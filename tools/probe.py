"""Diagnostic: run the free readers against the live sites."""
import sys
sys.path.insert(0, "backend")
from app.scrapers.base import scrape
from app.venues import VENUES

for v in VENUES:
    try:
        found = scrape(v, use_llm=False) or scrape(v, render=True, use_llm=False)
        print(f"RESULT {v.id}: {len(found)} shows, {sum(bool(e['time']) for e in found)} with time")
        for e in found[:3]:
            print("   ", e["date"], e["time"], e["title"][:60], "|", e["price"], "|", e["age_limit"])
    except Exception as e:
        print(f"RESULT {v.id}: ERR {type(e).__name__} {str(e)[:200]}")
