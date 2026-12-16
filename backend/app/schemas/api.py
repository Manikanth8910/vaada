from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal
from pydantic import BaseModel, Field


class ShopOut(BaseModel):
    id: str
    name: str
    owner_name: str
    city: str
    hindsight_bank_id: str


class ExtractedPromise(BaseModel):
    customer_name: str | None = None
    item_type: str | None = None
    fabric: str = "cotton"
    embellishment: str = "none"
    occasion: str = "daily"
    modifications: str = ""
    measurements_mentioned: dict[str, Any] = Field(default_factory=dict)
    price: int | None = None
    requested_date_raw: str | None = None
    resolved_date: date | None = None
    date_ambiguous: bool = False
    alternative_date: date | None = None
    date_note: str | None = None
    missing_fields: list[str] = Field(default_factory=list)
    language_detected: str = "en"


class RecalledMemoryCitation(BaseModel):
    memory_id: str
    text: str
    why_recalled: str
    category: str = "experience"
    customer_id: str | None = None
    timestamp: str | None = None
    source: str = "hindsight"


class CalibrationSummary(BaseModel):
    sample_size: int
    match_tier: str
    widened_note: str | None = None
    median_days: float | None = None
    p80_days: float | None = None
    min_days: int | None = None
    max_days: int | None = None
    spread_iqr: float | None = None
    late_count: int
    late_rate_pct: int | None = None
    confidence: str
    risk: Literal["low", "medium", "high"]
    suggested_safe_date: date
    requested_date: date | None = None
    rule_buffer_days: int = 0
    evidence_points: list[str] = Field(default_factory=list)


class ChatRequest(BaseModel):
    shop_id: str = "lakshmi_boutique"
    message: str = Field(..., min_length=1, max_length=2000)
    reference_date: date | None = None


class ChatResponse(BaseModel):
    shop_id: str
    extracted: ExtractedPromise
    needs_clarification: bool
    clarification_question: str | None = None
    calibration: CalibrationSummary | None = None
    explanation: str
    recalled_memories: list[RecalledMemoryCitation] = Field(default_factory=list)
    active_rules_applied: list[str] = Field(default_factory=list)
    memory_online: bool
    memory_mode: str
    llm_mode: str
    tool_calls_executed: list[str] = Field(default_factory=list)
    tool_recovery_used: bool = False
    pillar_insights: dict[str, list[str]] = Field(default_factory=dict)
    suggestion_id: str | None = None


class OrderCreateRequest(BaseModel):
    shop_id: str = "lakshmi_boutique"
    customer_name: str = Field(..., min_length=1, max_length=160)
    customer_phone_fake: str | None = None
    item_type: str = Field(..., min_length=1, max_length=80)
    fabric: str = "cotton"
    embellishment: str = "none"
    occasion: str = "daily"
    modifications: str = ""
    measurements_json: dict[str, Any] = Field(default_factory=dict)
    price: int | None = None
    promised_date: date
    assigned_staff_id: str | None = None
    idempotency_key: str | None = None
    suggestion_id: str | None = None
    owner_choice: str = "accepted_safe"


class OrderOutcomeRequest(BaseModel):
    status: Literal["in_progress", "ready", "delivered", "late", "returned"]
    actual_date: date | None = None
    cause: str = ""
    tailor_name: str | None = None
    complaint_note: str = ""


class OrderOut(BaseModel):
    id: str
    shop_id: str
    customer_id: str
    customer_name: str
    item_type: str
    fabric: str
    embellishment: str
    occasion: str
    modifications: str
    measurements_json: dict[str, Any]
    price: int | None
    created_at: datetime
    promised_date: date
    ready_date: date | None
    delivered_date: date | None
    status: str
    assigned_staff_id: str | None
    assigned_staff_name: str | None = None
    public_token: str
    risk_badge: Literal["low", "medium", "high"] = "low"
    risk_reason: str = ""


class DashboardOrdersResponse(BaseModel):
    shop_id: str
    promise_reliability_score: int | None
    total_completed: int
    total_on_time: int
    orders: list[OrderOut]


class PublicPromiseOut(BaseModel):
    order_id: str
    shop_name: str
    shop_city: str
    customer_first_name: str
    item_type: str
    fabric: str
    embellishment: str
    modifications: str
    status: str
    promised_date: date
    ready_date: date | None = None
    delivered_date: date | None = None
    created_at: datetime


class CustomerSummaryOut(BaseModel):
    id: str
    shop_id: str
    name: str
    phone_fake: str
    notes_summary: str
    preferences_json: dict[str, Any]
    order_count: int = 0
    return_count: int = 0
    late_count: int = 0


class CustomerDetailOut(BaseModel):
    customer: CustomerSummaryOut
    orders: list[OrderOut]
    recalled_memories: list[RecalledMemoryCitation]
    memory_online: bool
    memory_mode: str


class RuleOut(BaseModel):
    id: str
    shop_id: str
    text: str
    rationale: str
    status: str
    source_memory_refs: list[str]
    created_at: datetime
    updated_at: datetime


