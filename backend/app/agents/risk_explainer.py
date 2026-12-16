from __future__ import annotations

import json
import logging

from groq import AsyncGroq

from app.config import get_settings
from app.schemas.api import CalibrationSummary, ExtractedPromise, RecalledMemoryCitation

logger = logging.getLogger(__name__)


def deterministic_risk_explanation(
    extracted: ExtractedPromise,
    calibration: CalibrationSummary,
    recalled: list[RecalledMemoryCitation],
    active_rules: list[str],
) -> str:
    """Create a grounded explanation strictly from computed calibration and recalled memories."""
    parts: list[str] = []
    item_desc = f"{extracted.embellishment + ' ' if extracted.embellishment != 'none' else ''}{extracted.fabric} {extracted.item_type}"

    if calibration.sample_size < 3:
        parts.append(
            f"We only have {calibration.sample_size} comparable {item_desc} order(s) in history ({calibration.confidence})."
        )
    else:
        late_phrase = (
            f"{calibration.late_count} of {calibration.sample_size} comparable {item_desc} orders ({calibration.late_rate_pct}%) ran late"
        )
        parts.append(
            f"{late_phrase}, with a typical turnaround of {calibration.median_days} days (P80: {calibration.p80_days} days)."
        )

    if calibration.requested_date and calibration.requested_date < calibration.suggested_safe_date:
        parts.append(
            f"Promising {calibration.requested_date.strftime('%a %d %b')} carries {calibration.risk.upper()} risk. "
            f"Suggested safe date: {calibration.suggested_safe_date.strftime('%a %d %b')} (Confidence: {calibration.confidence})."
        )
    else:
        parts.append(
            f"Suggested safe date is {calibration.suggested_safe_date.strftime('%a %d %b')} "
            f"({calibration.risk.upper()} risk, Confidence: {calibration.confidence})."
        )

    if active_rules:
        parts.append(f"Applied shop rule: {active_rules[0]}")

    if recalled:
        parts.append(f"Vaada remembers: {recalled[0].text}")

    return " ".join(parts)


async def generate_risk_explanation(
    extracted: ExtractedPromise,
    calibration: CalibrationSummary,
    recalled: list[RecalledMemoryCitation],
    active_rules: list[str],
) -> tuple[str, str]:
    """Use Groq LLM to phrase plain-language advice grounded strictly in provided numbers & memories."""
    fallback = deterministic_risk_explanation(extracted, calibration, recalled, active_rules)
    settings = get_settings()
    if not settings.groq_api_key or settings.groq_api_key == "your_groq_api_key_here":
        return fallback, "deterministic_fallback"

    client = AsyncGroq(api_key=settings.groq_api_key, timeout=8.0)
    context_payload = {
        "customer_name": extracted.customer_name,
        "item": f"{extracted.embellishment} embroidery {extracted.fabric} {extracted.item_type}",
        "requested_date": calibration.requested_date.isoformat() if calibration.requested_date else None,
        "suggested_safe_date": calibration.suggested_safe_date.isoformat(),
        "sample_size": calibration.sample_size,
        "late_count": calibration.late_count,
        "late_rate_pct": calibration.late_rate_pct,
        "median_days": calibration.median_days,
        "p80_days": calibration.p80_days,
        "confidence": calibration.confidence,
        "risk": calibration.risk,
        "active_rules": active_rules,
        "recalled_memories": [{"text": m.text, "why": m.why_recalled} for m in recalled[:4]],
    }

    system_prompt = (
        "You are Vaada, a practical tailoring-shop assistant speaking to the boutique owner in 2-3 clear sentences. "
        "STRICT FACTUALITY RULE: Use ONLY the numbers, dates, rules, and memories in the JSON input. "
        "NEVER invent percentages or sample counts. If late_rate_pct is null, do NOT cite a percentage; state 'not enough history'. "
        "Highlight any customer fit memory or vendor delay cause if present."
    )
    try:
        res = await client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(context_payload)},
            ],
            temperature=0.2,
            max_tokens=220,
        )
        text = (res.choices[0].message.content or "").strip()
        if text:
            return text, f"groq:{settings.groq_model}"
    except Exception as exc:
        logger.warning("Groq risk explanation fallback: %s", exc)

    return fallback, "deterministic_fallback"
