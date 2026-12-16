from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
import json
import logging
from typing import Any, Literal

from groq import AsyncGroq
from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.agents.risk_explainer import deterministic_risk_explanation, generate_risk_explanation
from app.config import get_settings
from app.memory.hindsight_client import memory_gateway
from app.models.entities import Customer, Shop
from app.schemas.api import CalibrationSummary, ExtractedPromise, RecalledMemoryCitation
from app.stats.calibration import HistoricalOrderSample, calibrate_promise

logger = logging.getLogger(__name__)


class CalibrateToolArgs(BaseModel):
    item_type: str
    embellishment: Literal["none", "light", "heavy"] = "none"
    fabric: str = "cotton"
    occasion: str = "daily"
    requested_date_iso: str | None = None


class RecallToolArgs(BaseModel):
    query: str
    customer_name: str | None = None
    item_type: str | None = None


class RulesToolArgs(BaseModel):
    pass


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "calibrate_order_promise",
            "description": "Compute deterministic turnaround median, P80, late rate, confidence, and safe delivery date from past completed shop orders.",
            "parameters": {
                "type": "object",
                "properties": {
                    "item_type": {"type": "string"},
                    "embellishment": {"type": "string", "enum": ["none", "light", "heavy"]},
                    "fabric": {"type": "string"},
                    "occasion": {"type": "string"},
                    "requested_date_iso": {"type": ["string", "null"]},
                },
                "required": ["item_type"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "recall_customer_and_item_memory",
            "description": "Recall relevant customer fit preferences, past complaints, vendor bottlenecks, and similar order outcomes from Hindsight memory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "customer_name": {"type": ["string", "null"]},
                    "item_type": {"type": ["string", "null"]},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_active_shop_rules",
            "description": "List owner-approved shop scheduling and fitting rules.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


@dataclass
class PromiseAgentResult:
    calibration: CalibrationSummary
    recalled: list[RecalledMemoryCitation]
    explanation: str
    memory_online: bool
    llm_mode: str
    tool_calls_executed: list[str] = field(default_factory=list)
    tool_recovery_used: bool = False


async def run_promise_agent(
    db: Session,
    shop: Shop,
    extracted: ExtractedPromise,
    matched_cust: Customer | None,
    history: list[HistoricalOrderSample],
    active_rules: list[str],
    ref_day: date,
    groq_client: Any | None = None,
) -> PromiseAgentResult:
    """Run read-only Groq tool-calling loop with strict validation and error recovery."""
    settings = get_settings()

    # Deterministic baseline values always available as ground-truth guardrails & recovery path
    cal = calibrate_promise(
        history=history,
        item_type=extracted.item_type or "blouse",
        embellishment=extracted.embellishment,
        fabric=extracted.fabric,
        occasion=extracted.occasion,
        order_date=ref_day,
        requested_date=extracted.resolved_date,
        active_rules=active_rules,
    )
    cal_summary = CalibrationSummary(
        sample_size=cal.sample_size,
        match_tier=cal.match_tier,
        widened_note=cal.widened_note,
        median_days=cal.median_days,
        p80_days=cal.p80_days,
        min_days=cal.min_days,
        max_days=cal.max_days,
        spread_iqr=cal.spread_iqr,
        late_count=cal.late_count,
        late_rate_pct=cal.late_rate_pct,
        confidence=cal.confidence,
        risk=cal.risk,  # type: ignore[arg-type]
        suggested_safe_date=cal.suggested_safe_date,
        requested_date=cal.requested_date,
        rule_buffer_days=cal.rule_buffer_days,
        evidence_points=cal.evidence_points,
    )

    recall_query = (
        f"Customer {extracted.customer_name or ''}. "
        f"Order: {extracted.embellishment} embroidery {extracted.fabric} {extracted.item_type} "
        f"for {extracted.occasion}. {extracted.modifications}"
    ).strip()

    has_groq = groq_client is not None or (
        bool(settings.groq_api_key) and settings.groq_api_key != "your_groq_api_key_here"
    )

    if not has_groq:
        recalled_raw, memory_online = await memory_gateway.recall(
            db=db,
            shop_id=shop.id,
            bank_id=shop.hindsight_bank_id,
            query=recall_query,
            customer_id=matched_cust.id if matched_cust else None,
            customer_name=extracted.customer_name,
            item_type=extracted.item_type,
            limit=5,
        )
        recalled = [RecalledMemoryCitation(**r) for r in recalled_raw]
        explanation = deterministic_risk_explanation(extracted, cal_summary, recalled, active_rules)
        return PromiseAgentResult(
            calibration=cal_summary,
            recalled=recalled,
            explanation=explanation,
            memory_online=memory_online,
            llm_mode="deterministic_fallback",
            tool_calls_executed=["calibrate_order_promise", "recall_customer_and_item_memory"],
            tool_recovery_used=False,
        )

    client = groq_client or AsyncGroq(api_key=settings.groq_api_key, timeout=10.0)
    models = [settings.groq_model, settings.groq_fallback_model]
    executed_tools: list[str] = []
    recovery_used = False
    recalled_results: list[RecalledMemoryCitation] = []
    memory_online_flag = False
    recall_called = False

    system_prompt = (
        "You are Vaada, a promise-intelligence assistant for an Indian boutique owner. "
        "Before giving advice, call the read-only tools to calibrate turnaround stats, recall Hindsight memories, and check shop rules. "
        "CRITICAL: Never invent percentages or sample counts. If late_rate_pct is null, say 'not enough history'. "
        "Respond in 2-3 clear sentences citing only verified numbers and recalled memories."
    )
    user_payload = json.dumps(
        {
            "shop_name": shop.name,
            "today": ref_day.isoformat(),
            "extracted_order": extracted.model_dump(mode="json"),
        }
    )

    for model_name in models:
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_payload},
        ]
        try:
            for _step in range(3):
                completion = await client.chat.completions.create(
                    model=model_name,
                    messages=messages,
                    tools=TOOL_DEFINITIONS,
                    tool_choice="auto",
                    temperature=0.1,
                    max_tokens=320,
                )
                msg = completion.choices[0].message
                tool_calls = getattr(msg, "tool_calls", None) or []

                if not tool_calls:
                    content = (getattr(msg, "content", None) or "").strip()
                    if not recall_called:
                        recalled_raw, memory_online_flag = await memory_gateway.recall(
                            db=db,
                            shop_id=shop.id,
                            bank_id=shop.hindsight_bank_id,
                            query=recall_query,
                            customer_id=matched_cust.id if matched_cust else None,
                            customer_name=extracted.customer_name,
                            item_type=extracted.item_type,
                            limit=5,
                        )
                        recalled_results = [RecalledMemoryCitation(**r) for r in recalled_raw]
                        executed_tools.append("recall_customer_and_item_memory(ensured)")
                    if content:
                        return PromiseAgentResult(
                            calibration=cal_summary,
                            recalled=recalled_results,
                            explanation=content,
                            memory_online=memory_online_flag,
                            llm_mode=f"groq_tools:{model_name}",
                            tool_calls_executed=executed_tools,
                            tool_recovery_used=recovery_used,
                        )
                    break

                messages.append(
                    {
                        "role": "assistant",
                        "content": getattr(msg, "content", None) or "",
                        "tool_calls": [
                            {
                                "id": tc.id,
                                "type": "function",
                                "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                            }
                            for tc in tool_calls
                        ],
                    }
                )

                for tc in tool_calls:
                    fn_name = tc.function.name
                    raw_args = tc.function.arguments or "{}"
                    try:
                        parsed_args = json.loads(raw_args)
                    except json.JSONDecodeError:
                        recovery_used = True
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tc.id,
                                "content": json.dumps({"error": "Malformed JSON arguments; please pass valid JSON."}),
                            }
                        )
                        continue

                    if fn_name == "calibrate_order_promise":
                        try:
                            args = CalibrateToolArgs(**parsed_args)
                            executed_tools.append(fn_name)
                            tool_out = cal_summary.model_dump(mode="json")
                            if args.item_type != (extracted.item_type or ""):
                                tool_out["note"] = "Calibrated using verified extracted item type."
                        except ValidationError as ve:
                            recovery_used = True
                            tool_out = {"error": f"Invalid arguments: {ve}"}
                    elif fn_name == "recall_customer_and_item_memory":
                        try:
                            args = RecallToolArgs(**parsed_args)
                            recalled_raw, memory_online_flag = await memory_gateway.recall(
                                db=db,
                                shop_id=shop.id,
                                bank_id=shop.hindsight_bank_id,
                                query=args.query or recall_query,
                                customer_id=matched_cust.id if matched_cust else None,
                                customer_name=args.customer_name or extracted.customer_name,
                                item_type=args.item_type or extracted.item_type,
                                limit=5,
                            )
                            recalled_results = [RecalledMemoryCitation(**r) for r in recalled_raw]
                            recall_called = True
                            executed_tools.append(fn_name)
                            tool_out = {
                                "memory_online": memory_online_flag,
                                "memories": [r.model_dump(mode="json") for r in recalled_results],
                            }
                        except ValidationError as ve:
                            recovery_used = True
                            tool_out = {"error": f"Invalid recall arguments: {ve}"}
                    elif fn_name == "list_active_shop_rules":
                        RulesToolArgs(**(parsed_args if isinstance(parsed_args, dict) else {}))
                        executed_tools.append(fn_name)
                        tool_out = {"approved_rules": active_rules}
                    else:
                        recovery_used = True
                        logger.warning("Model requested unknown tool '%s'; returning structured error", fn_name)
                        tool_out = {
                            "error": f"Unknown tool '{fn_name}'. Allowed tools: calibrate_order_promise, recall_customer_and_item_memory, list_active_shop_rules."
                        }

                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "content": json.dumps(tool_out),
                        }
                    )

        except Exception as exc:
            recovery_used = True
            logger.warning("Groq tool-calling failed on %s (%s); trying recovery path", model_name, exc)
            continue

    # Final resilient fallback (guaranteed never to fail the owner)
    if not recall_called:
        recalled_raw, memory_online_flag = await memory_gateway.recall(
            db=db,
            shop_id=shop.id,
            bank_id=shop.hindsight_bank_id,
            query=recall_query,
            customer_id=matched_cust.id if matched_cust else None,
            customer_name=extracted.customer_name,
            item_type=extracted.item_type,
            limit=5,
        )
        recalled_results = [RecalledMemoryCitation(**r) for r in recalled_raw]

    explanation, explain_mode = await generate_risk_explanation(extracted, cal_summary, recalled_results, active_rules)
    return PromiseAgentResult(
        calibration=cal_summary,
        recalled=recalled_results,
        explanation=explanation,
        memory_online=memory_online_flag,
        llm_mode=explain_mode if explain_mode != "deterministic_fallback" else "deterministic_recovery",
        tool_calls_executed=executed_tools or ["calibrate_order_promise", "recall_customer_and_item_memory"],
        tool_recovery_used=True,
    )
