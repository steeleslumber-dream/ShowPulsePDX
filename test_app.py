import json
from datetime import date, datetime, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import main
from app.config import PACIFIC, show_day
from app.db import SQLiteRepo
from app.dedup import normalize_title
from app.llm import parse_social_post
from app.pipeline import ingest
from app.scrapers.base import parse_jsonld
from app.venues import VENUES, resolve_venue

SOON = (show_day() + timedelta(days=3)).isoformat()
AUTH = {"Authorization": "Bearer t0ken"}


def event(**over):
    return {"venue": "Holocene", "title": "Night Heron", "date": SOON, "event_type": "music", **over}


@pytest.fixture
def repo(tmp_path):
    return SQLiteRepo(str(tmp_path / "t.db"))


@pytest.fixture
def client(repo, monkeypatch):
    monkeypatch.setenv("INGEST_TOKEN", "t0ken")
    main.app.dependency_overrides[main.repo] = lambda: repo
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()


def test_all_venues_and_aliases():
    assert len(VENUES) == 16
    assert resolve_venue("black water bar").id == "blackwater-bar"
    assert resolve_venue("Dantes").id == "dantes"
    assert resolve_venue("Moda Center") is None


@pytest.mark.parametrize("variant", [
    "NIGHT HERON", "Night Heron w/ Special Guests", "Night Heron (21+)", "SOLD OUT: Night Heron",
    "Monqui Presents: Night Heron", "Night Heron with OGRE and friends"])
def test_title_variants_match(variant):
    assert normalize_title(variant) == normalize_title("Night Heron")


def test_distinct_titles_stay_distinct():
    assert normalize_title("Night Heron") != normalize_title("Night Herons Tribute")
    assert normalize_title("東京") != normalize_title("大阪")


def test_dedup_merges_and_website_wins(repo):
    ingest(repo, [event(price="$15", source_url="https://venue.example/a")], "website")
    result = ingest(repo, [event(title="night heron!", price="$99", time="20:00",
                                 source_url="https://instagram.com/p/x")], "social")
    assert result["updated"] == 1
    [row] = repo.query(SOON, SOON, [], [])
    assert (row["price"], row["time"], row["source"]) == ("$15", "20:00", "website")
    assert len(row["source_urls"]) == 2


def test_bad_rows_do_not_sink_batch(repo):
    result = ingest(repo, [event(), event(venue="Nowhere"), event(date="2001-01-01"),
                           event(title="CLOSED"), event(source_url="javascript:alert(1)")], "website")
    assert result["created"] == 1 and len(result["rejected"]) == 4


def test_tonight_weekend_windows():
    thursday, saturday = date(2026, 12, 24), date(2026, 12, 26)
    assert main.date_window("weekend", thursday) == (date(2026, 12, 25), date(2026, 12, 27))
    assert main.date_window("weekend", saturday) == (saturday, date(2026, 12, 27))
    assert show_day(datetime(2026, 12, 25, 1, 30, tzinfo=PACIFIC)) == thursday


def test_api_filters_and_auth(client):
    assert client.post("/api/ingest/events", json={"events": [event()]}).status_code == 401
    batch = {"events": [event(), event(venue="Dante's", title="Zine Fair", event_type="art")]}
    assert client.post("/api/ingest/events", json=batch, headers=AUTH).json()["created"] == 2
    assert len(client.get("/api/events").json()["events"]) == 2
    assert [e["title"] for e in client.get("/api/events?type=art").json()["events"]] == ["Zine Fair"]
    assert [e["venue"] for e in client.get("/api/events?venue=holocene").json()["events"]] == ["Holocene"]
    assert client.get("/api/events?when=tonight").json()["events"] == []


class FakeClaude:
    def __init__(self, events, stop="end_turn"):
        self.messages = self
        self.reply, self.stop = events, stop

    def create(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(stop_reason=self.stop, content=[
            SimpleNamespace(type="text", text=json.dumps({"events": self.reply}))])


def test_parser_sends_images_and_sets_source_url():
    fake = FakeClaude([event(time=None, price=None, age_limit=None)])
    [out] = parse_social_post("Fri show!", ["https://cdn.example/f.jpg", "http://bad"],
                              "https://instagram.com/p/1", account="holocenepdx", client=fake)
    assert out["source_url"] == "https://instagram.com/p/1"
    content = fake.kwargs["messages"][0]["content"]
    assert [c["type"] for c in content] == ["image", "text"]
    with pytest.raises(RuntimeError):
        parse_social_post("x", [], "https://a.example", client=FakeClaude([], "refusal"))


def test_webhook_end_to_end_is_idempotent(client, monkeypatch):
    calls = []
    def fake(text, images, url, **kw):
        calls.append(url)
        return [event(source_url=url)]
    monkeypatch.setattr(main, "parse_social_post", fake)
    post = {"caption": "Night Heron!", "source_url": "https://instagram.com/p/abc"}
    assert client.post("/api/webhooks/social", json=post, headers=AUTH).json()["status"] == "queued"
    assert client.post("/api/webhooks/social", json=post, headers=AUTH).json()["status"] == "duplicate"
    assert len(calls) == 1 and len(client.get("/api/events").json()["events"]) == 1


def test_webhook_records_failure_and_allows_retry(client, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("api down")
    monkeypatch.setattr(main, "parse_social_post", boom)
    post = {"caption": "x", "source_url": "https://instagram.com/p/f"}
    client.post("/api/webhooks/social", json=post, headers=AUTH)
    status = client.get("/api/posts/status", params={"source_url": post["source_url"]}, headers=AUTH).json()
    assert status["status"] == "failed"
    assert client.post("/api/webhooks/social", json=post, headers=AUTH).json()["status"] == "queued"


def test_jsonld_scraper_converts_utc_to_portland():
    ld = [{"@type": "MusicEvent", "name": "Late &amp; Loud", "startDate": "2027-01-03T05:00:00Z",
           "offers": [{"price": "13.15"}, {"price": 19}], "url": "/e/1"},
          {"@type": "ComedyEvent", "name": "Jokes", "startDate": "2027-01-03"}]
    [out] = parse_jsonld(resolve_venue("Holocene"), f'<script type="application/ld+json">{json.dumps(ld)}</script>')
    assert (out["title"], out["date"], out["time"], out["price"]) == ("Late & Loud", "2027-01-02", "21:00", "$13.15–$19")
    assert out["source_url"] == "https://www.holocene.org/e/1"


def test_pages_export_keeps_data_and_drops_cancelled(tmp_path, repo):
    import export
    later = (show_day() + timedelta(days=40)).isoformat()
    ingest(repo, [event(), event(title="Cancelled Band"), event(title="Far Future", date=later)], "website")
    ingest(repo, [event(title="Flyer Only")], "social")
    export.refresh_venue(repo, "holocene", [event()])
    path = tmp_path / "events.json"
    export.save(repo, path)
    fresh = SQLiteRepo(str(tmp_path / "b.db"))
    export.load(fresh, path)
    titles = {r["title"] for r in fresh.query(show_day().isoformat(), None, [], [])}
    assert titles == {"Night Heron", "Far Future", "Flyer Only"}
    assert "nothing usable" in export.refresh_venue(fresh, "holocene", [])
