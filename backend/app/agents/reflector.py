from __future__ import annotations

import logging
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.memory.hindsight_client import memory_gateway
from app.models.entities import MemoryRecord, Order, Rule, Shop

logger = logging.getLogger(__name__)

_REFLECT_RULE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "candidate_rules": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "rule_text": {"type": "string"},
                    "rationale": {"type": "string"},
                },
                "required": ["rule_text", "rationale"],
            },
        },
    },
    "required": ["summary", "candidate_rules"],
}


async def reflect_and_propose_rules(db: Session, shop: Shop) -> dict[str, Any]:
    """Reflect on shop outcomes/returns via Hindsight (with deterministic fallback) and create Proposed Rules."""
    reflect_query = (
        "Review recent delayed orders, embroidery vendor delays, fabric handling delays, "
        "and customer returns or complaints in this shop. Identify 2 to 4 concise, practical "
        "shop scheduling or fitting rules the owner should approve."
    )
    reflect_out, memory_online = await memory_gateway.reflect(
        db=db,
        shop_id=shop.id,
        bank_id=shop.hindsight_bank_id,
        shop_name=shop.name,
        query=reflect_query,
        response_schema=_REFLECT_RULE_SCHEMA,
    )

    existing_rules = db.scalars(select(Rule).where(Rule.shop_id == shop.id)).all()
    existing_texts = {r.text.strip().lower() for r in existing_rules}

    memories = db.scalars(
        select(MemoryRecord)
        .where(MemoryRecord.shop_id == shop.id, MemoryRecord.state == "valid")
        .order_by(MemoryRecord.created_at.desc())
    ).all()
    late_orders = db.scalars(
        select(Order).where(Order.shop_id == shop.id, Order.status.in_(["late", "returned"]))
    ).all()

    candidates: list[dict[str, Any]] = []
    structured = reflect_out.get("structured_output")
    mem_refs = reflect_out.get("memory_refs") or []
    summary = reflect_out.get("text") or ""

    if isinstance(structured, dict) and structured.get("candidate_rules"):
        summary = structured.get("summary") or summary
        for item in structured["candidate_rules"]:
            r_text = str(item.get("rule_text") or "").strip()
            r_rat = str(item.get("rationale") or "").strip()
            if r_text:
                candidates.append({"text": r_text, "rationale": r_rat, "refs": mem_refs or [m.id for m in memories[:3]]})

    # Fallback / supplement from accumulated experience memories & late/returned orders
    if not candidates:
        heavy_late = [o for o in late_orders if o.embellishment == "heavy"]
        silk_late = [o for o in late_orders if o.fabric == "silk"]
        fit_returns = [m for m in memories if m.category == "return" or "tight" in m.text.lower() or "neck" in m.text.lower()]

        if len(heavy_late) >= 2:
            candidates.append(
                {
                    "text": "Heavy embroidery orders require +3 days buffer for Kaveri Embroidery Works.",
                    "rationale": f"{len(heavy_late)} heavy-embroidery orders ran late due to external embroidery vendor delays.",
                    "refs": [m.id for m in memories if "embroidery" in m.text.lower()][:4],
                }
            )
        if len(silk_late) >= 2:
            candidates.append(
                {
                    "text": "Silk fabric adds +2 days for lining prep and hand-finishing.",
                    "rationale": f"{len(silk_late)} silk orders missed promised dates due to silk finishing time.",
                    "refs": [m.id for m in memories if "silk" in m.text.lower()][:4],
                }
            )
        if fit_returns:
            candidates.append(
                {
                    "text": "Verify customer sleeve & neckline fit memories before cutting when Ravi or Suresh starts a silk blouse.",
                    "rationale": f"Found {len(fit_returns)} return/complaint memory item(s) tied to sleeve ease or neckline preferences.",
                    "refs": [m.id for m in fit_returns][:4],
                }
            )
        if any(o.occasion in ("festival", "wedding") for o in late_orders):
            candidates.append(
                {
                    "text": "Wedding and festival week orders add +2 days workshop buffer.",
                    "rationale": "Seasonal backlog consistently slows vendor and finishing turnaround.",
                    "refs": [m.id for m in memories if "festival" in m.text.lower() or "wedding" in m.text.lower()][:4],
                }
            )

        if not summary:
            summary = (
                f"Reviewed {len(memories)} retained memories and {len(late_orders)} delayed/returned orders "
                f"in {shop.name} to surface candidate promise and quality rules."
            )

    created_rules: list[Rule] = []
    for cand in candidates:
        norm = cand["text"].strip().lower()
        if norm in existing_texts:
            continue
        existing_texts.add(norm)
        rule = Rule(
            shop_id=shop.id,
            text=cand["text"].strip(),
            rationale=cand["rationale"].strip(),
            status="proposed",
            source_memory_refs=cand.get("refs") or [],
        )
        db.add(rule)
        created_rules.append(rule)

    if created_rules:
        db.commit()
        for r in created_rules:
            db.refresh(r)

    all_proposed = db.scalars(
        select(Rule).where(Rule.shop_id == shop.id, Rule.status == "proposed").order_by(Rule.created_at.desc())
    ).all()

    return {
        "shop_id": shop.id,
        "bank_id": shop.hindsight_bank_id,
        "summary": summary,
        "proposed_rules": all_proposed,
        "memory_online": memory_online,
        "memory_mode": "hindsight" if memory_online else "offline_fallback",
    }
