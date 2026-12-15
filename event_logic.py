"""Conservative event identity, source-claim and announcement selection logic."""
from __future__ import annotations
import hashlib
import re
from collections import defaultdict
from datetime import date

EXCLUDED_TERMS = {"ekadashi", "ekādaśī", "dwadashi", "dvādaśī"}
ALLOWED_REVIEW_STATES = {"verified", "needs_review", "rejected", "superseded"}

def stable_key(*parts: str) -> str:
    raw = "|".join(str(p).strip() for p in parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()

def validate_event(event: dict) -> list[str]:
    errors = []
    for field in ("event_id", "claim_id", "date", "title", "category", "source", "review_status"):
        if not isinstance(event.get(field), str) or not event[field].strip():
            errors.append(f"missing_or_invalid:{field}")
    if event.get("review_status") not in ALLOWED_REVIEW_STATES:
        errors.append("invalid:review_status")
    try:
        parsed_date = date.fromisoformat(event.get("date", ""))
        if parsed_date.isoformat() != event.get("date"):
            errors.append("invalid:date_format_use_YYYY_MM_DD")
    except (TypeError, ValueError):
        errors.append("invalid:date")
    rel = event.get("relationship", {"type": "standalone", "parent_event_id": None})
    if not isinstance(rel, dict) or rel.get("type") not in {"standalone", "component", "part_of"}:
        errors.append("invalid:relationship")
    if isinstance(rel, dict) and rel.get("type") in {"component", "part_of"} and not rel.get("parent_event_id"):
        errors.append("missing:parent_event_id")
    return errors

def is_excluded(event: dict) -> bool:
    category = str(event.get("category", "")).casefold()
    title = str(event.get("title", "")).casefold()
    tags = " ".join(str(x).casefold() for x in event.get("tags", []))
    haystack = " ".join((category, title, tags))
    return any(re.search(r"(?<![\w])" + re.escape(term) + r"(?![\w])", haystack) for term in EXCLUDED_TERMS)

def announcement_key(event: dict) -> str:
    # Different source claims for the same event/date/basis are grouped;
    # different dates or date bases remain separate claims.
    return stable_key(event["event_id"], event["date"], event.get("date_basis", "unspecified"),
                      event.get("region", "unspecified"))

def select_announcements(events: list[dict], target_date: str) -> list[dict]:
    date.fromisoformat(target_date)
    grouped = {}
    for event in events:
        errors = validate_event(event)
        if errors:
            raise ValueError(f"Invalid event {event.get('title', '<untitled>')}: {', '.join(errors)}")
        if event["date"] != target_date or is_excluded(event):
            continue
        if event["review_status"] != "verified":
            continue
        key = announcement_key(event)
        if key not in grouped:
            grouped[key] = {
                "event_id": event["event_id"], "date": event["date"],
                "date_basis": event.get("date_basis", "unspecified"),
                "region": event.get("region", "unspecified"),
                "canonical_name": event.get("canonical_name") or event["title"],
                "titles": [], "categories": [], "details": [], "sources": [],
                "relationship": event.get("relationship", {"type": "standalone", "parent_event_id": None}),
            }
        item = grouped[key]
        for field, target in (("title", "titles"), ("category", "categories"),
                              ("details", "details"), ("source", "sources")):
            value = event.get(field)
            if value and value not in item[target]:
                item[target].append(value)
    # No title-based dedupe: event_id is the identity authority.
    return sorted(grouped.values(), key=lambda x: (x["canonical_name"].casefold(), x["event_id"]))
