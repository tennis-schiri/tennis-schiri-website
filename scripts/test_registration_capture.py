import copy
import json
import unittest
from datetime import date, datetime, timedelta, timezone
from registration_capture import CaptureError, retained_record, validate_capture

NOW = datetime(2026, 12, 30, 13, tzinfo=timezone.utc)
ID = "turnier-bad-saarow-2027-01-30"
OTHER = "turnier-bad-saarow-2027-02-06"
EVENTS = [
    dict(id=ID, source="nuliga", date=date(2027, 1, 30)),
    dict(id=OTHER, source="nuliga", date=date(2027, 2, 6)),
    dict(id="turnier-nk4", source="nk4", date=date(2027, 3, 1)),
]
ROWS = [
    dict(name="Herren", type="singles", count=5),
    dict(name="Damen", type="singles", count=0),
    dict(name="U14 männlich", type="singles", count=1),
    dict(name="Mixed Aktive", type="teams", count=2),
]


def snapshot(when=NOW, date_start="2027-01-30", rows=None):
    return dict(date_start=date_start, checked_at=when.isoformat(), complete=True,
                competitions=copy.deepcopy(ROWS if rows is None else rows))


def validate(batch, previous=None):
    return validate_capture(json.dumps({"events": batch}), EVENTS, previous or {}, NOW)


class CaptureTests(unittest.TestCase):
    def test_batch_totals_and_truthful_timestamp(self):
        capture = snapshot(NOW - timedelta(hours=2))
        result = validate({ID: capture, OTHER: snapshot(date_start="2027-02-06")})
        self.assertEqual(set(result), {ID, OTHER})
        row = result[ID]
        self.assertEqual((row["singles"], row["teams"]), (6, 2))
        self.assertEqual(row["checked_at"], capture["checked_at"])
        self.assertEqual(row["capture"], "manual")
        self.assertEqual(row["status"], "current")
        self.assertNotIn("confirmed", row["competitions"][0])

    def test_empty_wrong_or_personal_data_rejected(self):
        for value in (None, {}, {"events": {}}, {"events": {"turnier-nk4": snapshot()}}):
            with self.assertRaises(CaptureError):
                validate_capture(json.dumps(value), EVENTS, {}, NOW)
        for changes in ({"complete": False}, {"date_start": "2027-02-06"},
                        {"checked_at": "2026-12-30T12:00:00"},
                        {"checked_at": "2026-12-01T00:00:00Z"},
                        {"checked_at": "2027-01-01T00:00:00Z"},
                        {"email": "not-allowed@example.com"}):
            with self.subTest(changes=changes), self.assertRaises(CaptureError):
                validate({ID: dict(snapshot(), **changes)})

    def test_invalid_competitions_reject_entire_batch(self):
        for row in (dict(name="Herren", type="singles", count=True),
                    dict(name="Herren", type="singles", count=-1),
                    dict(name="Mixed Aktive", type="singles", count=2),
                    dict(name="Herren Max Mustermann", type="singles", count=2),
                    dict(name="Herren", type="singles", count=1, player="private"),
                    dict(name="Herren", type="singles", count=1)):
            with self.subTest(row=row), self.assertRaises(CaptureError):
                validate({ID: snapshot(), OTHER: snapshot(date_start="2027-02-06", rows=ROWS+[row])})

    def test_older_and_incomplete_capture_cannot_replace_verified_record(self):
        old = validate({ID: snapshot(NOW-timedelta(hours=3))})
        with self.assertRaisesRegex(CaptureError, "capture_not_newer"):
            validate({ID: snapshot(NOW-timedelta(hours=4))}, old)
        with self.assertRaisesRegex(CaptureError, "capture_missing_previous_competitions"):
            validate({ID: snapshot(rows=ROWS[:-1])}, old)
        # A genuine drop in counts is allowed; a zero is a confirmed entry, not missing data.
        new_rows = copy.deepcopy(ROWS)
        new_rows[0]["count"] = 0
        self.assertEqual(validate({ID: snapshot(rows=new_rows)}, old)[ID]["singles"], 1)

    def test_skip_never_claims_new_attempt(self):
        old = validate({ID: snapshot(NOW-timedelta(hours=3))})[ID]
        self.assertEqual(retained_record(EVENTS[0], old, NOW), old)
        aged = retained_record(EVENTS[0], old, NOW+timedelta(days=2))
        self.assertEqual(aged["status"], "stale")
        self.assertEqual(aged["checked_at"], old["checked_at"])
        self.assertEqual(aged["attempted_at"], old["attempted_at"])
        self.assertEqual(aged["competitions"], old["competitions"])
        self.assertEqual((aged["singles"], aged["teams"]), (old["singles"], old["teams"]))
        missing = retained_record(EVENTS[1], None, NOW)
        self.assertEqual(missing["status"], "unavailable")
        self.assertNotIn("attempted_at", missing)
        self.assertNotIn("singles", missing)

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaisesRegex(CaptureError, "capture_duplicate_key"):
            validate_capture('{"events":{},"events":{}}', EVENTS, {}, NOW)

if __name__ == "__main__":
    unittest.main()
