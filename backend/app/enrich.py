"""Free extras added after scraping: ticket prices from show pages, genres and band links.

Writes prices into data/events.json and genres/links into data/artists.json (keyed by dedup_key).
Lookups are cached, so a daily run only fetches what's new.
"""
import json
import re
import time
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

from .scrapers.base import USER_AGENT, _price, _walk, fetch

# Venues whose show pages publish a price. Etix pages (Mississippi, Polaris, Revolution, Aladdin) don't.
PRICE_PAGES = {"jack-london-revue", "dantes", "star-theater", "hawthorne-theatre", "mission-theater",
               "crystal-ballroom", "wonder-ballroom"}
_MONEY = r"\$\d+(?:\.\d\d)?"
_RANGE = rf"{_MONEY}(?:\s*(?:-|–|to|/)\s*{_MONEY})?"


def page_price(venue_id: str, html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    price = None
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            nodes = list(_walk(json.loads(tag.string or "", strict=False)))
        except json.JSONDecodeError:
            continue
        price = price or _price([n["offers"] for n in nodes if "offers" in n])
    if price == "Free":  # Hawthorne publishes a 0 placeholder, not a real price
        price = None
    for tag in soup(["script", "style"]):
        tag.decompose()
    text = soup.get_text(" ", strip=True)
    movie = False
    if venue_id in ("mission-theater", "crystal-ballroom"):
        cut = re.search(r"Share this|Add To Calendar|facility charge", text)
        text = text[:cut.start()] if cut else ""  # fees and menus come after the event details
        movie = bool(re.search(r"\d\s*[ap]m (?:movie|screening)\b", text, re.I))
        found = re.search(_RANGE, text)
    else:
        found = re.search(rf"({_RANGE})\s+(?:Buy Tickets|About )", text)
    if not price and found:
        price = re.sub(r"\s*(?:-|to|/)\s*", "–", found.group(found.lastindex or 0))
    return {"price": price, "movie": movie}


# --- genres -----------------------------------------------------------------------------------------

_KEYWORDS = [  # checked first: these titles describe a night, not a band
    ("Karaoke", r"karaoke"),
    ("Open Mic", r"open mic"),
    ("Burlesque & Drag", r"burlesque|burly|drag|cabaret"),
    ("Tribute & Covers", r"tribute|covers?\b|experience\b"),
    ("Dance / DJ", r"\bdj\b|\bdjs\b|dance|\brave\b|disco(~| party| night| spa)|emo nite|club night|party|\bball\b"),
    ("Jazz & Blues", r"\bjazz\b|\bblues\b"),
    ("Metal", r"\bmetal\b"),
    ("Punk", r"\bpunk\b"),
    ("Hip-Hop & R&B", r"hip.?hop|r&b"),
    ("Folk & Country", r"\bfolk\b|country|bluegrass|americana"),
]
_APPLE = [
    ("Metal", r"metal"), ("Punk", r"punk"), ("Hip-Hop & R&B", r"hip|rap|r&b|soul|funk"),
    ("Electronic", r"electronic|dance|house|techno"), ("Jazz & Blues", r"jazz|blues"),
    ("Folk & Country", r"country|folk|americana|bluegrass|songwriter"), ("Indie & Alternative", r"alternative|indie"),
    ("Pop", r"pop"), ("Rock", r"rock"), ("World & Latin", r"world|latin|latino|reggae|afro"),
    ("Classical", r"classical"),
]


def keyword_genre(title: str) -> str | None:
    return next((g for g, rx in _KEYWORDS if re.search(rx, title, re.I)), None)


def apple_genre(name: str) -> str | None:
    return next((g for g, rx in _APPLE if re.search(rx, name, re.I)), None)


def headliner(title: str) -> str | None:
    """Best guess at the band name in a listing title; None when it's clearly not one."""
    t = re.sub(r"^\s*(sold out|low tickets|rescheduled|just announced)\s*[:!–-]*\s*", "", title, flags=re.I)
    t = re.sub(r"^.{2,40}?\bpresents?\b\s*:?\s+", "", t, flags=re.I)
    t = re.split(r"\s+(?:w/|with\b|feat\.?|ft\.|featuring\b|\+|//|\||–|—|-)\s*|\s*[:(\[,]", t, maxsplit=1, flags=re.I)[0]
    t = t.strip(" .!*\"'")
    if not t or len(t) > 45 or re.search(
            r"karaoke|open mic|\bnight\b|party|\bdj\b|disco(~| party| night)|dance (party|night)|\brave\b|happy hour|burlesque|tribute|festival|\bfest\b|\bnye\b|new year|trivia", t, re.I):
        return None
    return t


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", re.sub(r"^the\s+", "", s.replace("&", "and")))


def lookup_artist(client, name: str) -> dict:
    """Apple's free search API. Only an exact name match counts, to avoid linking the wrong band."""
    r = client.get("https://itunes.apple.com/search",
                   params={"term": name, "entity": "musicArtist", "limit": 5, "country": "US"})
    r.raise_for_status()
    for hit in r.json()["results"]:
        if _norm(hit.get("artistName", "")) == _norm(name) and _norm(name):
            return {"genre": apple_genre(hit.get("primaryGenreName", "")),
                    "apple": hit.get("artistLinkUrl", "").split("?")[0] or None}
    return {"genre": None, "apple": None}


# --- run --------------------------------------------------------------------------------------------

def _read(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def _write(path: Path, data):
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False, sort_keys=True) + "\n")


