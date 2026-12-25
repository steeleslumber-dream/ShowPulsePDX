import hmac
import logging
from datetime import timedelta
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Query
from fastapi.staticfiles import StaticFiles

from .config import get_settings, show_day
from .db import get_repo
from .llm import parse_social_post
from .models import IngestBatch, SocialPost
from .pipeline import ingest
from .venues import VENUES, VENUES_BY_ID

log = logging.getLogger("showpulse")
app = FastAPI(title="PDX Show Pulse")


@lru_cache
def repo():
    return get_repo(get_settings())


def require_token(authorization: str = Header(default="")):
    token = get_settings().ingest_token
    if not token:
        raise HTTPException(503, "INGEST_TOKEN is not configured; writes are disabled")
    if not hmac.compare_digest(authorization.encode(), f"Bearer {token}".encode()):
        raise HTTPException(401, "bad token")


def date_window(when: str, today):
    """weekend = Friday to Sunday of this week, never including past days."""
    if when == "tonight":
        return today, today
    if when == "weekend":
        sunday = today + timedelta(days=6 - today.weekday())
        return max(today, sunday - timedelta(days=2)), sunday
    return today, None


@app.get("/api/venues")
def venues():
    return [{"id": v.id, "name": v.name} for v in VENUES]


@app.get("/api/events")
def events(when: Literal["tonight", "weekend", "all"] = "all",
           venue: list[str] = Query(default=[]),
           type: list[Literal["music", "art"]] = Query(default=[]),
           r=Depends(repo)):
    today = show_day()
    start, end = date_window(when, today)
    rows = r.query(start.isoformat(), end.isoformat() if end else None, venue, type)
    for row in rows:
        row["venue"] = VENUES_BY_ID[row["venue_id"]].name
        row.pop("dedup_key", None)
    return {"today": today.isoformat(), "events": rows}


@app.post("/api/ingest/events", dependencies=[Depends(require_token)])
def ingest_events(batch: IngestBatch, r=Depends(repo)):
    return ingest(r, batch.events, batch.source)


def process_post(r, post: dict):
    url = post["source_url"]
    try:
        found = parse_social_post(post["caption"], post["image_urls"], url,
                                  posted_at=post["posted_at"], account=post["account"])
        result = ingest(r, found, "social")
        status = "ingested" if result["created"] + result["updated"] else "skipped"
        r.save_post(url, post, status, str(result))
    except Exception as exc:  # recorded so the sender can retry
        log.exception("parsing failed for %s", url)
        r.save_post(url, post, "failed", type(exc).__name__ + ": " + str(exc)[:300])


@app.post("/api/webhooks/social", status_code=202, dependencies=[Depends(require_token)])
def social_webhook(post: SocialPost, background: BackgroundTasks, r=Depends(repo)):
    payload = post.model_dump(mode="json")
    url = payload["source_url"]
    previous = r.get_post(url)
    # Forwarders retry; don't pay to parse the same post twice. Failed or edited posts do get reprocessed.
    if previous and previous["status"] != "failed" and previous["payload"]["caption"] == post.caption:
        return {"status": "duplicate", "previous": previous["status"]}
    r.save_post(url, payload, "queued")
    background.add_task(process_post, r, payload)
    return {"status": "queued"}


@app.get("/api/posts/status", dependencies=[Depends(require_token)])
def post_status(source_url: str, r=Depends(repo)):
    found = r.get_post(source_url)
    if not found:
        raise HTTPException(404, "unknown post")
    return {"status": found["status"], "detail": found["detail"]}


_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _dist.is_dir():
    app.mount("/", StaticFiles(directory=_dist, html=True), name="web")
