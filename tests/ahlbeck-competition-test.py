#!/usr/bin/env python3
"""Validate user-approved 2027 Ahlbeck competition import and official source."""
from pathlib import Path
import json

root=Path(__file__).resolve().parents[1]/"public"
data=json.loads((root/"data/nuliga-tournaments.json").read_text(encoding="utf-8"))
events=data["events"]
assert "turnier-neuenhagen-mixed-2027" in events, "Other confirmed events must remain"
record=events["turnier-ahlbeck-2027"]
assert record["date_start"]=="2027-08-19"
assert record["date_end"]=="2027-08-22"
assert record["source_url"]=="https://tmv.liga.nu/cgi-bin/WebObjects/nuLigaTENDE.woa/wa/tournamentCalendar?date=2027-08-16&federation=TMV"
names=[x["name"] for x in record["competitions"]]
assert len(names)==20 and len(set(names))==20, "Exactly 20 distinct official competitions"
assert sum("Einzel" in x for x in names)==15
assert sum("Doppel" in x for x in names)==5
assert "Damen 70 Einzel (S-4)" in names
assert "Herren 75 Einzel (S-4)" in names
assert "Senioren Mixed 30 Doppel (-)" in names
for relative in ["index.html","turniere/index.html"]:
    page=(root/relative).read_text(encoding="utf-8")
    assert "20 bestätigte Konkurrenzen" in page, relative
    assert "konkreten Altersklassen und Meldefristen bitte" not in page, relative
js=(root/"assets/nuliga-tournaments.js").read_text(encoding="utf-8")
assert '"tmv.liga.nu"' in js and 'TMV-Kalender' in js
print("Ahlbeck 2027: 15 single and 5 double competitions confirmed from TMV; TVBB record preserved.")

# ROHA 2027: confirmed by the public TVBB calendar on 2026-12-05.
roha=events["turnier-roha-open-2027"]
assert roha["date_start"]=="2027-06-24" and roha["date_end"]=="2027-06-27"
assert roha["verified_on"]=="2026-12-05"
assert roha["source_url"]=="https://tvbb.liga.nu/cgi-bin/WebObjects/nuLigaTENDE.woa/wa/tournamentCalendar?date=2027-06-21&federation=TVBB"
assert "DUNLOP SENIORS TOUR" in roha["official_title"]
expected=["Herren 30 Einzel (S-4)","Herren 40 Einzel (S-4)","Herren 50 Einzel (S-4)","Herren 60 Einzel (S-4)","Damen 30 Einzel (S-4)","Damen 50 Einzel (S-4)"]
assert [c["name"] for c in roha["competitions"]]==expected
import re
for relative in ["index.html","turniere/index.html"]:
    page=(root/relative).read_text(encoding="utf-8")
    match=re.search(r'<article[^>]+(?:data-event-id|id)="turnier-roha-open-2027"[^>]*>.*?</article>',page,re.S)
    assert match, relative
    card=match.group(0)
    assert all(c in card for c in expected), relative
    assert "DUNLOP SENIORS TOUR" in card and "Noch nicht veröffentlicht" not in card
    assert "https://www.tennis.de/spielen/turniersuche.html#detail/889984" in card
    assert "Anmeldung demnächst" not in card
    assert "https://tvbb.liga.nu/cgi-bin/WebObjects/nuLigaTENDE.woa/wa/tournamentCalendar?date=2027-06-21&amp;federation=TVBB" in card
    assert "21.06.2027, 18:00 Uhr" in card and "21.06.2027, 20:00 Uhr" in card
print("ROHA 2027: six S-4 singles, verified official calendar, direct tournament link and both listings.")
