"""Diagnostic: Black Water's bar site and calendar pagination (robots.txt respected)."""
import re, sys
from urllib.parse import urljoin
sys.path.insert(0, "backend")
from bs4 import BeautifulSoup
from app.scrapers.base import fetch
from app.venues import VENUES_BY_ID

def soup(u, render=False):
    s = BeautifulSoup(fetch(u, render), "html.parser")
    return s

for render in (False, True):
    print(f"\n===== black water bar render={render}")
    try:
        s = soup("https://bar.blackwaterpdx.com/", render)
        print("links", sorted({a["href"] for a in s.find_all("a", href=True)})[:30])
        print("embeds", [t.get("src") for t in s.select("iframe")])
        for t in s(["script", "style", "svg"]): t.decompose()
        print("text", s.get_text(" | ", strip=True)[:2500])
        classes = {c for e in s.find_all(class_=True) for c in e["class"] if re.search("event|show|calendar", c, re.I)}
        print("classes", sorted(classes)[:30])
    except Exception as e:
        print("ERR", type(e).__name__, str(e)[:200])

for vid in ["hawthorne-theatre","wonder-ballroom","dantes","star-theater","jack-london-revue","mission-theater",
            "crystal-ballroom","aladdin-theater","mississippi-studios","high-water-mark"]:
    v = VENUES_BY_ID[vid]
    print(f"\n===== {vid}")
    try:
        s = soup(v.calendar_url)
        links = sorted({urljoin(v.calendar_url, a["href"]) for a in s.find_all("a", href=True)
                        if re.search(r"/page/|[?&](page|paged|twpage)=|calendar|/events/?$|/shows/?$|load", a["href"], re.I)})
        print("more", links[:12])
        print("pager", [re.sub(r"\s+"," ",str(n))[:400] for n in s.select("[class*=pagination], [class*=pager], [class*=load-more]")][:2])
        if vid == "high-water-mark":
            print("BLOCK", re.sub(r"\s+"," ",str(s.select_one(".grid-item")))[:1500])
        if vid in ("dantes","star-theater","jack-london-revue"):
            print("fields", sorted({c for e in s.select(".tw-section [class]") for c in e["class"] if c.startswith("tw")}))
    except Exception as e:
        print("ERR", type(e).__name__, str(e)[:200])
