from __future__ import annotations

from datetime import date, datetime, timezone
import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.extraction import extract_promise_from_message
from app.agents.promise_agent import run_promise_agent
from app.agents.reflector import reflect_and_propose_rules
from app.agents.voice import transcribe_voice_audio
from app.config import get_settings
from app.db.session import get_db
from app.engines.bazaarbrain import analyze_local_market, create_local_event, get_market_context_for_date
from app.engines.returnsense import analyze_returns, check_return_risk_for_order, create_return_incident
from app.engines.shopshield import (
    add_ledger_entry_and_scan,
    check_pricing_anomaly_for_order,
    resolve_loss_alert,
    scan_hidden_losses,
)
from app.memory.hindsight_client import memory_gateway
from app.models.entities import Customer, LossAlert, MemoryRecord, Order, OrderEvent, Rule, Shop, SimRun, Staff, Suggestion
from app.schemas.api import (
    BriefingItem,
    BriefingResponse,
    CalibrationSummary,
    ChatRequest,
    ChatResponse,
    CustomerDetailOut,
    CustomerSummaryOut,
    DashboardOrdersResponse,
    LedgerEntryCreateRequest,
    LocalEventCreateRequest,
    LossAlertPatchRequest,
    MemoryOut,
    MemoryPatchRequest,
    OrderCreateRequest,
    OrderOut,
    OrderOutcomeRequest,
    PublicPromiseOut,
    RecalledMemoryCitation,
    ReflectResponseOut,
    ReturnIncidentCreateRequest,
    RuleOut,
    RulePatchRequest,
    ShopOut,
    SimCompareResponse,
    SimMetrics,
    SimRunRequest,
    VoiceTranscribeResponse,
)
from app.seed.datasets import get_dataset_catalog_and_evaluation
from app.seed.synthetic import ensure_seed_data
from app.sim.simulator import SIMULATION_DISCLAIMER, build_learning_milestones, run_simulation
from app.stats.calibration import HistoricalOrderSample, calibrate_promise

router = APIRouter()

SAMPLES_PATH = Path(__file__).resolve().parents[1] / "seed" / "sample_messages.json"


def _get_shop_or_404(db: Session, shop_id: str) -> Shop:
    shop = db.get(Shop, shop_id)
    if not shop:
        raise HTTPException(status_code=404, detail=f"Shop '{shop_id}' not found")
    return shop


def _completed_order_samples(db: Session, shop_id: str) -> list[HistoricalOrderSample]:
    rows = db.scalars(
        select(Order).where(
            Order.shop_id == shop_id,
            Order.status.in_(["delivered", "late", "returned"]),
            Order.delivered_date.is_not(None),
        )
    ).all()
    samples: list[HistoricalOrderSample] = []
    for o in rows:
        if o.delivered_date is None:
            continue
        samples.append(
            HistoricalOrderSample(
                order_id=o.id,
                item_type=o.item_type,
                fabric=o.fabric,
                embellishment=o.embellishment,
                occasion=o.occasion,
                created_date=o.created_at.date(),
                promised_date=o.promised_date,
                actual_date=o.delivered_date,
                status=o.status,
            )
        )
    return samples


def _approved_rule_texts(db: Session, shop_id: str) -> list[str]:
    rules = db.scalars(
        select(Rule).where(Rule.shop_id == shop_id, Rule.status == "approved").order_by(Rule.created_at.asc())
    ).all()
    return [r.text for r in rules]


def _order_to_out(
    o: Order,
    customer_name: str,
    staff_name: str | None,
    risk_badge: str = "low",
    risk_reason: str = "",
) -> OrderOut:
    return OrderOut(
        id=o.id,
        shop_id=o.shop_id,
        customer_id=o.customer_id,
        customer_name=customer_name,
        item_type=o.item_type,
        fabric=o.fabric,
        embellishment=o.embellishment,
        occasion=o.occasion,
        modifications=o.modifications,
        measurements_json=o.measurements_json or {},
        price=o.price,
        created_at=o.created_at,
        promised_date=o.promised_date,
        ready_date=o.ready_date,
        delivered_date=o.delivered_date,
        status=o.status,
        assigned_staff_id=o.assigned_staff_id,
        assigned_staff_name=staff_name,
        public_token=o.public_token,
        risk_badge=risk_badge,  # type: ignore[arg-type]
        risk_reason=risk_reason,
    )


@router.get("/health")
async def health(db: Session = Depends(get_db)) -> dict[str, Any]:
    settings = get_settings()
    hindsight_status = await memory_gateway.check_health()
    db_ok = True
    try:
        db.scalars(select(Shop.id).limit(1)).all()
    except Exception:
        db_ok = False
    return {
        "status": "ok" if db_ok else "degraded",
        "database": db_ok,
        "hindsight": hindsight_status,
        "groq_configured": bool(settings.groq_api_key and settings.groq_api_key != "your_groq_api_key_here"),
        "groq_model": settings.groq_model,
    }


