"""python -m app.scrapers.run [--venue ID ...] [--dry-run] [--render] [--no-llm] [--post URL]"""
import argparse
import json
import os
import sys
import time

import httpx

from ..config import get_settings
from ..db import get_repo
from ..pipeline import ingest
from ..venues import VENUES, VENUES_BY_ID
from .base import scrape


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--venue", action="append", choices=list(VENUES_BY_ID))
    ap.add_argument("--dry-run", action="store_true", help="print JSON, store nothing")
    ap.add_argument("--render", action="store_true", help="render JavaScript with Playwright")
    ap.add_argument("--no-llm", action="store_true", help="JSON-LD only")
    ap.add_argument("--post", metavar="API_BASE", help="send to a remote API instead of the local database")
    args = ap.parse_args()

    failures = 0
    repo = None if args.dry_run or args.post else get_repo(get_settings())
    for venue in [VENUES_BY_ID[i] for i in args.venue] if args.venue else VENUES:
        try:
            events = scrape(venue, args.render, not args.no_llm)
            if args.dry_run:
                print(json.dumps(events, indent=2))
                summary = f"{len(events)} found"
            elif args.post:
                r = httpx.post(f"{args.post.rstrip('/')}/api/ingest/events", timeout=60,
                               headers={"Authorization": f"Bearer {os.environ['INGEST_TOKEN']}"},
                               json={"source": "website", "events": events})
                r.raise_for_status()
                summary = str(r.json())
            else:
                summary = str(ingest(repo, events, "website"))
            if not events:
                failures += 1
                summary += "  <-- nothing found; try --render or add a CUSTOM adapter"
            print(f"{venue.id}: {summary}", file=sys.stderr)
        except Exception as exc:  # one broken site must not stop the other fifteen
            failures += 1
            print(f"{venue.id}: FAILED {type(exc).__name__}: {exc}", file=sys.stderr)
        time.sleep(1)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