class RulePatchRequest(BaseModel):
    status: Literal["proposed", "approved", "rejected"] | None = None
    text: str | None = None


class ReflectResponseOut(BaseModel):
    shop_id: str
    bank_id: str
    summary: str
    proposed_rules: list[RuleOut]
    memory_online: bool
    memory_mode: str


class MemoryOut(BaseModel):
    id: str
    shop_id: str
    bank_id: str
    customer_id: str | None = None
    customer_name: str | None = None
    order_id: str | None = None
    hindsight_memory_id: str | None = None
    category: str
    text: str
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    state: str
    source: str
    created_at: datetime
    updated_at: datetime


class MemoryPatchRequest(BaseModel):
    text: str = Field(..., min_length=2, max_length=2000)
    category: str | None = None


class SimRunRequest(BaseModel):
    shop_id: str = "lakshmi_boutique"
    mode: Literal["on", "off", "both"] = "both"
    seed: int = 42
    num_orders: int = Field(default=40, ge=12, le=80)


class SimWeekPoint(BaseModel):
    week: int
    label: str
    orders_so_far: int
    late_so_far: int
    returns_so_far: int
    rolling_miss_rate_pct: float
    cumulative_cost_inr: int


class SimOrderTrace(BaseModel):
    seq: int
    week: int
    customer_name: str
    item_type: str
    fabric: str
    embellishment: str
    occasion: str
    requested_days: int
    promised_days: int
    actual_days: int
    was_late: bool
    had_repeat_return: bool
    note: str


class SimMetrics(BaseModel):
    mode: Literal["on", "off"]
    seed: int
    total_orders: int
    late_orders: int
    promise_miss_rate_pct: float
    repeat_returns: int
    avg_days_late: float
    estimated_cost_inr: int
    cost_assumption_note: str
    timeline: list[SimWeekPoint]
    sample_traces: list[SimOrderTrace]


class LearningMilestone(BaseModel):
    interaction_number: int
    stage_title: str
    prompt_example: str
    memory_off_reply: str
    memory_on_reply: str
    recalled_memories_count: int
    active_rules_count: int
    promised_days_on: int
    actual_days: int
    was_late_off: bool
    was_late_on: bool


class SimCompareResponse(BaseModel):
    seed: int
    simulation_disclaimer: str
    memory_off: SimMetrics | None = None
    memory_on: SimMetrics | None = None
    learning_milestones: list[LearningMilestone] = Field(default_factory=list)


class BriefingItem(BaseModel):
    order_id: str
    customer_name: str
    item_type: str
    fabric: str
    embellishment: str
    status: str
    promised_date: date
    days_remaining: int
    risk: Literal["low", "medium", "high"]
    reasons: list[str]
    suggested_action: str
    whatsapp_followup_draft: str = ""


class BriefingResponse(BaseModel):
    shop_id: str
    as_of: date
    at_risk_count: int
    items: list[BriefingItem]
    market_context_notes: list[str] = Field(default_factory=list)
    memory_online: bool


class VoiceTranscribeResponse(BaseModel):
    transcript: str
    language: str
    confidence_note: str
    provider: str


class ReturnIncidentCreateRequest(BaseModel):
    shop_id: str = "lakshmi_boutique"
    customer_id: str | None = None
    supplier_id: str | None = None
    item_type: str = Field(..., min_length=1, max_length=80)
    fabric: str = "cotton"
    reason_category: Literal[
        "sizing_fit",
        "supplier_defect",
        "misleading_expectation",
        "care_installation",
        "late_delivery",
    ]
    complaint_text: str = Field(..., min_length=3, max_length=1000)
    preventive_action: str = ""
    rework_cost_inr: int = Field(default=450, ge=0)


class LocalEventCreateRequest(BaseModel):
    shop_id: str = "lakshmi_boutique"
    title: str = Field(..., min_length=2, max_length=180)
    event_type: Literal[
        "temple_festival",
        "wedding_muhurtham",
        "heavy_rainfall",
        "school_holiday",
        "road_closure",
    ]
    start_date: date
    end_date: date
    demand_shift_pct: int = Field(default=0, ge=-90, le=300)
    turnaround_delta_days: int = Field(default=0, ge=0, le=14)
    weather_or_traffic_note: str = Field(..., min_length=2, max_length=500)
    outcome_observation: str = ""


class LedgerEntryCreateRequest(BaseModel):
    shop_id: str = "lakshmi_boutique"
    entry_date: date
    entry_type: Literal["daily_settlement", "supplier_invoice", "customer_refund", "billing_entry"]
    party_name: str = Field(..., min_length=1, max_length=160)
    reference_code: str = ""
    expected_amount_inr: int = Field(default=0, ge=0)
    actual_amount_inr: int = Field(default=0, ge=0)
    payment_mode: str = "upi"
    quantity_invoiced: int = Field(default=1, ge=0)
    quantity_received: int = Field(default=1, ge=0)
    notes: str = ""


class LossAlertPatchRequest(BaseModel):
    status: Literal["open", "resolved", "false_alarm"]
    resolved_note: str = ""
