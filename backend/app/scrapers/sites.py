"""Free per-site readers (no LLM). Venues that share a website platform share a reader."""
import re
from datetime import date, timedelta
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ..config import show_day

MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
_MONTH_DAY = re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*(\d{1,2})(?:st|nd|rd|th)?(?:,?\s*(20\d\d))?", re.I)
_TIME = re.compile(r"\b(\d{1,2})(?::(\d\d))?\s*([ap])\.?m\b", re.I)
_SKIP = re.compile(r"\b(comedy|comedian|stand-?up|movie|film|screening|podcast|trivia|pinball|bingo|history (&|and )?\s*art tour|science pub|forest pub|karaoke competition|^updating$|"
                   r"viewing party|private event|cancell?ed|postponed)\b", re.I)
_ART = re.compile(r"\b(art (show|market|fair|walk|opening)|exhibit(ion)?|gallery)\b", re.I)


def infer_date(month: int, day: int, year: int | None = None) -> str | None:
    """Listings often omit the year: take the next time that month/day comes round."""
    today = show_day()
    for y in [year] if year else [today.year, today.year + 1]:
        try:
            found = date(y, month, day)
        except ValueError:
            continue
        if year or found >= today - timedelta(days=2):
            return found.isoformat()
    return None


def parse_date(text: str) -> str | None:
    m = _MONTH_DAY.search(text or "")
    return infer_date(MONTHS[m[1].lower()], int(m[2]), int(m[3]) if m[3] else None) if m else None


def parse_time(text: str) -> str | None:
    """Show time if labelled, otherwise the last time listed."""
    text = text or ""
    after_show = re.split(r"show\s*:", text, maxsplit=1, flags=re.I)
    found = _TIME.findall(after_show[-1]) or _TIME.findall(text)
    if not found:
        return None
    h, m, half = found[0] if len(after_show) > 1 else found[-1]
    if not 1 <= int(h) <= 12:
        return None
    return f"{int(h) % 12 + (12 if half.lower() == 'p' else 0):02d}:{m or '00'}"


def text_of(node, selector: str) -> str:
    hit = node.select_one(selector) if node else None
    return " ".join(hit.get_text(" ", strip=True).split()) if hit else ""


def event(venue, title, day, time=None, price=None, age=None, url=None) -> dict | None:
    if not title or not day or _SKIP.search(title):
        return None
    return {"venue": venue.name, "title": title[:300], "date": day, "time": time, "price": (price or None) and price[:80],
            "age_limit": (age or None) and age[:40], "event_type": "art" if _ART.search(title) else "music",
            "source_url": urljoin(venue.calendar_url, url) if url else venue.calendar_url}


def _href(node, selector):
    hit = node.select_one(selector) if node else None
    return hit.get("href") if hit else None


def held_elsewhere(venue_id, url):
    """Shared calendars list other rooms; etix links end in -portland-<venue>."""
    if "etix.com" not in (url or "") or "-portland-" not in url:
        return False
    return venue_id not in url.rsplit("-portland-", 1)[1]


def etix_cards(venue, soup):
    """Mississippi Studios, Revolution Hall, Aladdin Theater."""
    for n in soup.select(".event__item, .event-wrapper, .event.event--card-style, .event.event--list-style"):
        meta = n.select_one('meta[itemprop="startDate"]')
        clock = None
        if meta:  # "+00:00" on these pages is really Portland wall time
            day, clock = meta["content"][:10], meta["content"][11:16]
        else:
            day = parse_date(text_of(n, ".event-date--full") or text_of(n, "h5"))
        url = _href(n, "a.event-title-link, h2 a, h3 a, a.event-action")
        if held_elsewhere(venue.id, url):
            continue
        yield event(venue, text_of(n, ".event-title, h3[itemprop=name]"), day,
                    parse_time(text_of(n, ".event-doors-showtime")) or clock,
                    None, text_of(n, ".event-age-restriction"), url)


def polaris(venue, soup):
    for n in soup.select("div.event"):
        times = text_of(n, ".event__time--show") or text_of(n, ".event__time--doors")
        yield event(venue, text_of(n, ".event__title"), parse_date(text_of(n, ".event__date")),
                    parse_time(times.replace("Show", "").replace("Doors", "")), url=_href(n, "a.event__action"))


