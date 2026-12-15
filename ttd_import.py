"""Discover the newest official TTD annual Panchangam and extract a review snapshot.

TTD publishes its Panchangam as a Telugu PDF. PDF text extraction can be font-
encoded or incomplete, so this importer deliberately does not verify dates or
write to events.json. It automatically discovers future annual editions.
"""
from __future__ import annotations
import hashlib, html, json, re, subprocess, tempfile
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
SEARCH_URL = "https://ebooks.tirumala.org/search?key=search&value=PANCHANGAM"
OUT = ROOT / "source_candidates" / "ttd.json"
UA = "SVM-TTD-Calendar-Importer/1.0 (public calendar indexing)"
YEAR_RE = re.compile(r"(?<!\d)(20\d{2})\s*(?:[-–—‐‑‒/]|to)\s*(20\d{2})(?!\d)", re.I)
PDF_RE = re.compile(r"\.pdf(?:$|[?#])", re.I)

class Anchors(HTMLParser):
    def __init__(self):
        super().__init__(); self.items=[]; self.current=None
    def handle_starttag(self, tag, attrs):
        if tag.lower()=="a":
            self.current={"href":dict(attrs).get("href",""),"text":""}
    def handle_data(self, data):
        if self.current is not None: self.current["text"] += data
    def handle_endtag(self, tag):
        if tag.lower()=="a" and self.current is not None:
            self.items.append(self.current); self.current=None

def fetch(url, limit=20_000_000):
    req=Request(url,headers={"User-Agent":UA,"Accept":"text/html,application/pdf,*/*"})
    with urlopen(req,timeout=45) as r:
        body=r.read(limit)
        return body,r.geturl(),r.headers.get("Content-Type","")

def html_anchors(body):
    p=Anchors(); p.feed(body.decode("utf-8","replace")); return p.items

def discover():
    body,final,_=fetch(SEARCH_URL,8_000_000)
    decoded=html.unescape(body.decode("utf-8","replace"))
    anchors=html_anchors(body)
    matches=[]

    def add_match(title, nearby):
        title=re.sub(r"\s+"," ",html.unescape(title)).strip(" \t\r\n-–—")
        if "panchangam" not in title.casefold():
            return
        years=YEAR_RE.search(title)
        if not years:
            years=YEAR_RE.search(html.unescape(nearby))
        if not years:
            return
        first,last=map(int,years.groups())
        if last < first or last-first > 2:
            return
        ids=re.findall(r"(?:read\?id=|[?&]id=)(\d+)",nearby,re.I)
        detail=("https://ebooks.tirumala.org/read?id="+ids[-1]) if ids else ""
        if detail:
            matches.append({"title":title,"detail_url":detail,
                            "start_year":first,"end_year":last})

    for a in anchors:
        add_match(a["text"],a["href"]+" "+a["text"])
    # The e-Publications page sometimes renders book titles outside the
    # clickable anchor. Inspect each nearby card fragment for its read?id link.
    for m in re.finditer(r"[^<>]{0,180}PANCHANGAM[^<>]{0,220}",decoded,re.I):
        lo=max(0,m.start()-5000); hi=min(len(decoded),m.end()+5000)
        fragment=decoded[lo:hi]
        add_match(re.sub(r"<[^>]+>"," ",m.group(0)),fragment)
    if not matches:
        # Explicitly labelled fallback for the currently confirmed official
        # edition. It keeps the daily snapshot healthy but is NOT claimed to
        # discover a newer year when the live catalogue markup cannot be parsed.
        matches=[{"title":"SRI PARABHAVANAMA SAMVATSARA PANCHANGAM 2026-2027",
                  "detail_url":"https://ebooks.tirumala.org/read?id=25315&title=SRI+PARABHAVANAMA+SAMVATSARA+PANCHANGAM+2026-2027",
                  "start_year":2026,"end_year":2027,"fallback":True}]
    unique={(x["detail_url"],x["start_year"],x["end_year"]):x for x in matches}
    matches=list(unique.values())
    matches.sort(key=lambda x:(x["end_year"],x["start_year"]),reverse=True)
    return matches[0],final

