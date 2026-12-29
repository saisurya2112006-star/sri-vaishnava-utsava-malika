"""Promote claims from the official Parakala Mutt date table into events.json.

Only the Mutt's own published India Thirunakshatra table is eligible.
Secondary city calendars and other imported candidates remain review-only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from event_logic import normalise_event_title, merge_source_claim

OFFICIAL_HOST = "www.parakalamatham.org"
OFFICIAL_PATH = "/thirunakshatra-aradhana-dates-india/"


def normalise_name(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).casefold()
    value = "".join(c for c in value if not unicodedata.combining(c))
    value = re.sub(r"\([^)]*\)", " ", value)
    value = re.sub(r"[^a-z0-9]+", " ", value)
    value = re.sub(r"\b(thirunakshatram|tirunakshatram|thirunaksatram|tirunaksatram)\b", " ", value)
    # Normalise common English transliteration of Sanskrit ś as "sh" vs "s".
    value = value.replace("sh", "s")
    return " ".join(value.split())


def stable_id(prefix: str, *parts: str) -> str:
    raw = "|".join(str(part).strip().casefold() for part in parts)
    return prefix + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def is_official_mutt_claim(candidate: dict) -> bool:
    from urllib.parse import urlparse
    parsed = urlparse(candidate.get("source_url", ""))
    return (
        candidate.get("authority") == "Parakāla Maṭham"
        and parsed.scheme == "https"
        and parsed.hostname == OFFICIAL_HOST
        and parsed.path.rstrip("/") == OFFICIAL_PATH.rstrip("/")
        and candidate.get("date_basis") == "official_mutt_published_civil_date"
        and candidate.get("source_label") == "Official Parakāla Maṭham Tirunakshatra & Aradhana Dates (India)"
    )


def collapse_exact_source_aliases(events: list[dict]) -> list[dict]:
    """Merge only same-date, same-authority, same-URL orthographic aliases."""
    output = []
    positions = {}
    for event in events:
        if not isinstance(event, dict):
            output.append(event)
            continue
        source = event.get("source_url", "")
        authority = event.get("authority", "")
        eligible = (
            authority == "Parakāla Maṭham"
            and source.startswith("https://" + OFFICIAL_HOST + OFFICIAL_PATH)
            and re.search(r"(?:thiru|tiru)nak", str(event.get("event_type", "")), re.I)
            and event.get("date")
        )
        if not eligible:
            output.append(event)
            continue
        key = (event["date"], authority, source, normalise_name(str(event.get("title", ""))))
        if key not in positions:
            positions[key] = len(output)
            event.setdefault("name_variants", [])
            if event.get("title") and event["title"] not in event["name_variants"]:
                event["name_variants"].append(event["title"])
            output.append(event)
            continue
        primary = output[positions[key]]
        variants = primary.setdefault("name_variants", [])
        for name in [event.get("title"), *event.get("name_variants", [])]:
            if name and name not in variants:
                variants.append(name)
        for field, value in (
            ("source_alias_claim_ids", event.get("claim_id")),
            ("source_alias_event_ids", event.get("event_id")),
        ):
            values = primary.setdefault(field, [])
            if value and value != primary.get("claim_id") and value != primary.get("event_id") and value not in values:
                values.append(value)
    return output


def promote(calendar: dict, candidate_payload: dict, verified_at: str | None = None) -> tuple[dict, int]:
    if not isinstance(calendar.get("events"), list):
        raise ValueError("events.json must contain an events array")
    candidates = candidate_payload.get("candidates", [])
    if not isinstance(candidates, list):
        raise ValueError("candidate payload must contain a candidates array")

    calendar["events"] = collapse_exact_source_aliases(calendar["events"])
    timestamp = verified_at or datetime.now(timezone.utc).isoformat()
    added = 0
    for candidate in candidates:
        if not isinstance(candidate, dict) or not is_official_mutt_claim(candidate):
            continue
        title = str(candidate.get("title", "")).strip()
        civil_date = str(candidate.get("date", "")).strip()
        if not title or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", civil_date):
            continue
        if re.search(r"ekadashi|ekadasi|dwadashi|dvadasi", title, re.I):
            continue

        source_url = candidate["source_url"]
        normal_title = normalise_name(title)
        # Match only the same date and normalized full title. Temple/place/name
        # qualifiers remain in the key, so same-date distinct observances survive.
        match = next((
            existing for existing in calendar["events"]
            if isinstance(existing, dict)
            and existing.get("date") == civil_date
            and normalise_name(str(existing.get("canonical_name") or existing.get("title", ""))) == normal_title
        ), None)
        if match is not None:
            if merge_source_claim(match, candidate):
                continue

        authority = candidate["authority"]
        event_id = stable_id("svm-parakala-", authority, normal_title)
        claim_id = stable_id("claim-parakala-", authority, civil_date, normal_title, source_url)
        event = {
            "date": civil_date,
            "title": title,
            "canonical_name": title,
            "name_variants": [title],
            "category": "Śrī Vaiṣṇava Thirunakṣatram",
            "event_type": "Thirunakṣatram",
            "details": "Date published in the official Parakāla Maṭham India Tirunakshatra & Aradhana Dates table.",
            "source": candidate["source_label"] + " — " + source_url,
            "source_label": candidate["source_label"],
            "source_url": source_url,
            "sources": [{"authority": candidate["authority"], "source_url": source_url, "source_label": candidate["source_label"]}],
            "source_year": str(candidate.get("source_year") or civil_date[:4]),
            "authority": authority,
            "source_region": "India (Maṭham-published calendar)",
            "event_id": event_id,
            "claim_id": claim_id,
            "date_basis": candidate["date_basis"],
            "region": "India (Maṭham-published calendar)",
            "identity_status": "verified",
            "announcement_group_id": None,
            "review_status": "verified",
            "verification": {
                "status": "verified",
                "method": "Automatically transcribed from the official Parakāla Maṭham India Thirunakshatra & Aradhana Dates table; the source is the issuing Maṭham's own published date list.",
                "verified_by": "SVM official-source calendar sync",
                "verified_at": timestamp,
                "notes": "Verification applies only to the date claim as published by Parakāla Maṭham for its own observance. It does not override another region's or institution's calendar."
            },
            "correction_history": [],
            "relationship": {"type": "standalone", "parent_event_id": None}
        }
        calendar["events"].append(event)
        added += 1

    calendar["events"].sort(key=lambda item: (item.get("date", ""), item.get("title", "").casefold()))
    return calendar, added


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--events", default="events.json")
    parser.add_argument("--candidates", default="source_candidates/parakala.json")
    args = parser.parse_args()
    events_path = Path(args.events)
    candidate_path = Path(args.candidates)
    calendar = json.loads(events_path.read_text(encoding="utf-8"))
    candidates = json.loads(candidate_path.read_text(encoding="utf-8"))
    updated, added = promote(calendar, candidates)
    events_path.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Official Parakāla sync: added {added} verified date claims to events.json.")


if __name__ == "__main__":
    main()