def rhp(venue, soup):
    """Hawthorne Theatre, Wonder Ballroom."""
    for n in soup.select(".rhpSingleEvent"):
        yield event(venue, text_of(n, "#eventTitle h2, #eventTitle"), parse_date(text_of(n, ".singleEventDate")),
                    parse_time(text_of(n, "[class*=rhp-event__time-text], [class*=rhp-event__doortext]")),
                    text_of(n, "[class*=rhp-event__cost-text]"), text_of(n, ".eventAgeRestriction"),
                    _href(n, "a#eventTitle"))


def ticketweb(venue, soup):
    """Dante's, Star Theater, The Jack London Revue."""
    for n in soup.select(".tw-section"):
        numbers = re.search(r"\b(\d{1,2})\.(\d{1,2})\b", text_of(n, ".tw-event-date"))
        day = infer_date(int(numbers[1]), int(numbers[2])) if numbers else parse_date(text_of(n, ".tw-event-date"))
        yield event(venue, text_of(n, ".tw-name a, .tw-name"), day,
                    parse_time(text_of(n, ".tw-event-time") or text_of(n, ".tw-event-door-time")),
                    text_of(n, ".tw-price"), text_of(n, ".tw-age-restriction"), _href(n, ".tw-name a"))


def holocene(venue, soup):
    for n in soup.select("article.crow"):
        url = _href(n, ".crow-title a") or ""
        full = re.search(r"/events/(\d{4}-\d\d-\d\d)", url)
        when = text_of(n, ".crow-when")
        age = re.search(r"\b(\d\d\+|all ages)", when, re.I)
        yield event(venue, text_of(n, ".crow-title"), full[1] if full else parse_date(text_of(n, ".crow-date")),
                    parse_time(when), text_of(n, ".crow-meta b"), age[1] if age else None, url)


def high_water_mark(venue, soup):
    for n in soup.select(".grid-item"):
        title = " – ".join(t for t in (text_of(n, ".event-headliner"), text_of(n, ".event-name")) if t)
        yield event(venue, title, parse_date(text_of(n, ".event-date")), url=_href(n, "a[href^=http]"))


def mcmenamins(venue, soup):
    for n in soup.select(".tm-panel-card.event"):
        headings = [h.get_text(" ", strip=True) for h in n.select("h3.uk-panel-title")]
        place = text_of(n, ".tm-card-title span")
        if len(headings) < 2 or (place and "mission" not in place.lower()):
            continue
        yield event(venue, headings[0], parse_date(headings[-1]), parse_time(text_of(n, ".uk-panel-time")),
                    age=text_of(n, ".uk-panel-ages"), url=_href(n, ".tm-panel-titlebg a"))


def crystal(venue, soup):
    for n in soup.select(".type-tribe_events"):
        day = parse_date(f"{text_of(n, 'time strong')} {text_of(n, 'time span')}")
        yield event(venue, text_of(n, ".display-in-title"), day, url=_href(n, ".wm-tour-schedule-wrap a"))


def black_water(venue, soup):
    for title in soup.select(".eventtitle"):
        when = title.find_next(class_="eventdate")
        yield event(venue, title.get_text(" ", strip=True).replace("*earlier*", "").strip(), parse_date(when.get_text(" ", strip=True)) if when else None)


READERS = {
    "mississippi-studios": etix_cards, "revolution-hall": etix_cards, "aladdin-theater": etix_cards,
    "polaris-hall": polaris, "hawthorne-theatre": rhp, "wonder-ballroom": rhp,
    "dantes": ticketweb, "star-theater": ticketweb, "jack-london-revue": ticketweb,
    "holocene": holocene, "high-water-mark": high_water_mark, "mission-theater": mcmenamins,
    "crystal-ballroom": crystal, "blackwater-bar": black_water,
}
PAGED = {"jack-london-revue", "crystal-ballroom"}  # listings continue on /page/2/, /page/3/ ...


def read(venue, html: str) -> list[dict]:
    found = READERS[venue.id](venue, BeautifulSoup(html, "html.parser"))
    return [e for e in found if e]


def next_pages(venue, html: str, limit: int = 5) -> list[str]:
    if venue.id not in PAGED:
        return []
    numbers = [int(n) for n in re.findall(r"/page/(\d+)/", html)]
    return [urljoin(venue.calendar_url, f"/page/{n}/") for n in range(2, min(max(numbers, default=1), limit) + 1)]
