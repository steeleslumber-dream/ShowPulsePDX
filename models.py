from datetime import date as Date
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, field_validator

EventType = Literal["music", "art"]


class EventIn(BaseModel):
    """The one JSON shape every source (scraper or social) must produce."""
    venue: str = Field(max_length=120)
    title: str = Field(min_length=1, max_length=300)
    date: Date
    time: str | None = None        # "HH:MM", 24h, Portland local
    price: str | None = Field(default=None, max_length=80)
    age_limit: str | None = Field(default=None, max_length=40)
    event_type: EventType = "music"
    source_url: str | None = Field(default=None, max_length=2000)

    @field_validator("time")
    @classmethod
    def check_time(cls, v):
        if v in (None, ""):
            return None
        h, _, m = v.partition(":")
        if not (h.isdigit() and m[:2].isdigit() and int(h) < 24 and int(m[:2]) < 60):
            raise ValueError("time must be HH:MM (24h)")
        return f"{int(h):02d}:{int(m[:2]):02d}"

    @field_validator("source_url")
    @classmethod
    def check_url(cls, v):
        # Rendered as a link in the UI, so never allow javascript: or data: URLs.
        if v and not v.lower().startswith(("https://", "http://")):
            raise ValueError("source_url must be http(s)")
        return v or None


class IngestBatch(BaseModel):
    source: Literal["website", "social"] = "website"
    events: list[dict] = Field(max_length=1000)  # validated one by one so one bad row doesn't sink the batch


class SocialPost(BaseModel):
    caption: str = Field(default="", max_length=10000)
    image_urls: list[HttpUrl] = Field(default_factory=list, max_length=10)
    source_url: HttpUrl
    account: str | None = Field(default=None, max_length=100)
    posted_at: str | None = Field(default=None, max_length=40)
