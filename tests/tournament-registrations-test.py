"""Validate the public aggregate-only schema and website integration."""
import json,re
from pathlib import Path
from datetime import date,datetime
ROOT=Path(__file__).resolve().parents[1]
feed=json.loads((ROOT/"public/data/tournament-registrations.json").read_text(encoding="utf-8"))
assert set(feed)=={"version","updated_at","events"}
assert feed["version"]==1 and isinstance(feed["events"],dict)
datetime.fromisoformat(feed["updated_at"].replace("Z","+00:00"))
for uid,rec in feed["events"].items():
    assert re.fullmatch(r"turnier-[a-z0-9-]+",uid)
    assert rec["source"] in ("nk4","nuliga")
    date.fromisoformat(rec["date_start"])
    assert rec["status"] in ("current","stale","unavailable")
    assert set(rec)<={"source","date_start","status","attempted_at","checked_at","competitions","singles","teams","capture"}
    assert "capture" not in rec or (rec["source"]=="nuliga" and rec["capture"]=="manual" and rec["status"]!="unavailable")
    if "attempted_at" in rec:
        datetime.fromisoformat(rec["attempted_at"].replace("Z","+00:00"))
    if rec["status"]=="unavailable":
        assert not any(key in rec for key in ("competitions","singles","teams","checked_at"))
        continue
    datetime.fromisoformat(rec["checked_at"].replace("Z","+00:00"))
    rows=rec["competitions"]
    assert isinstance(rows,list) and 0<len(rows)<=100
    assert len({(c["name"].casefold(),c["type"]) for c in rows})==len(rows)
    for c in rows:
        assert set(c)<={"name","type","count","confirmed","pending"}
        assert re.fullmatch(r"[\w\s().,/+-]{1,90}",c["name"])
        assert c["type"] in ("singles","teams")
        assert type(c["count"]) is int and 0<=c["count"]<=10000
        if rec.get("capture")=="manual":
            assert "confirmed" not in c and "pending" not in c
        elif rec["source"]=="nuliga":
            assert type(c["confirmed"]) is int and c["confirmed"]>=0
            assert type(c["pending"]) is int and c["pending"]>=0
            assert c["count"]==c["confirmed"]+c["pending"]
    for field in ("singles","teams"):
        assert rec[field]==sum(c["count"] for c in rows if c["type"]==field)
for path in ("public/index.html","public/turniere/index.html","public/turniere/termin.html"):
    assert "nuliga-tournaments.js?v=" in (ROOT/path).read_text(encoding="utf-8")
assert 'id="event-registration-counts"' in (ROOT/"public/turniere/termin.html").read_text(encoding="utf-8")
js=(ROOT/"public/assets/nuliga-tournaments.js").read_text(encoding="utf-8")
assert "tournament-registrations.json" in js and "registrationChip" in js and "renderRegistration" in js
assert "Meldestand noch nicht verfügbar" in js
print("Meldedaten und Website-Integration geprüft:",len(feed["events"]),"Turniere")
