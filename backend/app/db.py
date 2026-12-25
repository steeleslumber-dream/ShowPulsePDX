"""Storage behind one small interface: SQLite by default, Supabase when SUPABASE_URL is set."""
import json
import sqlite3
from contextlib import contextmanager

from .config import Settings

FIELDS = ("dedup_key", "venue_id", "title", "date", "time", "price", "age_limit",
          "event_type", "source", "source_url", "source_urls", "is_demo")


class SQLiteRepo:
    def __init__(self, path: str):
        self.path = path
        with self._conn() as c:
            c.executescript("""
            create table if not exists events(
              id integer primary key, dedup_key text not null unique, venue_id text not null,
              title text not null, date text not null, time text, price text, age_limit text,
              event_type text not null check(event_type in ('music','art')),
              source text not null, source_url text, source_urls text not null default '[]',
              is_demo integer not null default 0, updated_at text default current_timestamp);
            create index if not exists events_date on events(date);
            create table if not exists social_posts(
              source_url text primary key, payload text not null, status text not null,
              detail text, updated_at text default current_timestamp);
            """)

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.path, timeout=15)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    @staticmethod
    def _row(r) -> dict:
        d = dict(r)
        d["source_urls"] = json.loads(d["source_urls"])
        d["is_demo"] = bool(d["is_demo"])
        return d

    def upsert(self, record: dict, merge_fn) -> str:
        with self._conn() as c:
            c.execute("begin immediate")  # read + write must be atomic or concurrent ingests lose data
            found = c.execute("select * from events where dedup_key=?", (record["dedup_key"],)).fetchone()
            data = merge_fn(self._row(found), record) if found else record
            values = [json.dumps(data[f]) if f == "source_urls" else data[f] for f in FIELDS]
            updates = ",".join(f"{f}=excluded.{f}" for f in FIELDS[1:])
            c.execute(
                f"insert into events({','.join(FIELDS)}) values({','.join('?' * len(FIELDS))}) "
                f"on conflict(dedup_key) do update set {updates}, updated_at=current_timestamp", values)
        return "updated" if found else "created"

    def query(self, start: str, end: str | None, venues: list[str], types: list[str]) -> list[dict]:
        sql, args = "select * from events where date>=?", [start]
        if end:
            sql, args = sql + " and date<=?", args + [end]
        for column, values in (("venue_id", venues), ("event_type", types)):
            if values:
                sql += f" and {column} in ({','.join('?' * len(values))})"
                args += values
        with self._conn() as c:
            return [self._row(r) for r in c.execute(sql + " order by date, time is null, time, title limit 1000", args)]

    def get_post(self, url: str) -> dict | None:
        with self._conn() as c:
            r = c.execute("select * from social_posts where source_url=?", (url,)).fetchone()
        return {**dict(r), "payload": json.loads(r["payload"])} if r else None

    def save_post(self, url: str, payload: dict, status: str, detail: str | None = None):
        with self._conn() as c:
            c.execute(
                "insert into social_posts(source_url,payload,status,detail) values(?,?,?,?) "
                "on conflict(source_url) do update set payload=excluded.payload,status=excluded.status,"
                "detail=excluded.detail,updated_at=current_timestamp",
                (url, json.dumps(payload), status, detail))


class SupabaseRepo:
    """Server-side only: uses the service key. Apply supabase/schema.sql first."""
    def __init__(self, url: str, key: str):
        from supabase import create_client
        self.db = create_client(url, key)

    def upsert(self, record: dict, merge_fn) -> str:
        t = self.db.table("events")
        found = t.select("*").eq("dedup_key", record["dedup_key"]).execute().data
        data = merge_fn(found[0], record) if found else record
        self.db.table("events").upsert({f: data[f] for f in FIELDS}, on_conflict="dedup_key").execute()
        return "updated" if found else "created"

    def query(self, start, end, venues, types):
        q = self.db.table("events").select("*").gte("date", start)
        if end:
            q = q.lte("date", end)
        if venues:
            q = q.in_("venue_id", venues)
        if types:
            q = q.in_("event_type", types)
        return q.order("date").order("time").order("title").limit(1000).execute().data

    def get_post(self, url):
        data = self.db.table("social_posts").select("*").eq("source_url", url).execute().data
        return data[0] if data else None

    def save_post(self, url, payload, status, detail=None):
        self.db.table("social_posts").upsert(
            {"source_url": url, "payload": payload, "status": status, "detail": detail},
            on_conflict="source_url").execute()


def get_repo(s: Settings):
    if s.supabase_url and s.supabase_key:
        return SupabaseRepo(s.supabase_url, s.supabase_key)
    return SQLiteRepo(s.database_path)
