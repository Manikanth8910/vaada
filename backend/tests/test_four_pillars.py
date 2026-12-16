from datetime import date

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.session import Base, get_db
from app.main import create_app
from app.seed.synthetic import ensure_seed_data


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_pillars.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)
    with TestingSession() as db:
        ensure_seed_data(db, force=False)

    def override_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app = create_app()
    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as c:
        yield c


def test_returnsense_bazaarbrain_shopshield_and_unified_chat(client: TestClient):
    # 1. ReturnSense: analyze + log new return
    rs = client.get("/returns?shop_id=lakshmi_boutique")
    assert rs.status_code == 200
    rs_data = rs.json()
    assert rs_data["total_incidents"] >= 6
    assert len(rs_data["recurring_dissatisfaction_alerts"]) >= 1
    assert any(s["name"] == "Surat Silk Mills" and s["risk_level"] == "high" for s in rs_data["suppliers"])

    rs_add = client.post(
        "/returns",
        json={
            "shop_id": "lakshmi_boutique",
            "item_type": "kurta",
            "fabric": "silk",
            "reason_category": "supplier_defect",
            "supplier_id": "sup_surat",
            "complaint_text": "Zari border frayed after steam finish.",
            "preventive_action": "Inspect zari edges before cutting.",
            "rework_cost_inr": 500,
        },
    )
    assert rs_add.status_code == 200
    assert rs_add.json()["retained"] is True

    # 2. BazaarBrain: analyze + add local event
    bb = client.get("/bazaar?shop_id=lakshmi_boutique")
    assert bb.status_code == 200
    bb_data = bb.json()
    assert len(bb_data["active_events"]) >= 1
    assert bb_data["recommended_extra_days"] >= 1
    assert len(bb_data["weekday_pattern"]["series"]) == 7
    assert len(bb_data["market_anomalies"]) >= 1

    today_iso = date.today().isoformat()
    bb_add = client.post(
        "/bazaar/events",
        json={
            "shop_id": "lakshmi_boutique",
            "title": "Arundelpet Drainage Repair",
            "event_type": "road_closure",
            "start_date": today_iso,
            "end_date": today_iso,
            "demand_shift_pct": -20,
            "turnaround_delta_days": 1,
            "weather_or_traffic_note": "Front lane blocked for 1 day.",
        },
    )
    assert bb_add.status_code == 200
    assert bb_add.json()["retained"] is True

    # 3. ShopShield: scan seeded anomalies (all 5 types), resolve one, add new discrepancy
    ss = client.post("/shield/scan?shop_id=lakshmi_boutique")
    assert ss.status_code == 200
    ss_data = ss.json()
    alert_types = {a["alert_type"] for a in ss_data["alerts"]}
    assert {
        "cash_upi_mismatch",
        "duplicate_supplier_payment",
        "short_delivery",
        "unrecorded_refund",
        "pricing_mistake",
    }.issubset(alert_types)
    assert ss_data["open_exposure_inr"] > 0

    first_alert_id = ss_data["alerts"][0]["id"]
    resolved = client.patch(
        f"/shield/alerts/{first_alert_id}",
        json={"status": "resolved", "resolved_note": "Reconciled with bank statement"},
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"

    ss_new = client.post(
        "/shield/entries",
        json={
            "shop_id": "lakshmi_boutique",
            "entry_date": today_iso,
            "entry_type": "daily_settlement",
            "party_name": "Evening Counter",
            "reference_code": "DAY-EVE-99",
            "expected_amount_inr": 5000,
            "actual_amount_inr": 4200,
            "payment_mode": "cash",
            "notes": "₹800 discrepancy at evening close",
        },
    )
    assert ss_new.status_code == 200
    assert ss_new.json()["new_alerts_found"] >= 1

    # 4. Unified 4-pillar Chat Intake + Morning Briefing
    chat = client.post(
        "/chat",
        json={
            "shop_id": "lakshmi_boutique",
            "message": "Meena Devi wants a heavy-embroidery silk blouse by Friday, budget 650.",
        },
    )
    assert chat.status_code == 200
    insights = chat.json()["pillar_insights"]
    assert len(insights["returnsense"]) >= 1
    assert len(insights["bazaarbrain"]) >= 1
    assert len(insights["shopshield"]) >= 1

    brief = client.get("/briefing?shop_id=lakshmi_boutique")
    assert brief.status_code == 200
    assert len(brief.json()["market_context_notes"]) >= 1
    assert len(brief.json()["items"][0]["whatsapp_followup_draft"]) > 10

    # 5. External dataset benchmarks & multi-trade 3rd shop
    ds = client.get("/datasets")
    assert ds.status_code == 200
    assert ds.json()["benchmarks"]["rjac_returns_sample_count"] == 25
    assert ds.json()["benchmarks"]["bitext_orders_sample_count"] == 25

    sai_chat = client.post(
        "/chat",
        json={
            "shop_id": "sri_sai_furniture",
            "message": "Venkatesh Rao wants a teak dining table delivered by Friday",
        },
    )
    assert sai_chat.status_code == 200
    assert sai_chat.json()["extracted"]["item_type"] == "dining table"
    assert sai_chat.json()["calibration"]["sample_size"] >= 3
