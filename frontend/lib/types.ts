export type Lang = "en" | "hi" | "te";

export interface Shop {
  id: string;
  name: string;
  owner_name: string;
  city: string;
  hindsight_bank_id: string;
}

export interface StaffMember {
  id: string;
  name: string;
  skills: string;
}

export interface SampleMessage {
  label: string;
  language: string;
  message: string;
}

export interface ExtractedPromise {
  customer_name: string | null;
  item_type: string | null;
  fabric: string;
  embellishment: string;
  occasion: string;
  modifications: string;
  measurements_mentioned: Record<string, unknown>;
  price: number | null;
  requested_date_raw: string | null;
  resolved_date: string | null;
  date_ambiguous: boolean;
  alternative_date: string | null;
  date_note: string | null;
  missing_fields: string[];
  language_detected: string;
}

export interface RecalledMemoryCitation {
  memory_id: string;
  text: string;
  why_recalled: string;
  category: string;
  customer_id: string | null;
  timestamp: string | null;
  source: string;
}

export interface CalibrationSummary {
  sample_size: number;
  match_tier: string;
  widened_note: string | null;
  median_days: number | null;
  p80_days: number | null;
  min_days: number | null;
  max_days: number | null;
  spread_iqr: number | null;
  late_count: number;
  late_rate_pct: number | null;
  confidence: string;
  risk: "low" | "medium" | "high";
  suggested_safe_date: string;
  requested_date: string | null;
  rule_buffer_days: number;
  evidence_points: string[];
}

export interface ChatResponse {
  shop_id: string;
  extracted: ExtractedPromise;
  needs_clarification: boolean;
  clarification_question: string | null;
  calibration: CalibrationSummary | null;
  explanation: string;
  recalled_memories: RecalledMemoryCitation[];
  active_rules_applied: string[];
  memory_online: boolean;
  memory_mode: string;
  llm_mode: string;
  tool_calls_executed?: string[];
  tool_recovery_used?: boolean;
  pillar_insights?: {
    returnsense?: string[];
    bazaarbrain?: string[];
    shopshield?: string[];
  };
  suggestion_id: string | null;
}

export interface OrderItem {
  id: string;
  shop_id: string;
  customer_id: string;
  customer_name: string;
  item_type: string;
  fabric: string;
  embellishment: string;
  occasion: string;
  modifications: string;
  measurements_json: Record<string, unknown>;
  price: number | null;
  created_at: string;
  promised_date: string;
  ready_date: string | null;
  delivered_date: string | null;
  status: string;
  assigned_staff_id: string | null;
  assigned_staff_name: string | null;
  public_token: string;
  risk_badge: "low" | "medium" | "high";
  risk_reason: string;
}

export interface DashboardOrdersResponse {
  shop_id: string;
  promise_reliability_score: number | null;
  total_completed: number;
  total_on_time: number;
  orders: OrderItem[];
}

export interface PublicPromiseOut {
  order_id: string;
  shop_name: string;
  shop_city: string;
  customer_first_name: string;
  item_type: string;
  fabric: string;
  embellishment: string;
  modifications: string;
  status: string;
  promised_date: string;
  ready_date: string | null;
  delivered_date: string | null;
  created_at: string;
}

export interface CustomerSummary {
  id: string;
  shop_id: string;
  name: string;
  phone_fake: string;
  notes_summary: string;
  preferences_json: Record<string, unknown>;
  order_count: number;
  return_count: number;
  late_count: number;
}

export interface CustomerDetail {
  customer: CustomerSummary;
  orders: OrderItem[];
  recalled_memories: RecalledMemoryCitation[];
  memory_online: boolean;
  memory_mode: string;
}

export interface RuleItem {
  id: string;
  shop_id: string;
  text: string;
  rationale: string;
  status: "proposed" | "approved" | "rejected";
  source_memory_refs: string[];
  created_at: string;
  updated_at: string;
}

export interface ReflectResponse {
  shop_id: string;
  bank_id: string;
  summary: string;
  proposed_rules: RuleItem[];
  memory_online: boolean;
  memory_mode: string;
}

export interface MemoryItem {
  id: string;
  shop_id: string;
  bank_id: string;
  customer_id: string | null;
  customer_name: string | null;
  order_id: string | null;
  hindsight_memory_id: string | null;
  category: string;
  text: string;
  metadata_json: Record<string, unknown>;
  state: string;
  source: string;
  created_at: string;
  updated_at: string;
}

export interface SimWeekPoint {
  week: number;
  label: string;
  orders_so_far: number;
  late_so_far: number;
  returns_so_far: number;
  rolling_miss_rate_pct: number;
  cumulative_cost_inr: number;
}

export interface SimOrderTrace {
  seq: number;
  week: number;
  customer_name: string;
  item_type: string;
  fabric: string;
  embellishment: string;
  occasion: string;
  requested_days: number;
  promised_days: number;
  actual_days: number;
  was_late: boolean;
  had_repeat_return: boolean;
  note: string;
}

export interface SimMetrics {
  mode: "on" | "off";
  seed: number;
  total_orders: number;
  late_orders: number;
  promise_miss_rate_pct: number;
  repeat_returns: number;
  avg_days_late: number;
  estimated_cost_inr: number;
  cost_assumption_note: string;
  timeline: SimWeekPoint[];
  sample_traces: SimOrderTrace[];
}

