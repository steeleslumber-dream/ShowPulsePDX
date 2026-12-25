"""Diagnostic: do the venues' own show pages list prices? Honors robots.txt."""
import sys, re, time, collections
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
    hosts = collections.Counter(urlsplit(urljoin(url, a["href"])).netloc for c in cards for a in c.find_all("a", href=True))
    pages = sorted({urljoin(url, a["href"]) for a in s.find_all("a", href=True)
                    if re.search(r"/(events?|shows?|tm-event|e)/[^/#?]+", a["href"]) and "etix.com" not in a["href"]})
    print(f"PAGE {v} link_hosts={dict(hosts)} venue_show_pages={len(pages)} {pages[:4]}")
