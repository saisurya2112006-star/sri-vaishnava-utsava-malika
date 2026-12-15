"""Import dated public Ahobila Mutt homepage notices as review-only candidates.

This deliberately does not access or bypass the paid annual calendar.
"""
from __future__ import annotations
import hashlib, json, re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

ROOT=Path(__file__).resolve().parent
URL="https://ahobilamutt.org/"
OUT=ROOT/"source_candidates"/"ahobila_public.json"
UA="SVM-Public-Notice-Importer/1.0"

class Text(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts=[]
    def handle_data(self,data):
        value=re.sub(r"\s+"," ",data).strip()
        if value: self.parts.append(value)

def parse_public_notices(html, source_url=URL):
    parser=Text(); parser.feed(html)
    text=" ".join(parser.parts)
    # Restrict to dated public notices containing explicitly identifiable event terms.
    date_re=re.compile(r"(?P<month>Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+(?P<day>\d{1,2})(?:st|nd|rd|th)?(?:\s*(?:-|to|–|—)\s*(?P<end>\d{1,2})(?:st|nd|rd|th)?)?,?\s*(?P<year>20\d{2})",re.I)
    allowed=("utsavam","thirunakshatram","aradhana","brahmotsavam","tada","adhyayana","jayanthi","jayanti")
    found={}
    for m in date_re.finditer(text):
        left=text[max(0,m.start()-180):m.start()]
        # Keep only the event-name words immediately before the date.
        words=left.split()
        endings={"utsavam","uthsavam","thirunakshatram","aradhana","brahmotsavam","jayanthi","jayanti"}
        positions=[i for i,w in enumerate(words) if w.strip(".,:;|•-").casefold() in endings]
        if not positions: continue
        i=positions[-1]
        width=2 if i>0 and words[i-1].strip(" :;|•-").casefold()=="tada" else 3
        title=" ".join(words[max(0,i-width):i+1]).strip(" :;|•-")
        if not any(k in title.casefold() for k in allowed): continue
        try: start=datetime.strptime(f"{m.group('month')} {m.group('day')} {m.group('year')}","%b %d %Y").date()
        except ValueError: continue
        end=start
        if m.group("end"):
            try: end=start.replace(day=int(m.group("end")))
            except ValueError: continue
        key=(start.isoformat(),title.casefold())
        found[key]={
            "date":start.isoformat(),"end_date":end.isoformat() if end!=start else None,
            "title":title,"authority":"Ahobila Maṭham",
            "source_label":"Ahobila Maṭham public website notice",
            "source_url":source_url,"source_region":"As stated in source notice",
            "source_year":str(start.year),"date_basis":"official_public_notice_civil_date",
            "review_status":"needs_review","identity_status":"needs_review",
            "announcement_eligible":False,
            "review_note":"Public notice extracted automatically. Verify exact title, venue, timezone and date span before promotion. This is not the annual Maṭham calendar."
        }
    return sorted(found.values(),key=lambda x:(x["date"],x["title"]))

def main():
    req=Request(URL,headers={"User-Agent":UA,"Accept":"text/html"})
    with urlopen(req,timeout=30) as response:
        raw=response.read(5_000_000); final=response.geturl()
    html=raw.decode("utf-8","replace")
    candidates=parse_public_notices(html,final)
    payload={"schema_version":1,"generated_at_utc":datetime.now(timezone.utc).isoformat(),
      "source_url":final,"source_sha256":hashlib.sha256(raw).hexdigest(),
      "candidate_count":len(candidates),
      "policy":"Public notices only; review-only; never changes events.json or accesses paid calendars.",
      "candidates":candidates}
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Ahobila public notice importer: {len(candidates)} review-only candidates.")
if __name__=="__main__": main()
