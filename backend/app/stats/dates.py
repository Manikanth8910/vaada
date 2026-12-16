from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
import re


WEEKDAYS = {
    "monday": 0,
    "mon": 0,
    "tuesday": 1,
    "tue": 1,
    "tues": 1,
    "wednesday": 2,
    "wed": 2,
    "thursday": 3,
    "thu": 3,
    "thur": 3,
    "thurs": 3,
    "friday": 4,
    "fri": 4,
    "saturday": 5,
    "sat": 5,
    "sunday": 6,
    "sun": 6,
}

MONTHS = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}


@dataclass(frozen=True)
class DateResolution:
    resolved_date: date | None
    raw_phrase: str | None
    is_ambiguous: bool
    alternative_date: date | None
    note: str | None


def snap_to_working_day(target: date) -> date:
    """Round forward to a working day (Mon-Sat; Sunday is shop off-day)."""
    if target.weekday() == 6:
        return target + timedelta(days=1)
    return target


def add_working_days_buffer(start_date: date, days_to_add: int) -> date:
    """Add calendar days rounded up to the next working day (skipping Sunday)."""
    candidate = start_date + timedelta(days=max(1, days_to_add))
    return snap_to_working_day(candidate)


def _next_weekday(ref_date: date, target_weekday: int, force_next_week: bool = False) -> date:
    days_ahead = (target_weekday - ref_date.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7
    candidate = ref_date + timedelta(days=days_ahead)
    if force_next_week and days_ahead <= 7:
        # "next Friday" when today is e.g. Tue -> next week's Friday (+7 if <=4 days, or +7 always)
        if days_ahead <= 6:
            candidate = candidate + timedelta(days=7)
    return candidate


def resolve_requested_date(text_or_phrase: str | None, ref_date: date | None = None) -> DateResolution:
    """Resolve an English/Hinglish/Tenglish date phrase against ref_date deterministically."""
    today = ref_date or date.today()
    if not text_or_phrase or not text_or_phrase.strip():
        return DateResolution(None, None, False, None, None)

    raw = text_or_phrase.strip()
    lower = raw.lower()

    # ISO YYYY-MM-DD
    iso_match = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", lower)
    if iso_match:
        try:
            parsed = datetime.strptime(iso_match.group(1), "%Y-%m-%d").date()
            return DateResolution(parsed, iso_match.group(1), False, None, None)
        except ValueError:
            pass

    # Explicit relative words (EN / Hinglish / Tenglish)
    if re.search(r"\b(today|aaj|ivala|eeroju)\b", lower):
        return DateResolution(today, raw, False, None, "Resolved to today.")
    if re.search(r"\b(tomorrow|kal|repu)\b", lower):
        return DateResolution(today + timedelta(days=1), raw, False, None, "Resolved to tomorrow.")
    if re.search(r"\b(day after tomorrow|parso|ellundi)\b", lower):
        return DateResolution(today + timedelta(days=2), raw, False, None, "Resolved to 2 days from today.")
    if re.search(r"\b(next week|agle hafte|next sunday)\b", lower):
        return DateResolution(today + timedelta(days=7), raw, True, today + timedelta(days=10), "Resolved 'next week' to +7 days; please confirm exact date.")

    # "in N days" / "N days lo" / "N din mein"
    in_days = re.search(r"\b(?:in\s+)?(\d{1,2})\s+(?:days?|din(?:\s+mein)?|rojulu|roju(?:llo)?)\b", lower)
    if in_days:
        n_days = int(in_days.group(1))
        return DateResolution(today + timedelta(days=n_days), in_days.group(0), False, None, None)

    # "20 Dec" or "Dec 20" or "20th December"
    d_m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([a-z]{3,9})\b", lower)
    m_d = re.search(r"\b([a-z]{3,9})\s+(\d{1,2})(?:st|nd|rd|th)?\b", lower)
    for match, day_first in ((d_m, True), (m_d, False)):
        if match:
            first, second = match.group(1), match.group(2)
            month_name = second if day_first else first
            day_str = first if day_first else second
            if month_name in MONTHS:
                day_num = int(day_str)
                month_num = MONTHS[month_name]
                year = today.year
                try:
                    parsed = date(year, month_num, day_num)
                    if parsed < today - timedelta(days=30):
                        parsed = date(year + 1, month_num, day_num)
                    return DateResolution(parsed, match.group(0), False, None, None)
                except ValueError:
                    pass

    # Weekday names: "next Friday", "this Friday", or bare "Friday"
    for name, wd in WEEKDAYS.items():
        wd_match = re.search(rf"\b(this|next|coming)?\s*{name}\b", lower)
        if wd_match:
            qualifier = (wd_match.group(1) or "").strip()
            upcoming = _next_weekday(today, wd, force_next_week=False)
            following = upcoming + timedelta(days=7)
            if qualifier == "next":
                # If upcoming is <= 4 days away, "next <Day>" is commonly ambiguous between upcoming and +7
                if (upcoming - today).days <= 4:
                    return DateResolution(
                        following,
                        wd_match.group(0).strip(),
                        True,
                        upcoming,
                        f"Resolved 'next {name.title()}' to {following.isoformat()}; confirm if you meant {upcoming.isoformat()}.",
                    )
                return DateResolution(following, wd_match.group(0).strip(), False, None, None)
            if qualifier in ("this", "coming"):
                return DateResolution(upcoming, wd_match.group(0).strip(), False, None, None)

            # Bare weekday: always flag ambiguity when upcoming is within 7 days so owner confirms
            return DateResolution(
                upcoming,
                wd_match.group(0).strip(),
                True,
                following,
                f"Resolved '{name.title()}' to {upcoming.isoformat()}; confirm if you meant next week ({following.isoformat()}).",
            )

    return DateResolution(None, raw, False, None, None)
