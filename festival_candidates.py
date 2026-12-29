"""Generate review-only festival candidates from reviewed Panchanga rules.

Candidates are never verified or announced by this module. A source-backed,
tradition-specific rule is required even to create a candidate.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
RULES_PATH=ROOT/"festival_rules.json"
PANCHANGA_DIR=ROOT/"panchanga"
OUTPUT=ROOT/"festival_candidates.json"
REQUIRED_RULE_FIELDS=("rule_id","title","event_type","category","authority","source_url","source_label","region","condition","review_status")

def validate_rule(rule):
    errors=[]
    if not isinstance(rule,dict): return ["rule_not_object"]
    for field in REQUIRED_RULE_FIELDS:
        value=rule.get(field)
        if field=="condition":
            if not isinstance(value,dict): errors.append("missing_or_invalid:"+field)
        elif not isinstance(value,str) or not value.strip():
            errors.append("missing_or_invalid:"+field)
    if rule.get("review_status") not in {"verified","needs_review"}: errors.append("invalid:review_status")
    source=rule.get("source_url","")
    if not source.startswith(("https://","http://")): errors.append("invalid:source_url")
    return errors

def matches(record,condition):
    for key in ("tithi_number","paksha","nakshatra_number","masa_number","adhika_masa","tamil_month"):
        if key in condition and condition[key] is not None and condition[key]!=record.get(key): return False
    locations=condition.get("location_ids")
    if locations and record.get("location_id") not in locations: return False
    return True

def candidate_id(rule_id,civil_date,location_id):
    raw="|".join((rule_id,civil_date,location_id))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]

def skipped_tithi_matches(record,next_record,condition):
    """Match a target tithi that occurred between successive local sunrises."""
    if not condition.get("allow_skipped_tithi"):
        return False
    target=condition.get("tithi_number")
    if not isinstance(target,int):
        return False
    if record.get("tithi_number") != target-1 or next_record.get("tithi_number") != target+1:
        return False
    for key in ("paksha","masa_number","adhika_masa","tamil_month"):
        expected=condition.get(key)
        if expected is not None and record.get(key) != expected:
            return False
        if record.get(key) != next_record.get(key):
            return False
    locations=condition.get("location_ids")
    if locations and (record.get("location_id") not in locations or next_record.get("location_id") != record.get("location_id")):
        return False
    return True

def build_candidates(rules_payload,snapshot_paths,year=None):
    rules=rules_payload.get("rules",[])
    errors=[]
    for index,rule in enumerate(rules):
        errors.extend(f"rules[{index}]:{error}" for error in validate_rule(rule))
    if errors: raise ValueError("Invalid festival rules: "+"; ".join(errors))
    candidates=[]
    for path in sorted(snapshot_paths):
        payload=json.loads(Path(path).read_text(encoding="utf-8"))
        records=payload.get("records",[])
        for index,record in enumerate(records):
            if year is not None and not str(record.get("civil_date","")).startswith(f"{year:04d}-"):
                continue
            next_record=records[index+1] if index+1<len(records) else None
            for rule in rules:
                condition=rule["condition"]
                if matches(record,condition):
                    selection="tithi_at_local_sunrise"
                elif next_record is not None and skipped_tithi_matches(record,next_record,condition):
                    selection="target_tithi_skipped_between_successive_sunrises"
                else:
                    continue
                secondary=rule.get("secondary_nakshatra")
                secondary_match=(secondary is None or record.get("nakshatra_number")==secondary.get("number"))
                candidates.append({
                    "candidate_id":candidate_id(rule["rule_id"],record["civil_date"],record["location_id"]),
                    "date":record["civil_date"],"title":rule["title"],"event_type":rule["event_type"],
                    "category":rule["category"],"authority":rule["authority"],"source_url":rule["source_url"],
                    "source_label":rule["source_label"],"region":rule["region"],"location_id":record["location_id"],
                    "panchanga_reference":{key:record.get(key) for key in ("tithi_number","paksha","nakshatra_number","masa_number","adhika_masa","tamil_month")},
                    "tithi_selection":selection,
                    "target_tithi_number":condition.get("tithi_number"),
                    "secondary_nakshatra":secondary,
                    "secondary_nakshatra_at_sunrise":secondary_match,
                    "rule_note":rule.get("rule_note"),
                    "rule_id":rule["rule_id"],"rule_review_status":rule["review_status"],
                    "review_status":"needs_review","identity_status":"needs_review","announcement_eligible":False
                })
    return sorted(candidates,key=lambda item:(item["date"],item["location_id"],item["title"]))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--rules",default=str(RULES_PATH))
    parser.add_argument("--panchanga-dir",default=str(PANCHANGA_DIR))
    parser.add_argument("--output",default=str(OUTPUT))
    parser.add_argument("--year",type=int,default=None,help="Include only records in this Gregorian year.")
    args=parser.parse_args()
    rules=json.loads(Path(args.rules).read_text(encoding="utf-8"))
    paths=list(Path(args.panchanga_dir).glob("*.json"))
    candidates=build_candidates(rules,paths,args.year)
    result={"schema_version":1,"generated_from_rules":len(rules.get("rules",[])),"year_filter":args.year,"candidate_count":len(candidates),
            "policy":"Candidates require human/authority review; never auto-verified or announced.","candidates":candidates}
    Path(args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+chr(10),encoding="utf-8")
    print(f"Generated {len(candidates)} review-only candidates from {len(rules.get('rules',[]))} rules" + (f" for {args.year}." if args.year else "."))

if __name__=="__main__": main()
