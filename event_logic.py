"""Event identity, claim validation and announcement selection."""
from __future__ import annotations
import hashlib,re,unicodedata
from collections import defaultdict
from datetime import date
from urllib.parse import urlparse

ALLOWED_REVIEW_STATES={"verified","needs_review","rejected","superseded"}
ALLOWED_IDENTITY_STATES={"verified","needs_review"}
ALLOWED_RELATIONSHIPS={"standalone","component","part_of"}

def stable_key(*parts: str) -> str:
    return hashlib.sha256("|".join(str(p).strip() for p in parts).encode("utf-8")).hexdigest()

def normalise_event_title(value: str) -> str:
    """Conservative cross-calendar key; preserve names and temple qualifiers."""
    value=unicodedata.normalize("NFKD",str(value)).casefold()
    value="".join(c for c in value if not unicodedata.combining(c))
    value=re.sub(r"\(\s*\d+(?:st|nd|rd|th)?\s*\)"," ",value)
    value=re.sub(r"[^a-z0-9]+"," ",value)
    aliases={
        "jayanthi":"jayanti", "jayanti":"jayanti",
        "utsavam":"utsav", "utsava":"utsav", "utsav":"utsav",
        "thirunatchathiram":"thirunakshatram",
        "thirunakshatram":"thirunakshatram",
        "tirunakshatram":"thirunakshatram",
        "thirunaksatram":"thirunakshatram",
        "tirunaksatram":"thirunakshatram",
        "thirunakshathram":"thirunakshatram",
        "tirunakshathram":"thirunakshatram",
        "tondaradippodi":"tondaradipodi",
        "deshikendra":"desikendra",
        "brahmotsavam":"brahmotsav", "brahmotsav":"brahmotsav",
        "kalyanotsavam":"kalyanotsav", "kalyanotsav":"kalyanotsav",
        "theppotsavam":"theppotsav", "theppotsav":"theppotsav",
        "rathotsavam":"rathotsav", "rathotsav":"rathotsav",
    }
    tokens=[]
    for token in value.split():
        if token in {"sri","shri","sree"}:
            continue
        tokens.append(aliases.get(token,token))
    return " ".join(tokens)


def _normalise(value: str) -> str:
    return normalise_event_title(value)


def _event_context(event: dict) -> str:
    for field in ("temple_name","temple","venue","location","site","divya_desam"):
        value=event.get(field)
        if isinstance(value,str) and value.strip():
            return normalise_event_title(value)
    return ""


def _temple_specific_title(title: str) -> bool:
    words=set(normalise_event_title(title).split())
    # Common Jayanti/Jayanthi festivals are shared observances, not venue-specific
    # merely because a calendar appends the word "Utsavam".
    if "jayanti" in words:
        return False
    return bool(words & {"brahmotsav","utsav","purappadu","vahanam","thirumanjanam",
                         "sattumurai","kalyanotsav","theppotsav","float","rathotsav"})


def merge_matching_event(events: list[dict], incoming: dict) -> dict | None:
    """Merge a same-date title match only when venue identity is compatible.

    Shared sampradaya observances (e.g. an Azhwar/Acharya Thirunakshatram)
    may be attested by multiple institutions. Temple-specific utsavams require
    matching venue context; an identical generic title from two temples stays
    separate when the source records do not establish a common venue.
    """
    title=incoming.get("canonical_name") or incoming.get("title","")
    if not title or not incoming.get("date"):
        return None
    key=normalise_event_title(title)
    incoming_context=_event_context(incoming)
    for existing in events:
        if not isinstance(existing,dict) or existing.get("date")!=incoming.get("date"):
            continue
        existing_names=[existing.get("canonical_name"),existing.get("title"),
                        *existing.get("name_variants",[])]
        if not any(name and normalise_event_title(name)==key for name in existing_names):
            continue
        existing_context=_event_context(existing)
        if incoming_context and existing_context and incoming_context!=existing_context:
            continue
        if _temple_specific_title(title) and not (incoming_context and existing_context and incoming_context==existing_context):
            same_source=(existing.get("authority")==incoming.get("authority")
                         and existing.get("source_url")==incoming.get("source_url"))
            if not same_source:
                continue
        return existing if merge_source_claim(existing,incoming) else None
    return None


