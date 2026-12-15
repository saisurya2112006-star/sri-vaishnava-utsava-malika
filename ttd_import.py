"""Discover the newest official TTD annual Panchangam and save a review snapshot.

The importer discovers year-labelled editions from TTD e-Publications. It never
promotes machine-extracted Telugu text into verified event dates or writes
events.json: every date still requires reliable source-context verification.
"""
from __future__ import annotations
import hashlib
import html
import json
import re
import subprocess
import tempfile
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
CURRENT_FALLBACK = {
    "title": "SRI PARABHAVANAMA SAMVATSARA PANCHANGAM 2026-2027",
    "detail_url": "https://ebooks.tirumala.org/read?id=25315&title=SRI+PARABHAVANAMA+SAMVATSARA+PANCHANGAM+2026-2027",
    "start_year": 2026, "end_year": 2027, "fallback": True,
}
CURRENT_PDF = "https://ebooks.tirumala.org/downloads/SRI%20PARABHAVANAMA%20SAMVATSARA%20PANCHANGAM%202026-2027.PDF"

class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []
        self.current = None
    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self.current = {"href": dict(attrs).get("href", ""), "text": ""}
    def handle_data(self, data):
        if self.current is not None:
            self.current["text"] += data
    def handle_endtag(self, tag):
        if tag.lower() == "a" and self.current is not None:
            self.items.append(self.current)
            self.current = None

