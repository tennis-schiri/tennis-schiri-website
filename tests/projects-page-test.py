#!/usr/bin/env python3
"""TENNILO project showcase: independent detail page, real Score assets, honest ClubDisplay preview."""
from pathlib import Path
import hashlib
import re

root = Path(__file__).resolve().parents[1] / "public"
home = (root / "index.html").read_text(encoding="utf-8")
page = (root / "projekte/index.html").read_text(encoding="utf-8")
style = (root / "assets/project-showcase.css").read_text(encoding="utf-8")

for token in (
    'id="tennilo"', 'id="clubdisplay"', 'href="projekte/#score"',
    'href="projekte/#clubdisplay"', 'class="ts-projects-grid"',
    'src="assets/score-app-watch-20261217.webp"',
    'src="assets/projekte-clubdisplay-vorschau.svg"',
):
    assert token in home, f"Startseiten-Teaser fehlt: {token}"
for token in (
    'id="score"', 'id="clubdisplay"', 'id="score-einblicke"',
    'src="../assets/score-app-watch-20261217.webp"',
    'src="../assets/score-app-phone-20261217.webp"',
    'src="../assets/score-app-board-20261217.webp"',
    'src="../assets/projekte-clubdisplay-vorschau.svg"',
    'src="../assets/projekte-clubdisplay-logo.png"',
    'https://tennilo.de/clubdisplay/',
    'https://clubdisplay.tennilo.de/',
    'kein', 'Testversion',
):
    assert token in page, f"Projektseite unvollständig: {token}"
assert 'keine echte bildschirmaufnahme' in page.lower(), "Illustration muss gekennzeichnet bleiben"
assert 'project-features' in style and '.ts-projects-grid' in style
assert '<meta name="robots" content="noindex,nofollow,noarchive">' in page

# The three images are exact, byte-for-byte snapshots provided by the TENNILO website.
official_blobs = {
    "projekte-score-watch.png": "9f662c0bc113348d762524eda8044bcdbfe66e26",
    "projekte-score-phone.png": "c5f672b973408481204d17556fcbd43dbeac3b79",
    "projekte-score-board.png": "287fe6070dfb5785ea211772678b74c6f8ef4612",
    "projekte-clubdisplay-logo.png": "2d460f33f2856149b2d70eae4f0a0534e704fea0",
    "tennilo-founders-logo.png": "2963c59312df4bf3f23cd211f4b7df369a31426b",
}
for filename, expected in official_blobs.items():
    data = (root / "assets" / filename).read_bytes()
    assert data.startswith(b"\x89PNG\r\n\x1a\n"), f"Ungültige Bilddatei: {filename}"
    blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    assert blob == expected, f"Originalbild verändert: {filename}"

# New native app images must be authentic WebP assets and deployable.
for filename in ["score-app-watch-20261217.webp","score-app-phone-20261217.webp","score-app-board-20261217.webp"]:
    data = (root / "assets" / filename).read_bytes()
    assert data[:4] == b"RIFF" and data[8:12] == b"WEBP", filename

# Founders is a distinct funding initiative; the project teaser must link
# to the official information and never simulate a checkout on this website.
founders_css = (root / "assets/tennilo-founders-showcase.css").read_text(encoding="utf-8")
founders_poster = (root / "assets/tennilo-founders-video-poster.jpg").read_bytes()
assert founders_poster.startswith(b"\xff\xd8"), "Founders video-poster missing or not JPEG"
for token in (
    'id="tennilo-founders"',
    'https://tennilo.de/founders/',
    'href="projekte/#founders"',
    'src="assets/tennilo-founders-logo.png"',
    'assets/tennilo-founders-showcase.css?v=1',
):
    assert token in home, f"Founders teaser missing: {token}"
for token in (
    'id="founders"',
    'src="../assets/tennilo-founders-logo.png"',
    'poster="../assets/tennilo-founders-video-poster.jpg"',
    '<source src="../assets/tennilo-founders-video.mp4" type="video/mp4">',
    'https://www.startnext.com/tennilo-founders',
    '14. Dezember 2026',
    'keine Bestellung oder Zahlung',
    '../assets/tennilo-founders-showcase.css?v=1',
):
    assert token in page, f"Founders project detail missing: {token}"
assert '.ts-founders-teaser' in founders_css and '.ts-founders-project' in founders_css
for workflow in (".github/workflows/deploy-live.yml", ".github/workflows/deploy.yml"):
    text = (root.parent / workflow).read_text(encoding="utf-8")
    assert "cp tennilo-brand-source/public/assets/tennilo-founders-video.mp4 public/assets/tennilo-founders-video.mp4" in text, (
        f"Original Founders video must be copied for actual deployment: {workflow}"
    )

svg = (root / "assets/projekte-clubdisplay-vorschau.svg").read_text(encoding="utf-8")
assert 'KEIN ORIGINAL-SCREENSHOT' in svg
assert 'viewBox="0 0 1600 900"' in svg

# All content pages should expose the project page through header and footer.
pages = sorted(root.rglob("index.html")) + [root / "turniere/termin.html"]
assert len(pages) == 17, f"17 Website-Dokumente erwartet, {len(pages)} gefunden"
for p in pages:
    html = p.read_text(encoding="utf-8")
    links = re.findall(r'<a href="(?:\.\./)?projekte/"[^>]*>Projekte</a>', html)
    if len(links) != 2:
        raise AssertionError(f"Projekte-Link fehlt in Navigation oder Footer: {p}")
print("TENNILO-Projekte: Score, ClubDisplay und Founders, Original-Screenshots, Kampagnenvideo, Kennzeichnung und 17 Seiten geprüft.")
