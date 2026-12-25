"""GitHub Pages mode: refresh data/events.json (no server, no database to keep).

    python export.py          scrape all venues
    python export.py --post   add one social post, read from POST_* environment variables
"""
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.config import show_day
from app.db import FIELDS, SQLiteRepo
from app.enrich import enrich
from app.llm import parse_social_post
from app.models import SocialPost
from app.pipeline import ingest
from app.scrapers.base import scrape
from app.venues import VENUES

DATA = Path(__file__).resolve().parent.parent / "data" / "events.json"


def load(repo, path: Path):
    cutoff = (show_day() - timedelta(days=1)).isoformat()
    for row in json.loads(path.read_text())["events"]:
        if row["date"] >= cutoff:  # past shows drop out here
            repo.upsert({f: row[f] for f in FIELDS}, lambda old, new: new)


def save(repo, path: Path):
    events = repo.query((show_day() - timedelta(days=1)).isoformat(), None, [], [])
    for e in events:
        e.pop("id", None), e.pop("updated_at", None)
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    path.write_text(json.dumps({"updated_at": stamp, "events": events}, indent=1, ensure_ascii=False) + "\n")


def refresh_venue(repo, venue_id: str, found: list[dict]) -> str:
    """Merge a scrape. Website shows that vanished (cancelled) are removed, but only inside the
    date range the new page covers, so a short or partial page doesn't wipe later shows."""
    with tempfile.TemporaryDirectory() as tmp:
        trial = SQLiteRepo(f"{tmp}/trial.db")
        ingest(trial, found, "website")
        fresh = [r for r in trial.query("0000", None, [venue_id], [])]
    if not fresh:
        return "nothing usable; kept previous shows"
    keys = {r["dedup_key"] for r in fresh}
    first, last = min(r["date"] for r in fresh), max(r["date"] for r in fresh)
    stale = [r["id"] for r in repo.query(first, last, [venue_id], [])
             if r["source"] == "website" and r["dedup_key"] not in keys]
    with repo._conn() as c:
        c.executemany("delete from events where id=?", [(i,) for i in stale])
    result = ingest(repo, found, "website")
    return f"{result['created']} new, {result['updated']} updated, {len(stale)} removed, {len(result['rejected'])} rejected"


def scrape_all(repo) -> list[str]:
    use_llm = bool(os.getenv("ANTHROPIC_API_KEY"))
    report = []
    for venue in VENUES:
        try:
            found = scrape(venue, use_llm=use_llm)
            if not found:  # JavaScript-built calendar: try again in a real browser
                found = scrape(venue, render=True, use_llm=use_llm)
            report.append(f"{venue.name}: {refresh_venue(repo, venue.id, found)}")
        except Exception as exc:  # one broken site must not stop the rest
            report.append(f"{venue.name}: FAILED {type(exc).__name__}: {exc}"[:300])
    return report


def add_post(repo) -> list[str]:
    image = os.getenv("POST_IMAGE_URL", "").strip()
    post = SocialPost(caption=os.getenv("POST_CAPTION", ""), source_url=os.getenv("POST_URL", ""),
                      account=os.getenv("POST_ACCOUNT") or None, image_urls=[image] if image else [])
    data = post.model_dump(mode="json")
    found = parse_social_post(data["caption"], data["image_urls"], data["source_url"], account=data["account"])
    result = ingest(repo, found, "social")
    if not result["created"] + result["updated"]:
        sys.exit(f"No show added. Parsed {len(found)}; rejected: {result['rejected']}")
    return [str(result)]


def main():
    with tempfile.TemporaryDirectory() as tmp:
        repo = SQLiteRepo(f"{tmp}/events.db")
        load(repo, DATA)
        report = add_post(repo) if "--post" in sys.argv else scrape_all(repo)
        save(repo, DATA)
    report += enrich(DATA.parent)
    print("\n".join(report))
    if summary := os.getenv("GITHUB_STEP_SUMMARY"):
        with open(summary, "a") as f:
            f.write("\n".join(f"- {line}" for line in report) + "\n")


if __name__ == "__main__":
    main()
