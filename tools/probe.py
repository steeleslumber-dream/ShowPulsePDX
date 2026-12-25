"""Diagnostic: print sample listings per venue (robots.txt respected)."""
import re, sys
sys.path.insert(0, "backend")
from bs4 import BeautifulSoup
from app.scrapers.base import fetch
from app.venues import VENUES_BY_ID

SEL = {"mississippi-studios": ".event__item", "polaris-hall": ".events__grid-event, .event",
       "revolution-hall": ".event-wrapper", "aladdin-theater": ".event",
       "hawthorne-theatre": ".eventWrapper", "wonder-ballroom": ".eventWrapper, .rhpSingleEvent",
       "dantes": ".tw-section, .tw-plugin-upcoming-event-list > *", "star-theater": ".tw-section",
       "jack-london-revue": ".tw-section", "holocene": "[class*=crow]", "high-water-mark": "[class*=event-header]",
       "mission-theater": ".event, .tm-card-title", "crystal-ballroom": ".type-tribe_events", "blackwater-bar": "iframe, script[src], main"}

for vid, sel in SEL.items():
    v = VENUES_BY_ID[vid]
    print(f"\n===== {vid}")
    try:
        s = BeautifulSoup(fetch(v.calendar_url), "html.parser")
        if vid == "blackwater-bar":
            print("links", sorted({a["href"] for a in s.find_all("a", href=True)})[:40])
            print("embeds", [t.get("src") for t in s.select("iframe, script[src]")])
            for t in s(["script", "style", "svg"]):
                t.decompose()
            print("text", s.get_text(" ", strip=True)[:1500])
            continue
        nodes = s.select(sel)
        if not nodes:  # walk up from a known title/date class
            hit = s.select_one(".tw-event-time, .crow-date, .event-date, .eventWrapper, .tm-card-title")
            for _ in range(4):
                hit = hit.parent if hit and hit.parent else hit
            nodes = [hit] if hit else []
        print("count", len(nodes))
        for n in nodes[:2]:
            for t in n(["svg", "script", "style", "img", "picture"]):
                t.decompose()
            html = re.sub(r"\s+", " ", str(n))
            html = re.sub(r' (style|srcset|data-[\w-]+|aria-[\w-]+|sizes)="[^"]*"', "", html)
            print("NODE", html[:2600])
        for sel2 in (".tw-event-date", ".crow-date", ".event-date"):
            hit = s.select_one(sel2)
            if hit and vid in ("dantes", "star-theater", "jack-london-revue", "holocene", "high-water-mark"):
                for _ in range(3):
                    hit = hit.parent
                print("BLOCK", re.sub(r"\s+", " ", str(hit))[:2600])
                break
    except Exception as e:
        print("ERR", type(e).__name__, str(e)[:200])
