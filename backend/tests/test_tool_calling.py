from datetime import date
import json
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.agents.promise_agent import run_promise_agent
from app.db.session import Base
from app.models.entities import Customer, Shop
from app.schemas.api import ExtractedPromise
from app.seed.synthetic import ensure_seed_data
from app.stats.calibration import HistoricalOrderSample


def _setup_db(tmp_path):
    db_file = tmp_path / "tool_test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)
    db = TestingSession()
    ensure_seed_data(db, force=False)
    shop = db.get(Shop, "lakshmi_boutique")
    cust = db.get(Customer, "cust_lak_01")
    return db, shop, cust


def _extracted():
    return ExtractedPromise(
        customer_name="Meena Devi",
        item_type="blouse",
        fabric="silk",
        embellishment="heavy",
        occasion="wedding",
        modifications="full sleeves",
        requested_date_raw="Friday",
        resolved_date=date(2026, 12, 18),
    )


def _history():
    return [
        HistoricalOrderSample(
            order_id=f"h_{i}",
            item_type="blouse",
            fabric="silk",
            embellishment="heavy",
            occasion="wedding",
            created_date=date(2026, 11, i),
            promised_date=date(2026, 11, i + 3),
            actual_date=date(2026, 11, i + 7),
            status="late",
        )
        for i in range(1, 6)
    ]


class _FakeGroqHappyPath:
    def __init__(self):
        self.calls = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    async def _create(self, **kwargs):
        self.calls += 1
        if self.calls == 1:
            tc1 = SimpleNamespace(
                id="call_1",
                function=SimpleNamespace(
                    name="calibrate_order_promise",
                    arguments=json.dumps(
                        {
                            "item_type": "blouse",
                            "embellishment": "heavy",
                            "fabric": "silk",
                            "occasion": "wedding",
                            "requested_date_iso": "2026-12-18",
                        }
                    ),
                ),
            )
            tc2 = SimpleNamespace(
                id="call_2",
                function=SimpleNamespace(
                    name="recall_customer_and_item_memory",
                    arguments=json.dumps({"query": "Meena Devi silk blouse", "customer_name": "Meena Devi", "item_type": "blouse"}),
                ),
            )
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="", tool_calls=[tc1, tc2]))]
            )
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content="5 of 5 comparable heavy silk blouses ran late. Recommend safe date 2026-12-23 and remember Meena prefers +1 inch sleeve ease.",
                        tool_calls=[],
                    )
                )
            ]
        )


class _FakeGroqMalformedAndUnknownTool:
    def __init__(self):
        self.calls = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    async def _create(self, **kwargs):
        self.calls += 1
        if self.calls == 1:
            bad_json = SimpleNamespace(
                id="call_bad_json",
                function=SimpleNamespace(name="calibrate_order_promise", arguments="{broken json"),
            )
            unknown_tool = SimpleNamespace(
                id="call_unknown",
                function=SimpleNamespace(name="send_whatsapp_now", arguments="{}"),
            )
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="", tool_calls=[bad_json, unknown_tool]))]
            )
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content="Recovered after malformed tool call: heavy silk blouses require a later safe date.",
                        tool_calls=[],
                    )
                )
            ]
        )


class _FakeGroqToolUseFailedError:
    def __init__(self):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    async def _create(self, **kwargs):
        # Simulate Groq BadRequestError / tool_use_failed
        if kwargs.get("tools"):
            raise RuntimeError("Error code: 400 - {'error': {'code': 'tool_use_failed', 'message': 'Failed to call a function'}}")
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content="Recovered safely via fallback explainer.",
                        tool_calls=[],
                    )
                )
            ]
        )


@pytest.mark.asyncio
async def test_groq_tool_calling_happy_path(tmp_path):
    db, shop, cust = _setup_db(tmp_path)
    try:
        res = await run_promise_agent(
            db=db,
            shop=shop,
            extracted=_extracted(),
            matched_cust=cust,
            history=_history(),
            active_rules=[],
            ref_day=date(2026, 12, 15),
            groq_client=_FakeGroqHappyPath(),
        )
        assert res.llm_mode.startswith("groq_tools:")
        assert "calibrate_order_promise" in res.tool_calls_executed
        assert "recall_customer_and_item_memory" in res.tool_calls_executed
        assert res.tool_recovery_used is False
        assert len(res.recalled) >= 1
    finally:
        db.close()


@pytest.mark.asyncio
async def test_groq_tool_calling_recovers_from_malformed_args_and_unknown_tool(tmp_path):
    db, shop, cust = _setup_db(tmp_path)
    try:
        res = await run_promise_agent(
            db=db,
            shop=shop,
            extracted=_extracted(),
            matched_cust=cust,
            history=_history(),
            active_rules=[],
            ref_day=date(2026, 12, 15),
            groq_client=_FakeGroqMalformedAndUnknownTool(),
        )
        assert res.tool_recovery_used is True
        assert res.calibration.risk == "high"
        assert "Recovered" in res.explanation
    finally:
        db.close()


@pytest.mark.asyncio
async def test_groq_tool_calling_recovers_from_tool_use_failed_error(tmp_path):
    db, shop, cust = _setup_db(tmp_path)
    try:
        res = await run_promise_agent(
            db=db,
            shop=shop,
            extracted=_extracted(),
            matched_cust=cust,
            history=_history(),
            active_rules=[],
            ref_day=date(2026, 12, 15),
            groq_client=_FakeGroqToolUseFailedError(),
        )
        assert res.tool_recovery_used is True
        assert res.calibration.sample_size == 5
        assert len(res.recalled) >= 1
        assert res.explanation != ""
    finally:
        db.close()
