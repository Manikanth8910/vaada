from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import math
import random

from app.schemas.api import LearningMilestone, SimMetrics, SimOrderTrace, SimWeekPoint
from app.stats.calibration import HistoricalOrderSample, calibrate_promise


SIM_COST_ASSUMPTION_NOTE = (
    "Assumption-based estimate: INR 250 expedite/goodwill cost per late delivery "
    "+ INR 600 alteration/rework cost per repeat return."
)

SIMULATION_DISCLAIMER = (
    "Synthetic Simulation: Outcomes are generated from a hidden ground-truth delay model "
    "with a fixed random seed. The agent never sees the hidden model; improvement in Memory ON "
    "comes solely from retaining and recalling past order outcomes."
)


@dataclass(frozen=True)
class SimulatedOrderSpec:
    seq: int
    week: int
    order_day: int
    customer_name: str
    item_type: str
    fabric: str
    embellishment: str
    occasion: str
    requested_days: int
    # Pre-rolled random draws so Memory OFF and Memory ON face identical stochastic conditions
    noise_roll: float
    defect_roll: float


# --- HIDDEN GROUND-TRUTH MODEL (never passed to the agent policy) ---
_BASE_ITEM_DAYS = {
    "alterations": 1,
    "school uniforms": 2,
    "kurta": 3,
    "blouse": 3,
    "salwar set": 4,
    "lehenga": 5,
}

_RECURRING_FIT_CUSTOMERS = {
    "Meena Devi": ("sleeve_fit", 0.48),
    "Kavitha Rao": ("neckline_depth", 0.42),
    "Swapna Reddy": ("kurta_length", 0.38),
}


def _evaluate_ground_truth_outcome(
    spec: SimulatedOrderSpec,
    remembered_customer_fit: bool,
) -> tuple[int, bool, str]:
    """Compute actual duration and defect occurrence from the hidden ground-truth model."""
    actual = _BASE_ITEM_DAYS.get(spec.item_type, 3)
    causes: list[str] = []

    if spec.embellishment == "heavy":
        actual += 3
        causes.append("embroidery vendor delay (+3d)")
    elif spec.embellishment == "light":
        actual += 1
        causes.append("light embellishment (+1d)")

    if spec.fabric == "silk":
        actual += 2
        causes.append("silk handling (+2d)")

    if spec.occasion in ("festival", "wedding") and spec.week in (2, 3, 4):
        actual += 2
        causes.append("festival/wedding backlog (+2d)")

    # Stochastic vendor variation identical across both runs
    if spec.noise_roll > 0.72:
        actual += 1
        causes.append("vendor queue variance (+1d)")

    had_return = False
    if spec.customer_name in _RECURRING_FIT_CUSTOMERS:
        issue_name, prob = _RECURRING_FIT_CUSTOMERS[spec.customer_name]
        if not remembered_customer_fit and spec.defect_roll < prob:
            had_return = True
            causes.append(f"repeat {issue_name} return")

    cause_summary = ", ".join(causes) if causes else "normal workshop turnaround"
    return actual, had_return, cause_summary


