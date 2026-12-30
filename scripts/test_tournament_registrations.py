import unittest
from unittest.mock import Mock, patch
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import sys
import sync_tournament_registrations as sync
from sync_tournament_registrations import catalogue, parse_nuliga, ReadError, record, fail_record, request
from build_newsletter_events import tournament_rows

ROOT=Path(__file__).resolve().parents[1]
# Fixture mirrors the confirmed management UI, with no participant records.
CARDS = """Übersicht
Konkurrenzen
Herren
Einzel offen
Aktuell 5 Zulassungen
Meldungen Zulassungen
Meldungen Zulassungen
Hauptfeld Spieler
Damen
Einzel offen
Aktuell 2 Zulassungen
Meldungen Zulassungen
Meldungen Zulassungen
Hauptfeld Spieler
Herren 30
Einzel offen
Aktuell 0 Zulassungen
Meldungen Zulassungen
Meldungen Zulassungen
Damen 30
Einzel offen
Aktuell 0 Zulassungen
Meldungen Zulassungen
Meldungen Zulassungen
U18 männlich
Einzel offen
Aktuell 0 Zulassungen
Meldungen Zulassungen
Meldungen Zulassungen
U14 männlich
Einzel offen
Aktuell 8 Zulassungen
Meldungen Zulassungen
Meldungen Zulassungen
Hauptfeld Spieler
U18 weiblich
Einzel offen
Aktuell 0 Zulassungen
Meldungen Zulassungen
Meldungen Zulassungen
U14 weiblich
Einzel offen
Aktuell 1 Zulassungen
Meldungen Zulassungen
Meldungen Zulassungen
Hauptfeld Spieler
Mixed Aktive
Doppel offen
Aktuell 6 Zulassungen
2
Meldungen Zulassungen
Meldungen Zulassungen
Hauptfeld Spieler
"""
class RegistrationsTest(unittest.TestCase):
    def setUp(self):
        self.event={"source":"nuliga","date":date(2026,12,27),"id":"turnier-bad-saarow-2026-12-27"}
        self.stamp="2026-12-09T09:17:24Z"
    def test_http_failure_reports_only_status_and_host(self):
        session = Mock()
        session.request.return_value.status_code = 403
        with self.assertRaisesRegex(ReadError, r"^http_403_tvbb\.liga\.nu$"):
            request(session, "GET", "https://tvbb.liga.nu/private?session=redacted", {"tvbb.liga.nu"})
        session.request.assert_called_once()
    def test_public_mode_never_uses_blocked_nuliga_login(self):
        old = record(self.event, parse_nuliga(CARDS), self.stamp)
        old["attempted_at"] = self.stamp
        feed = {"version":1,"updated_at":self.stamp,"events":{self.event["id"]:old}}
        with TemporaryDirectory() as tmp:
            out = Path(tmp)/"feed.json"
            out.write_text(json.dumps(feed))
            with patch.object(sync, "OUT", out), patch.object(sync, "catalogue", return_value=[self.event]), patch.object(sync, "login") as login, patch.object(sync.requests, "Session") as session, patch.object(sys, "argv", ["sync", "--mode", "public"]):
                self.assertEqual(sync.main(), 0)
                login.assert_not_called()
                session.assert_not_called()
            item = json.loads(out.read_text())["events"][self.event["id"]]
            self.assertEqual(item["checked_at"], self.stamp)
            self.assertEqual(item["attempted_at"], self.stamp)
            self.assertEqual(item["status"], "stale")
            self.assertEqual(item["singles"], 16)

    def test_capture_invalid_batch_leaves_file_untouched(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)/"feed.json"
            original = '{"version":1,"updated_at":"2026-12-09T09:17:24Z","events":{}}'
            out.write_text(original)
            with patch.object(sync, "OUT", out), patch.object(sync, "catalogue", return_value=[self.event]), patch.dict(os.environ, {"REGISTRATION_CAPTURE":"{}"}), patch.object(sys, "argv", ["sync", "--mode", "capture"]):
                self.assertEqual(sync.main(), 2)
            self.assertEqual(out.read_text(), original)

    def test_confirmed_and_pending(self):
        rows=parse_nuliga(CARDS)
        self.assertEqual(len(rows),9)
        result=record(self.event,rows,self.stamp)
        self.assertEqual(result["singles"],16)
        self.assertEqual(result["teams"],8)
        self.assertEqual(sum(r["confirmed"] for r in rows),22)
        self.assertEqual(sum(r["pending"] for r in rows),2)
        self.assertEqual(rows[-1]["type"],"teams")
    def test_partial_or_ambiguous_never_zero(self):
        for text in ("Meldungen nicht verfügbar",CARDS.replace("Aktuell 8 Zulassungen\n",""),CARDS.replace("\n2\nMeldungen","\n2\n3\nMeldungen")):
            with self.subTest(text=text[:40]):
                with self.assertRaises(ReadError):
                    parse_nuliga(text)
    def test_stale_preserves_last_good(self):
        old=record(self.event,parse_nuliga(CARDS),self.stamp)
        new=fail_record(self.event,old,"2026-12-10T05:15:00Z")
        self.assertEqual(new["status"],"stale")
        self.assertEqual(new["singles"],16)
        self.assertEqual(new["teams"],8)
        self.assertEqual(new["checked_at"],self.stamp)
        missing=fail_record(self.event,None,self.stamp)
        self.assertEqual(missing["status"],"unavailable")
        self.assertNotIn("singles",missing)
    def test_catalogue_covers_all_future_website_tournaments(self):
        today=date(2026,12,9)
        cards=tournament_rows((ROOT/"public/turniere/index.html").read_text())
        expected={c["id"] for c in cards if c["id"].startswith("turnier-") and date.fromisoformat(c["date_start"])>=today}
        actual=catalogue(today)
        self.assertEqual({e["id"] for e in actual},expected)
        self.assertTrue(expected)
        self.assertTrue(all(e["date"]>=today for e in actual))
        self.assertTrue(any(e["source"]=="nk4" for e in actual))
        self.assertTrue(any(e["source"]=="nuliga" for e in actual))
        self.assertFalse(any(e["id"].startswith("regelworkshop") for e in actual))
    def test_ahlbeck_uses_shared_tvbb_login(self):
        events = {e["id"]: e for e in catalogue(date(2026, 12, 18))}
        self.assertEqual(events["turnier-ahlbeck-2027"]["portal"], "tvbb.liga.nu")
        self.assertEqual({e["portal"] for e in events.values() if e["source"] == "nuliga"}, {"tvbb.liga.nu"})

    def test_no_past_events(self):
        self.assertTrue(all(e["date"]>=date(2027,1,1) for e in catalogue(date(2027,1,1))))

if __name__=="__main__":
    unittest.main()
