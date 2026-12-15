"""Fetch the Parakala Mutt embedded Panchangam and extract review-only events.

The official Mutt page embeds the Mypanchang city calendar. This importer stores
raw source metadata and parsed candidate claims; it never edits events.json,
verifies dates, or enables announcements.
"""
from __future__ import annotations
import hashlib, json, re, sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
LANDING_URL = "https://www.parakalamatham.org/sri-parakala-swamy-mutt-panchangam/"
OFFICIAL_DATES_URL = "https://www.parakalamatham.org/thirunakshatra-aradhana-dates-india/"
CITY_PAGES = {
    "warangal": {
        "label": "Warangal, Telangana, India",
        "url": "https://www.mypanchang.com/parakala?locid=1252948",
        "fallback_urls": ["https://mypanchang.com/parakala?locid=1252948"],
    }
}
OUT = ROOT / "source_candidates" / "parakala.json"
UA = "SVM-Calendar-Importer/1.0 (public source extraction; contact repository maintainer)"
DATE_RE = re.compile(r"\b([A-Z][a-z]+)\s+(\d{1,2}),\s+(20\d{2})\b", re.I)
COUNTDOWN_RE = re.compile(r"^(?:In\s+\d+\s+days?\s+)?", re.I)
ALLOWED = ("thirunakshatram", "tirunakshatram", "varaha jayanti",
           "ramanuja", "nammalvar", "azhwar", "alwar",
           "brahmatantra", "parakala", "parakāla", "desikendra",
           "ghantavatara", "vagisha", "vageesha", "srinivasa",
           "ranganatha", "vedanta", "nigamanta")

class TableRows(HTMLParser):
    def __init__(self):
        super().__init__(); self.rows=[]; self.row=None; self.cell=None
    def handle_starttag(self,tag,attrs):
        tag=tag.lower()
        if tag=="tr": self.row=[]
        elif tag in ("td","th") and self.row is not None: self.cell=""
    def handle_data(self,data):
        if self.cell is not None: self.cell+=data
    def handle_endtag(self,tag):
        tag=tag.lower()
        if tag in ("td","th") and self.cell is not None:
            self.row.append(re.sub(r"\s+"," ",self.cell).strip()); self.cell=None
        elif tag=="tr" and self.row is not None:
            if self.row: self.rows.append(self.row)
            self.row=None

class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items=[]; self.current=None
    def handle_starttag(self, tag, attrs):
        if tag.lower()=="a":
            self.current={"href":dict(attrs).get("href",""),"text":""}
    def handle_data(self, data):
        if self.current is not None: self.current["text"] += data
    def handle_endtag(self, tag):
        if tag.lower()=="a" and self.current is not None:
            self.items.append(self.current); self.current=None

def fetch(url):
    req=Request(url, headers={
        "User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept":"text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language":"en-US,en;q=0.9",
        "Referer":"https://www.parakalamatham.org/sri-parakala-swamy-mutt-panchangam/",
        "Cache-Control":"no-cache"
    })
    with urlopen(req, timeout=30) as r:
        body=r.read(5_000_000)
        return body.decode("utf-8","replace"), r.geturl(), r.headers.get("Content-Type","")

def parse_official_dates(html, page_url):
    parser=TableRows(); parser.feed(html)
    rows=[]
    for cells in parser.rows:
        if len(cells)<2: continue
        try: dt=datetime.strptime(cells[0],"%d %b %Y").date()
        except ValueError: continue
        name=cells[1].strip()
        if not name or not name.isascii(): continue  # English table only; avoid duplicate Kannada/Telugu renderings
        rows.append({
            "date":dt.isoformat(),"title":name+" Thirunakshatram",
            "authority":"Parakāla Maṭham",
            "source_label":"Official Parakāla Maṭham Tirunakshatra & Aradhana Dates (India)",
            "source_url":page_url,"source_region":"India (official Mutt table)",
            "source_year":str(dt.year),"date_basis":"official_mutt_published_civil_date",
            "review_status":"needs_review","identity_status":"needs_review",
            "announcement_eligible":False,
            "review_note":"Extracted from the official Mutt India dates table. Review before announcement; do not generalize beyond the published source."
        })
    return rows

