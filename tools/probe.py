"""Diagnostic: does an Etix ticket page show a price in a full browser? Honors robots.txt."""
import sys, json, re, time
sys.path.insert(0, "backend")
from bs4 import BeautifulSoup
from app.scrapers.base import fetch

events = json.load(open("data/events.json"))["events"]
for v in ("mississippi-studios", "polaris-hall", "revolution-hall", "aladdin-theater"):
    for e in [e for e in events if e["venue_id"] == v and "etix.com" in (e["source_url"] or "")][2:4]:
        try:
            s = BeautifulSoup(fetch(e["source_url"], render=True), "html.parser")
            for t in s(["script", "style"]): t.decompose()
            text = s.get_text(" ", strip=True)
            money = [text[max(0, m.start()-60):m.end()+30] for m in re.finditer(r"\$\s?\d+", text)][:3]
            print(f"PAGE {v} len={len(text)} money={money}\n  start={text[:250]}")
        except Exception as ex:
            print(f"PAGE {v} ERR {type(ex).__name__} {str(ex)[:200]}")
            if isinstance(ex, PermissionError): break
        time.sleep(3)
