# PDX Show Pulse

Music and art shows at 16 Portland venues. FastAPI + SQLite/Supabase, React + Tailwind.

## Free hosting: GitHub Pages
Actions scrapes daily and Pages serves the result. No server or database.

1. Create a **public** repo and push this folder to its `main` branch (use git, so the hidden
   `.github` folder is included).
2. Settings > Pages > Source: **GitHub Actions**.
3. Optional, billed by Anthropic: Settings > Secrets and variables > Actions, add `ANTHROPIC_API_KEY`.
   The venue calendars are read without it; it is only needed to add posts and as a fallback.
4. Actions > **Update and publish** > Run workflow. The run summary lists what each venue returned.

To add an Instagram post, run the same workflow and fill in its link, caption and flyer URL.
This replaces the webhook. Scrapers have not been tried against the live sites, and some sites may
block GitHub's servers. GitHub can delay scheduled runs, and disables them in public repos after
60 days without activity. Everything in the repo, including `data/events.json`, is public.

## Run it with a server
Needs Python 3.11+ and Node 20+. From this folder:

    python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r backend/requirements.txt
    cp .env.example .env                                   # fill in INGEST_TOKEN and ANTHROPIC_API_KEY
    (cd frontend && npm install && npm run build)
    cd backend
    python seed_demo.py                                    # optional fictional data; --clear removes it
    uvicorn app.main:app --host 0.0.0.0 --port 8000

Open http://localhost:8000. For UI development, also run `npm run dev` in `frontend/`.
Tests: `cd backend && python -m pytest`.

## Ingestion
**Scrapers** (run from `backend/`):

    python -m app.scrapers.run --dry-run --venue holocene   # inspect first
    python -m app.scrapers.run                              # all 16 into the database

Each venue page is read as schema.org JSON-LD, falling back to the LLM (which costs API credit).
**They have not been run against the live sites.** On first run, dry-run each venue and check the
output against its site. Fix URLs in `app/venues.py`; use `--render` for JavaScript calendars
(`pip install playwright && playwright install chromium`); or add a parser to `READERS` in
`app/scrapers/sites.py`. Paginated calendars only yield their first page. Check each site's terms.
To keep it fresh, run the command daily with cron or your host's scheduler.

**JSON API**

    curl -X POST localhost:8000/api/ingest/events -H "Authorization: Bearer $INGEST_TOKEN" \
      -H "Content-Type: application/json" \
      -d '{"source":"website","events":[{"venue":"Holocene","title":"Example","date":"2027-01-09","time":"21:00","event_type":"music"}]}'

**Social webhook** (returns 202, parses in the background)

    curl -X POST localhost:8000/api/webhooks/social -H "Authorization: Bearer $INGEST_TOKEN" \
      -H "Content-Type: application/json" \
      -d '{"source_url":"https://www.instagram.com/p/XXXX/","account":"holocene","caption":"...","image_urls":["https://..."],"posted_at":"2026-12-24T12:00:00-08:00"}'

Check the result at `GET /api/posts/status?source_url=...` (same token).

Instagram's own webhooks don't send you other accounts' posts, so something has to forward them:
a phone share shortcut, an automation service, or a licensed data provider. Flyer image URLs
must be publicly fetchable; Instagram CDN links expire, so forward them promptly.

## Deduplication
Key = venue + date + normalized title (case, punctuation, "presents", age/sold-out tags and support
acts are ignored). Website data wins over social on conflicts; either fills the other's blanks.
Limits: early and late shows with the same title on one night merge into one, and differently
worded titles for one show stay separate.

## Supabase
Run `backend/supabase/schema.sql` in the SQL editor, then set `SUPABASE_URL` and
`SUPABASE_SERVICE_KEY` (server only, never in the frontend). This path is not yet tested against a
live project. Upserts there are not transactional, so run one ingest job at a time.

## Deploy
`docker build -t showpulse . && docker run -p 8000:8000 --env-file .env -v showpulse:/data -e DATABASE_PATH=/data/showpulse.db showpulse`
Use an HTTPS host before pointing a webhook at it.
