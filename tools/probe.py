"""Diagnostic: how is each venue calendar built? Uses the scraper's own fetch (robots.txt respected)."""
import collections, json, re, sys
from urllib.parse import urljoin, urlsplit
sys.path.insert(0, "backend")
from bs4 import BeautifulSoup
from app.scrapers.base import fetch, _walk
from app.venues import VENUES

DATE = re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? \d{1,2}\b")
for v in VENUES:
    if v.id in ("the-get-down", "twilight-cafe"):
        continue
    for render in (False, True):
        print(f"\n===== {v.id} render={render} {v.calendar_url}")
        try:
            html = fetch(v.calendar_url, render)
            s = BeautifulSoup(html, "html.parser")
            types = collections.Counter()
            for t in s.find_all("script", type="application/ld+json"):
                try:
                    types.update(str(n.get("@type")) for n in _walk(json.loads(t.string or "null")) if n.get("@type"))
                except json.JSONDecodeError:
                    types["BAD_JSON"] += 1
            print("len", len(html), "title", s.title.get_text().strip()[:80] if s.title else None, "ld", dict(types))
            links = [urljoin(v.calendar_url, a["href"]) for a in s.find_all("a", href=True)]
            print("hosts", collections.Counter(urlsplit(l).netloc for l in links).most_common(8))
            print("pages", sorted({l for l in links if re.search(r"event|calendar|show", l, re.I)})[:12])
            for t in s(["script", "style", "svg"]):
                t.decompose()
            classes = collections.Counter(c for el in s.find_all(class_=True) for c in el["class"]
                                          if re.search(r"event|show|date|title|listing", c, re.I))
            print("classes", classes.most_common(20))
            hit = s.find(string=DATE)
            if hit:
                node = hit.parent
                while node.parent and len(str(node.parent)) < 2500:
                    node = node.parent
                print("sample", re.sub(r"\s+", " ", str(node))[:2500])
                break
        except Exception as e:
            print("ERR", type(e).__name__, str(e)[:200])
