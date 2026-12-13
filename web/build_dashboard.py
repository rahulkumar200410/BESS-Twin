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
# search and confidence panel: numbers from the committed 10.7 W/K design-basis study, never typed into the page
import json
x = json.load(open(os.path.join(root, "results_design_basis_extras.json"), encoding="utf-8"))
srch, nom, wid, rc = x["search"], x["nominal_coolant"], x["wider_coolant"], x["R_C_nominal_coolant"]
pc = lambda v: f"{v * 100:.1f} %"
names = {"standard": "standard BMS", "lowloss": "low-loss BMS"}
meet = "; ".join(f"₹{q['inr']:,} ({q['cfg']['bal']} balancing, {names.get(q['cfg']['bms'], q['cfg']['bms'])}{', ' + '/'.join(q['warns']) + ' WARN' if q['warns'] else ''})"
                 for q in sorted(srch["qualifying"], key=lambda q: q["inr"]))
fill = {"S_BASIS": f"{x['G_basis_W_per_K']} W/K design basis", "S_SRC": "results_design_basis_extras.json", "S_N": str(srch["n"]),
        "S_NOHARD": str(srch["budget_and_no_hard_failure"]), "S_MEET": str(srch["meet_every_target"]), "S_MEETLIST": meet,
        "S_CLEAN": str(srch["meet_every_target_no_warning"]),
        "U_R3R5R11": " · ".join(f"{k} {pc(nom['p_' + k])}" for k in ("R3", "R5", "R11")), "U_R4": pc(nom["p_R4"]), "U_R4W": pc(wid["p_R4"]),
        "U_R4M": pc(nom["p_R4_margin"]), "U_R4MW": pc(wid["p_R4_margin"]), "U_RC": pc(rc["p_R4"]) + f" (keeps 3 °C: {pc(rc['p_R4_margin'])})"}
for k, v in fill.items(): page = page.replace("{{" + k + "}}", v)
assert "{{S_" not in page and "{{U_" not in page
import benchcal; page = benchcal.inject(page)   # start in the bench-calibrated state (calib.json)
os.makedirs(os.path.join(root, "docs"), exist_ok=True)
for p in ("bess_dashboard.html", os.path.join("docs", "checker.html")):
    # offline, the Studio is bess_studio.html; online it is the site's home page
    out = page.replace('href="studio.html"', 'href="bess_studio.html"').replace('href="lab.html"', 'href="bess_lab.html"') if p == "bess_dashboard.html" else page   # online the Studio stays at studio.html; the site home (index.html) is the one-page site
    open(os.path.join(root, p), "w", encoding="utf-8").write(out)
print("wrote bess_dashboard.html and docs/checker.html")
