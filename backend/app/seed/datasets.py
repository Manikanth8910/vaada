from __future__ import annotations

import json
from pathlib import Path
from typing import Any

BENCHMARK_DIR = Path(__file__).resolve().parent / "external_benchmarks"


DATASET_CATALOG: list[dict[str, Any]] = [
    {
        "id": "hf_rjac_ecommerce_returns",
        "title": "HuggingFace: rjac/e-commerce-customer-support-qa (Curated 25-row Return/Delivery Slice)",
        "pillar": "ReturnSense & Vaada",
        "source_url": "https://huggingface.co/datasets/rjac/e-commerce-customer-support-qa",
        "local_file": "hf_ecommerce_returns_sample.json",
        "use_in_vaada": "Benchmarks return reason categorization (delivery delays, refunds, installation/care issues, cancellations).",
    },
    {
        "id": "hf_bitext_customer_support",
        "title": "HuggingFace: bitext/Bitext-customer-support-llm-chatbot-training-dataset (25-row Order/Refund Slice)",
        "pillar": "Vaada & ShopShield",
        "source_url": "https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset",
        "local_file": "hf_bitext_orders_refunds.json",
        "use_in_vaada": "Benchmarks customer intent parsing across order tracking, address/delivery modifications, and refund inquiries.",
    },
    {
        "id": "open_meteo_india_weather",
        "title": "Open-Meteo Live Weather API (Guntur 16.31N, 80.44E & Vijayawada 16.51N, 80.65E)",
        "pillar": "BazaarBrain",
        "source_url": "https://open-meteo.com/",
        "local_file": None,
        "use_in_vaada": "Live 5-day precipitation and temperature feed to warn on heavy rainfall impact in BazaarBrain.",
    },
    {
        "id": "kaggle_reference_sources",
        "title": "Verified Kaggle External Reference Benchmarks (Documented in docs/DATASETS_AND_SOURCES.md)",
        "pillar": "All 4 Pillars",
        "source_url": "https://www.kaggle.com/datasets",
        "local_file": None,
        "use_in_vaada": "DataCo Smart Supply Chain (Late Delivery Risk), Indian Festival E-Commerce Sales, Product Return Reasons, Procurement Invoice Fraud.",
    },
]


def _classify_external_return_reason(row: dict[str, Any]) -> str:
    txt = f"{row.get('issue_area', '')} {row.get('issue_category', '')} {row.get('issue_sub_category', '')}".lower()
    if any(k in txt for k in ("deliver", "ship", "pickup", "delay", "attempt")):
        return "late_delivery"
    if any(k in txt for k in ("refund", "cod", "payment")):
        return "refund_or_billing"
    if any(k in txt for k in ("size", "fit", "wrong", "damaged", "defect")):
        return "supplier_or_fit_defect"
    if any(k in txt for k in ("install", "setup", "login", "cancel", "replace")):
        return "care_installation_or_process"
    return "general_support"


def get_dataset_catalog_and_evaluation() -> dict[str, Any]:
    """Load local external benchmark slices and run deterministic classification evaluation."""
    rjac_path = BENCHMARK_DIR / "hf_ecommerce_returns_sample.json"
    bitext_path = BENCHMARK_DIR / "hf_bitext_orders_refunds.json"

    rjac_rows = json.loads(rjac_path.read_text(encoding="utf-8")) if rjac_path.exists() else []
    bitext_rows = json.loads(bitext_path.read_text(encoding="utf-8")) if bitext_path.exists() else []

    reason_counts: dict[str, int] = {}
    for row in rjac_rows:
        cat = _classify_external_return_reason(row)
        reason_counts[cat] = reason_counts.get(cat, 0) + 1

    intent_counts: dict[str, int] = {}
    for row in bitext_rows:
        intent = str(row.get("intent") or "unknown")
        intent_counts[intent] = intent_counts.get(intent, 0) + 1

    return {
        "sources": DATASET_CATALOG,
        "benchmarks": {
            "rjac_returns_sample_count": len(rjac_rows),
            "rjac_mapped_categories": reason_counts,
            "rjac_preview": rjac_rows[:5],
            "bitext_orders_sample_count": len(bitext_rows),
            "bitext_intents": intent_counts,
            "bitext_preview": bitext_rows[:5],
        },
    }