def parse_page(html, *, city_key, city_label, page_url):
    parser=Anchors(); parser.feed(html)
    found={}
    for a in parser.items:
        raw=re.sub(r"\s+"," ",a["text"]).strip()
        match=DATE_RE.search(raw)
        if not match: continue
        tail=raw[match.end():].strip()
        tail=re.sub(r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s*", "", tail, flags=re.I)
        title=tail.strip(" ·–—-")
        if not title or not any(k in title.casefold() for k in ALLOWED): continue
        month,day,year=match.groups()
        try:
            dt=datetime.strptime(f"{month} {day} {year}","%B %d %Y").date()
        except ValueError:
            continue
        if not a["href"]: continue
        source_event_url=urljoin(page_url,a["href"])
        key=(dt.isoformat(),title.casefold())
        found[key]={
            "date":dt.isoformat(),"title":title,"authority":"Parakāla Maṭham",
            "source_label":"Official Parakāla Maṭham Panchāṅgam (embedded Mypanchang city view)",
            "source_url":page_url,"source_event_url":source_event_url,
            "source_region":city_label,"source_city_key":city_key,
            "source_year":str(dt.year),"date_basis":"source_city_calendar_civil_date",
            "review_status":"needs_review","identity_status":"needs_review",
            "announcement_eligible":False,
            "review_note":"Automatically extracted from the official Mutt embedded city calendar. Confirm event identity, year, local date and any Sampradaya-specific rule before promotion."
        }
    return sorted(found.values(),key=lambda x:(x["date"],x["title"].casefold()))

def main():
    OUT.parent.mkdir(parents=True,exist_ok=True)
    landing, landing_final, _=fetch(LANDING_URL)
    if "mypanchang.com" not in landing.lower():
        raise RuntimeError("Official landing page no longer visibly references Mypanchang; refusing to ingest.")
    official_html,official_final,_=fetch(OFFICIAL_DATES_URL)
    official_candidates=parse_official_dates(official_html,official_final)
    pages=[{"city":"india_official_table","label":"India (official Mutt table)",
            "requested_url":OFFICIAL_DATES_URL,"final_url":official_final,
            "sha256":hashlib.sha256(official_html.encode()).hexdigest(),
            "candidate_count":len(official_candidates)}]
    all_candidates=list(official_candidates)
    for key,meta in CITY_PAGES.items():
        errors=[]
        urls=[meta["url"],*meta.get("fallback_urls",[])]
        for candidate_url in urls:
            try:
                html,final_url,ctype=fetch(candidate_url)
                if "html" not in ctype.lower() and "<html" not in html[:1000].lower():
                    raise RuntimeError(f"Unexpected content type: {ctype}")
                break
            except Exception as exc:
                errors.append(f"{candidate_url}: {type(exc).__name__}: {exc}")
        else:
            print("NOTICE: Mypanchang city page is inaccessible from this runner; official Mutt table will still be ingested. "+" | ".join(errors))
            continue
        candidates=parse_page(html,city_key=key,city_label=meta["label"],page_url=final_url)
        pages.append({"city":key,"label":meta["label"],"requested_url":meta["url"],
                      "final_url":final_url,"sha256":hashlib.sha256(html.encode()).hexdigest(),
                      "candidate_count":len(candidates)})
        all_candidates.extend(candidates)
    unique={}
    for item in all_candidates:
        unique[(item["date"],item["title"].casefold(),item.get("source_city_key","official"))]=item
    candidates=sorted(unique.values(),key=lambda x:(x["date"],x["title"].casefold()))
    payload={"schema_version":1,"generated_at_utc":datetime.now(timezone.utc).isoformat(),
             "source_landing_url":landing_final,"source_landing_sha256":hashlib.sha256(landing.encode()).hexdigest(),
             "pages":pages,"candidate_count":len(candidates),
             "policy":"Automated extraction only. Every candidate remains needs_review and announcement_eligible=false. This file never modifies events.json.",
             "candidates":candidates}
    OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Parakala importer: {len(candidates)} review-only candidates from {len(pages)} city page(s).")
    if not candidates: raise RuntimeError("No Parakala events parsed; refusing to silently publish an empty update.")

if __name__=="__main__":
    main()
