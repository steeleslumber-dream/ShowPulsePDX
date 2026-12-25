from app import enrich


def test_prices_from_show_pages():
    assert enrich.page_price("dantes", "<div>Ages 21 and up $21.09 Buy Tickets</div>")["price"] == "$21.09"
    assert enrich.page_price("star-theater", "<p>$31.39 - $51.99 Buy Tickets</p>")["price"] == "$31.39–$51.99"
    movie = enrich.page_price("mission-theater", "<p>6pm doors, 7pm movie $10 All ages Share this a $2 fee</p>")
    assert movie == {"price": "$10", "movie": True}
    assert enrich.page_price("mission-theater", "<p>8pm show Share this $2 facility charge</p>")["price"] is None
    assert enrich.page_price("dantes", "<p>VIP upgrade ($45) only</p>")["price"] is None


def test_headliner_and_genre():
    assert enrich.headliner("SOLD OUT: The Disco Biscuits") == "The Disco Biscuits"
    assert enrich.headliner("Conjurer w/ Armed for Apocalypse & Guest") == "Conjurer"
    assert enrich.headliner("Rare Americans – Welcome to Crooked City Tour") == "Rare Americans"
    assert enrich.headliner("Karaoke Night - Free!") is None
    assert enrich.keyword_genre("BURLY-Q REVUE") == "Burlesque & Drag"
    assert enrich.apple_genre("Alternative") == "Indie & Alternative"
    assert enrich.headliner("HOTWAX disco~glam~metal~punk~hiphop") is None


def test_zero_placeholder_is_not_free():
    ld = '<script type="application/ld+json">{"@type":"Event","offers":{"price":"0"}}</script>'
    assert enrich.page_price("hawthorne-theatre", ld)["price"] is None
