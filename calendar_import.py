"""Import an authorised ICS calendar into review-only SVM candidates.

This tool never writes to events.json and never verifies or announces imported dates.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
from datetime import datetime, date

def unescape_ics(value: str) -> str:
    return (value.replace(r"\\n", "\n").replace(r"\\,", ",")
            .replace(r"\\;", ";").replace(r"\\\\", "\\"))

def unfold(text: str) -> list[str]:
    lines=[]
    for raw in text.replace("\r\n","\n").replace("\r","\n").split("\n"):
        if raw.startswith((" ","\t")) and lines:
            lines[-1] += raw[1:]
        else:
            lines.append(raw)
    return lines

def parse_property(line: str):
    if ":" not in line:
        return None, None, None
    left,value=line.split(":",1)
    bits=left.split(";")
    name=bits[0].upper()
    params={}
    for bit in bits[1:]:
        if "=" in bit:
            key,val=bit.split("=",1)
            params[key.upper()]=val.strip('"')
    return name,params,value

def parse_ics(text: str, *, authority: str, source_url: str,
              source_label: str, source_year: str, region: str) -> list[dict]:
    lines=unfold(text)
    events=[]
    current=None
    for line in lines:
        if line.upper()=="BEGIN:VEVENT":
            current={}
            continue
        if line.upper()=="END:VEVENT":
            if current is not None:
                start=current.get("DTSTART")
                summary=current.get("SUMMARY")
                if start and summary:
                    raw_date=start[2]
                    if re.fullmatch(r"\d{8}",raw_date):
                        event_date=date(int(raw_date[:4]),int(raw_date[4:6]),int(raw_date[6:8])).isoformat()
                        date_kind="all_day_ics_date"
                    else:
                        match=re.match(r"(\d{4})(\d{2})(\d{2})T",raw_date)
                        if not match:
                            current=None
                            continue
                        event_date=date(int(match.group(1)),int(match.group(2)),int(match.group(3))).isoformat()
                        date_kind="timed_ics_local_date_requires_timezone_review"
                    uid=current.get("UID",("",{},summary))[2]
                    raw_id="|".join((authority,uid,event_date,source_url))
                    events.append({
                        "candidate_id":hashlib.sha256(raw_id.encode("utf-8")).hexdigest()[:20],
                        "date":event_date,
                        "title":unescape_ics(summary[2]),
                        "description":unescape_ics(current.get("DESCRIPTION",("",{},""))[2]),
                        "uid":uid,
                        "date_kind":date_kind,
                        "authority":authority,
                        "source_url":source_url,
                        "source_label":source_label,
                        "source_year":source_year,
                        "region":region,
                        "review_status":"needs_review",
                        "identity_status":"needs_review",
                        "announcement_eligible":False,
                        "review_note":"Imported from ICS only. Verify the event identity, local date, tradition-specific rule and authority before adding to events.json."
                    })
            current=None
            continue
        if current is None:
            continue
        name,params,value=parse_property(line)
        if name:
            current[name]=(name,params,value)
    return sorted(events,key=lambda item:(item["date"],item["title"].casefold()))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--ics",required=True)
    parser.add_argument("--authority",required=True)
    parser.add_argument("--source-url",required=True)
    parser.add_argument("--source-label",required=True)
    parser.add_argument("--source-year",required=True)
    parser.add_argument("--region",required=True)
    parser.add_argument("--output",default="calendar_import_candidates.json")
    args=parser.parse_args()
    events=parse_ics(Path(args.ics).read_text(encoding="utf-8-sig"),authority=args.authority,
        source_url=args.source_url,source_label=args.source_label,source_year=args.source_year,region=args.region)
    result={"schema_version":1,"imported_count":len(events),
        "policy":"ICS imports are review-only; they are never automatically verified or announced.",
        "candidates":events}
    Path(args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Imported {len(events)} review-only candidates -> {args.output}")

if __name__=="__main__":
    main()
