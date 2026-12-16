from datetime import date, timedelta

from app.stats.calibration import HistoricalOrderSample, calibrate_promise
from app.stats.dates import resolve_requested_date, snap_to_working_day


def _sample(item: str, emb: str, fab: str, promised: int, actual: int, idx: int = 1) -> HistoricalOrderSample:
    created = date(2026, 11, 1) + timedelta(days=idx)
    return HistoricalOrderSample(
        order_id=f"o_{idx}",
        item_type=item,
        fabric=fab,
        embellishment=emb,
        occasion="wedding",
        created_date=created,
        promised_date=created + timedelta(days=promised),
        actual_date=created + timedelta(days=actual),
        status="late" if actual > promised else "delivered",
    )


def test_calibration_cold_start_hides_percentage():
    res = calibrate_promise(
        history=[_sample("blouse", "heavy", "silk", 3, 6, 1)],
        item_type="blouse",
        embellishment="heavy",
        fabric="silk",
        order_date=date(2026, 12, 16),
        requested_date=date(2026, 12, 18),
    )
    assert res.sample_size == 1
    assert res.match_tier == "insufficient_history"
    assert res.late_rate_pct is None
    assert res.confidence == "Low, not enough history"


def test_calibration_widens_when_exact_lt_3():
    history = [
        _sample("blouse", "heavy", "silk", 3, 7, 1),
        _sample("blouse", "heavy", "cotton", 3, 6, 2),
        _sample("blouse", "heavy", "georgette", 3, 7, 3),
        _sample("blouse", "heavy", "cotton", 3, 8, 4),
    ]
    res = calibrate_promise(
        history=history,
        item_type="blouse",
        embellishment="heavy",
        fabric="silk",
        order_date=date(2026, 12, 15),  # Tuesday
        requested_date=date(2026, 12, 18),  # Friday (3 days)
    )
    assert res.match_tier == "dropped_fabric"
    assert res.sample_size == 4
    assert res.confidence == "Medium"
    assert res.late_rate_pct == 100
    assert res.risk == "high"
    assert res.suggested_safe_date >= date(2026, 12, 22)


def test_calibration_high_confidence_with_8_low_spread_orders():
    history = [_sample("kurta", "none", "cotton", 3, 3 if i % 2 == 0 else 4, i) for i in range(1, 10)]
    res = calibrate_promise(
        history=history,
        item_type="kurta",
        embellishment="none",
        fabric="cotton",
        order_date=date(2026, 12, 15),
        requested_date=date(2026, 12, 21),
    )
    assert res.sample_size == 9
    assert res.match_tier == "exact"
    assert res.confidence == "High"
    assert res.risk == "low"


def test_sunday_snaps_to_monday():
    sunday = date(2026, 12, 20)
    assert sunday.weekday() == 6
    assert snap_to_working_day(sunday) == date(2026, 12, 21)


def test_date_resolution_and_ambiguity():
    tuesday = date(2026, 12, 15)

    amb = resolve_requested_date("Meena needs a blouse by Friday", ref_date=tuesday)
    assert amb.resolved_date == date(2026, 12, 18)
    assert amb.is_ambiguous is True
    assert amb.alternative_date == date(2026, 12, 25)

    explicit = resolve_requested_date("Meena needs a blouse this Friday", ref_date=tuesday)
    assert explicit.resolved_date == date(2026, 12, 18)
    assert explicit.is_ambiguous is False

    kal = resolve_requested_date("Priya ko lehenga kal chahiye", ref_date=tuesday)
    assert kal.resolved_date == date(2026, 12, 16)

    repu = resolve_requested_date("Kavitha ki kurta repu kavali", ref_date=tuesday)
    assert repu.resolved_date == date(2026, 12, 16)

    ellundi = resolve_requested_date("Swapna saree blouse ellundi kavali", ref_date=tuesday)
    assert ellundi.resolved_date == date(2026, 12, 17)

    explicit_date = resolve_requested_date("Deliver by 22 Dec", ref_date=tuesday)
    assert explicit_date.resolved_date == date(2026, 12, 22)
    assert explicit_date.is_ambiguous is False
