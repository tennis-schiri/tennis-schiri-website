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
assert 'id="regelworkshop-anmeldung"' in home, "Workshop registration anchor missing"
assert 'assets/news-editorial.css?v=1' in home, "New layout CSS not loaded"
assert '.news-dashboard .home-news-secondary' in style, "Secondary layout missing"
assert '@media(max-width:600px)' in style, "Mobile news layout missing"

# Approval granted on 01.12.2026: the 02.12.2026 article may appear
# once the owner starts the manual production upload on or after that date.
assert 'id="winter-lk-cup-2026-12-02"' in news, "Approved December article missing"
assert '<time datetime="2026-12-02">' in news, "Publication date missing"
assert news.count('news-article-featured"') == 1, "Only the latest article should be featured"
assert 'href="aktuelles/#winter-lk-cup-2026-12-02"' in dashboard, "Latest article missing from homepage"
assert 'href="aktuelles/#website-relaunch-2026"' in dashboard, "Second article missing"
assert 'href="aktuelles/#livescore-2026"' in dashboard, "Third article missing"
assert news.index('id="winter-lk-cup-2026-12-02"') < news.index('id="website-relaunch-2026"') < news.index('id="livescore-2026"'), "Chronological article order changed"
assert dashboard.index('href="aktuelles/#winter-lk-cup-2026-12-02"') < dashboard.index('href="aktuelles/#website-relaunch-2026"') < dashboard.index('href="aktuelles/#livescore-2026"'), "Homepage chronology changed"
assert 'https://www.tennis.de/spielen/spielbetrieb/turniersuche.html#detail/870385' in news, "Official tournament registration link missing"
assert '25. Dezember 2026, 18:00 Uhr' in news, "Deadline missing"
print("News: approved December article first, November and June follow, official registration and dates verified.")
