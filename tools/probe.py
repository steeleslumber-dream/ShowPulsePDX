"""Diagnostic: where do prices and genres live?"""
import sys, json, re, time, collections
sys.path.insert(0, "backend")
import httpx
from bs4 import BeautifulSoup
from app.scrapers.base import fetch

events = json.load(open("data/events.json"))["events"]
by = collections.defaultdict(list)
for e in events:
    by[e["venue_id"]].append(e)
for v, rows in by.items():
    for e in rows[1:3]:
        try:
            html = fetch(e["source_url"])
            s = BeautifulSoup(html, "html.parser")
            ld = [t.get_text()[:500] for t in s.select('script[type="application/ld+json"]') if "offers" in t.get_text()]
            for t in s(["script", "style"]): t.decompose()
            text = s.get_text(" ", strip=True)
            money = [text[max(0, m.start()-50):m.end()+30] for m in re.finditer(r"\$\s?\d+|\bFree\b|no cover", text, re.I)][:3]
            genre = [str(n)[:150] for n in s.select("[class*=genre], [class*=Genre]")][:2]
            print(f"PAGE {v} {e['source_url'][:90]}\n  ld={ld[:1]}\n  money={money}\n  genre={genre}")
        except Exception as ex:
            print(f"PAGE {v} ERR {type(ex).__name__} {str(ex)[:120]}")

ua = {"User-Agent": "PDXShowPulse/1.0 (https://github.com/steeleslumber-dream/ShowPulsePDX)"}
for name in ["The Macks", "Swirlies", "Tezeta Band", "Anna von Hausswolff", "Youth Fountain"]:
    for url, params in [("https://musicbrainz.org/ws/2/artist", {"query": f'artist:"{name}"', "fmt": "json", "limit": 2}),
                        ("https://itunes.apple.com/search", {"term": name, "entity": "musicArtist", "limit": 2})]:
        try:
            r = httpx.get(url, params=params, headers=ua, timeout=20)
            print("API", name, url.split("/")[2], r.status_code, r.text.strip()[:400].replace("\n", " "))
        except Exception as ex:
            print("API", name, type(ex).__name__)
        time.sleep(1.2)
