from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import math
from typing import Iterable

from app.stats.dates import add_working_days_buffer


@dataclass(frozen=True)
class HistoricalOrderSample:
    order_id: str
    item_type: str
    fabric: str
    embellishment: str
    occasion: str
    created_date: date
    promised_date: date
    actual_date: date
    status: str

    @property
    def actual_duration_days(self) -> int:
        return max(1, (self.actual_date - self.created_date).days)

    @property
    def is_late(self) -> bool:
        return self.actual_date > self.promised_date or self.status == "late"


@dataclass(frozen=True)
class CalibrationResult:
    sample_size: int
    match_tier: str
    widened_note: str | None
    median_days: float | None
    p80_days: float | None
    min_days: int | None
    max_days: int | None
    spread_iqr: float | None
    late_count: int
    late_rate_pct: int | None  # Strictly None when sample_size < 3
    confidence: str
    risk: str
    suggested_safe_date: date
    requested_date: date | None
    rule_buffer_days: int
    evidence_points: list[str]


def percentile(sorted_values: list[float], pct: float) -> float:
    """Compute linear-interpolated percentile on non-empty sorted list."""
    if not sorted_values:
        raise ValueError("sorted_values must not be empty")
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    k = (len(sorted_values) - 1) * (pct / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return float(sorted_values[int(k)])
    return float(sorted_values[f] * (c - k) + sorted_values[c] * (k - f))


def select_comparable_orders(
    history: Iterable[HistoricalOrderSample],
    item_type: str,
    embellishment: str = "none",
    fabric: str = "cotton",
) -> tuple[list[HistoricalOrderSample], str, str | None]:
    """Select comparable completed orders, widening step-by-step if n < 3."""
    all_samples = list(history)
    norm_item = item_type.strip().lower()
    norm_emb = (embellishment or "none").strip().lower()
    norm_fab = (fabric or "cotton").strip().lower()

    tier1 = [
        o for o in all_samples
        if o.item_type.lower() == norm_item
        and o.embellishment.lower() == norm_emb
        and o.fabric.lower() == norm_fab
    ]
    if len(tier1) >= 3:
        return tier1, "exact", None

    tier2 = [
        o for o in all_samples
        if o.item_type.lower() == norm_item
        and o.embellishment.lower() == norm_emb
    ]
    if len(tier2) >= 3:
        return (
            tier2,
            "dropped_fabric",
            f"Only {len(tier1)} exact {norm_fab} matches; widened to all {norm_emb} {norm_item} orders.",
        )

    tier3 = [o for o in all_samples if o.item_type.lower() == norm_item]
    if len(tier3) >= 3:
        return (
            tier3,
            "dropped_embellishment",
            f"Fewer than 3 {norm_emb} {norm_item} orders; widened to all {norm_item} orders.",
        )

    if len(all_samples) >= 3:
        return (
            all_samples,
            "shop_baseline",
            f"Fewer than 3 {norm_item} orders; widened across all completed shop orders.",
        )

    best = tier1 or tier2 or tier3 or all_samples
    return best, "insufficient_history", "Fewer than 3 completed comparable orders in history."


def calibrate_promise(
    history: Iterable[HistoricalOrderSample],
    item_type: str,
    embellishment: str = "none",
    fabric: str = "cotton",
    occasion: str = "daily",
    order_date: date | None = None,
    requested_date: date | None = None,
    active_rules: list[str] | None = None,
) -> CalibrationResult:
    """Deterministically calibrate promise duration, safe date, confidence, and risk."""
    ref_today = order_date or date.today()
    samples, match_tier, widened_note = select_comparable_orders(
        history,
        item_type=item_type,
        embellishment=embellishment,
        fabric=fabric,
    )
    n = len(samples)
    rules_text = " ".join(active_rules or []).lower()

    # Check approved shop rules for deterministic buffer adjustments
    rule_buffer = 0
    if embellishment.lower() == "heavy" and "heavy" in rules_text and ("3 day" in rules_text or "+3" in rules_text):
        rule_buffer = max(rule_buffer, 3)
    if fabric.lower() == "silk" and "silk" in rules_text and ("2 day" in rules_text or "+2" in rules_text):
        rule_buffer = max(rule_buffer, 2)
    if occasion.lower() in ("festival", "wedding") and ("festival" in rules_text or "wedding" in rules_text):
        rule_buffer = max(rule_buffer, 2)

    evidence: list[str] = []
    if widened_note:
        evidence.append(widened_note)

    if n == 0:
        default_days = max(3, 3 + rule_buffer)
        safe_date = add_working_days_buffer(ref_today, default_days)
        if requested_date and requested_date >= safe_date:
            risk = "low"
        elif rule_buffer > 0 and requested_date and (requested_date - ref_today).days < default_days:
            risk = "medium"
        else:
            risk = "low"
        evidence.append("0 completed comparable orders found — not enough history for numeric delay rate.")
        return CalibrationResult(
            sample_size=0,
            match_tier="insufficient_history",
            widened_note=widened_note,
            median_days=None,
            p80_days=None,
            min_days=None,
            max_days=None,
            spread_iqr=None,
            late_count=0,
            late_rate_pct=None,
            confidence="Low, not enough history",
            risk=risk,
            suggested_safe_date=safe_date,
            requested_date=requested_date,
            rule_buffer_days=rule_buffer,
            evidence_points=evidence,
        )

    durations = sorted(float(s.actual_duration_days) for s in samples)
    med = round(percentile(durations, 50), 1)
    p80 = round(percentile(durations, 80), 1)
    p25 = percentile(durations, 25)
    p75 = percentile(durations, 75)
    iqr = round(p75 - p25, 1)
    min_d = int(min(durations))
    max_d = int(max(durations))
    late_count = sum(1 for s in samples if s.is_late)

    # Section 9 rule: Never compute/show numeric percentage unless n >= 3
    late_rate_pct: int | None = round((late_count / n) * 100) if n >= 3 else None

    if n < 3:
        confidence = "Low, not enough history"
    elif n <= 7:
        confidence = "Medium"
    elif iqr <= 2.5:
        confidence = "High"
    else:
        confidence = "Medium"

    recommended_days = max(math.ceil(p80), math.ceil(med) + rule_buffer)
    safe_date = add_working_days_buffer(ref_today, recommended_days)

    if requested_date is None:
        risk = "medium" if (late_rate_pct is not None and late_rate_pct >= 40) else "low"
    else:
        gap_days = (safe_date - requested_date).days
        req_days = max(1, (requested_date - ref_today).days)
        if n < 3:
            risk = "medium" if (rule_buffer > 0 and requested_date < safe_date) else "low"
        elif gap_days >= 2 or (late_rate_pct is not None and late_rate_pct >= 50 and req_days < med):
            risk = "high"
        elif gap_days >= 1 or (late_rate_pct is not None and late_rate_pct >= 30 and req_days <= p80):
            risk = "medium"
        else:
            risk = "low"

    if n >= 3 and late_rate_pct is not None:
        evidence.append(
            f"{late_count} of {n} comparable orders ({late_rate_pct}%) missed their original promised date."
        )
    else:
        evidence.append(
            f"Only {n} comparable order(s) found — not enough history to show a delay percentage."
        )
    evidence.append(f"Typical turnaround: median {med} days, 80th percentile {p80} days (range {min_d}–{max_d} days).")
    if rule_buffer > 0:
        evidence.append(f"Active shop rules add +{rule_buffer} day buffer for this order profile.")

    return CalibrationResult(
        sample_size=n,
        match_tier=match_tier,
        widened_note=widened_note,
        median_days=med,
        p80_days=p80,
        min_days=min_d,
        max_days=max_d,
        spread_iqr=iqr,
        late_count=late_count,
        late_rate_pct=late_rate_pct,
        confidence=confidence,
        risk=risk,
        suggested_safe_date=safe_date,
        requested_date=requested_date,
        rule_buffer_days=rule_buffer,
        evidence_points=evidence,
    )
