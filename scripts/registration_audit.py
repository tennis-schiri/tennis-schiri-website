#!/usr/bin/env python3
"""Read-only comparison of public aggregate feeds and preview of validated captures."""
import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from registration_capture import CaptureError, competition_key, parse_stamp, unique_object, validate_capture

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


def audit_transition(previous, candidate, mode, today):
    """Check that the batch cannot erase or falsely refresh verified observations."""
    if mode not in ("public", "capture", "authorized"):
        raise ValueError("invalid_mode")
    before, after = previous["events"], candidate["events"]
    violations = []
    summary = {}
    for event_id in sorted(before.keys() | after.keys()):
        old, new = before.get(event_id), after.get(event_id)
        if new is None:
            if old["date_start"] >= today.isoformat():
                violations.append([event_id, "future_event_removed"])
            continue
        source = new["source"]
        stats = summary.setdefault(source, {"new_observations": 0, "retained": 0,
                                            "stale_or_unavailable": 0})
        if new["status"] != "current":
            stats["stale_or_unavailable"] += 1
        if old is not None and (old["source"], old["date_start"]) != (source, new["date_start"]):
            violations.append([event_id, "event_identity_changed"])
            continue
        old_stamp = parse_stamp(old["checked_at"]) if old and old.get("checked_at") else None
        new_stamp = parse_stamp(new["checked_at"]) if new.get("checked_at") else None
        fresh = new_stamp is not None and (old_stamp is None or new_stamp > old_stamp)
        if fresh:
            stats["new_observations"] += 1
        else:
            stats["retained"] += 1
        if old_stamp is not None:
            if new_stamp is None or new_stamp < old_stamp:
                violations.append([event_id, "observation_lost_or_older"])
            elif not fresh:
                for key in ("competitions", "singles", "teams", "capture"):
                    if old.get(key) != new.get(key):
                        violations.append([event_id, "counts_changed_without_observation"])
                        break
                if old["status"] == "stale" and new["status"] == "current":
                    violations.append([event_id, "stale_marked_current_without_observation"])
            elif not competition_counts(old).keys() <= competition_counts(new).keys():
                violations.append([event_id, "previous_competition_missing"])
        if mode == "public" and source == "nuliga":
            # The protected source is not contacted in public mode.
            if fresh or new.get("attempted_at") != (old or {}).get("attempted_at"):
                violations.append([event_id, "paused_source_reported_as_attempted"])
        if mode == "capture" and source != "nuliga" and fresh:
            violations.append([event_id, "capture_wrong_source"])
    return {"ok": not violations, "mode": mode, "sources": summary, "violations": violations}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected", type=Path, default=FEED,
                        help="public aggregate JSON from the current checkout")
    sub = parser.add_subparsers(dest="mode", required=True)
    compare = sub.add_parser("compare", help="compare two downloaded public feeds")
    compare.add_argument("observed", type=Path)
    preview = sub.add_parser("preview", help="validate aggregate capture before upload")
    preview.add_argument("capture", type=Path)
    transition = sub.add_parser("transition", help="validate previous and proposed feeds before publishing")
    transition.add_argument("previous", type=Path)
    transition.add_argument("--mode", dest="source_mode", choices=("public", "capture", "authorized"), required=True)
    args = parser.parse_args()
    try:
        expected = read_feed(args.expected)
        if args.mode == "compare":
            report = compare_feeds(expected, read_feed(args.observed))
            code = 0 if report["match"] else 1
        elif args.mode == "transition":
            today = datetime.now(ZoneInfo("Europe/Berlin")).date()
            report = audit_transition(read_feed(args.previous), expected, args.source_mode, today)
            code = 0 if report["ok"] else 1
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
