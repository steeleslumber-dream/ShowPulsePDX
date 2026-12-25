"""Diagnostic: do the venues' own show pages list prices? Honors robots.txt."""
import sys, re, time
from urllib.parse import urljoin, urlsplit
sys.path.insert(0, "backend")
from bs4 import BeautifulSoup
from app.scrapers.base import fetch
from app.venues import VENUES_BY_ID

for v in ("mississippi-studios", "polaris-hall", "revolution-hall", "aladdin-theater"):
    url = VENUES_BY_ID[v].calendar_url
    try:
        s = BeautifulSoup(fetch(url), "html.parser")
    except Exception as ex:
        print(f"PAGE {v} calendar ERR {type(ex).__name__} {str(ex)[:150]}"); continue
    cards = s.select(".event__item, .event-wrapper, .event.event--card-style, .event.event--list-style, div.event")
    own = []
    for c in cards:
        for a in c.find_all("a", href=True):
            link = urljoin(url, a["href"])
            if urlsplit(link).netloc == urlsplit(url).netloc and link.rstrip("/") != url.rstrip("/") and link not in own:
                own.append(link)
    print(f"PAGE {v} calendar={url} cards={len(cards)} own_links={len(own)} $onCalendar={len(re.findall(chr(92)+'$'+chr(92)+'d', s.get_text()))}")
    for link in own[2:5]:
        try:
            p = BeautifulSoup(fetch(link), "html.parser")
            ld = [t.get_text() for t in p.select('script[type="application/ld+json"]') if "offers" in t.get_text()]
            for t in p(["script", "style"]): t.decompose()
            text = p.get_text(" ", strip=True)
            money = [text[max(0, m.start()-90):m.end()+50] for m in re.finditer(r"\$\s?\d+", text)][:4]
            print(f"PAGE {v} {link}\n  money={money}\n  ld={[x[:300] for x in ld[:1]]}")
        except Exception as ex:
            print(f"PAGE {v} {link} ERR {type(ex).__name__} {str(ex)[:150]}")
        time.sleep(1)
