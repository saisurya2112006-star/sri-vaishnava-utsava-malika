"""Monitor configured calendar-source URLs without changing event claims.

A reachable or changed page is not proof that an event date is correct.
This utility only records availability, final URL, response metadata and a
content fingerprint for human/source-specific review.
"""
from __future__ import annotations
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, urljoin

ROOT=Path(__file__).resolve().parent
SOURCES=ROOT/"calendar_sources.json"
OUTPUT=ROOT/"source_status.json"
TIMEOUT=20
USER_AGENT="SVM-Calendar-Source-Monitor/1.0 (GitHub Actions; public calendar-source audit)"

def discover_pdf_urls(page_url):
    """Discover same-site monthly PDF links from the Andavan calendar landing page."""
    request=urllib.request.Request(page_url,headers={"User-Agent":USER_AGENT,"Accept":"text/html,*/*"})
    try:
        with urllib.request.urlopen(request,timeout=TIMEOUT) as response:
            html=response.read(2_000_000).decode("utf-8","replace")
            final_url=response.geturl()
    except Exception:
        return []
    urls=[]
    for href in re.findall(r"""href\s*=\s*["']([^"']+\.pdf(?:\?[^"']*)?)["']""",html,re.I):
        absolute=urllib.parse.urljoin(final_url,href)
        parsed=urlparse(absolute)
        if parsed.scheme in {"http","https"} and parsed.netloc.lower()==urlparse(final_url).netloc.lower():
            urls.append(absolute)
    return sorted(set(urls))

def collect_urls(payload):
    found={}
    def add(label,url):
        if not isinstance(url,str): return
        url=url.strip()
        parsed=urlparse(url)
        if parsed.scheme not in {"http","https"} or not parsed.netloc: return
        found.setdefault(url,[]).append(label)
    for source in payload.get("sources",[]):
        if not isinstance(source,dict): continue
        authority=source.get("authority","Unlabelled authority")
        if source.get("monitor", True) is False:
            continue
        for key,value in source.items():
            if key.endswith("_url") or key=="url":
                add(f"{authority} [{key}]",value)
                if key=="url" and source.get("source_adapter")=="andavan_monthly_pdf_links" and source.get("discover_pdf_links"):
                    for pdf_url in discover_pdf_urls(value):
                        add(f"{authority} [discovered monthly PDF]",pdf_url)
    return [{"url":url,"labels":sorted(set(labels))} for url,labels in sorted(found.items())]

def inspect(url):
    request=urllib.request.Request(url,headers={"User-Agent":USER_AGENT,"Accept":"text/html,application/pdf,application/json,*/*"})
    try:
        with urllib.request.urlopen(request,timeout=TIMEOUT) as response:
            body=response.read(2_000_000)
            content_type=response.headers.get("Content-Type","")
            return {
                "status":"reachable","http_status":response.status,
                "final_url":response.geturl(),"content_type":content_type,
                "bytes_sampled":len(body),"sha256_sample":hashlib.sha256(body).hexdigest(),
                "title":extract_title(body) if "html" in content_type.lower() or b"<html" in body[:1024].lower() else None,
                "error":None
            }
    except urllib.error.HTTPError as exc:
        return {"status":"http_error","http_status":exc.code,"final_url":exc.geturl(),"content_type":exc.headers.get("Content-Type",""),"bytes_sampled":0,"sha256_sample":None,"title":None,"error":str(exc)}
    except Exception as exc:
        return {"status":"unreachable","http_status":None,"final_url":None,"content_type":None,"bytes_sampled":0,"sha256_sample":None,"title":None,"error":f"{type(exc).__name__}: {exc}"}

def extract_title(body):
    match=re.search(br"<title[^>]*>(.*?)</title\s*>",body,re.I|re.S)
    if not match: return None
    return re.sub(r"\s+"," ",match.group(1).decode("utf-8","replace")).strip()[:240]

def main():
    payload=json.loads(SOURCES.read_text(encoding="utf-8"))
    previous={}
    if OUTPUT.exists():
        try:
            old=json.loads(OUTPUT.read_text(encoding="utf-8"))
            previous={item["url"]:item for item in old.get("results",[])}
        except Exception: previous={}
    now=datetime.now(timezone.utc).isoformat(timespec="seconds")
    results=[]
    for item in collect_urls(payload):
        result={"url":item["url"],"labels":item["labels"],**inspect(item["url"])}
        old=previous.get(item["url"],{})
        result["content_changed"]=bool(old.get("sha256_sample") and result.get("sha256_sample") and old["sha256_sample"]!=result["sha256_sample"])
        results.append(result)
    OUTPUT.write_text(json.dumps({"checked_at_utc":now,"note":"Availability and content fingerprints do not verify religious dates. Review changes against the issuing authority.","results":results},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    changed=sum(bool(x["content_changed"]) for x in results)
    failed=sum(x["status"]!="reachable" for x in results)
    print(f"Checked {len(results)} source URLs; {failed} unavailable/error; {changed} content fingerprint changes.")
    for item in results:
        if item["status"]!="reachable" or item["content_changed"]:
            print(f"REVIEW: {item['url']} status={item['status']} changed={item['content_changed']} error={item['error']}")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