def merge_source_claim(existing: dict, incoming: dict) -> bool:
    """Append a distinct source record without replacing the canonical event."""
    url=incoming.get("source_url")
    authority=incoming.get("authority")
    if not isinstance(url,str) or not url.strip() or not isinstance(authority,str) or not authority.strip():
        return False
    sources=existing.setdefault("sources",[])
    if not isinstance(sources,list):
        sources=[]
        existing["sources"]=sources
    # Backfill the original legacy singular source before appending a new one.
    legacy_url=existing.get("source_url")
    legacy_authority=existing.get("authority")
    if legacy_url and legacy_authority:
        legacy={"authority":legacy_authority,"source_url":legacy_url,
                "source_label":existing.get("source_label","")}
        if legacy not in sources:
            sources.append(legacy)
    record={"authority":authority,"source_url":url,"source_label":incoming.get("source_label","")}
    if record not in sources:
        sources.append(record)
    existing.setdefault("name_variants",[])
    for name in (incoming.get("title"),*incoming.get("name_variants",[])):
        if name and name not in existing["name_variants"]:
            existing["name_variants"].append(name)
    return True

def is_excluded(event: dict) -> bool:
    tags=event.get("tags",[])
    if not isinstance(tags,list): tags=[]
    words=set(_normalise(" ".join([str(event.get("category","")),str(event.get("title","")),*map(str,tags)])).split())
    return bool(words & {"ekadashi","ekadasi","dwadashi","dvadasi"})

def validate_event(event: dict) -> list[str]:
    if not isinstance(event,dict): return ["invalid:event_not_object"]
    errors=[]
    required=("event_id","claim_id","date","title","category","source","review_status","identity_status","event_type","authority","source_label","source_region","date_basis")
    for field in required:
        if not isinstance(event.get(field),str) or not event[field].strip(): errors.append(f"missing_or_invalid:{field}")
    if event.get("review_status") not in ALLOWED_REVIEW_STATES: errors.append("invalid:review_status")
    if event.get("identity_status") not in ALLOWED_IDENTITY_STATES: errors.append("invalid:identity_status")
    try:
        parsed=date.fromisoformat(event.get("date",""))
        if parsed.isoformat()!=event.get("date"): errors.append("invalid:date_format_use_YYYY_MM_DD")
    except (TypeError,ValueError): errors.append("invalid:date")
    url=event.get("source_url")
    if url is None:
        if event.get("review_status")=="verified": errors.append("verified_event_missing_source_url")
    elif not isinstance(url,str) or urlparse(url).scheme not in {"http","https"} or not urlparse(url).netloc:
        errors.append("invalid:source_url")
    rel=event.get("relationship")
    if not isinstance(rel,dict) or rel.get("type") not in ALLOWED_RELATIONSHIPS: errors.append("invalid:relationship")
    elif rel.get("type") in {"component","part_of"} and not rel.get("parent_event_id"): errors.append("missing:parent_event_id")
    verification=event.get("verification")
    if not isinstance(verification,dict): errors.append("invalid:verification")
    elif event.get("review_status")=="verified":
        if verification.get("status")!="verified" or not verification.get("method") or not verification.get("verified_by") or not verification.get("verified_at"): errors.append("verified_event_missing_verification_audit")
    group=event.get("announcement_group_id")
    if group is not None and (not isinstance(group,str) or not group.strip()): errors.append("invalid:announcement_group_id")
    if event.get("review_status")=="verified" and event.get("identity_status")!="verified": errors.append("verified_event_identity_not_verified")
    return errors

