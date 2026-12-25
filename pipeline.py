"""validate -> resolve venue -> dedup/merge -> store. Every source goes through here."""
from datetime import timedelta

from pydantic import ValidationError

from .config import show_day
from .dedup import dedup_key, merge
from .models import EventIn
from .venues import resolve_venue

_NOT_SHOWS = ("closed", "private event", "venue closed", "closed for private event")


def ingest(repo, raw_events: list[dict], source: str, is_demo: bool = False) -> dict:
    result = {"created": 0, "updated": 0, "rejected": []}
    today = show_day()
    for index, raw in enumerate(raw_events):
        try:
            event = EventIn.model_validate(raw)
            venue = resolve_venue(event.venue)
            if not venue:
                raise ValueError(f"unknown venue: {event.venue!r}")
            if event.title.strip().lower() in _NOT_SHOWS:
                raise ValueError("not a show (closure/private event)")
            if not today - timedelta(days=1) <= event.date <= today + timedelta(days=550):
                raise ValueError(f"date out of range: {event.date}")
        except (ValidationError, ValueError) as exc:
            result["rejected"].append({"index": index, "reason": str(exc)[:300]})
            continue
        day = event.date.isoformat()
        record = {
            **event.model_dump(exclude={"venue", "date"}),
            "title": event.title.strip(), "venue_id": venue.id, "date": day, "source": source,
            "source_urls": [event.source_url] if event.source_url else [],
            "dedup_key": dedup_key(venue.id, day, event.title), "is_demo": is_demo,
        }
        result[repo.upsert(record, merge)] += 1
    return result
