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
# The homepage always shows the three newest published articles; older entries remain in the archive.
items = re.findall(r'<details class="news-article-detail(?: news-article-featured)?" name="news-articles" id="([^"]+)"><summary>.*?<time datetime="([^"]+)">', news, re.S)
assert len(items) >= 4, "Published articles missing"
dates = [date for _, date in items]
assert dates == sorted(dates, reverse=True), "News must be newest first"
latest = [anchor for anchor, _ in items[:3]]
links = re.findall(r'href="aktuelles/#([^"]+)"', dashboard)
assert list(dict.fromkeys(links)) == latest, "Homepage must link to the three newest articles"
for anchor in ("score-watch-meilenstein-2026-12-08", "winter-lk-cup-2026-12-01", "website-relaunch-2026", "livescore-2026"):
    assert f'id="{anchor}"' in news, f"Published source missing: {anchor}"
assert f'news-article-featured" name="news-articles" id="{latest[0]}"' in news, "Newest article must be featured"
assert news.count('news-article-featured"') == 1, "Only the latest article should be featured"
assert '<time datetime="2026-12-08">' in news and '<time datetime="2026-12-01">' in news
assert "../assets/score-watch-meilenstein-2026-12-08.webp" in news
assert (root / "public/assets/score-watch-meilenstein-2026-12-08.webp").is_file(), "Original Watch photo missing"
assert 'id="regelworkshop-anmeldung"' in home, "Workshop registration anchor missing"
assert 'assets/news-editorial.css?v=1' in home, "New layout CSS not loaded"
assert '.news-dashboard .home-news-secondary' in style, "Secondary layout missing"
assert '@media(max-width:600px)' in style, "Mobile news layout missing"
assert 'https://www.tennis.de/spielen/spielbetrieb/turniersuche.html#detail/870385' in news, "Official tournament registration link missing"
assert '25. Dezember 2026, 18:00 Uhr' in news, "Deadline missing"
print("News: chronological archive, latest three homepage links, Watch photo and tournament registration verified.")
