from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timezone
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.memory.hindsight_client import memory_gateway
from app.models.entities import LedgerEntry, LossAlert, Order, Shop


async def scan_hidden_losses(db: Session, shop: Shop) -> dict[str, Any]:
    """Deterministically detect cash/UPI mismatches, duplicate vendor payments, short deliveries, unrecorded refunds, and pricing errors."""
    entries = db.scalars(
        select(LedgerEntry).where(LedgerEntry.shop_id == shop.id).order_by(LedgerEntry.entry_date.desc())
    ).all()
    existing_alerts = db.scalars(select(LossAlert).where(LossAlert.shop_id == shop.id)).all()
    existing_keys = {(a.ledger_entry_id or "", a.alert_type) for a in existing_alerts}

    new_candidates: list[dict[str, Any]] = []

    # 1. Duplicate supplier payments (same party + same non-empty reference_code)
    inv_groups: dict[tuple[str, str], list[LedgerEntry]] = defaultdict(list)
    for ent in entries:
        if ent.entry_type == "supplier_invoice" and ent.reference_code:
            inv_groups[(ent.party_name.lower(), ent.reference_code.lower())].append(ent)

    for (_party, _ref), group in inv_groups.items():
        if len(group) >= 2:
            latest = group[0]
            key = (latest.id, "duplicate_supplier_payment")
            if key not in existing_keys:
                new_candidates.append(
                    {
                        "ledger_entry_id": latest.id,
                        "alert_type": "duplicate_supplier_payment",
                        "title": f"Duplicate payment to {latest.party_name} (Ref {latest.reference_code})",
                        "explanation": (
                            f"Invoice {latest.reference_code} for {latest.party_name} was paid {len(group)} times "
                            f"({', '.join(x.payment_mode for x in group)}). Duplicate outflow: ₹{latest.actual_amount_inr}."
                        ),
                        "estimated_loss_inr": latest.actual_amount_inr,
                    }
                )

    for ent in entries:
        # 2. Cash vs Digital mismatch on daily settlement
        if ent.entry_type == "daily_settlement" and ent.actual_amount_inr < ent.expected_amount_inr:
            diff = ent.expected_amount_inr - ent.actual_amount_inr
            if (ent.id, "cash_upi_mismatch") not in existing_keys:
                new_candidates.append(
                    {
                        "ledger_entry_id": ent.id,
                        "alert_type": "cash_upi_mismatch",
                        "title": f"Cash & UPI settlement shortfall on {ent.entry_date}",
                        "explanation": (
                            f"Expected counter total ₹{ent.expected_amount_inr}, recorded ₹{ent.actual_amount_inr} "
                            f"(₹{diff} gap). Note: {ent.notes}"
                        ),
                        "estimated_loss_inr": diff,
                    }
                )

        # 3. Short delivery vs invoiced quantity
        if ent.entry_type == "supplier_invoice" and ent.quantity_invoiced > ent.quantity_received >= 0:
            missing_qty = ent.quantity_invoiced - ent.quantity_received
            unit_cost = ent.actual_amount_inr / max(1, ent.quantity_invoiced)
            est_loss = round(missing_qty * unit_cost)
            if (ent.id, "short_delivery") not in existing_keys:
                new_candidates.append(
                    {
                        "ledger_entry_id": ent.id,
                        "alert_type": "short_delivery",
                        "title": f"Short delivery from {ent.party_name} ({ent.reference_code})",
                        "explanation": (
                            f"Invoiced {ent.quantity_invoiced} units for ₹{ent.actual_amount_inr}, "
                            f"but received only {ent.quantity_received} units ({missing_qty} short; est. ₹{est_loss})."
                        ),
                        "estimated_loss_inr": est_loss,
                    }
                )

        # 4. Unrecorded customer refund
        if ent.entry_type == "customer_refund" and ent.actual_amount_inr > 0 and ent.expected_amount_inr == 0:
            if (ent.id, "unrecorded_refund") not in existing_keys:
                new_candidates.append(
                    {
                        "ledger_entry_id": ent.id,
                        "alert_type": "unrecorded_refund",
                        "title": f"Unreceipted cash refund to {ent.party_name}",
                        "explanation": (
                            f"₹{ent.actual_amount_inr} paid out via {ent.payment_mode} without matching return/credit ledger receipt. {ent.notes}"
                        ),
                        "estimated_loss_inr": ent.actual_amount_inr,
                    }
                )

        # 5. Pricing mistake (billed well below standard catalog/expected rate)
        if ent.entry_type == "billing_entry" and ent.actual_amount_inr < ent.expected_amount_inr:
            diff = ent.expected_amount_inr - ent.actual_amount_inr
            if (ent.id, "pricing_mistake") not in existing_keys:
                new_candidates.append(
                    {
                        "ledger_entry_id": ent.id,
                        "alert_type": "pricing_mistake",
                        "title": f"Under-billing detected on {ent.reference_code} ({ent.party_name})",
                        "explanation": (
                            f"Standard rate is ₹{ent.expected_amount_inr}, but billed only ₹{ent.actual_amount_inr} "
                            f"(₹{diff} undercharge). {ent.notes}"
                        ),
                        "estimated_loss_inr": diff,
                    }
                )

    created_alerts: list[LossAlert] = []
    for cand in new_candidates:
        alert = LossAlert(
            shop_id=shop.id,
            ledger_entry_id=cand["ledger_entry_id"],
            alert_type=cand["alert_type"],
            title=cand["title"],
            explanation=cand["explanation"],
            estimated_loss_inr=cand["estimated_loss_inr"],
            status="open",
        )
        db.add(alert)
        created_alerts.append(alert)

    if created_alerts:
        db.commit()
        for al in created_alerts:
            db.refresh(al)
            await memory_gateway.retain(
                db=db,
                shop_id=shop.id,
                bank_id=shop.hindsight_bank_id,
                shop_name=shop.name,
                content=f"ShopShield alert ({al.alert_type}): {al.title} — {al.explanation}",
                category="loss_alert",
                metadata={"pillar": "shopshield", "alert_type": al.alert_type, "loss_inr": str(al.estimated_loss_inr)},
            )

    all_alerts = db.scalars(
        select(LossAlert).where(LossAlert.shop_id == shop.id).order_by(LossAlert.created_at.desc())
    ).all()

    open_loss = sum(a.estimated_loss_inr for a in all_alerts if a.status == "open")
    recovered_loss = sum(a.estimated_loss_inr for a in all_alerts if a.status == "resolved")

    # Historical discrepancy analysis: group recurring alerts by type and refund spike summary
    by_type: dict[str, dict[str, int]] = {}
    for al in all_alerts:
        bucket = by_type.setdefault(al.alert_type, {"count": 0, "total_inr": 0})
        bucket["count"] += 1
        bucket["total_inr"] += al.estimated_loss_inr

    refund_entries = [e for e in entries if e.entry_type == "customer_refund"]
    refund_spike = {
        "refund_count": len(refund_entries),
        "refund_total_inr": sum(e.actual_amount_inr for e in refund_entries),
        "unusual_refund_pattern": len(refund_entries) >= 2 or any(e.expected_amount_inr == 0 for e in refund_entries),
    }

    return {
        "shop_id": shop.id,
        "new_alerts_found": len(created_alerts),
        "open_exposure_inr": open_loss,
        "recovered_inr": recovered_loss,
        "discrepancy_summary": [
            {"alert_type": k, "count": v["count"], "total_inr": v["total_inr"]}
            for k, v in by_type.items()
        ],
        "refund_pattern": refund_spike,
        "alerts": [
            {
                "id": a.id,
                "alert_type": a.alert_type,
                "title": a.title,
                "explanation": a.explanation,
                "estimated_loss_inr": a.estimated_loss_inr,
                "status": a.status,
                "resolved_note": a.resolved_note,
                "created_at": a.created_at.isoformat(),
            }
            for a in all_alerts
        ],
        "entries": [
            {
                "id": e.id,
                "entry_date": e.entry_date.isoformat(),
                "entry_type": e.entry_type,
                "party_name": e.party_name,
                "reference_code": e.reference_code,
                "expected_amount_inr": e.expected_amount_inr,
                "actual_amount_inr": e.actual_amount_inr,
                "payment_mode": e.payment_mode,
                "quantity_invoiced": e.quantity_invoiced,
                "quantity_received": e.quantity_received,
                "notes": e.notes,
            }
            for e in entries
        ],
    }


