from datetime import timedelta

import pytest

from app.config import show_day
from app.pipeline import ingest
from app.scrapers import sites
from app.venues import VENUES_BY_ID

D = show_day() + timedelta(days=5)
LONG = f"{D:%a}, {D:%B} {D.day}, {D.year}"
SHORT = f"{D:%a}, {D:%b} {D.day:02d}"

CASES = {
    "mississippi-studios": f'<div class="event__item"><div class="event"><h5>{LONG}</h5><h2 class="event-title"><a class="event-action" href="https://etix.example/1">Band</a></h2><span class="event-doors-showtime">Doors: 8PM / Show: 9 PM</span></div></div>',
    "aladdin-theater": f'<div class="event event--card-style"><meta itemprop="startDate" content="{D}T21:00:00+00:00"/><a class="event-title-link" href="/e"><h3 class="event-title">Band</h3></a></div>',
    "polaris-hall": f'<div class="event"><div class="event__date">{SHORT}</div><h2 class="event__title">Band</h2><div class="event__time--show"><span>Show</span> <span>9PM</span></div></div>',
    "wonder-ballroom": f'<div class="rhpSingleEvent"><div class="singleEventDate">{SHORT}</div><div class="rhp-event__doortext--card">Show: 9 pm</div><a id="eventTitle" href="/e"><h2>Band</h2></a></div>',
    "dantes": f'<div class="tw-section"><span class="tw-event-date">{D.month}.{D.day}</span><div class="tw-name"><a href="/e">Band</a></div><span class="tw-event-time">Show: 9:00 pm</span></div>',
    "holocene": f'<article class="crow"><h3 class="crow-title"><a href="/events/{D}-band">Band</a></h3><span class="crow-when">9PM · 21+</span></article>',
    "high-water-mark": f'<div class="grid-item"><p class="event-date">{D:%A %B} {D.day}</p><span class="event-headliner">Band</span></div>',
    "mission-theater": f'<div class="tm-panel-card event"><div class="tm-panel-titlebg"><a href="/e"><h3 class="uk-panel-title">Band</h3></a></div><h3 class="uk-panel-title">{D:%A, %B} {D.day}</h3><p class="uk-panel-time">9pm</p></div>',
    "crystal-ballroom": f'<div class="type-tribe_events"><h1 class="display-in-title">Band</h1><time><strong>{D:%B}</strong><span>{D.day}</span></time></div>',
    "blackwater-bar": f'<p class="eventtitle">Band</p><p class="eventdate">When: {D:%A %B} {D.day}, {D.year}</p>',
}


@pytest.mark.parametrize("venue_id", CASES)
def test_reader(venue_id, tmp_path):
    [found] = sites.read(VENUES_BY_ID[venue_id], CASES[venue_id])
    assert (found["title"], found["date"]) == ("Band", D.isoformat())
    if venue_id not in ("high-water-mark", "crystal-ballroom", "blackwater-bar"):
        assert found["time"] == "21:00"
    from app.db import SQLiteRepo
    assert ingest(SQLiteRepo(str(tmp_path / "t.db")), [found], "website")["created"] == 1


def test_non_shows_are_skipped():
    venue = VENUES_BY_ID["blackwater-bar"]
    html = f'<p class="eventtitle">Beginners’ Pinball Night</p><p class="eventdate">{LONG}</p>'
    assert sites.read(venue, html) == []
    assert sites.parse_time("Doors: 11:30 pm / Show: 11:55 pm") == "23:55"
    assert sites.parse_time("12AM") == "00:00"
    for title in ("Mission Theater History & Art Tour", "OMSI Science Pub", "Borneo's Forest Pub", "UPDATING"):
        assert sites.event(venue, title, "2027-01-01") is None


def test_shows_at_other_rooms_are_dropped():
    url = "https://www.etix.com/ticket/p/1/band-portland-"
    assert sites.held_elsewhere("mississippi-studios", url + "polaris-hall")
    assert not sites.held_elsewhere("revolution-hall", url + "show-bar-at-revolution-hall")
    assert not sites.held_elsewhere("aladdin-theater", url + "aladdin-theater")
