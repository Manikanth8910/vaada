from datetime import date
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.session import Base, get_db
from app.main import create_app
from app.schemas.api import VoiceTranscribeResponse
from app.seed.synthetic import ensure_seed_data


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_vaada.db"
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


def test_end_to_end_promise_outcome_reflect_inspector_flow(client: TestClient):
    # 1. Health & shops & samples
    assert client.get("/health").status_code == 200
    shops = client.get("/shops").json()
    assert len(shops) == 3
    assert {s["hindsight_bank_id"] for s in shops} == {
        "shop_lakshmi_boutique",
        "shop_ananya_tailors",
        "shop_sri_sai_furniture",
    }
    assert len(client.get("/samples").json()) >= 5

    # 2. Missing field clarification
    vague = client.post("/chat", json={"shop_id": "lakshmi_boutique", "message": "Someone needs something urgent tomorrow"})
    assert vague.status_code == 200
    assert vague.json()["needs_clarification"] is True

    # 3. Flow A: Risk check on Meena heavy silk blouse by Friday
    chat = client.post(
        "/chat",
        json={
            "shop_id": "lakshmi_boutique",
            "message": "Meena Devi wants a heavy-embroidery silk blouse by Friday, full sleeves +1 inch extra.",
            "reference_date": "2026-12-15",
        },
    )
    assert chat.status_code == 200
    cdata = chat.json()
    assert cdata["needs_clarification"] is False
    assert cdata["calibration"]["risk"] == "high"
    assert cdata["calibration"]["sample_size"] >= 3
    assert len(cdata["recalled_memories"]) >= 1
    assert cdata["extracted"]["date_ambiguous"] is True

    # 4. Confirm order with idempotency key
    order_payload = {
        "shop_id": "lakshmi_boutique",
        "customer_name": "Meena Devi",
        "item_type": "blouse",
        "fabric": "silk",
        "embellishment": "heavy",
        "occasion": "wedding",
        "modifications": "full sleeves +1 inch extra",
        "promised_date": cdata["calibration"]["suggested_safe_date"],
        "idempotency_key": "idem-meena-001",
        "suggestion_id": cdata["suggestion_id"],
        "owner_choice": "accepted_safe",
    }
    o1 = client.post("/orders", json=order_payload)
    o2 = client.post("/orders", json=order_payload)
    assert o1.status_code == 200 and o2.status_code == 200
    assert o1.json()["id"] == o2.json()["id"]
    order_id = o1.json()["id"]
    public_token = o1.json()["public_token"]

    # 5. Customer Promise Page (read-only)
    pub = client.get(f"/orders/public/{public_token}")
    assert pub.status_code == 200
    assert pub.json()["customer_first_name"] == "Meena"
    assert pub.json()["shop_name"] == "Lakshmi Boutique"

    # 6. Flow B: Outcome capture
    outcome = client.patch(
        f"/orders/{order_id}/outcome",
        json={
            "status": "late",
            "actual_date": "2026-12-28",
            "cause": "Embroidery vendor Kaveri Works delay",
            "tailor_name": "Suresh",
        },
    )
    assert outcome.status_code == 200
    assert outcome.json()["status"] == "late"

    # 7. Customer card & recalled memories
    custs = client.get("/customers?shop_id=lakshmi_boutique").json()
    meena = next(c for c in custs if c["name"] == "Meena Devi")
    detail = client.get(f"/customers/{meena['id']}").json()
    assert len(detail["recalled_memories"]) >= 1

    # 8. Flow C: Reflect -> Propose rules -> Approve rule
    reflect = client.post("/reflect?shop_id=lakshmi_boutique")
    assert reflect.status_code == 200
    rules = client.get("/rules?shop_id=lakshmi_boutique").json()
    proposed = [r for r in rules if r["status"] == "proposed"]
    assert len(proposed) >= 1
    approved = client.patch(f"/rules/{proposed[0]['id']}", json={"status": "approved"})
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    # 9. Memory Inspector: list, edit, delete
    mems = client.get("/memories?shop_id=lakshmi_boutique&q=Meena").json()
    assert len(mems) >= 1
    target_mem_id = mems[0]["id"]
    edited = client.patch(f"/memories/{target_mem_id}", json={"text": "Meena prefers 1.5 inch extra ease at sleeve."})
    assert edited.status_code == 200
    assert "1.5 inch" in edited.json()["text"]
    deleted = client.delete(f"/memories/{target_mem_id}")
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True
    remaining_ids = {m["id"] for m in client.get("/memories?shop_id=lakshmi_boutique").json()}
    assert target_mem_id not in remaining_ids

    # 10. Morning briefing & Time Machine
    brief = client.get("/briefing?shop_id=lakshmi_boutique")
    assert brief.status_code == 200
    assert brief.json()["at_risk_count"] >= 1

    sim = client.post("/sim/run", json={"shop_id": "lakshmi_boutique", "mode": "both", "seed": 42, "num_orders": 40})
    assert sim.status_code == 200
    sdata = sim.json()
    assert sdata["memory_on"]["promise_miss_rate_pct"] < sdata["memory_off"]["promise_miss_rate_pct"]


def test_voice_endpoint_mocked_and_unconfigured(client: TestClient):
    res = client.post(
        "/voice/transcribe",
        files={"audio": ("sample.webm", b"fake-audio-bytes", "audio/webm")},
        data={"language": "hi"},
    )
    # Without GROQ_API_KEY, returns 503 with clear Web Speech fallback note
    assert res.status_code == 503

    with patch(
        "app.api.routes.transcribe_voice_audio",
        new=AsyncMock(
            return_value=VoiceTranscribeResponse(
                transcript="Meena ko Friday tak heavy blouse chahiye",
                language="hi",
                confidence_note="Please confirm or edit the transcribed message before sending.",
                provider="groq:whisper-large-v3-turbo",
            )
        ),
    ):
        ok = client.post(
            "/voice/transcribe",
            files={"audio": ("sample.webm", b"fake-audio-bytes", "audio/webm")},
            data={"language": "hi"},
        )
        assert ok.status_code == 200
        assert "Meena" in ok.json()["transcript"]