def fetch(url: str, limit: int = 40_000_000):
    req = Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/pdf,*/*",
        "Accept-Language": "en-US,en;q=0.9",
    })
    with urlopen(req, timeout=30) as response:
        body = response.read(limit)
        return body, response.geturl(), response.headers.get("Content-Type", "")

def discover():
    try:
        body, final_url, _ = fetch(SEARCH_URL, 8_000_000)
    except Exception as exc:
        # The TTD catalogue occasionally times out. Preserve a successful
        # daily snapshot of the last verified official edition; a later run
        # will retry live discovery and replace it when a newer edition appears.
        print(f"TTD catalogue unavailable ({type(exc).__name__}); using known official 2026-27 baseline.")
        return dict(CURRENT_FALLBACK), SEARCH_URL
    decoded = html.unescape(body.decode("utf-8", "replace"))
    parser = Anchors()
    parser.feed(decoded)
    matches = []

    def add_match(title, nearby):
        title = re.sub(r"\s+", " ", html.unescape(title)).strip()
        if "panchangam" not in title.casefold():
            return
        years = YEAR_RE.search(title) or YEAR_RE.search(html.unescape(nearby))
        if not years:
            return
        start_year, end_year = map(int, years.groups())
        if end_year < start_year or end_year - start_year > 2:
            return
        ids = re.findall(r"(?:read\?id=|[?&]id=)(\d+)", nearby, re.I)
        if not ids:
            return
        matches.append({
            "title": title,
            "detail_url": "https://ebooks.tirumala.org/read?id=" + ids[-1],
            "start_year": start_year,
            "end_year": end_year,
            "fallback": False,
        })

    for anchor in parser.items:
        add_match(anchor["text"], anchor["href"] + " " + anchor["text"])

    # Some versions render title and read?id link in separate elements.
    for match in re.finditer(r"[^<>]{0,220}PANCHANGAM[^<>]{0,260}", decoded, re.I):
        lo = max(0, match.start() - 5000)
        hi = min(len(decoded), match.end() + 5000)
        fragment = decoded[lo:hi]
        title = re.sub(r"<[^>]+>", " ", match.group(0))
        add_match(title, fragment)

    unique = {(x["detail_url"], x["start_year"], x["end_year"]): x for x in matches}
    matches = list(unique.values())
    if not matches:
        # Keep the known official edition as a labelled baseline when the
        # catalogue markup changes. Never claim this fallback is a new edition.
        matches = [dict(CURRENT_FALLBACK)]
    matches.sort(key=lambda x: (x["end_year"], x["start_year"]), reverse=True)
    return matches[0], final_url

def locate_pdf(publication):
    if publication.get("fallback"):
        return CURRENT_PDF
    try:
        body, final_url, _ = fetch(publication["detail_url"], 8_000_000)
    except Exception as exc:
        # TTD's detail endpoint intermittently stalls even while its official
        # catalogue and direct PDF remain available. Use the pinned official
        # PDF only for the exact known edition; never guess a future PDF URL.
        if (publication.get("start_year"), publication.get("end_year")) == (2026, 2027):
            print(f"TTD detail page unavailable ({type(exc).__name__}); using verified official 2026-27 PDF URL.")
            return CURRENT_PDF
        raise
    decoded = html.unescape(body.decode("utf-8", "replace"))
    parser = Anchors()
    parser.feed(decoded)
    for anchor in parser.items:
        href = urljoin(final_url, anchor["href"])
        if "ebooks.tirumala.org" in href and (PDF_RE.search(href) or "download" in href.casefold()):
            return href
    for match in re.finditer(r"""(?:href|src|data-url)\s*=\s*["']([^"']+)["']""", decoded, re.I):
        href = urljoin(final_url, match.group(1))
        if "ebooks.tirumala.org" in href and PDF_RE.search(href):
            return href
    raise RuntimeError("Latest TTD publication page did not expose an official PDF download URL.")

def extract_pdf(pdf_bytes):
    with tempfile.TemporaryDirectory() as temp_dir:
        pdf_path = Path(temp_dir) / "ttd.pdf"
        text_path = Path(temp_dir) / "ttd.txt"
        pdf_path.write_bytes(pdf_bytes)
        result = subprocess.run(
            ["pdftotext", "-layout", str(pdf_path), str(text_path)],
            capture_output=True, text=True, timeout=120
        )
        if result.returncode != 0:
            raise RuntimeError("pdftotext failed: " + result.stderr[-1000:])
        return text_path.read_text(encoding="utf-8", errors="replace") if text_path.exists() else ""

def main():
    publication, listing_url = discover()
    pdf_url = locate_pdf(publication)
    pdf_bytes, final_pdf_url, content_type = fetch(pdf_url)
    if not pdf_bytes.startswith(b"%PDF") and "pdf" not in content_type.casefold():
        raise RuntimeError("TTD download did not return a PDF; refusing to create a snapshot.")
    extracted = extract_pdf(pdf_bytes)
    payload = {
        "schema_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "authority": "Tirumala Tirupati Devasthanams (TTD)",
        "publication_title": publication["title"],
        "source_year": f'{publication["start_year"]}-{publication["end_year"]}',
        "catalogue_discovery": "known_official_baseline_fallback" if publication.get("fallback") else "live_catalogue",
        "listing_url": listing_url,
        "detail_url": publication["detail_url"],
        "pdf_url": final_pdf_url,
        "pdf_sha256": hashlib.sha256(pdf_bytes).hexdigest(),
        "pdf_bytes": len(pdf_bytes),
        "content_type": content_type,
        "extracted_text_sha256": hashlib.sha256(extracted.encode("utf-8")).hexdigest(),
        "extracted_text_chars": len(extracted),
        "extracted_text_preview": extracted[:12000],
        "extraction_status": "text_extracted_review_required" if len(extracted) > 500 else "text_extraction_insufficient",
        "candidate_count": 0,
        "candidates": [],
        "policy": "Official TTD annual PDF discovery and text extraction only. Telugu PDF text may be font-encoded or incomplete. No event date is verified or announced from machine extraction alone; source-context review is required before events.json promotion."
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f'TTD snapshot: {publication["title"]}; mode={payload["catalogue_discovery"]}; PDF={len(pdf_bytes)} bytes; extracted_chars={len(extracted)}; dates remain review-only.')

if __name__ == "__main__":
    main()
