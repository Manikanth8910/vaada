from __future__ import annotations

from datetime import date
import logging
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.memory.hindsight_client import memory_gateway
from app.models.entities import LocalEvent, Order, Shop

logger = logging.getLogger(__name__)

_CITY_COORDS: dict[str, tuple[float, float]] = {
    "guntur": (16.3067, 80.4365),
    "vijayawada": (16.5062, 80.6480),
}
_WEEKDAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


async def fetch_live_weather_forecast(city: str) -> dict[str, Any]:
    """Fetch 5-day Open-Meteo weather forecast for Indian city (graceful offline fallback)."""
    lat, lon = _CITY_COORDS.get(city.strip().lower(), (16.3067, 80.4365))
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}&daily=precipitation_sum,temperature_2m_max"
        f"&timezone=Asia%2FKolkata&forecast_days=5"
    )
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                daily = data.get("daily", {})
                times = daily.get("time", [])
                precips = daily.get("precipitation_sum", [])
                temps = daily.get("temperature_2m_max", [])
                days = [
                    {
                        "date": times[i],
                        "precip_mm": float(precips[i] or 0.0),
                        "max_temp_c": float(temps[i] or 0.0),
                    }
                    for i in range(min(len(times), len(precips), len(temps)))
                ]
                rain_risk = any(d["precip_mm"] >= 10.0 for d in days)
                return {
                    "online": True,
                    "source": "open-meteo",
                    "city": city,
                    "rain_risk": rain_risk,
                    "days": days,
                }
    except Exception as exc:
        logger.debug("Open-Meteo weather fetch unavailable: %s", exc)
    return {"online": False, "source": "offline", "city": city, "rain_risk": False, "days": []}


def compute_weekday_demand_pattern(db: Session, shop_id: str) -> dict[str, Any]:
    """Compute customer order traffic distribution across days of the week."""
    orders = db.scalars(select(Order).where(Order.shop_id == shop_id)).all()
    counts = {i: 0 for i in range(7)}
    for o in orders:
        counts[o.created_at.weekday()] += 1
    series = [{"day": _WEEKDAY_LABELS[i], "orders": counts[i]} for i in range(7)]
    peak = max(series, key=lambda x: x["orders"]) if orders else {"day": "Sat", "orders": 0}
    quiet = min(series, key=lambda x: x["orders"]) if orders else {"day": "Tue", "orders": 0}
    return {
        "series": series,
        "peak_weekday": peak["day"],
        "quietest_weekday": quiet["day"],
        "total_orders_analyzed": len(orders),
    }