def validate_dataset(events: list[dict]) -> list[str]:
    if not isinstance(events,list): return ["events_not_a_list"]
    errors=[];claims={};ids=defaultdict(list);group_owners=defaultdict(set)
    for i,event in enumerate(events):
        for err in validate_event(event):
            label=event.get("title","<untitled>") if isinstance(event,dict) else "<invalid>"
            errors.append(f"events[{i}] {label}: {err}")
        if not isinstance(event,dict): continue
        claim=event.get("claim_id")
        if claim:
            if claim in claims: errors.append(f"duplicate_claim_id:{claim}:events[{claims[claim]}],events[{i}]")
            else: claims[claim]=i
        if event.get("event_id"): ids[event["event_id"]].append((i,event))
        if event.get("announcement_group_id"): group_owners[event["announcement_group_id"]].add(event.get("event_id"))
    for event_id,records in ids.items():
        if len(records)>1 and any(e.get("identity_status")!="verified" for _,e in records):
            errors.append(f"unreviewed_event_id_reused:{event_id}")
        groups={e.get("announcement_group_id") for _,e in records if e.get("announcement_group_id")}
        if len(groups)>1: errors.append(f"conflicting_announcement_groups:{event_id}")
    for group_id,owners in group_owners.items():
        if len(owners)>1: errors.append(f"announcement_group_spans_multiple_event_ids:{group_id}")
    known=set(ids)
    for i,event in enumerate(events):
        if not isinstance(event,dict): continue
        rel=event.get("relationship",{})
        parent=rel.get("parent_event_id") if isinstance(rel,dict) else None
        if parent and parent not in known: errors.append(f"missing_parent_event:{event.get('event_id')}:{parent}")
        if parent==event.get("event_id"): errors.append(f"self_parent_reference:{event.get('event_id')}")
    parents={e.get("event_id"):e.get("relationship",{}).get("parent_event_id") for e in events if isinstance(e,dict) and isinstance(e.get("relationship"),dict)}
    for start in parents:
        seen=set();node=start
        while node:
            if node in seen: errors.append(f"parent_cycle:{start}");break
            seen.add(node);node=parents.get(node)
    return errors

def announcement_key(event: dict) -> str:
    identity=event.get("announcement_group_id") or event.get("event_id") or event["claim_id"]
    return stable_key(identity,event["date"],event.get("date_basis","unspecified"),event.get("source_region","unspecified"))

def select_announcements(events: list[dict], target_date: str) -> list[dict]:
    parsed=date.fromisoformat(target_date)
    if parsed.isoformat()!=target_date: raise ValueError("target_date must use YYYY-MM-DD")
    errors=validate_dataset(events)
    if errors: raise ValueError("Invalid calendar dataset: "+"; ".join(errors))
    grouped={}
    for event in events:
        if event["date"]!=target_date or is_excluded(event): continue
        # "needs_review" is informational only: it never blocks an event with a
        # usable source. Explicitly rejected or superseded claims remain excluded.
        if event.get("review_status") in {"rejected","superseded"}: continue
        source_url=event.get("source_url")
        if not isinstance(source_url,str) or urlparse(source_url).scheme not in {"http","https"} or not urlparse(source_url).netloc: continue
        key=announcement_key(event)
        if key not in grouped:
            grouped[key]={"event_id":event["event_id"],"date":event["date"],"date_basis":event["date_basis"],"region":event["source_region"],"canonical_name":event.get("canonical_name") or event["title"],"titles":[],"categories":[],"details":[],"sources":[],"claim_ids":[],"announcement_group_id":event.get("announcement_group_id"),"relationship":event["relationship"]}
        item=grouped[key]
        for field,target in (("title","titles"),("category","categories"),("details","details"),("claim_id","claim_ids")):
            value=event.get(field)
            if value and value not in item[target]: item[target].append(value)
        source_records=event.get("sources")
        if isinstance(source_records,list) and source_records:
            for record in source_records:
                if not isinstance(record,dict):
                    continue
                record_url=record.get("source_url")
                if not isinstance(record_url,str) or urlparse(record_url).scheme not in {"http","https"}:
                    continue
                parts=[record.get("authority",""),record.get("source_label",""),record_url]
                source_entry=" — ".join(str(part) for part in parts if part)
                if source_entry and source_entry not in item["sources"]:
                    item["sources"].append(source_entry)
        else:
            source_entry=event.get("source_label","")
            if source_url: source_entry += " — " + source_url
            if source_entry and source_entry not in item["sources"]:
                item["sources"].append(source_entry)
    return sorted(grouped.values(),key=lambda x:(x["canonical_name"].casefold(),x["event_id"]))

if __name__=="__main__":
    import argparse,json,sys
    parser=argparse.ArgumentParser(description="Validate SVM calendar data")
    parser.add_argument("--validate",metavar="JSON_FILE")
    args=parser.parse_args()
    if args.validate:
        with open(args.validate,encoding="utf-8") as h: payload=json.load(h)
        errors=validate_dataset(payload.get("events"))
        if errors: print("\n".join(errors),file=sys.stderr);raise SystemExit(1)
        print(f"Validated {len(payload['events'])} event records; verification state preserved.")
