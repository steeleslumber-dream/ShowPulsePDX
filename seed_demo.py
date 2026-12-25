"""Fill the local database with clearly fictional sample shows. `--clear` removes them."""
import sys
from datetime import timedelta

from app.config import get_settings, show_day
from app.db import get_repo
from app.pipeline import ingest
from app.venues import VENUES

ACTS = ["Paper Lanterns", "Static Orchard", "The Drizzle Kings", "Neon Sasquatch", "Moss & Wire",
        "Velvet Overpass", "Cloud Cult Cousins", "Burnside Ghosts", "Saltwater Arcade", "Fern Machine"]


def rows():
    today = show_day()
    for i in range(30):
        art = i % 7 == 3
        yield {
            "venue": VENUES[(i * 5) % len(VENUES)].name,
            "title": f"DEMO: {'Flyer Art Market' if art else ACTS[i % len(ACTS)]}",
            "date": (today + timedelta(days=i // 4)).isoformat(),
            "time": ["19:00", "20:00", "21:00", "20:30"][i % 4],
            "price": ["$15", "$22", "Free", "$12–$18", None][i % 5],
            "age_limit": ["21+", "All ages", None][i % 3],
            "event_type": "art" if art else "music",
        }


if __name__ == "__main__":
    s = get_settings()
    if s.supabase_url:
        sys.exit("Demo data is for local SQLite only.")
    repo = get_repo(s)
    with repo._conn() as c:
        c.execute("delete from events where is_demo=1")
    if "--clear" not in sys.argv:
        print(ingest(repo, list(rows()), "website", is_demo=True))
