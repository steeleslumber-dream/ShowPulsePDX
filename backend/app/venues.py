"""The 16 tracked venues. `aliases` map scraper/social spellings onto one id.
`calendar_url` is where the scraper looks; check each one on first run (see README)."""
import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class Venue:
    id: str
    name: str
    calendar_url: str
    aliases: tuple[str, ...] = ()


VENUES: tuple[Venue, ...] = (
    Venue("mississippi-studios", "Mississippi Studios", "https://www.mississippistudios.com/", ("mississippistudios",)),
    Venue("polaris-hall", "Polaris Hall", "https://www.polarishall.com/", ("polarishall",)),
    Venue("hawthorne-theatre", "Hawthorne Theatre", "https://hawthornetheatre.com/events/", ("hawthorne theater", "hawthornetheatre")),
    Venue("wonder-ballroom", "Wonder Ballroom", "https://wonderballroom.com/events/", ("wonderballroom",)),
    Venue("revolution-hall", "Revolution Hall", "https://www.revolutionhall.com/", ("rev hall", "revolutionhall", "show bar at revolution hall")),
    Venue("the-get-down", "The Get Down", "https://thegetdownpdx.com/calendar", ("get down", "thegetdownpdx", "the get down pdx")),
    Venue("twilight-cafe", "Twilight Cafe & Bar", "https://www.twilightcafeandbar.com/", ("twilight cafe", "twilight cafe and bar", "the twilight")),
    Venue("high-water-mark", "The High Water Mark", "https://www.highwatermarklounge.com/", ("high water mark", "high water mark lounge", "highwatermark")),
    Venue("holocene", "Holocene", "https://www.holocene.org/calendar", ("holocenepdx",)),
    Venue("dantes", "Dante's", "https://danteslive.com/", ("dantes live", "danteslive")),
    Venue("star-theater", "Star Theater", "https://startheaterportland.com/", ("star theatre", "star theater portland")),
    Venue("mission-theater", "McMenamins Mission Theater", "https://www.mcmenamins.com/mission-theater", ("mission theater", "mission theatre", "mcmenamins mission theatre")),
    Venue("crystal-ballroom", "McMenamins Crystal Ballroom", "https://www.crystalballroompdx.com/", ("crystal ballroom",)),
    Venue("jack-london-revue", "The Jack London Revue", "https://www.jacklondonrevue.com/", ("jack london revue", "jack london")),
    Venue("aladdin-theater", "Aladdin Theater", "https://www.aladdin-theater.com/", ("aladdin theatre", "aladdin")),
    Venue("blackwater-bar", "Blackwater Bar", "https://bar.blackwaterpdx.com/", ("black water", "black water bar", "blackwater", "blackwaterpdx")),
)

VENUES_BY_ID = {v.id: v for v in VENUES}


def _key(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", text.lower().replace("&", "and"))


_LOOKUP = {_key(n): v for v in VENUES for n in (v.id, v.name, *v.aliases)}


def resolve_venue(name: str | None) -> Venue | None:
    """Exact match on a normalized name/alias. No fuzzy matching: a wrong venue is worse than a rejected event."""
    if not name:
        return None
    return _LOOKUP.get(_key(name))
