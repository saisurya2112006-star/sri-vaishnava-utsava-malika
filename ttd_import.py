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
YEAR_RE = re.compile(r"(?<!\d)(20\d{2})\s*[-–/]\s*(20\d{2})(?!\d)")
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
        title=re.sub(r"\\s+"," ",html.unescape(title)).strip(" \\t\\r\\n-–—")
        if "panchangam" not in title.casefold():
            return
        years=YEAR_RE.search(title)
        if not years:
            # Some listing templates place the year range in nearby card text.
            years=YEAR_RE.search(html.unescape(nearby))
        if not years:
            return
        nums=[int(x) for x in years.groups() if x]
        if len(nums)<2:
            return
        first,last=nums[-2],nums[-1]
        if last < first or last-first > 2:
            return
        ids=re.findall(r"(?:read\\?\\?id=|read\\?id=|[?&]id=)(\\d+)",nearby,re.I)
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
        # Known current official edition is a baseline only; it is never
        # represented as the newest edition if the live catalogue is unreadable.
        raise RuntimeError("TTD e-Publications listing was reachable but no year-labelled Panchangam detail link could be parsed. No stale edition was substituted.")
    unique={(x["detail_url"],x["start_year"],x["end_year"]):x for x in matches}
    matches=list(unique.values())
    matches.sort(key=lambda x:(x["end_year"],x["start_year"]),reverse=True)
    return matches[0],final

