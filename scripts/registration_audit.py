#!/usr/bin/env python3
"""Read-only comparison of public aggregate feeds and preview of validated captures."""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from registration_capture import CaptureError, competition_key, unique_object, validate_capture

ROOT = Path(__file__).resolve().parents[1]
FEED = ROOT / "public/data/tournament-registrations.json"


def read_feed(path):
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if (not isinstance(data, dict) or set(data) != {"version", "updated_at", "events"}
            or type(data["version"]) is not int or data["version"] != 1 or not isinstance(data["events"], dict)
            or not all(re.fullmatch(r"turnier-[a-z0-9-]+", key)
                       for key in data["events"])):
        raise ValueError("invalid_public_feed")
    return data


def aggregate(item):
    if item is None:
        return None
    return {key: item.get(key) for key in
            ("date_start", "status", "checked_at", "singles", "teams")}


def competition_counts(item):
    return {competition_key(row): row["count"] for row in
            (item or {}).get("competitions", [])}


def record_diff(before, after):
    old_rows, new_rows = competition_counts(before), competition_counts(after)
    rows = []
    for key in sorted(old_rows.keys() | new_rows.keys()):
        old, new = old_rows.get(key), new_rows.get(key)
        if old != new:
            rows.append({"competition": key[0], "type": key[1],
                         "before": old, "after": new,
                         "delta": new - old if old is not None and new is not None else None})
    return {"before": aggregate(before), "after": aggregate(after),
            "competition_changes": rows}


def compare_feeds(expected, observed):
    before, after = observed["events"], expected["events"]
    return {
        "match": expected == observed,
        "expected_updated_at": expected["updated_at"],
        "observed_updated_at": observed["updated_at"],
        "differences": {
            event_id: record_diff(before.get(event_id), after.get(event_id))
            for event_id in sorted(before.keys() | after.keys())
            if before.get(event_id) != after.get(event_id)
        },
    }


def preview_capture(raw, events, previous, now):
    """Reuse the actual capture validator; never write a file or contact nuLiga."""
    captures = validate_capture(raw, events, previous, now)
    return {
        "mode": "preview_only",
        "event_count": len(captures),
        "events": {
            event_id: record_diff(previous.get(event_id), captures[event_id])
            for event_id in sorted(captures)
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected", type=Path, default=FEED,
                        help="public aggregate JSON from the current checkout")
    sub = parser.add_subparsers(dest="mode", required=True)
    compare = sub.add_parser("compare", help="compare two downloaded public feeds")
    compare.add_argument("observed", type=Path)
    preview = sub.add_parser("preview", help="validate aggregate capture before upload")
    preview.add_argument("capture", type=Path)
    args = parser.parse_args()
    try:
        expected = read_feed(args.expected)
        if args.mode == "compare":
            report = compare_feeds(expected, read_feed(args.observed))
            code = 0 if report["match"] else 1
        else:
            # The existing catalogue derives IDs from website pages and excludes past
            # tournaments. Import lazily; compare mode needs only the standard library.
            from sync_tournament_registrations import catalogue
            now = datetime.now(timezone.utc)
            today = now.astimezone(ZoneInfo("Europe/Berlin")).date()
            report = preview_capture(args.capture.read_text(encoding="utf-8"),
                                     catalogue(today), expected["events"], now)
            code = 0
    except Exception as exc:
        # Fixed diagnostics only; never echo file contents, credentials or URLs.
        detail = str(exc) if isinstance(exc, CaptureError) else type(exc).__name__
        print(json.dumps({"error": detail}), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
