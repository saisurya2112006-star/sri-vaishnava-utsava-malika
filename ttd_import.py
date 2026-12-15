"""Discover the newest official TTD annual Panchangam and extract a review snapshot.

TTD publishes its Panchangam as a Telugu PDF. PDF text extraction can be font-
encoded or incomplete, so this importer deliberately does not verify dates or
write to events.json. It automatically discovers future annual editions.
"""
from __future__ import annotations
import hashlib, json, re, subprocess, tempfile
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
    body,final,_=fetch(SEARCH_URL,5_000_000)
    matches=[]
    for a in html_anchors(body):
        title=re.sub(r"\s+"," ",a["text"]).strip()
        if "panchangam" not in title.casefold(): continue
        years=YEAR_RE.search(title)
        if not years: continue
        start,end=map(int,years.groups())
        if end < start or end-start > 2: continue
        matches.append({"title":title,"detail_url":urljoin(final,a["href"]),
                        "start_year":start,"end_year":end})
    if not matches:
        raise RuntimeError("No year-labelled TTD Panchangam found on official e-Publications listing; refusing stale fallback.")
    matches.sort(key=lambda x:(x["end_year"],x["start_year"]),reverse=True)
    return matches[0],final

def locate_pdf(detail_url):
    body,final,_=fetch(detail_url,5_000_000)
    links=[]
    for a in html_anchors(body):
        href=urljoin(final,a["href"])
        if PDF_RE.search(href) or "download" in href.casefold():
            links.append(href)
    # The official e-Publications detail page can expose the PDF in an embedded
    # viewer URL rather than a conventional .pdf anchor.
    for href in links:
        if "ebooks.tirumala.org" in href:
            return href
    raise RuntimeError("Latest TTD Panchangam detail page had no recognisable official PDF link.")

def extract_pdf(pdf_bytes):
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/"ttd.pdf"; txt=Path(td)/"ttd.txt"
        path.write_bytes(pdf_bytes)
        proc=subprocess.run(["pdftotext","-layout",str(path),str(txt)],
                            capture_output=True,text=True,timeout=90)
        if proc.returncode != 0:
            raise RuntimeError("pdftotext failed: "+proc.stderr[-1000:])
        text=txt.read_text(encoding="utf-8",errors="replace") if txt.exists() else ""
    return text

def main():
    publication,listing_url=discover()
    pdf_url=locate_pdf(publication["detail_url"])
    pdf,final_url,ctype=fetch(pdf_url,40_000_000)
    if not (pdf.startswith(b"%PDF") or "pdf" in ctype.casefold()):
        raise RuntimeError("TTD download did not return a PDF; refusing to process.")
    extracted=extract_pdf(pdf)
    # A compact review artifact keeps the exact source hash, text, and extraction
    # diagnostics. It never treats machine extraction as a verified calendar.
    text_hash=hashlib.sha256(extracted.encode("utf-8")).hexdigest()
    pdf_hash=hashlib.sha256(pdf).hexdigest()
    payload={
      "schema_version":1,"generated_at_utc":datetime.now(timezone.utc).isoformat(),
      "authority":"Tirumala Tirupati Devasthanams (TTD)",
      "publication_title":publication["title"],
      "source_year":f'{publication["start_year"]}-{publication["end_year"]}',
      "listing_url":listing_url,"detail_url":publication["detail_url"],
      "pdf_url":final_url,"pdf_sha256":pdf_hash,"pdf_bytes":len(pdf),
      "content_type":ctype,"extracted_text_sha256":text_hash,
      "extracted_text_chars":len(extracted),
      "extracted_text_preview":extracted[:12000],
      "extraction_status":"text_extracted_review_required" if len(extracted)>500 else "text_extraction_insufficient",
      "candidate_count":0,"candidates":[],
      "policy":"Official TTD annual PDF discovered automatically. Machine-extracted Telugu text is not a verified date list. No dates are promoted to events.json until each date and observance is reliably checked against the PDF/source context."
    }
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f'TTD discovery: {publication["title"]}; PDF {len(pdf)} bytes; extracted {len(extracted)} characters; review required.')

if __name__=="__main__":
    main()
