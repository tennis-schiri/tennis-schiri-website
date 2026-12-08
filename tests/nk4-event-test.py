#!/usr/bin/env python3
"""NK4 Neuenhagen: event calendar, venue, highlight, timed invitation and newsletter."""
from pathlib import Path
import re
import sys
root=Path(__file__).resolve().parents[1]
public=root/"public"
home=(public/"index.html").read_text(encoding="utf-8")
page=(public/"turniere/index.html").read_text(encoding="utf-8")
detail=(public/"assets/tournament-detail.js").read_text(encoding="utf-8")
uid="turnier-nk4-neuenhagen-2026-12-29"
title="NK4 Tour Special @ Neuenhagener TC 93 e.V."
address="Hildesheimer Straße 11–13, 15366 Neuenhagen bei Berlin"
def contains_card(markup, pattern):
    m=re.search(pattern,markup,re.S)
    assert m, "NK4 entry missing"
    return m.group(0)
card=contains_card(page,rf'<article class="tourney-card nk4-event" id="{uid}"[^>]*>.*?</article>')
teaser=contains_card(home,rf'<article class="event tournament-row"[^>]+data-event-id="{uid}"[^>]*>.*?</article>')
assert page.count(f'id="{uid}"') == 1, "Duplicate NK4 event ID"
assert len(re.findall(rf'<article\b[^>]+data-event-id="{uid}"',home)) == 1, "Duplicate homepage event"
assert page.index('id="turnier-bad-saarow-2026-12-27"') < page.index(f'id="{uid}"') < page.index('id="turnier-bad-saarow-2027-01-30"'), "Wrong calendar order"
for part in (card,teaser):
    for token in ('2026-12-29',title,'Meet &amp; Greet mit Nicolas Kiefer','12:00–18:00 Uhr','Neuenhagener Tennisclub 93 e. V.','Tennishalle'):
        assert token in part, f"NK4 fact missing: {token}"
    assert 'LK</span>' not in part, "Unconfirmed LK status advertised"
assert 'data-start-time="12:00"' in card and 'data-end-time="18:00"' in card, "Exact event times missing"
assert 'https://www.nk4tour.com/de/turniere/details/?turnier_id=63' in card and 'https://www.nk4tour.com/de/turniere/details/?turnier_id=63' in teaser, "Supplied official NK4 URL must be linked from both listings"
assert 'Zur offiziellen NK4-Turnierseite' in card, "Official link must not imply unverified registration status"
assert 'class="tournament-cta"' in card, "NK4 tournament link missing"
for part in (card,teaser):
    assert part.count('href="https://www.nk4tour.com/de/turniere/details/?turnier_id=63"') == 1, "Keep one official NK4 action"
    assert part.count('class="tournament-cta"') == 1, "Keep one primary CTA"
    assert part.count('12:00–18:00 Uhr') == 1, "Avoid repeating the event hours within a card"
    assert '28.12.2026, 9:00 Uhr (Ortszeit)' in part, "Confirmed NK4 deadline missing"
    assert 'persönlichen Link aus der Bestätigungsmail' in part and 'vorhandenen Link nutzen' in part, "Explain the NK4 registration steps"
    assert 'Startgebühr' not in part, "Do not invent event fees"
featured_id=re.search(r'<div class="featured-tournament"[^>]*data-event-id="([^"]+)"',home)
assert featured_id, "Homepage featured card needs a stable event identity"
featured_row=re.search(rf'<article[^>]*data-event-id="{featured_id.group(1)}"',home)
assert featured_row and 'featured-hidden' in featured_row.group() and ' hidden ' in featured_row.group(), "Initial list must hide the featured event before scripts run"
assert "NK4-Turnier – Jugend &amp; Erwachsene" not in page and "NK4-Turnier – Jugend &amp; Erwachsene" not in home, "Old event name still displayed"
assert "NK4 Tour Special @ Neuenhagener TC 93 e.V. · 12–18 Uhr" in page, "Venue card not renamed"
assert f'href="termin.html?id={uid}"' in page
assert f'href="turniere/termin.html?id={uid}"' in home
ntc=re.search(r'<article class="event-group venue-card">\s*<div class="eyebrow kicker">NEUENHAGEN</div>(.*?)</article>',page,re.S)
assert ntc, "NTC venue card missing"
assert address in ntc.group(1), "Known NTC hall address must be used"
assert f'href="termin.html?id={uid}"' in ntc.group(1), "No NTC venue link to NK4"
for token in ("card.dataset.startTime","card.dataset.endTime","DTEND;TZID=Europe/Berlin:","DTSTART;TZID=Europe/Berlin:","fields.set('ctz','Europe/Berlin')","if(endTime)row('Ende'"):
    assert token in detail, f"Timed calendar integration missing: {token}"
sys.path.insert(0,str(root/"scripts"))
from build_newsletter_events import tournament_rows
entries=[e for e in tournament_rows(page) if e["id"]==uid]
assert len(entries)==1, "NK4 missing/duplicated in newsletter event catalog"
event=entries[0]
assert event["date_start"]=="2026-12-29" and event["date_end"]=="2026-12-29"
assert event["type"]=="turnier" and not event["outdoor"]
assert event["title"]=="NK4 Tour Special @ Neuenhagener TC 93 e.V.", "Newsletter event title not updated"
assert "Neuenhagener Tennisclub" in event["location"]
assert event["url"]=="https://www.nk4tour.com/de/turniere/details/?turnier_id=63"
assert event["link_label"]=="Zur NK4-Turnierseite", "Newsletter should not assume open registration"
print("NK4: 29.12.2026, 12–18 Uhr, Halle Neuenhagen, Nicolas Kiefer und offizieller NK4-Link in Website und Newsletter geprüft.")
