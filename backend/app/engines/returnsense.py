from __future__ import annotations

from collections import Counter
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.memory.hindsight_client import memory_gateway
from app.models.entities import Customer, ReturnIncident, Shop, Supplier


def analyze_returns(db: Session, shop: Shop) -> dict[str, Any]:
    """Compute ReturnSense root causes, supplier quality history, and preventive actions."""
    incidents = db.scalars(
        select(ReturnIncident).where(ReturnIncident.shop_id == shop.id).order_by(ReturnIncident.created_at.desc())
    ).all()
    suppliers = {s.id: s for s in db.scalars(select(Supplier).where(Supplier.shop_id == shop.id)).all()}
    customers = {c.id: c.name for c in db.scalars(select(Customer).where(Customer.shop_id == shop.id)).all()}

    reason_counts = Counter(i.reason_category for i in incidents)
    item_counts = Counter(f"{i.fabric} {i.item_type}" for i in incidents)
    total_rework_cost = sum(i.rework_cost_inr for i in incidents)

    sup_stats: list[dict[str, Any]] = []
    for sup_id, sup in suppliers.items():
        sup_inc = [i for i in incidents if i.supplier_id == sup_id]
        sup_stats.append(
            {
                "supplier_id": sup.id,
                "name": sup.name,
                "category": sup.category,
                "city": sup.city,
                "incident_count": len(sup_inc),
                "rework_cost_inr": sum(i.rework_cost_inr for i in sup_inc),
                "risk_level": "high" if len(sup_inc) >= 2 and any(x.reason_category == "supplier_defect" for x in sup_inc) else ("medium" if sup_inc else "low"),
                "notes": sup.notes,
                "top_prevention": sup_inc[0].preventive_action if sup_inc else "Continue current quality checks.",
            }
        )
    sup_stats.sort(key=lambda x: x["incident_count"], reverse=True)

    recommendations: list[str] = []
    for inc in incidents:
        if inc.preventive_action and inc.preventive_action not in recommendations:
            recommendations.append(inc.preventive_action)

    # Recurring dissatisfaction detection across suppliers, item+reason pairs, and repeat customers
    recurring_alerts: list[dict[str, Any]] = []
    for s in sup_stats:
        if s["incident_count"] >= 2:
            recurring_alerts.append(
                {
                    "scope": "supplier",
                    "label": s["name"],
                    "count": s["incident_count"],
                    "summary": f"{s['name']} linked to {s['incident_count']} incidents (₹{s['rework_cost_inr']} rework). {s['top_prevention']}",
                }
            )
    item_reason_counts = Counter((f"{i.fabric} {i.item_type}", i.reason_category) for i in incidents)
    for (prod, rcat), cnt in item_reason_counts.items():
        if cnt >= 2:
            recurring_alerts.append(
                {
                    "scope": "product_pattern",
                    "label": f"{prod} ({rcat.replace('_', ' ')})",
                    "count": cnt,
                    "summary": f"{cnt} repeated returns on {prod} due to {rcat.replace('_', ' ')}.",
                }
            )
    cust_counts = Counter(i.customer_id for i in incidents if i.customer_id)
    for cid, cnt in cust_counts.items():
        if cnt >= 2:
            cname = customers.get(cid, "Customer")
            recurring_alerts.append(
                {
                    "scope": "customer",
                    "label": cname,
                    "count": cnt,
                    "summary": f"{cname} experienced {cnt} return incidents — mandate fit/expectation sign-off before next delivery.",
                }
            )

    formatted_incidents = [
        {
            "id": inc.id,
            "customer_id": inc.customer_id,
            "customer_name": customers.get(inc.customer_id or "", "Walk-in Customer"),
            "supplier_name": suppliers[inc.supplier_id].name if inc.supplier_id and inc.supplier_id in suppliers else None,
            "item_type": inc.item_type,
            "fabric": inc.fabric,
            "reason_category": inc.reason_category,
            "complaint_text": inc.complaint_text,
            "preventive_action": inc.preventive_action,
            "rework_cost_inr": inc.rework_cost_inr,
            "created_at": inc.created_at.isoformat(),
        }
        for inc in incidents
    ]

    return {
        "shop_id": shop.id,
        "total_incidents": len(incidents),
        "total_rework_cost_inr": total_rework_cost,
        "reason_breakdown": dict(reason_counts),
        "top_problem_items": [{"item": k, "count": v} for k, v in item_counts.most_common(4)],
        "recurring_dissatisfaction_alerts": recurring_alerts,
        "suppliers": sup_stats,
        "recommendations": recommendations[:6],
        "incidents": formatted_incidents,
    }


