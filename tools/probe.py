import sys, collections, re
sys.path.insert(0, "backend")
from bs4 import BeautifulSoup
from app.scrapers.base import fetch, scrape
from app.venues import VENUES_BY_ID
v = VENUES_BY_ID["mission-theater"]
c = collections.Counter(e["title"] for e in scrape(v, use_llm=False))
for t, n in c.most_common():
    print("T", n, t[:90])
cards = BeautifulSoup(fetch(v.calendar_url), "html.parser").select(".tm-panel-card.event")
for card in cards[:40:6]:
    print("LINKS", [a.get("href","")[:100] for a in card.find_all("a")][-2:], "|", card.get_text(" ", strip=True)[:200])
