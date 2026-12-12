#!/usr/bin/env python3
"""Build the quick module checker: inline engine.js and the embedded fonts so the page is one self-contained file.
Writes bess_dashboard.html (offline copy, next to bess_studio.html) and docs/checker.html (what GitHub Pages and Vercel serve).
The Studio is the site's home page (docs/index.html, written by build_studio.py)."""
import os, base64
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.join(here, "..")
src = open(os.path.join(here, "dashboard_src.html"), encoding="utf-8").read()
eng = open(os.path.join(here, "engine.js"), encoding="utf-8").read()
assert src.count("/*ENGINE*/") == 1 and src.count("/*FONTS*/") == 1
FD = os.path.join(here, "vendor", "fonts")   # SIL OFL 1.1, licences alongside
faces = [("Inter", 400, "inter-latin-400-normal.woff2"), ("Inter", 600, "inter-latin-600-normal.woff2"),
         ("Barlow Semi Condensed", 600, "barlow-semi-condensed-latin-600-normal.woff2"), ("IBM Plex Mono", 500, "ibm-plex-mono-latin-500-normal.woff2")]
css = "".join("@font-face{font-family:'%s';font-style:normal;font-weight:%d;font-display:swap;src:url(data:font/woff2;base64,%s) format('woff2')}\n"
              % (n, w, base64.b64encode(open(os.path.join(FD, f), "rb").read()).decode()) for n, w, f in faces)
page = src.replace("/*ENGINE*/", eng).replace("/*FONTS*/", css)
import benchcal; page = benchcal.inject(page)   # start in the bench-calibrated state (calib.json)
os.makedirs(os.path.join(root, "docs"), exist_ok=True)
for p in ("bess_dashboard.html", os.path.join("docs", "checker.html")):
    # offline, the Studio is bess_studio.html; online it is the site's home page
    out = page.replace('href="studio.html"', 'href="bess_studio.html"').replace('href="lab.html"', 'href="bess_lab.html"') if p == "bess_dashboard.html" else page   # online the Studio stays at studio.html; the site home (index.html) is the one-page site
    open(os.path.join(root, p), "w", encoding="utf-8").write(out)
print("wrote bess_dashboard.html and docs/checker.html")