def check_return_risk_for_order(
    db: Session,
    shop_id: str,
    item_type: str,
    fabric: str,
    customer_id: str | None = None,
) -> list[str]:
    """Return concise ReturnSense warnings relevant to a prospective order."""
    incidents = db.scalars(select(ReturnIncident).where(ReturnIncident.shop_id == shop_id)).all()
    suppliers = {s.id: s for s in db.scalars(select(Supplier).where(Supplier.shop_id == shop_id)).all()}
    warnings: list[str] = []

    if customer_id:
        cust_inc = [i for i in incidents if i.customer_id == customer_id]
        for ci in cust_inc[:2]:
            warnings.append(f"Customer return history: {ci.complaint_text} Prevention: {ci.preventive_action}")

    fabric_defects = [
        i for i in incidents
        if i.fabric.lower() == fabric.lower() and i.reason_category in ("supplier_defect", "care_installation")
    ]
    if fabric_defects:
        sample = fabric_defects[0]
        sup_name = suppliers[sample.supplier_id].name if sample.supplier_id and sample.supplier_id in suppliers else "supplier"
        warnings.append(
            f"ReturnSense ({len(fabric_defects)} {fabric} incident(s), {sup_name}): {sample.preventive_action}"
        )

    item_fit = [
        i for i in incidents
        if i.item_type.lower() == item_type.lower() and i.reason_category == "sizing_fit" and i.customer_id != customer_id
    ]
    if item_fit and len(warnings) < 2:
        warnings.append(f"Fitting reminder for {item_type}: {item_fit[0].preventive_action}")

    return warnings[:3]


async def create_return_incident(
    db: Session,
    shop: Shop,
    item_type: str,
    fabric: str,
    reason_category: str,
    complaint_text: str,
    preventive_action: str = "",
    customer_id: str | None = None,
    supplier_id: str | None = None,
    rework_cost_inr: int = 450,
) -> dict[str, Any]:
    inc = ReturnIncident(
        shop_id=shop.id,
        customer_id=customer_id,
        supplier_id=supplier_id,
        item_type=item_type.strip().lower(),
        fabric=fabric.strip().lower(),
        reason_category=reason_category.strip(),
        complaint_text=complaint_text.strip(),
        preventive_action=preventive_action.strip(),
        rework_cost_inr=rework_cost_inr,
    )
    db.add(inc)
    db.commit()
    db.refresh(inc)

    sup = db.get(Supplier, supplier_id) if supplier_id else None
    mem_text = (
        f"ReturnSense ({reason_category}): {fabric} {item_type} returned — {complaint_text}."
        + (f" Supplier: {sup.name}." if sup else "")
        + (f" Prevention: {preventive_action}." if preventive_action else "")
    )
    await memory_gateway.retain(
        db=db,
        shop_id=shop.id,
        bank_id=shop.hindsight_bank_id,
        shop_name=shop.name,
        content=mem_text,
        category="return",
        customer_id=customer_id,
        metadata={"pillar": "returnsense", "reason": reason_category, "fabric": fabric, "item_type": item_type},
    )
    return {"id": inc.id, "retained": True, "text": mem_text}
