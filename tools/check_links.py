#!/usr/bin/env python3
"""List every hyperlink in a PDF with HTTP status and page title (a reviewer's aid; bot-protected sites answer 403).
    python3 tools/check_links.py "Submission_Files/Arthav_BESS TWIN_NIT Raipur.pdf" > docs/link_check_final.txt"""
import re, sys, urllib.request
import pdfplumber
seen = {}
for i, pg in enumerate(pdfplumber.open(sys.argv[1]).pages, 1):
    for h in pg.hyperlinks:
        if h.get("uri"): seen.setdefault(h["uri"], i)
for u, i in seen.items():
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 Chrome/120"}), timeout=25)
        code, body = r.status, r.read(200000).decode("utf-8", "ignore")
    except Exception as e:
        code, body = getattr(e, "code", "ERR"), ""
    m = re.search(r"<title[^>]*>([^<]{0,90})", body, re.I)
    print(code, f"p{i}", u, "|", m.group(1).strip() if m else "")
