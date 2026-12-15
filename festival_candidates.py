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
        if not isinstance(rule.get(field),str) or not rule[field].strip():
            errors.append("missing_or_invalid:"+field)
    if rule.get("review_status") not in {"verified","needs_review"}:
        errors.append("invalid:review_status")
    source=rule.get("source_url","")
    if not source.startswith(("https://","http://")):
        errors.append("invalid:source_url")
    if not isinstance(rule.get("condition"),dict):
        errors.append("invalid:condition")
    return errors

def matches(record, condition):
    for key in ("tithi_number","paksha","nakshatra_number","masa_number","adhika_masa"):
        if key in condition and condition[key] != record.get(key):
            return False
    locations=condition.get("location_ids")
    if locations and record.get("location_id") not in locations:
        return False
    return True

def candidate_id(rule_id, civil_date, location_id):
    raw="|".join((rule_id,civil_date,location_id))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]

def build_candidates(rules_payload, snapshot_paths):
    rules=rules_payload.get("rules",[])
    errors=[]
    for index,rule in enumerate(rules):
        for error in validate_rule(rule):
            errors.append(f"rules[{index}]:{error}")
    if errors:
        raise ValueError("Invalid festival rules: "+"; ".join(errors))
    candidates=[]
    for path in sorted(snapshot_paths):
        payload=json.loads(Path(path).read_text(encoding="utf-8"))
        for record in payload.get("records",[]):
            for rule in rules:
                if not matches(record,rule["condition"]):
                    continue
                cid=candidate_id(rule["rule_id"],record["civil_date"],record["location_id"])
                candidates.append({
                    "candidate_id":cid,
                    "date":record["civil_date"],
                    "title":rule["title"],
                    "event_type":rule["event_type"],
                    "category":rule["category"],
                    "authority":rule["authority"],
                    "source_url":rule["source_url"],
                    "source_label":rule["source_label"],
                    "region":rule["region"],
                    "location_id":record["location_id"],
                    "panchanga_reference":{
                        "tithi_number":record["tithi_number"],
                        "paksha":record["paksha"],
                        "nakshatra_number":record["nakshatra_number"],
                        "masa_number":record["masa_number"],
                        "adhika_masa":record["adhika_masa"]
                    },
                    "rule_id":rule["rule_id"],
                    "rule_review_status":rule["review_status"],
                    "review_status":"needs_review",
                    "identity_status":"needs_review",
                    "announcement_eligible":False
                })
    candidates.sort(key=lambda item:(item["date"],item["location_id"],item["title"]))
    return candidates

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--rules",default=str(RULES_PATH))
    parser.add_argument("--panchanga-dir",default=str(PANCHANGA_DIR))
    parser.add_argument("--output",default=str(OUTPUT))
    args=parser.parse_args()
    rules=json.loads(Path(args.rules).read_text(encoding="utf-8"))
    paths=list(Path(args.panchanga_dir).glob("*.json"))
    candidates=build_candidates(rules,paths)
    result={
        "schema_version":1,
        "generated_from_rules":len(rules.get("rules",[])),
        "candidate_count":len(candidates),
        "policy":"Candidates require human/authority review; never auto-verified or announced.",
        "candidates":candidates
    }
    Path(args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+chr(10),encoding="utf-8")
    print(f"Generated {len(candidates)} review-only candidates from {len(rules.get('rules',[]))} rules.")

if __name__=="__main__":
    main()