def enrich(data_dir: Path, max_pages: int = 500, max_artists: int = 600, pause: float = 3.2) -> list[str]:
    events_path, cache_path = data_dir / "events.json", data_dir / "cache.json"
    data = json.loads(events_path.read_text())
    cache = {"pages": {}, "artists": {}, **_read(cache_path)}
    pages, artists = cache["pages"], cache["artists"]
    retry_before = (date.today() - timedelta(days=7)).isoformat()

    fetched = 0
    for e in data["events"]:
        url = e.get("source_url")
        if not url or e["venue_id"] not in PRICE_PAGES:
            continue
        seen = pages.get(url)
        stale = not seen or (not seen.get("price") and seen["checked"] < retry_before)
        if stale and not e.get("price") and fetched < max_pages:
            fetched += 1
            try:
                pages[url] = {**page_price(e["venue_id"], fetch(url)), "checked": date.today().isoformat()}
            except Exception as exc:  # one bad page must not stop the rest
                pages[url] = {"price": None, "movie": False, "checked": date.today().isoformat()}
                print(f"price page failed: {url}: {type(exc).__name__}")
            time.sleep(0.5)
    data["events"] = [e for e in data["events"] if not pages.get(e.get("source_url"), {}).get("movie")]
    for e in data["events"]:
        e["price"] = e.get("price") or pages.get(e.get("source_url"), {}).get("price")

    looked, blocked, extras = 0, False, {}
    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=20) as client:
        for e in sorted(data["events"], key=lambda e: e["date"]):  # soonest shows first
            if e["event_type"] != "music":
                continue
            night = keyword_genre(e["title"]) in ("Dance / DJ", "Karaoke", "Open Mic", "Burlesque & Drag")
            name = None if night else headliner(e["title"])
            key = _norm(name) if name else ""
            if key and key not in artists and not blocked and looked < max_artists:
                looked += 1
                try:
                    artists[key] = lookup_artist(client, name)
                except Exception as exc:  # rate limited: carry on tomorrow
                    blocked = True
                    print(f"artist lookup stopped: {type(exc).__name__}: {exc}"[:200])
                if looked % 50 == 0:
                    _write(cache_path, cache)
                time.sleep(pause)
            hit = artists.get(key, {})
            extras[e["dedup_key"]] = {"artist": name, "apple": hit.get("apple"),
                                      "genre": keyword_genre(e["title"]) or hit.get("genre")}

    # When each show was first seen, for "Just added". The very first run is the baseline, not "new".
    first_run = "seen" not in cache
    seen_at = cache.setdefault("seen", {})
    now = "" if first_run else datetime.now(timezone.utc).isoformat(timespec="seconds")
    for e in data["events"]:
        added = seen_at.setdefault(e["dedup_key"], now)
        extras.setdefault(e["dedup_key"], {})["added"] = added

    events_path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    _write(cache_path, cache)
    _write(data_dir / "artists.json", extras)
    total = len(data["events"])
    return [f"Prices: {sum(bool(e['price']) for e in data['events'])} of {total} shows ({fetched} pages read)",
            f"Genres: {sum(bool(x.get('genre')) for x in extras.values())} of {total}; "
            f"Apple Music links: {sum(bool(x.get('apple')) for x in extras.values())} ({looked} bands looked up)"]
