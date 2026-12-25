"""Duplicate key = venue + date + normalized title."""
import re
import unicodedata

_SUPPORT = re.compile(r"\s+(?:w/|with\b|feat\.?\s|ft\.?\s|featuring\b|\+\s|plus\s+(?:special\s+)?guests?\b).*$")
_NOISE = re.compile(
    r"\b(sold\s*out|low\s*tickets|rescheduled|new\s*date|all\s*ages|18\s*\+|21\s*\+|21\s+and\s+over|an\s+evening\s+with|live\s+in\s+concert)(?!\w)"
)
_PRESENTS = re.compile(r"^.{2,40}?\bpresents?\b\s*:?\s+")


def normalize_title(title: str) -> str:
    t = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    t = _NOISE.sub(" ", t)
    t = re.sub(r"[\(\[][^\)\]]*[\)\]]", " ", t)      # (21+), [late show]
    t = _PRESENTS.sub("", t.strip())
    stripped = _SUPPORT.sub("", t)
    if stripped.strip():
        t = stripped
    t = re.sub(r"^\s*the\s+", "", t.replace("&", " and "))
    key = re.sub(r"[^a-z0-9]", "", t)
    # Non-Latin or symbol-only titles would normalize to nothing and collide.
    return key or re.sub(r"\s+", "", title.casefold())


def dedup_key(venue_id: str, date_iso: str, title: str) -> str:
    return f"{venue_id}|{date_iso}|{normalize_title(title)}"


def merge(existing: dict, incoming: dict) -> dict:
    """Fill gaps from either side. A venue website outranks a social post on conflicts."""
    website_over_social = existing["source"] == "website" and incoming["source"] == "social"
    out = dict(existing)
    for field in ("title", "time", "price", "age_limit", "event_type", "source_url"):
        new = incoming.get(field)
        if new and (not out.get(field) or not website_over_social):
            out[field] = new
    if incoming["source"] == "website":
        out["source"] = "website"
    out["source_urls"] = list(dict.fromkeys([*existing["source_urls"], *incoming["source_urls"]]))
    return out