@router.get("/shops", response_model=list[ShopOut])
def list_shops(db: Session = Depends(get_db)) -> list[ShopOut]:
    shops = db.scalars(select(Shop).order_by(Shop.id.asc())).all()
    return [
        ShopOut(
            id=s.id,
            name=s.name,
            owner_name=s.owner_name,
            city=s.city,
            hindsight_bank_id=s.hindsight_bank_id,
        )
        for s in shops
    ]


@router.get("/staff")
def list_staff(shop_id: str = Query("lakshmi_boutique"), db: Session = Depends(get_db)) -> list[dict[str, str]]:
    _get_shop_or_404(db, shop_id)
    rows = db.scalars(select(Staff).where(Staff.shop_id == shop_id).order_by(Staff.name.asc())).all()
    return [{"id": s.id, "name": s.name, "skills": s.skills} for s in rows]


@router.get("/samples")
def list_sample_messages() -> list[dict[str, str]]:
    if SAMPLES_PATH.exists():
        return json.loads(SAMPLES_PATH.read_text(encoding="utf-8"))
    return []


@router.post("/seed")
def reseed_data(force: bool = Query(False), db: Session = Depends(get_db)) -> dict[str, int]:
    return ensure_seed_data(db, force=force)


@router.post("/memories/sync")
async def sync_memories_to_hindsight(
    shop_id: str = Query("lakshmi_boutique"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    shop = _get_shop_or_404(db, shop_id)
    synced = await memory_gateway.sync_pending_memories(db, shop.id, shop.hindsight_bank_id, shop.name)
    return {"shop_id": shop.id, "bank_id": shop.hindsight_bank_id, "synced": synced}


@router.post("/voice/transcribe", response_model=VoiceTranscribeResponse)
async def voice_transcribe(
    audio: UploadFile = File(...),
    language: str | None = Form(None),
) -> VoiceTranscribeResponse:
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Empty audio recording uploaded.")
    try:
        return await transcribe_voice_audio(audio_bytes, audio.filename or "voice.webm", language_hint=language)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Voice transcription failed: {exc}") from exc


@router.post("/chat", response_model=ChatResponse)
async def chat_intake(payload: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    shop = _get_shop_or_404(db, payload.shop_id)
    ref_day = payload.reference_date or date.today()
    customers = db.scalars(select(Customer).where(Customer.shop_id == shop.id)).all()
    cust_by_name = {c.name.lower(): c for c in customers}

    extracted, llm_mode = await extract_promise_from_message(
        payload.message,
        known_customer_names=[c.name for c in customers],
        reference_date=ref_day,
    )

    if extracted.missing_fields:
        missing_labels = []
        if "customer_name" in extracted.missing_fields:
            missing_labels.append("the customer's name")
        if "item_type" in extracted.missing_fields:
            missing_labels.append("the garment item (blouse, kurta, lehenga, salwar set, or alteration)")
        question = f"Could you confirm {' and '.join(missing_labels)} so I can check past delivery history?"
        health = await memory_gateway.check_health()
        return ChatResponse(
            shop_id=shop.id,
            extracted=extracted,
            needs_clarification=True,
            clarification_question=question,
            calibration=None,
            explanation=question,
            recalled_memories=[],
            active_rules_applied=[],
            memory_online=bool(health.get("online")),
            memory_mode="hindsight" if health.get("online") else "offline_fallback",
            llm_mode=llm_mode,
            suggestion_id=None,
        )

    matched_cust = cust_by_name.get((extracted.customer_name or "").lower())
    if matched_cust is None and extracted.customer_name:
        first_tok = extracted.customer_name.split()[0].lower()
        for c in customers:
            if c.name.split()[0].lower() == first_tok:
                matched_cust = c
                extracted.customer_name = c.name
                break

    history = _completed_order_samples(db, shop.id)
    active_rules = _approved_rule_texts(db, shop.id)

    agent_res = await run_promise_agent(
        db=db,
        shop=shop,
        extracted=extracted,
        matched_cust=matched_cust,
        history=history,
        active_rules=active_rules,
        ref_day=ref_day,
    )
    cal_summary = agent_res.calibration
    recalled = agent_res.recalled
    memory_online = agent_res.memory_online
    explanation = agent_res.explanation
    if agent_res.llm_mode != "deterministic_fallback":
        llm_mode = agent_res.llm_mode

    # Cross-pillar intelligence from ReturnSense, BazaarBrain, and ShopShield
    rs_warnings = check_return_risk_for_order(
        db=db,
        shop_id=shop.id,
        item_type=extracted.item_type or "blouse",
        fabric=extracted.fabric,
        customer_id=matched_cust.id if matched_cust else None,
    )
    bb_extra_days, bb_notes = get_market_context_for_date(db, shop.id, extracted.resolved_date or ref_day)
    if bb_extra_days > 0:
        cal_summary.evidence_points.append(
            f"BazaarBrain local calendar adds +{bb_extra_days}d caution due to active neighbourhood event(s)."
        )
    ss_warnings = check_pricing_anomaly_for_order(
        db=db,
        shop_id=shop.id,
        item_type=extracted.item_type or "blouse",
        embellishment=extracted.embellishment,
        quoted_price=extracted.price,
    )
    pillar_insights = {
        "returnsense": rs_warnings,
        "bazaarbrain": bb_notes,
        "shopshield": ss_warnings,
    }

    sug = Suggestion(
        shop_id=shop.id,
        customer_name=extracted.customer_name or "",
        requested_date=extracted.resolved_date,
        suggested_date=cal_summary.suggested_safe_date,
        risk=cal_summary.risk,
        confidence=cal_summary.confidence,
        evidence_json={
            "calibration": cal_summary.model_dump(mode="json"),
            "recalled_memory_ids": [r.memory_id for r in recalled],
            "pillar_insights": pillar_insights,
        },
        owner_choice="pending",
    )
    db.add(sug)
    db.commit()
    db.refresh(sug)

    return ChatResponse(
        shop_id=shop.id,
        extracted=extracted,
        needs_clarification=False,
        clarification_question=None,
        calibration=cal_summary,
        explanation=explanation,
        recalled_memories=recalled,
        active_rules_applied=active_rules,
        memory_online=memory_online,
        memory_mode="hindsight" if memory_online else "offline_fallback",
        llm_mode=llm_mode,
        tool_calls_executed=agent_res.tool_calls_executed,
        tool_recovery_used=agent_res.tool_recovery_used,
        pillar_insights=pillar_insights,
        suggestion_id=sug.id,
    )


@router.post("/orders", response_model=OrderOut)
async def create_order(payload: OrderCreateRequest, db: Session = Depends(get_db)) -> OrderOut:
    shop = _get_shop_or_404(db, payload.shop_id)

    if payload.idempotency_key:
        existing = db.scalar(
            select(Order).where(
                Order.shop_id == shop.id,
                Order.idempotency_key == payload.idempotency_key,
            )
        )
        if existing:
            cust = db.get(Customer, existing.customer_id)
            staff = db.get(Staff, existing.assigned_staff_id) if existing.assigned_staff_id else None
            return _order_to_out(existing, cust.name if cust else payload.customer_name, staff.name if staff else None)

    customers = db.scalars(select(Customer).where(Customer.shop_id == shop.id)).all()
    customer = next(
        (c for c in customers if c.name.lower() == payload.customer_name.strip().lower()),
        None,
    )
    if customer is None:
        customer = Customer(
            shop_id=shop.id,
            name=payload.customer_name.strip(),
            phone_fake=payload.customer_phone_fake or f"+91-90000-{len(customers) + 300:05d}",
            notes_summary=payload.modifications or "",
            preferences_json=payload.measurements_json or {},
        )
        db.add(customer)
        db.flush()
    elif payload.measurements_json:
        merged = {**(customer.preferences_json or {}), **payload.measurements_json}
        customer.preferences_json = merged

    order = Order(
        shop_id=shop.id,
        customer_id=customer.id,
        item_type=payload.item_type.strip().lower(),
        fabric=payload.fabric.strip().lower(),
        embellishment=payload.embellishment.strip().lower(),
        occasion=payload.occasion.strip().lower(),
        modifications=payload.modifications.strip(),
        measurements_json=payload.measurements_json or {},
        price=payload.price,
        promised_date=payload.promised_date,
        status="received",
        assigned_staff_id=payload.assigned_staff_id,
        idempotency_key=payload.idempotency_key,
    )
    db.add(order)
    db.flush()

    db.add(
        OrderEvent(
            order_id=order.id,
            type="promise",
            payload_json={
                "promised_date": payload.promised_date.isoformat(),
                "owner_choice": payload.owner_choice,
            },
        )
    )

    if payload.suggestion_id:
        sug = db.get(Suggestion, payload.suggestion_id)
        if sug and sug.shop_id == shop.id:
            sug.order_id = order.id
            sug.owner_choice = payload.owner_choice

    db.commit()
    db.refresh(order)

    # Retain promise memory in Hindsight
    emb_label = f"{order.embellishment}-embroidery " if order.embellishment != "none" else ""
    promise_text = (
        f"Promised {customer.name} a {emb_label}{order.fabric} {order.item_type} "
        f"by {order.promised_date.strftime('%a %d %b %Y')}."
    )
    if order.modifications:
        promise_text += f" Notes: {order.modifications}."
    await memory_gateway.retain(
        db=db,
        shop_id=shop.id,
        bank_id=shop.hindsight_bank_id,
        shop_name=shop.name,
        content=promise_text,
        category="promise",
        customer_id=customer.id,
        order_id=order.id,
        metadata={
            "customer_name": customer.name,
            "item_type": order.item_type,
            "embellishment": order.embellishment,
            "fabric": order.fabric,
            "promised_date": order.promised_date.isoformat(),
        },
    )

    if order.modifications:
        await memory_gateway.retain(
            db=db,
            shop_id=shop.id,
            bank_id=shop.hindsight_bank_id,
            shop_name=shop.name,
            content=f"{customer.name} preference for {order.item_type}: {order.modifications}.",
            category="preference",
            customer_id=customer.id,
            order_id=order.id,
            metadata={"customer_name": customer.name, "item_type": order.item_type},
        )

    staff = db.get(Staff, order.assigned_staff_id) if order.assigned_staff_id else None
    return _order_to_out(order, customer.name, staff.name if staff else None)


@router.patch("/orders/{order_id}/outcome", response_model=OrderOut)
async def update_order_outcome(
    order_id: str,
    payload: OrderOutcomeRequest,
    db: Session = Depends(get_db),
) -> OrderOut:
    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    shop = _get_shop_or_404(db, order.shop_id)
    customer = db.get(Customer, order.customer_id)
    staff = db.get(Staff, order.assigned_staff_id) if order.assigned_staff_id else None
    tailor_label = payload.tailor_name or (staff.name if staff else None)
    actual_d = payload.actual_date or date.today()

    order.status = payload.status
    if payload.status == "ready":
        order.ready_date = actual_d
    elif payload.status in ("delivered", "late", "returned"):
        if order.ready_date is None:
            order.ready_date = actual_d
        order.delivered_date = actual_d

    evt_type = "return" if payload.status == "returned" else ("delay" if payload.status == "late" else payload.status)
    db.add(
        OrderEvent(
            order_id=order.id,
            type=evt_type,
            payload_json={
                "status": payload.status,
                "actual_date": actual_d.isoformat(),
                "cause": payload.cause,
                "complaint_note": payload.complaint_note,
                "tailor": tailor_label,
            },
        )
    )
    db.commit()
    db.refresh(order)

    if payload.status in ("delivered", "late", "returned") and customer is not None:
        days_diff = (actual_d - order.promised_date).days
        cause_text = payload.cause or payload.complaint_note or "no cause specified"
        if payload.status == "returned":
            mem_text = (
                f"{customer.name} returned {order.fabric} {order.item_type}: {cause_text}."
                + (f" Tailor: {tailor_label}." if tailor_label else "")
            )
            cat = "return"
        elif payload.status == "late" or days_diff > 0:
            mem_text = (
                f"{customer.name}'s {order.embellishment}-embroidery {order.fabric} {order.item_type} "
                f"delivered {actual_d.strftime('%a %d %b')}, {max(1, days_diff)} day(s) late. Cause: {cause_text}."
                + (f" Tailor: {tailor_label}." if tailor_label else "")
            )
            cat = "outcome"
        else:
            mem_text = (
                f"{customer.name}'s {order.fabric} {order.item_type} delivered on time on {actual_d.strftime('%a %d %b')}."
            )
            cat = "outcome"

        await memory_gateway.retain(
            db=db,
            shop_id=shop.id,
            bank_id=shop.hindsight_bank_id,
            shop_name=shop.name,
            content=mem_text,
            category=cat,
            customer_id=customer.id,
            order_id=order.id,
            metadata={
                "customer_name": customer.name,
                "item_type": order.item_type,
                "embellishment": order.embellishment,
                "tailor": tailor_label or "",
                "status": payload.status,
            },
        )

    return _order_to_out(order, customer.name if customer else "Customer", tailor_label)


@router.get("/orders", response_model=DashboardOrdersResponse)
def list_orders(
    shop_id: str = Query("lakshmi_boutique"),
    status: str | None = Query(None),
    db: Session = Depends(get_db),
) -> DashboardOrdersResponse:
    _get_shop_or_404(db, shop_id)
    customers = {c.id: c.name for c in db.scalars(select(Customer).where(Customer.shop_id == shop_id)).all()}
    staff_map = {s.id: s.name for s in db.scalars(select(Staff).where(Staff.shop_id == shop_id)).all()}
    history = _completed_order_samples(db, shop_id)
    active_rules = _approved_rule_texts(db, shop_id)

    total_completed = len(history)
    total_on_time = sum(1 for h in history if not h.is_late and h.status == "delivered")
    reliability_score = round((total_on_time / total_completed) * 100) if total_completed >= 3 else None

    q = select(Order).where(Order.shop_id == shop_id)
    if status:
        q = q.where(Order.status == status)
    orders = db.scalars(q.order_by(Order.promised_date.asc(), Order.created_at.desc())).all()

    out_orders: list[OrderOut] = []
    today = date.today()
    for o in orders:
        risk_badge = "low"
        risk_reason = ""
        if o.status in ("received", "in_progress", "ready"):
            cal = calibrate_promise(
                history=history,
                item_type=o.item_type,
                embellishment=o.embellishment,
                fabric=o.fabric,
                occasion=o.occasion,
                order_date=o.created_at.date(),
                requested_date=o.promised_date,
                active_rules=active_rules,
            )
            risk_badge = cal.risk
            if o.promised_date < today and o.status != "ready":
                risk_badge = "high"
                risk_reason = f"Past due by {(today - o.promised_date).days} day(s)"
            elif cal.risk != "low":
                risk_reason = f"Safe target {cal.suggested_safe_date.strftime('%d %b')} ({cal.confidence})"
        elif o.status in ("late", "returned"):
            risk_badge = "high"
            risk_reason = "Missed promise / returned"

        out_orders.append(
            _order_to_out(
                o,
                customers.get(o.customer_id, "Unknown"),
                staff_map.get(o.assigned_staff_id) if o.assigned_staff_id else None,
                risk_badge=risk_badge,
                risk_reason=risk_reason,
            )
        )

    return DashboardOrdersResponse(
        shop_id=shop_id,
        promise_reliability_score=reliability_score,
        total_completed=total_completed,
        total_on_time=total_on_time,
        orders=out_orders,
    )


@router.get("/orders/public/{token}", response_model=PublicPromiseOut)
def get_public_promise(token: str, db: Session = Depends(get_db)) -> PublicPromiseOut:
    order = db.scalar(select(Order).where(Order.public_token == token))
    if not order:
        raise HTTPException(status_code=404, detail="Promise link not found")
    shop = _get_shop_or_404(db, order.shop_id)
    customer = db.get(Customer, order.customer_id)
    first_name = (customer.name.split()[0] if customer and customer.name else "Customer")
    return PublicPromiseOut(
        order_id=order.id,
        shop_name=shop.name,
        shop_city=shop.city,
        customer_first_name=first_name,
        item_type=order.item_type,
        fabric=order.fabric,
        embellishment=order.embellishment,
        modifications=order.modifications,
        status=order.status,
        promised_date=order.promised_date,
        ready_date=order.ready_date,
        delivered_date=order.delivered_date,
        created_at=order.created_at,
    )


@router.get("/customers", response_model=list[CustomerSummaryOut])
def list_customers(shop_id: str = Query("lakshmi_boutique"), db: Session = Depends(get_db)) -> list[CustomerSummaryOut]:
    _get_shop_or_404(db, shop_id)
    customers = db.scalars(select(Customer).where(Customer.shop_id == shop_id).order_by(Customer.name.asc())).all()
    orders = db.scalars(select(Order).where(Order.shop_id == shop_id)).all()
    counts: dict[str, dict[str, int]] = {}
    for o in orders:
        c = counts.setdefault(o.customer_id, {"total": 0, "returns": 0, "late": 0})
        c["total"] += 1
        if o.status == "returned":
            c["returns"] += 1
        if o.status == "late":
            c["late"] += 1

    return [
        CustomerSummaryOut(
            id=cust.id,
            shop_id=cust.shop_id,
            name=cust.name,
            phone_fake=cust.phone_fake,
            notes_summary=cust.notes_summary,
            preferences_json=cust.preferences_json or {},
            order_count=counts.get(cust.id, {}).get("total", 0),
            return_count=counts.get(cust.id, {}).get("returns", 0),
            late_count=counts.get(cust.id, {}).get("late", 0),
        )
        for cust in customers
    ]


@router.get("/customers/{customer_id}", response_model=CustomerDetailOut)
async def get_customer_detail(customer_id: str, db: Session = Depends(get_db)) -> CustomerDetailOut:
    cust = db.get(Customer, customer_id)
    if not cust:
        raise HTTPException(status_code=404, detail="Customer not found")
    shop = _get_shop_or_404(db, cust.shop_id)
    staff_map = {s.id: s.name for s in db.scalars(select(Staff).where(Staff.shop_id == shop.id)).all()}
    orders = db.scalars(
        select(Order).where(Order.customer_id == cust.id).order_by(Order.created_at.desc())
    ).all()

    recalled_raw, memory_online = await memory_gateway.recall(
        db=db,
        shop_id=shop.id,
        bank_id=shop.hindsight_bank_id,
        query=f"{cust.name} preferences measurements returns complaints orders",
        customer_id=cust.id,
        customer_name=cust.name,
        limit=8,
    )

    summary = CustomerSummaryOut(
        id=cust.id,
        shop_id=cust.shop_id,
        name=cust.name,
        phone_fake=cust.phone_fake,
        notes_summary=cust.notes_summary,
        preferences_json=cust.preferences_json or {},
        order_count=len(orders),
        return_count=sum(1 for o in orders if o.status == "returned"),
        late_count=sum(1 for o in orders if o.status == "late"),
    )

    return CustomerDetailOut(
        customer=summary,
        orders=[
            _order_to_out(
                o,
                cust.name,
                staff_map.get(o.assigned_staff_id) if o.assigned_staff_id else None,
                risk_badge="high" if o.status in ("late", "returned") else "low",
            )
            for o in orders
        ],
        recalled_memories=[RecalledMemoryCitation(**r) for r in recalled_raw],
        memory_online=memory_online,
        memory_mode="hindsight" if memory_online else "offline_fallback",
    )


@router.post("/reflect", response_model=ReflectResponseOut)
async def trigger_reflect(
    shop_id: str = Query("lakshmi_boutique"),
    db: Session = Depends(get_db),
) -> ReflectResponseOut:
    shop = _get_shop_or_404(db, shop_id)
    result = await reflect_and_propose_rules(db, shop)
    return ReflectResponseOut(
        shop_id=result["shop_id"],
        bank_id=result["bank_id"],
        summary=result["summary"],
        proposed_rules=[
            RuleOut(
                id=r.id,
                shop_id=r.shop_id,
                text=r.text,
                rationale=r.rationale,
                status=r.status,
                source_memory_refs=r.source_memory_refs or [],
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
            for r in result["proposed_rules"]
        ],
        memory_online=result["memory_online"],
        memory_mode=result["memory_mode"],
    )


@router.get("/rules", response_model=list[RuleOut])
def list_rules(shop_id: str = Query("lakshmi_boutique"), db: Session = Depends(get_db)) -> list[RuleOut]:
    _get_shop_or_404(db, shop_id)
    rules = db.scalars(select(Rule).where(Rule.shop_id == shop_id).order_by(Rule.created_at.desc())).all()
    return [
        RuleOut(
            id=r.id,
            shop_id=r.shop_id,
            text=r.text,
            rationale=r.rationale,
            status=r.status,
            source_memory_refs=r.source_memory_refs or [],
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in rules
    ]


@router.patch("/rules/{rule_id}", response_model=RuleOut)
async def update_rule(rule_id: str, payload: RulePatchRequest, db: Session = Depends(get_db)) -> RuleOut:
    rule = db.get(Rule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    shop = _get_shop_or_404(db, rule.shop_id)

    if payload.text is not None and payload.text.strip():
        rule.text = payload.text.strip()
    if payload.status is not None:
        rule.status = payload.status
    rule.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(rule)

    if payload.status == "approved":
        await memory_gateway.retain(
            db=db,
            shop_id=shop.id,
            bank_id=shop.hindsight_bank_id,
            shop_name=shop.name,
            content=f"Owner approved rule: {rule.text}",
            category="owner_decision",
            metadata={"rule_id": rule.id},
        )
    elif payload.status == "rejected":
        await memory_gateway.retain(
            db=db,
            shop_id=shop.id,
            bank_id=shop.hindsight_bank_id,
            shop_name=shop.name,
            content=f"Owner rejected proposed rule: {rule.text}",
            category="owner_decision",
            metadata={"rule_id": rule.id},
        )

    return RuleOut(
        id=rule.id,
        shop_id=rule.shop_id,
        text=rule.text,
        rationale=rule.rationale,
        status=rule.status,
        source_memory_refs=rule.source_memory_refs or [],
        created_at=rule.created_at,
        updated_at=rule.updated_at,
    )


@router.get("/memories", response_model=list[MemoryOut])
def list_memories(
    shop_id: str = Query("lakshmi_boutique"),
    customer_id: str | None = Query(None),
    q: str | None = Query(None),
    db: Session = Depends(get_db),
) -> list[MemoryOut]:
    _get_shop_or_404(db, shop_id)
    customers = {c.id: c.name for c in db.scalars(select(Customer).where(Customer.shop_id == shop_id)).all()}
    stmt = select(MemoryRecord).where(MemoryRecord.shop_id == shop_id, MemoryRecord.state == "valid")
    if customer_id:
        stmt = stmt.where(MemoryRecord.customer_id == customer_id)
    rows = db.scalars(stmt.order_by(MemoryRecord.created_at.desc())).all()
    if q and q.strip():
        needle = q.strip().lower()
        rows = [
            r
            for r in rows
            if needle in r.text.lower()
            or needle in r.category.lower()
            or needle in customers.get(r.customer_id or "", "").lower()
        ]
    return [
        MemoryOut(
            id=r.id,
            shop_id=r.shop_id,
            bank_id=r.bank_id,
            customer_id=r.customer_id,
            customer_name=customers.get(r.customer_id or ""),
            order_id=r.order_id,
            hindsight_memory_id=r.hindsight_memory_id,
            category=r.category,
            text=r.text,
            metadata_json=r.metadata_json or {},
            state=r.state,
            source=r.source,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in rows
    ]


@router.patch("/memories/{memory_id}", response_model=MemoryOut)
async def patch_memory(memory_id: str, payload: MemoryPatchRequest, db: Session = Depends(get_db)) -> MemoryOut:
    rec = db.get(MemoryRecord, memory_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Memory not found")
    updated, _ = await memory_gateway.edit_memory(db, rec, payload.text.strip(), payload.category)
    cust = db.get(Customer, updated.customer_id) if updated.customer_id else None
    return MemoryOut(
        id=updated.id,
        shop_id=updated.shop_id,
        bank_id=updated.bank_id,
        customer_id=updated.customer_id,
        customer_name=cust.name if cust else None,
        order_id=updated.order_id,
        hindsight_memory_id=updated.hindsight_memory_id,
        category=updated.category,
        text=updated.text,
        metadata_json=updated.metadata_json or {},
        state=updated.state,
        source=updated.source,
        created_at=updated.created_at,
        updated_at=updated.updated_at,
    )


@router.delete("/memories/{memory_id}")
async def delete_memory(memory_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    rec = db.get(MemoryRecord, memory_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Memory not found")
    hindsight_deleted = await memory_gateway.delete_memory(db, rec)
    return {"deleted": True, "memory_id": memory_id, "hindsight_synced": hindsight_deleted}


@router.post("/sim/run", response_model=SimCompareResponse)
def run_time_machine(payload: SimRunRequest, db: Session = Depends(get_db)) -> SimCompareResponse:
    shop = _get_shop_or_404(db, payload.shop_id)
    modes = ["off", "on"] if payload.mode == "both" else [payload.mode]
    out_off: SimMetrics | None = None
    out_on: SimMetrics | None = None

    for mode in modes:
        metrics = run_simulation(mode=mode, seed=payload.seed, num_orders=payload.num_orders)
        sim_row = SimRun(
            shop_id=shop.id,
            mode=mode,
            seed=payload.seed,
            metrics_json=metrics.model_dump(mode="json", exclude={"timeline", "sample_traces"}),
            timeline_json=[t.model_dump(mode="json") for t in metrics.timeline],
        )
        db.add(sim_row)
        if mode == "off":
            out_off = metrics
        else:
            out_on = metrics
    db.commit()

    return SimCompareResponse(
        seed=payload.seed,
        simulation_disclaimer=SIMULATION_DISCLAIMER,
        memory_off=out_off,
        memory_on=out_on,
        learning_milestones=build_learning_milestones(out_off, out_on),
    )


@router.get("/sim/compare", response_model=SimCompareResponse)
def compare_time_machine(
    shop_id: str = Query("lakshmi_boutique"),
    seed: int = Query(42),
    num_orders: int = Query(40, ge=12, le=80),
    db: Session = Depends(get_db),
) -> SimCompareResponse:
    _get_shop_or_404(db, shop_id)
    off = run_simulation(mode="off", seed=seed, num_orders=num_orders)
    on = run_simulation(mode="on", seed=seed, num_orders=num_orders)
    return SimCompareResponse(
        seed=seed,
        simulation_disclaimer=SIMULATION_DISCLAIMER,
        memory_off=off,
        memory_on=on,
        learning_milestones=build_learning_milestones(off, on),
    )


@router.get("/banks/isolation")
async def bank_isolation_status(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """Show per-shop isolated Hindsight memory bank counts to prove banks never leak across shops."""
    shops = db.scalars(select(Shop).order_by(Shop.id.asc())).all()
    out: list[dict[str, Any]] = []
    for s in shops:
        mems = db.scalars(
            select(MemoryRecord).where(MemoryRecord.shop_id == s.id, MemoryRecord.state == "valid")
        ).all()
        orders = db.scalars(select(Order).where(Order.shop_id == s.id)).all()
        rules = db.scalars(select(Rule).where(Rule.shop_id == s.id, Rule.status == "approved")).all()
        out.append(
            {
                "shop_id": s.id,
                "shop_name": s.name,
                "city": s.city,
                "hindsight_bank_id": s.hindsight_bank_id,
                "memory_count": len(mems),
                "order_count": len(orders),
                "approved_rule_count": len(rules),
                "sample_memory": mems[0].text if mems else "",
            }
        )
    return out


@router.get("/briefing", response_model=BriefingResponse)
async def morning_briefing(
    shop_id: str = Query("lakshmi_boutique"),
    db: Session = Depends(get_db),
) -> BriefingResponse:
    shop = _get_shop_or_404(db, shop_id)
    today = date.today()
    open_orders = db.scalars(
        select(Order).where(
            Order.shop_id == shop.id,
            Order.status.in_(["received", "in_progress", "ready"]),
        )
    ).all()
    customers = {c.id: c for c in db.scalars(select(Customer).where(Customer.shop_id == shop.id)).all()}
    history = _completed_order_samples(db, shop.id)
    active_rules = _approved_rule_texts(db, shop.id)

    memory_online = False
    items: list[BriefingItem] = []

    for o in open_orders:
        cust = customers.get(o.customer_id)
        cust_name = cust.name if cust else "Customer"
        cal = calibrate_promise(
            history=history,
            item_type=o.item_type,
            embellishment=o.embellishment,
            fabric=o.fabric,
            occasion=o.occasion,
            order_date=o.created_at.date(),
            requested_date=o.promised_date,
            active_rules=active_rules,
        )
        days_remaining = (o.promised_date - today).days
        risk = cal.risk
        reasons = list(cal.evidence_points[:2])
        if days_remaining < 0 and o.status != "ready":
            risk = "high"
            reasons.insert(0, f"Already overdue by {abs(days_remaining)} day(s).")
        elif days_remaining <= 1 and o.status == "received":
            risk = "high"
            reasons.insert(0, "Due within 24 hours and still in 'received' state.")

        recalled_raw, mem_ok = await memory_gateway.recall(
            db=db,
            shop_id=shop.id,
            bank_id=shop.hindsight_bank_id,
            query=f"{cust_name} {o.embellishment} {o.fabric} {o.item_type}",
            customer_id=o.customer_id,
            customer_name=cust_name,
            item_type=o.item_type,
            limit=2,
        )
        memory_online = memory_online or mem_ok
        if recalled_raw:
            reasons.append(f"Memory: {recalled_raw[0]['text']}")

        if risk == "high":
            action = f"Call {cust_name} proactively or move to priority finishing (safe target {cal.suggested_safe_date.strftime('%d %b')})."
            followup = (
                f"Namaste {cust_name.split()[0]} garu! Quick update from {shop.name}: "
                f"your {o.fabric} {o.item_type} is in careful finishing ({o.modifications or 'standard fit'}). "
                f"To keep quality 100%, expected ready date is {cal.suggested_safe_date.strftime('%d %b')}. Please let us know if you need an earlier trial!"
            )
        elif risk == "medium":
            action = "Check tailor progress today and verify embroidery/lining status."
            followup = (
                f"Namaste {cust_name.split()[0]} garu, your {o.fabric} {o.item_type} at {shop.name} is progressing well for {o.promised_date.strftime('%d %b')}. We will ping once ready for pickup!"
            )
        else:
            action = "On track — keep standard schedule."
            followup = (
                f"Namaste {cust_name.split()[0]} garu! Your {o.fabric} {o.item_type} is on schedule for {o.promised_date.strftime('%d %b')} at {shop.name}."
            )

        items.append(
            BriefingItem(
                order_id=o.id,
                customer_name=cust_name,
                item_type=o.item_type,
                fabric=o.fabric,
                embellishment=o.embellishment,
                status=o.status,
                promised_date=o.promised_date,
                days_remaining=days_remaining,
                risk=risk,  # type: ignore[arg-type]
                reasons=reasons,
                suggested_action=action,
                whatsapp_followup_draft=followup,
            )
        )

    risk_rank = {"high": 0, "medium": 1, "low": 2}
    items.sort(key=lambda it: (risk_rank[it.risk], it.days_remaining))
    _, market_notes = get_market_context_for_date(db, shop.id, today)

    return BriefingResponse(
        shop_id=shop.id,
        as_of=today,
        at_risk_count=sum(1 for it in items if it.risk in ("high", "medium")),
        items=items,
        market_context_notes=market_notes,
        memory_online=memory_online,
    )


# --- Pillar 2: ReturnSense Routes ---
@router.get("/returns")
def get_return_intelligence(
    shop_id: str = Query("lakshmi_boutique"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    shop = _get_shop_or_404(db, shop_id)
    return analyze_returns(db, shop)


@router.post("/returns")
async def log_return_incident(
    payload: ReturnIncidentCreateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    shop = _get_shop_or_404(db, payload.shop_id)
    return await create_return_incident(
        db=db,
        shop=shop,
        item_type=payload.item_type,
        fabric=payload.fabric,
        reason_category=payload.reason_category,
        complaint_text=payload.complaint_text,
        preventive_action=payload.preventive_action,
        customer_id=payload.customer_id,
        supplier_id=payload.supplier_id,
        rework_cost_inr=payload.rework_cost_inr,
    )


# --- Pillar 3: BazaarBrain Routes ---
@router.get("/bazaar")
async def get_bazaar_intelligence(
    shop_id: str = Query("lakshmi_boutique"),
    target_date: date | None = Query(None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    shop = _get_shop_or_404(db, shop_id)
    return await analyze_local_market(db, shop, target_date=target_date)


@router.post("/bazaar/events")
async def add_bazaar_event(
    payload: LocalEventCreateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    shop = _get_shop_or_404(db, payload.shop_id)
    return await create_local_event(
        db=db,
        shop=shop,
        title=payload.title,
        event_type=payload.event_type,
        start_date=payload.start_date,
        end_date=payload.end_date,
        demand_shift_pct=payload.demand_shift_pct,
        turnaround_delta_days=payload.turnaround_delta_days,
        weather_or_traffic_note=payload.weather_or_traffic_note,
        outcome_observation=payload.outcome_observation,
    )


# --- Pillar 4: ShopShield Routes ---
@router.get("/shield")
async def get_shield_dashboard(
    shop_id: str = Query("lakshmi_boutique"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    shop = _get_shop_or_404(db, shop_id)
    return await scan_hidden_losses(db, shop)


@router.post("/shield/scan")
async def run_shield_scan(
    shop_id: str = Query("lakshmi_boutique"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    shop = _get_shop_or_404(db, shop_id)
    return await scan_hidden_losses(db, shop)


@router.post("/shield/entries")
async def create_shield_ledger_entry(
    payload: LedgerEntryCreateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    shop = _get_shop_or_404(db, payload.shop_id)
    return await add_ledger_entry_and_scan(db, shop, payload.model_dump())


@router.patch("/shield/alerts/{alert_id}")
async def update_shield_alert(
    alert_id: str,
    payload: LossAlertPatchRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    alert = db.get(LossAlert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Loss alert not found")
    shop = _get_shop_or_404(db, alert.shop_id)
    return await resolve_loss_alert(db, shop, alert, payload.status, payload.resolved_note)


@router.get("/datasets")
def list_external_datasets() -> dict[str, Any]:
    return get_dataset_catalog_and_evaluation()
