import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

PACIFIC = ZoneInfo("America/Los_Angeles")


def show_day(now: datetime | None = None) -> date:
    """The 'tonight' date in Portland. Before 3am still counts as the previous night."""
    now = (now or datetime.now(PACIFIC)).astimezone(PACIFIC)
    return (now - timedelta(hours=3)).date()


@dataclass(frozen=True)
class Settings:
    ingest_token: str
    database_path: str
    supabase_url: str
    supabase_key: str
    llm_model: str


def get_settings() -> Settings:
    return Settings(
        ingest_token=os.getenv("INGEST_TOKEN", ""),
        database_path=os.getenv("DATABASE_PATH", "showpulse.db"),
        supabase_url=os.getenv("SUPABASE_URL", ""),
        supabase_key=os.getenv("SUPABASE_SERVICE_KEY", ""),
        llm_model=os.getenv("LLM_MODEL", "claude-haiku-5-5"),
    )