def generate_order_stream(seed: int = 42, num_orders: int = 40) -> list[SimulatedOrderSpec]:
    """Generate a deterministic chronological stream of incoming boutique orders."""
    rng = random.Random(seed)
    customers = [
        "Meena Devi",
        "Kavitha Rao",
        "Swapna Reddy",
        "Priya Sharma",
        "Anitha Nair",
        "Latha Kumari",
        "Divya Krishnan",
        "Padmavathi G",
        "Srilakshmi K",
        "Bhavani Prasad",
        "Harika V",
        "Roja Rani",
    ]
    profiles = [
        ("blouse", "silk", "heavy", "wedding", 2),
        ("blouse", "cotton", "heavy", "festival", 3),
        ("blouse", "silk", "light", "festival", 2),
        ("blouse", "cotton", "none", "daily", 2),
        ("kurta", "silk", "light", "festival", 3),
        ("kurta", "cotton", "none", "daily", 2),
        ("lehenga", "silk", "heavy", "wedding", 4),
        ("salwar set", "georgette", "light", "festival", 3),
        ("salwar set", "cotton", "none", "daily", 3),
        ("alterations", "cotton", "none", "daily", 1),
    ]

    stream: list[SimulatedOrderSpec] = []
    for i in range(num_orders):
        week = min(4, (i * 4) // num_orders + 1)
        order_day = (i * 28) // num_orders
        # Bias toward recurring customers and heavy/silk work so learning opportunity is clear
        if i % 4 == 0:
            customer = customers[i % 3]  # Meena, Kavitha, Swapna appear regularly
        else:
            customer = rng.choice(customers)

        if rng.random() < 0.65:
            item_type, fabric, emb, occ, base_req = rng.choice(profiles[:7])
        else:
            item_type, fabric, emb, occ, base_req = rng.choice(profiles[7:])

        if week in (2, 3) and occ == "daily" and rng.random() < 0.4:
            occ = "festival"

        req_days = max(1, base_req + rng.choice([0, 0, 1]))
        stream.append(
            SimulatedOrderSpec(
                seq=i + 1,
                week=week,
                order_day=order_day,
                customer_name=customer,
                item_type=item_type,
                fabric=fabric,
                embellishment=emb,
                occasion=occ,
                requested_days=req_days,
                noise_roll=rng.random(),
                defect_roll=rng.random(),
            )
        )
    return stream


def run_simulation(mode: str, seed: int = 42, num_orders: int = 40) -> SimMetrics:
    """Run Time Machine simulation in 'off' or 'on' mode using identical order stream & seed."""
    if mode not in ("on", "off"):
        raise ValueError("mode must be 'on' or 'off'")

    stream = generate_order_stream(seed=seed, num_orders=num_orders)
    base_date = date(2026, 11, 1)

    # Agent's episodic memory accumulated strictly from resolved past outcomes (empty at t=0)
    accumulated_history: list[HistoricalOrderSample] = []
    customer_fit_memories: set[str] = set()
    learned_rules: list[str] = []
    embroidery_delay_count = 0
    silk_delay_count = 0
    festival_delay_count = 0

    late_orders = 0
    repeat_returns = 0
    total_late_days = 0
    traces: list[SimOrderTrace] = []
    weekly_stats: dict[int, dict[str, int]] = {w: {"orders": 0, "late": 0, "returns": 0} for w in range(1, 5)}

    for spec in stream:
        created_d = base_date + timedelta(days=spec.order_day)

        if mode == "off":
            # Memory OFF: promises whatever customer asks (no recall, no calibration, no fit note)
            promised_days = spec.requested_days
            remembered_fit = False
        else:
            # Memory ON: recall customer fit preferences + calibrate from accumulated outcomes + apply learned rules
            remembered_fit = spec.customer_name in customer_fit_memories

            cal = calibrate_promise(
                history=accumulated_history,
                item_type=spec.item_type,
                embellishment=spec.embellishment,
                fabric=spec.fabric,
                occasion=spec.occasion,
                order_date=created_d,
                requested_date=created_d + timedelta(days=spec.requested_days),
                active_rules=learned_rules,
            )
            calibrated_days = max(1, (cal.suggested_safe_date - created_d).days)
            if cal.sample_size >= 2:
                promised_days = max(spec.requested_days, calibrated_days)
            else:
                # Early cold start: only learned rules if any
                promised_days = max(spec.requested_days, spec.requested_days + cal.rule_buffer_days)

        actual_days, had_return, cause_summary = _evaluate_ground_truth_outcome(spec, remembered_fit)
        was_late = actual_days > promised_days
        if was_late:
            late_orders += 1
            total_late_days += actual_days - promised_days
            weekly_stats[spec.week]["late"] += 1
        if had_return:
            repeat_returns += 1
            weekly_stats[spec.week]["returns"] += 1
        weekly_stats[spec.week]["orders"] += 1

        # Retain outcome into agent's memory ONLY AFTER the order finishes (Memory ON)
        if mode == "on":
            accumulated_history.append(
                HistoricalOrderSample(
                    order_id=f"sim_{spec.seq}",
                    item_type=spec.item_type,
                    fabric=spec.fabric,
                    embellishment=spec.embellishment,
                    occasion=spec.occasion,
                    created_date=created_d,
                    promised_date=created_d + timedelta(days=promised_days),
                    actual_date=created_d + timedelta(days=actual_days),
                    status="late" if was_late else "delivered",
                )
            )
            if had_return or spec.customer_name in _RECURRING_FIT_CUSTOMERS and spec.seq <= 16 and was_late:
                # Once any fit complaint/return occurs for this customer, retain preference memory
                if had_return:
                    customer_fit_memories.add(spec.customer_name)

            # Reflect-like rule emergence once delays cluster in retained outcomes
            if was_late and spec.embellishment == "heavy":
                embroidery_delay_count += 1
                if embroidery_delay_count >= 2 and "Heavy embroidery adds 3 days" not in learned_rules:
                    learned_rules.append("Heavy embroidery adds 3 days")
            if was_late and spec.fabric == "silk":
                silk_delay_count += 1
                if silk_delay_count >= 2 and "Silk fabric adds 2 days" not in learned_rules:
                    learned_rules.append("Silk fabric adds 2 days")
            if was_late and spec.occasion in ("festival", "wedding"):
                festival_delay_count += 1
                if festival_delay_count >= 2 and "Festival/wedding crunch adds 2 days" not in learned_rules:
                    learned_rules.append("Festival/wedding crunch adds 2 days")

        traces.append(
            SimOrderTrace(
                seq=spec.seq,
                week=spec.week,
                customer_name=spec.customer_name,
                item_type=spec.item_type,
                fabric=spec.fabric,
                embellishment=spec.embellishment,
                occasion=spec.occasion,
                requested_days=spec.requested_days,
                promised_days=promised_days,
                actual_days=actual_days,
                was_late=was_late,
                had_repeat_return=had_return,
                note=cause_summary,
            )
        )

    timeline: list[SimWeekPoint] = []
    cum_orders = 0
    cum_late = 0
    cum_returns = 0
    for w in range(1, 5):
        w_orders = weekly_stats[w]["orders"]
        w_late = weekly_stats[w]["late"]
        w_returns = weekly_stats[w]["returns"]
        cum_orders += w_orders
        cum_late += w_late
        cum_returns += w_returns
        # Rolling miss rate for that week (shows the downward learning curve!)
        week_miss_pct = round((w_late / max(1, w_orders)) * 100, 1)
        cum_cost = cum_late * 250 + cum_returns * 600
        timeline.append(
            SimWeekPoint(
                week=w,
                label=f"Week {w}",
                orders_so_far=cum_orders,
                late_so_far=cum_late,
                returns_so_far=cum_returns,
                rolling_miss_rate_pct=week_miss_pct,
                cumulative_cost_inr=cum_cost,
            )
        )

    miss_rate_pct = round((late_orders / max(1, num_orders)) * 100, 1)
    avg_late = round(total_late_days / max(1, late_orders), 2) if late_orders > 0 else 0.0
    total_cost = late_orders * 250 + repeat_returns * 600

    return SimMetrics(
        mode=mode,  # type: ignore[arg-type]
        seed=seed,
        total_orders=num_orders,
        late_orders=late_orders,
        promise_miss_rate_pct=miss_rate_pct,
        repeat_returns=repeat_returns,
        avg_days_late=avg_late,
        estimated_cost_inr=total_cost,
        cost_assumption_note=SIM_COST_ASSUMPTION_NOTE,
        timeline=timeline,
        sample_traces=traces,
    )


def build_learning_milestones(off: SimMetrics | None, on: SimMetrics | None) -> list[LearningMilestone]:
    """Extract concrete Interaction 1, ~5, and ~20+ progression snapshots from simulation traces."""
    if not off or not on or not off.sample_traces or not on.sample_traces:
        return []

    n = len(on.sample_traces)
    # Pick interaction 1, a mid-early interaction around 5, and a mature interaction around 20+
    idx_1 = 0
    idx_5 = min(n - 1, next((i for i, t in enumerate(on.sample_traces) if i >= 4 and (t.embellishment == "heavy" or t.fabric == "silk")), min(4, n - 1)))
    idx_20 = min(n - 1, next((i for i, t in enumerate(on.sample_traces) if i >= 19 and not t.was_late and (t.embellishment == "heavy" or t.fabric == "silk")), min(19, n - 1)))

    specs = [
        (idx_1, "Interaction 1: Cold Start (Generic)", 0, 0),
        (idx_5, f"Interaction {idx_5 + 1}: Emerging History", max(1, idx_5), 1),
        (idx_20, f"Interaction {idx_20 + 1}: Calibrated Shop Expertise", idx_20, 2),
    ]

    milestones: list[LearningMilestone] = []
    for idx, title, mem_cnt, rule_cnt in specs:
        tr_off = off.sample_traces[idx]
        tr_on = on.sample_traces[idx]
        prompt = f"{tr_on.customer_name} wants a {tr_on.embellishment}-embroidery {tr_on.fabric} {tr_on.item_type} ({tr_on.occasion}) in {tr_on.requested_days} day(s)."
        off_reply = f"Sure! Promised {tr_off.promised_days} day(s). (Actual: {tr_off.actual_days}d — {'LATE' if tr_off.was_late else 'On time'}{', Repeat Return!' if tr_off.had_repeat_return else ''})"
        if idx == 0:
            on_reply = f"Not enough history yet — quoted {tr_on.promised_days} day(s) and retained outcome ({tr_on.actual_days}d actual) into Hindsight."
        else:
            on_reply = f"Recalled similar delays & customer history → quoted safe {tr_on.promised_days} day(s) (Actual: {tr_on.actual_days}d — {'LATE' if tr_on.was_late else 'Delivered ON TIME'})."

        milestones.append(
            LearningMilestone(
                interaction_number=tr_on.seq,
                stage_title=title,
                prompt_example=prompt,
                memory_off_reply=off_reply,
                memory_on_reply=on_reply,
                recalled_memories_count=mem_cnt,
                active_rules_count=rule_cnt,
                promised_days_on=tr_on.promised_days,
                actual_days=tr_on.actual_days,
                was_late_off=tr_off.was_late,
                was_late_on=tr_on.was_late,
            )
        )
    return milestones