export interface LearningMilestone {
  interaction_number: number;
  stage_title: string;
  prompt_example: string;
  memory_off_reply: string;
  memory_on_reply: string;
  recalled_memories_count: number;
  active_rules_count: number;
  promised_days_on: number;
  actual_days: number;
  was_late_off: boolean;
  was_late_on: boolean;
}

export interface SimCompareResponse {
  seed: number;
  simulation_disclaimer: string;
  memory_off: SimMetrics | null;
  memory_on: SimMetrics | null;
  learning_milestones?: LearningMilestone[];
}

export interface BankIsolationItem {
  shop_id: string;
  shop_name: string;
  city: string;
  hindsight_bank_id: string;
  memory_count: number;
  order_count: number;
  approved_rule_count: number;
  sample_memory: string;
}

export interface BriefingItem {
  order_id: string;
  customer_name: string;
  item_type: string;
  fabric: string;
  embellishment: string;
  status: string;
  promised_date: string;
  days_remaining: number;
  risk: "low" | "medium" | "high";
  reasons: string[];
  suggested_action: string;
  whatsapp_followup_draft?: string;
}

export interface BriefingResponse {
  shop_id: string;
  as_of: string;
  at_risk_count: number;
  items: BriefingItem[];
  market_context_notes?: string[];
  memory_online: boolean;
}

export interface HealthResponse {
  status: string;
  database: boolean;
  hindsight: { online: boolean; url: string; reason?: string; status_code?: number };
  groq_configured: boolean;
  groq_model: string;
}

export interface ReturnIntelligenceResponse {
  shop_id: string;
  total_incidents: number;
  total_rework_cost_inr: number;
  reason_breakdown: Record<string, number>;
  top_problem_items: Array<{ item: string; count: number }>;
  recurring_dissatisfaction_alerts?: Array<{
    scope: string;
    label: string;
    count: number;
    summary: string;
  }>;
  suppliers: Array<{
    supplier_id: string;
    name: string;
    category: string;
    city: string;
    incident_count: number;
    rework_cost_inr: number;
    risk_level: "low" | "medium" | "high";
    notes: string;
    top_prevention: string;
  }>;
  recommendations: string[];
  incidents: Array<{
    id: string;
    customer_id: string | null;
    customer_name: string;
    supplier_name: string | null;
    item_type: string;
    fabric: string;
    reason_category: string;
    complaint_text: string;
    preventive_action: string;
    rework_cost_inr: number;
    created_at: string;
  }>;
}

export interface LocalMarketEvent {
  id: string;
  title: string;
  event_type: string;
  start_date: string;
  end_date: string;
  demand_shift_pct: number;
  turnaround_delta_days: number;
  weather_or_traffic_note: string;
  outcome_observation: string;
  is_active: boolean;
}

export interface BazaarIntelligenceResponse {
  shop_id: string;
  city: string;
  reference_date: string;
  active_events: LocalMarketEvent[];
  upcoming_events: LocalMarketEvent[];
  past_events: LocalMarketEvent[];
  net_demand_shift_pct: number;
  recommended_extra_days: number;
  learned_patterns: Array<{
    event_type: string;
    occurrences: number;
    avg_demand_shift_pct: number;
    turnaround_delta_days: number;
    insight: string;
  }>;
  weekday_pattern?: {
    series: Array<{ day: string; orders: number }>;
    peak_weekday: string;
    quietest_weekday: string;
    total_orders_analyzed: number;
  };
  market_anomalies?: Array<{
    event_id: string;
    title: string;
    severity: string;
    demand_shift_pct: number;
    turnaround_delta_days: number;
    summary: string;
  }>;
  live_weather?: {
    online: boolean;
    source: string;
    city: string;
    rain_risk: boolean;
    days: Array<{ date: string; precip_mm: number; max_temp_c: number }>;
  };
  advisories: string[];
}

export interface ShopShieldResponse {
  shop_id: string;
  new_alerts_found: number;
  open_exposure_inr: number;
  recovered_inr: number;
  discrepancy_summary?: Array<{ alert_type: string; count: number; total_inr: number }>;
  refund_pattern?: { refund_count: number; refund_total_inr: number; unusual_refund_pattern: boolean };
  alerts: Array<{
    id: string;
    alert_type: string;
    title: string;
    explanation: string;
    estimated_loss_inr: number;
    status: "open" | "resolved" | "false_alarm";
    resolved_note: string;
    created_at: string;
  }>;
  entries: Array<{
    id: string;
    entry_date: string;
    entry_type: string;
    party_name: string;
    reference_code: string;
    expected_amount_inr: number;
    actual_amount_inr: number;
    payment_mode: string;
    quantity_invoiced: number;
    quantity_received: number;
    notes: string;
  }>;
}

export interface DatasetsResponse {
  sources: Array<{
    id: string;
    title: string;
    pillar: string;
    source_url: string;
    local_file: string | null;
    use_in_vaada: string;
  }>;
  benchmarks: {
    rjac_returns_sample_count: number;
    rjac_mapped_categories: Record<string, number>;
    bitext_orders_sample_count: number;
    bitext_intents: Record<string, number>;
  };
}
