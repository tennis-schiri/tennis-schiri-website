import copy
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from registration_audit import audit_transition, compare_feeds, preview_capture
from registration_capture import CaptureError, validate_capture
from test_registration_capture import EVENTS, NOW, ID, OTHER, ROWS, snapshot


def raw(capture):
    return json.dumps({"events": capture})


class RegistrationAuditTests(unittest.TestCase):
    def setUp(self):
        self.old = validate_capture(raw({ID: snapshot(NOW - timedelta(hours=1))}),
                                    EVENTS, {}, NOW)

    def test_equal_counts_new_observation(self):
        report = preview_capture(raw({ID: snapshot()}), EVENTS, self.old, NOW)
        change = report["events"][ID]
        self.assertEqual(change["competition_changes"], [])
        self.assertEqual(change["before"]["singles"], change["after"]["singles"])
        self.assertNotEqual(change["before"]["checked_at"], change["after"]["checked_at"])

    def test_add_and_withdrawal_separated_by_type(self):
        rows = copy.deepcopy(ROWS)
        rows[0]["count"] += 1
        rows[-1]["count"] -= 1
        result = preview_capture(raw({ID: snapshot(rows=rows)}), EVENTS, self.old, NOW)
        event = result["events"][ID]
        self.assertEqual(event["after"]["singles"], 7)
        self.assertEqual(event["after"]["teams"], 1)
        self.assertEqual({row["type"]: row["delta"] for row in event["competition_changes"]},
                         {"singles": 1, "teams": -1})

    def test_no_baseline_is_not_zero(self):
        result = preview_capture(raw({OTHER: snapshot(date_start="2027-02-06")}),
                                 EVENTS, self.old, NOW)["events"][OTHER]
        self.assertIsNone(result["before"])
        self.assertTrue(all(c["before"] is None and c["delta"] is None
                            for c in result["competition_changes"]))

    def test_replay_duplicate_partial_rejected_and_previous_untouched(self):
        before = copy.deepcopy(self.old)
        for capture in (snapshot(NOW - timedelta(hours=1)),
                        snapshot(rows=ROWS + [ROWS[0]]),
                        snapshot(rows=ROWS[:-1])):
            with self.assertRaises(CaptureError):
                preview_capture(raw({ID: capture}), EVENTS, self.old, NOW)
            self.assertEqual(self.old, before)

    def test_feed_exact_match_and_stale_status(self):
        expected = {"version": 1, "updated_at": NOW.isoformat(), "events": self.old}
        actual = copy.deepcopy(expected)
        self.assertTrue(compare_feeds(expected, actual)["match"])
        actual["events"][ID]["status"] = "stale"
        report = compare_feeds(expected, actual)
        self.assertFalse(report["match"])
        self.assertEqual(report["differences"][ID]["before"]["status"], "stale")
        self.assertEqual(report["differences"][ID]["after"]["status"], "current")
        self.assertEqual(report["differences"][ID]["competition_changes"], [])

    def test_transition_honest_retention_and_new_capture(self):
        old = {"events": self.old}
        today = NOW.date()
        retained = copy.deepcopy(old)
        retained["events"][ID]["status"] = "stale"
        result = audit_transition(old, retained, "public", today)
        self.assertTrue(result["ok"])
        self.assertEqual(result["sources"]["nuliga"]["new_observations"], 0)
        new = {"events": validate_capture(raw({ID: snapshot()}), EVENTS, self.old, NOW)}
        self.assertTrue(audit_transition(old, new, "capture", today)["ok"])
        self.assertFalse(audit_transition(old, new, "public", today)["ok"])

    def test_transition_rejects_lost_category_and_unverified_count(self):
        old = {"events": self.old}
        new = {"events": validate_capture(raw({ID: snapshot()}), EVENTS, self.old, NOW)}
        new["events"][ID]["competitions"].pop()
        self.assertFalse(audit_transition(old, new, "authorized", NOW.date())["ok"])
        changed = copy.deepcopy(old)
        changed["events"][ID]["competitions"][0]["count"] += 1
        self.assertFalse(audit_transition(old, changed, "public", NOW.date())["ok"])

    def test_transition_rejects_missing_future_event_and_observation_loss(self):
        old = {"events": self.old}
        self.assertFalse(audit_transition(old, {"events": {}}, "public", NOW.date())["ok"])
        self.assertTrue(audit_transition(old, {"events": {}}, "public",
                                         NOW.date() + timedelta(days=100))["ok"])
        new = copy.deepcopy(old)
        del new["events"][ID]["checked_at"]
        self.assertFalse(audit_transition(old, new, "public", NOW.date())["ok"])

    def test_cli_mismatch_and_match_are_read_only(self):
        script = Path(__file__).with_name("registration_audit.py")
        with tempfile.TemporaryDirectory() as tmp:
            expected, actual = Path(tmp)/"expected.json", Path(tmp)/"actual.json"
            feed = {"version": 1, "updated_at": NOW.isoformat(), "events": self.old}
            expected.write_text(json.dumps(feed))
            actual.write_text(json.dumps(dict(feed, updated_at="different")))
            previous = (expected.read_bytes(), actual.read_bytes())
            cmd = [sys.executable, str(script), "--expected", str(expected), "compare", str(actual)]
            result = subprocess.run(cmd, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 1)
            self.assertFalse(json.loads(result.stdout)["match"])
            self.assertEqual(previous, (expected.read_bytes(), actual.read_bytes()))
            actual.write_bytes(expected.read_bytes())
            result = subprocess.run(cmd, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0)
            self.assertTrue(json.loads(result.stdout)["match"])


if __name__ == "__main__":
    unittest.main()
