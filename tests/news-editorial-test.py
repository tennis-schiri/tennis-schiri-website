#!/usr/bin/env python3
"""Check that the news dashboard is useful and unreleased articles stay unpublished."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
home = (root / "public/index.html").read_text(encoding="utf-8")
news = (root / "public/aktuelles/index.html").read_text(encoding="utf-8")
style = (root / "public/assets/news-editorial.css").read_text(encoding="utf-8")

start = home.index('<div class="home-news-grid news-dashboard">')
end = home.index('</section>', start)
dashboard = home[start:end]
assert dashboard.count('<article class="home-news-card') == 3, "Expected feature and two compact items"
assert dashboard.count('home-news-featured') == 1, "Only one article should be featured"
assert dashboard.count('home-news-compact') == 2, "Two compact links required"
for anchor in ("website-relaunch-2026", "livescore-2026"):
    assert f'id="{anchor}"' in news, f"Published source missing: {anchor}"
    assert f'href="aktuelles/#{anchor}"' in dashboard, f"Homepage reference missing: {anchor}"
assert 'href="#regelworkshop-anmeldung"' in dashboard, "Workshop service link missing"
assert 'id="regelworkshop-anmeldung"' in home, "Workshop registration anchor missing"
assert 'assets/news-editorial.css?v=1' in home, "New layout CSS not loaded"
assert '.news-dashboard .home-news-secondary' in style, "Secondary layout missing"
assert '@media(max-width:600px)' in style, "Mobile news layout missing"

# The editorial calendar is not a permission to publish tomorrow's article.
for source in (home, news):
    assert 'id="winter-lk-cup-2026-12-02"' not in source, "Draft must remain unpublished"
    assert '<time datetime="2026-12-02">' not in source, "Unapproved news date published"
assert news.index('id="website-relaunch-2026"') < news.index('id="livescore-2026"'), "News chronology changed"
print("News: two published articles and a workshop hint; future article remains unpublished.")