async def analyze_local_market(db: Session, shop: Shop, target_date: date | None = None, include_weather: bool = True) -> dict[str, Any]:
    """Summarize historical & active local market events, weekday traffic, anomalies, and weather."""
    ref_day = target_date or date.today()
    events = db.scalars(
        select(LocalEvent).where(LocalEvent.shop_id == shop.id).order_by(LocalEvent.start_date.asc())
    ).all()

    active_now = [e for e in events if e.start_date <= ref_day <= e.end_date]
    upcoming = [e for e in events if e.start_date > ref_day]
    past = [e for e in events if e.end_date < ref_day]

    total_demand_shift = sum(e.demand_shift_pct for e in active_now)
    extra_turnaround_days = max((e.turnaround_delta_days for e in active_now), default=0)

    by_type: dict[str, list[LocalEvent]] = {}
    for ev in events:
        by_type.setdefault(ev.event_type, []).append(ev)

    learned_patterns: list[dict[str, Any]] = []
    for ev_type, evs in by_type.items():
        avg_demand = round(sum(x.demand_shift_pct for x in evs) / len(evs))
        max_delta = max(x.turnaround_delta_days for x in evs)
        learned_patterns.append(
            {
                "event_type": ev_type,
                "occurrences": len(evs),
                "avg_demand_shift_pct": avg_demand,
                "turnaround_delta_days": max_delta,
                "insight": evs[-1].outcome_observation or evs[-1].weather_or_traffic_note,
            }
        )

    market_anomalies = [
        {
            "event_id": e.id,
            "title": e.title,
            "severity": "high" if abs(e.demand_shift_pct) >= 50 or e.turnaround_delta_days >= 2 else "medium",
            "demand_shift_pct": e.demand_shift_pct,
            "turnaround_delta_days": e.turnaround_delta_days,
            "summary": f"{e.title}: {e.demand_shift_pct:+d}% demand shift & +{e.turnaround_delta_days}d turnaround impact.",
        }
        for e in events
        if abs(e.demand_shift_pct) >= 25 or e.turnaround_delta_days >= 1
    ]

    weekday_pattern = compute_weekday_demand_pattern(db, shop.id)
    live_weather = await fetch_live_weather_forecast(shop.city) if include_weather else {"online": False, "days": [], "rain_risk": False}

    def _ser(e: LocalEvent) -> dict[str, Any]:
        return {
            "id": e.id,
            "title": e.title,
            "event_type": e.event_type,
            "start_date": e.start_date.isoformat(),
            "end_date": e.end_date.isoformat(),
            "demand_shift_pct": e.demand_shift_pct,
            "turnaround_delta_days": e.turnaround_delta_days,
            "weather_or_traffic_note": e.weather_or_traffic_note,
            "outcome_observation": e.outcome_observation,
            "is_active": e.start_date <= ref_day <= e.end_date,
        }

    advisories: list[str] = []
    for e in active_now:
        advisories.append(
            f"{e.title} ({e.event_type.replace('_', ' ')}): demand {e.demand_shift_pct:+d}%, add +{e.turnaround_delta_days}d buffer. {e.weather_or_traffic_note}"
        )
    if live_weather.get("rain_risk"):
        advisories.append("Live Open-Meteo forecast shows >=10mm rainfall ahead — expect fewer walk-ins and +1d delivery buffer.")
    if weekday_pattern["total_orders_analyzed"] >= 5:
        advisories.append(
            f"Weekday traffic pattern: busiest on {weekday_pattern['peak_weekday']}, quietest on {weekday_pattern['quietest_weekday']} (schedule finishing & prep on {weekday_pattern['quietest_weekday']})."
        )
    if not active_now and upcoming:
        nxt = upcoming[0]
        advisories.append(
            f"Upcoming in {(nxt.start_date - ref_day).days}d: {nxt.title} ({nxt.demand_shift_pct:+d}% demand shift)."
        )

    return {
        "shop_id": shop.id,
        "city": shop.city,
        "reference_date": ref_day.isoformat(),
        "active_events": [_ser(e) for e in active_now],
        "upcoming_events": [_ser(e) for e in upcoming],
        "past_events": [_ser(e) for e in past],
        "net_demand_shift_pct": total_demand_shift,
        "recommended_extra_days": extra_turnaround_days,
        "learned_patterns": learned_patterns,
        "weekday_pattern": weekday_pattern,
        "market_anomalies": market_anomalies,
        "live_weather": live_weather,
        "advisories": advisories,
    }


def get_market_context_for_date(db: Session, shop_id: str, check_date: date | None) -> tuple[int, list[str]]:
    """Return (extra_turnaround_days, context_notes) for a prospective delivery/order window."""
    ref = check_date or date.today()
    events = db.scalars(select(LocalEvent).where(LocalEvent.shop_id == shop_id)).all()
    overlapping = [e for e in events if e.start_date <= ref <= e.end_date]
    if not overlapping:
        return 0, []
    extra = max(e.turnaround_delta_days for e in overlapping)
    notes = [
        f"BazaarBrain ({e.title}): {e.demand_shift_pct:+d}% local demand, +{e.turnaround_delta_days}d logistics/rush impact."
        for e in overlapping
    ]
    return extra, notes


async def create_local_event(
    db: Session,
    shop: Shop,
    title: str,
    event_type: str,
    start_date: date,
    end_date: date,
    demand_shift_pct: int,
    turnaround_delta_days: int,
    weather_or_traffic_note: str,
    outcome_observation: str = "",
) -> dict[str, Any]:
    ev = LocalEvent(
        shop_id=shop.id,
        title=title.strip(),
        event_type=event_type.strip(),
        start_date=start_date,
        end_date=end_date,
        demand_shift_pct=demand_shift_pct,
        turnaround_delta_days=turnaround_delta_days,
        weather_or_traffic_note=weather_or_traffic_note.strip(),
        outcome_observation=outcome_observation.strip() or weather_or_traffic_note.strip(),
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)

    mem_text = (
        f"BazaarBrain ({shop.city} - {ev.event_type}): {ev.title} ({ev.start_date} to {ev.end_date}) "
        f"shifted demand {ev.demand_shift_pct:+d}% and turnaround by +{ev.turnaround_delta_days}d. {ev.outcome_observation}"
    )
    await memory_gateway.retain(
        db=db,
        shop_id=shop.id,
        bank_id=shop.hindsight_bank_id,
        shop_name=shop.name,
        content=mem_text,
        category="market_event",
        metadata={"pillar": "bazaarbrain", "event_type": ev.event_type, "city": shop.city},
    )
    return {"id": ev.id, "retained": True, "text": mem_text}