def check_pricing_anomaly_for_order(
    db: Session,
    shop_id: str,
    item_type: str,
    embellishment: str,
    quoted_price: int | None,
) -> list[str]:
    """Flag potential under-pricing in Chat Intake compared to historical comparable prices."""
    if quoted_price is None:
        return []
    comparable_prices = [
        o.price
        for o in db.scalars(
            select(Order).where(
                Order.shop_id == shop_id,
                Order.item_type == item_type.lower(),
                Order.embellishment == embellishment.lower(),
                Order.price.is_not(None),
            )
        ).all()
        if o.price is not None
    ]
    if len(comparable_prices) < 3:
        return []
    comparable_prices.sort()
    median_price = comparable_prices[len(comparable_prices) // 2]
    if quoted_price < round(median_price * 0.65):
        return [
            f"ShopShield Pricing Check: Quoted ₹{quoted_price} is much lower than typical ₹{median_price} for {embellishment} {item_type} (prevents billing mistake)."
        ]
    return []


async def resolve_loss_alert(
    db: Session,
    shop: Shop,
    alert: LossAlert,
    status: str,
    resolved_note: str = "",
) -> dict[str, Any]:
    alert.status = status
    alert.resolved_note = resolved_note.strip()
    alert.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)

    mem_text = (
        f"ShopShield owner decision ({status}): {alert.title}. "
        + (f"Note: {resolved_note}." if resolved_note else "")
    )
    await memory_gateway.retain(
        db=db,
        shop_id=shop.id,
        bank_id=shop.hindsight_bank_id,
        shop_name=shop.name,
        content=mem_text,
        category="owner_decision",
        metadata={"pillar": "shopshield", "alert_id": alert.id, "status": status},
    )
    return {
        "id": alert.id,
        "status": alert.status,
        "resolved_note": alert.resolved_note,
    }


async def add_ledger_entry_and_scan(
    db: Session,
    shop: Shop,
    payload: dict[str, Any],
) -> dict[str, Any]:
    ent = LedgerEntry(
        shop_id=shop.id,
        entry_date=payload["entry_date"],
        entry_type=payload["entry_type"],
        party_name=payload["party_name"].strip(),
        reference_code=payload.get("reference_code", "").strip(),
        expected_amount_inr=int(payload.get("expected_amount_inr", 0)),
        actual_amount_inr=int(payload.get("actual_amount_inr", 0)),
        payment_mode=payload.get("payment_mode", "upi").strip(),
        quantity_invoiced=int(payload.get("quantity_invoiced", 1)),
        quantity_received=int(payload.get("quantity_received", 1)),
        notes=payload.get("notes", "").strip(),
    )
    db.add(ent)
    db.commit()
    return await scan_hidden_losses(db, shop)
