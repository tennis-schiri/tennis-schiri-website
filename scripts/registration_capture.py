"""Validate a batch of aggregate registration counts from an authorized operator.

Raw nuLiga exports, credentials, names and session material must stay local.
Only tournament IDs, competition labels, counts and observation timestamps are
accepted. A capture is atomic: an incomplete or invalid batch changes nothing.
"""
from datetime import datetime, timedelta, timezone
import json
import re

FRESH_FOR = timedelta(hours=36)
CATEGORY = re.compile(
    r"(?:Senioren |Seniorinnen )?(?:Herren|Damen|Mixed|Jungen|Mädchen|Junioren|Juniorinnen|"
    r"U\s?\d{1,2}|[MW]U\d{1,2})(?:\s+(?:U?\d{1,2}|männlich|weiblich|Aktive|"
    r"offen|Einzel|Doppel|Mixed))*", re.I)


class CaptureError(ValueError):
    """Fixed diagnostic codes; never includes operator input."""


def parse_stamp(value):
    if not isinstance(value, str):
        raise CaptureError("capture_timestamp")
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError()
        return stamp.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise CaptureError("capture_timestamp") from None


def matching_record(event, previous):
    return bool(previous and previous.get("source") == event["source"]
                and previous.get("date_start") == event["date"].isoformat()
                and previous.get("checked_at")
                and isinstance(previous.get("competitions"), list)
                and previous["competitions"])


def retained_record(event, previous, now):
    """No request was attempted: retain the real timestamps, not today's date."""
    if matching_record(event, previous):
        result = dict(previous)
        try:
            age = now - parse_stamp(result["checked_at"])
            if age > FRESH_FOR or age < -timedelta(minutes=5):
                result["status"] = "stale"
        except CaptureError:
            result["status"] = "stale"
        return result
    result = dict(source=event["source"], date_start=event["date"].isoformat(),
                  status="unavailable")
    if previous and previous.get("source") == event["source"] and previous.get("date_start") == result["date_start"] and previous.get("attempted_at"):
        result["attempted_at"] = previous["attempted_at"]
    return result


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise CaptureError("capture_duplicate_key")
        result[key] = value
    return result


def competition_key(row):
    return (" ".join(row["name"].split()).casefold(), row["type"])


def validate_capture(raw, events, previous, now):
    if not raw or len(raw) > 60_000:
        raise CaptureError("capture_missing_or_too_large")
    try:
        payload = json.loads(raw, object_pairs_hook=unique_object)
    except (ValueError, TypeError) as exc:
        if isinstance(exc, CaptureError):
            raise
        raise CaptureError("capture_json") from None
    if not isinstance(payload, dict) or set(payload) != {"events"}:
        raise CaptureError("capture_schema")
    batch = payload["events"]
    allowed = {e["id"]: e for e in events if e["source"] == "nuliga"}
    if not isinstance(batch, dict) or not batch or not set(batch) <= set(allowed):
        raise CaptureError("capture_event")
    result = {}
    for event_id, capture in batch.items():
        event = allowed[event_id]
        if (not isinstance(capture, dict) or set(capture) !=
                {"date_start", "checked_at", "complete", "competitions"}):
            raise CaptureError("capture_event_schema")
        if capture["date_start"] != event["date"].isoformat():
            raise CaptureError("capture_event_date")
        if capture["complete"] is not True:
            raise CaptureError("capture_not_complete")
        checked = parse_stamp(capture["checked_at"])
        if not now - FRESH_FOR <= checked <= now + timedelta(minutes=5):
            raise CaptureError("capture_age")
        old = previous.get(event_id)
        if matching_record(event, old) and checked <= parse_stamp(old["checked_at"]):
            raise CaptureError("capture_not_newer")
        rows = capture["competitions"]
        if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
            raise CaptureError("capture_competitions")
        clean = []
        for row in rows:
            if not isinstance(row, dict) or set(row) != {"name", "type", "count"}:
                raise CaptureError("capture_competition_schema")
            name = row["name"]
            if not isinstance(name, str) or not 1 <= len(name) <= 70 or not CATEGORY.fullmatch(name):
                raise CaptureError("capture_competition_label")
            name = " ".join(name.split())
            kind, count = row["type"], row["count"]
            expected_team = bool(re.search(r"\b(?:Mixed|Doppel)\b", name, re.I))
            if kind not in ("singles", "teams") or (kind == "teams") != expected_team:
                raise CaptureError("capture_competition_type")
            if type(count) is not int or not 0 <= count <= 10000:
                raise CaptureError("capture_count")
            clean.append(dict(name=name, type=kind, count=count))
        keys = {competition_key(row) for row in clean}
        if len(keys) != len(clean) or sum(row["count"] for row in clean) > 10000:
            raise CaptureError("capture_duplicate_or_range")
        # Never replace a complete snapshot with a partial category list. A
        # deliberately changed competition catalogue needs a separate review.
        if matching_record(event, old) and not {
                competition_key(row) for row in old["competitions"]} <= keys:
            raise CaptureError("capture_missing_previous_competitions")
        stamp = checked.isoformat(timespec="seconds")
        result[event_id] = dict(source="nuliga", date_start=capture["date_start"],
                                status="current", checked_at=stamp, attempted_at=stamp,
                                competitions=clean, capture="manual",
                                singles=sum(row["count"] for row in clean if row["type"] == "singles"),
                                teams=sum(row["count"] for row in clean if row["type"] == "teams"))
    return result
