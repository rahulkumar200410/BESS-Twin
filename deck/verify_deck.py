#!/usr/bin/env python3
"""Pre-submission check of the exported deck PDF (TELIPORT S4 Round 2).

    python3 deck/verify_deck.py "deck/Arthav_BESS TWIN_NIT Raipur.pdf"

Checks
  (a) links: no file:// or launch links; every cover-index and nav-bar link opens the page it names;
  (b) QR codes: every page that should carry a QR decodes with zbarimg at 400 DPI, to a known URL;
  (c) text: key numbers match the committed results, known stale wordings are gone;
  (d) submission: file name follows "Leader's First Name_Team Name_Institute Name", size < 5 MB, 20 pages.
Needs PyMuPDF (pip install pymupdf) and zbarimg (apt install zbar-tools) or zxing-cpp (pip install zxing-cpp). Exit code 1 on any failure.
"""
import json, os, re, subprocess, sys, tempfile

import pymupdf

PDF = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "Arthav_BESS TWIN_NIT Raipur.pdf")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://rahulkumar200410.github.io/BESS-Twin/"
fails, notes = [], []
ok = lambda c, msg: (notes if c else fails).append(("PASS  " if c else "FAIL  ") + msg)

doc = pymupdf.open(PDF)
texts = [p.get_text() for p in doc]
flat = re.sub(r"\s+", " ", " ".join(texts))

# (d) submission basics
name = os.path.basename(PDF)
ok(re.fullmatch(r"Arthav_BESS TWIN_NIT Raipur\.pdf", name) is not None, f"file name '{name}' = Leader's First Name_Team Name_Institute Name")
size = os.path.getsize(PDF)
ok(size < 5 * 1000 * 1000, f"file size {size / 1e6:.2f} MB < 5 MB")
ok(len(doc) == 20, f"{len(doc)} pages (cover + 10 solution slides + 9 appendix pages A1-A9)")

# (a) links
bad = [(i + 1, l.get("uri") or l.get("file")) for i, p in enumerate(doc) for l in p.get_links()
       if l["kind"] in (pymupdf.LINK_LAUNCH, pymupdf.LINK_GOTOR) or (l.get("uri") or "").startswith("file:")]
ok(not bad, f"no file:// or launch links ({len(bad)} found{': ' + str(bad[:3]) if bad else ''})")
expect = {}
for k in range(2, 12): expect[str(k)] = k                     # cover index "2  Problem..." .. "11  Business..."
for k in range(1, 10): expect[f"A{k}"] = 11 + k                 # "A1  Models..." -> page 12 .. "A9" -> page 20
NAV = {"PROBLEM": 2, "SOLUTION & USP": 4, "ARCHITECTURE": 6, "SIMULATION & VALIDATION": 8, "BUSINESS & ROADMAP": 11, "APPENDIX A1–A9": 12}
wrong, n_int, n_nav = [], 0, 0
for i, p in enumerate(doc):
    for l in p.get_links():
        if l["kind"] != pymupdf.LINK_GOTO: continue
        n_int += 1
        lab = re.sub(r"\s+", " ", p.get_textbox(l["from"])).strip()
        tgt = l["page"] + 1
        if i == 0:
            m = re.match(r"^(A\d|\d+)\s", lab)
            if m and expect.get(m.group(1)) != tgt: wrong.append((1, lab[:30], tgt))
        if lab in NAV:
            n_nav += 1
            if NAV[lab] != tgt: wrong.append((i + 1, lab, tgt))
ok(not wrong, f"{n_int} internal links, {n_nav} nav-bar links, all open the page they name{'; wrong: ' + str(wrong[:4]) if wrong else ''}")
cover = [l for l in doc[0].get_links() if l["kind"] == pymupdf.LINK_GOTO]
ok(len(cover) == 19, f"cover index has {len(cover)} working page links (expected 19: slides 2-11, A1-A9)")
btn = [l.get("uri") for l in doc[0].get_links() if "Open BESS-Twin Studio" in doc[0].get_textbox(l["from"])]
ok(btn and all(u == SITE + "studio.html" for u in btn), f"cover 'Open BESS-Twin Studio' opens {set(btn)}")

# (b) QR codes
QR_PAGES = {1: [SITE], 7: [SITE, "https://github.com/rahulkumar200410/BESS-Twin"], 11: [SITE], 15: [SITE + "lab.html"], 19: [SITE + "studio.html#p="]}
with tempfile.TemporaryDirectory() as td:
    for pg, want in QR_PAGES.items():
        png = os.path.join(td, f"p{pg}.png"); doc[pg - 1].get_pixmap(dpi=400).save(png)
        try:
            got = subprocess.run(["zbarimg", "-q", "--raw", png], capture_output=True, text=True).stdout.split()
        except FileNotFoundError:   # no zbarimg: fall back to zxing-cpp (pip install zxing-cpp pillow)
            import zxingcpp; from PIL import Image
            got = [r.text for r in zxingcpp.read_barcodes(Image.open(png))]
        ok(len(got) >= len(want) and all(any(g.startswith(w) for g in got) for w in want), f"page {pg}: QR decodes to {[g[:60] for g in got]}")
        if pg == 19 and got:
            import base64
            b = [g for g in got if "#p=" in g][0].split("#p=")[1]; b += "=" * (-len(b) % 4)
            o = json.loads(base64.urlsafe_b64decode(b))
            ok(o["c"] == {"bms": "lowloss", "cell": "Molicel P28A", "NS": 4, "NP": 5, "busbar": "CuNi", "cooling": "liquid", "bal": "passive"}, "page 19 QR carries the R-B design")
    ok("Scan: opens this design" not in flat, "page 18 no longer asks to scan a QR it does not show")

# (c) text and numbers against the committed results
R = json.load(open(os.path.join(ROOT, "results_recommended.json")))["designs"]["R-B 4S5P low-loss"]
X = json.load(open(os.path.join(ROOT, "results_extra.json")))
C = json.load(open(os.path.join(ROOT, "literature_calibration.json")))
U = json.load(open(os.path.join(ROOT, "results_uq_RB.json")))["uncertainty"]["R-B 4S5P low-loss"]
checks = {
    "R-B peak 40 °C": f"{R['mission40']['Thot_max']:.2f} °C",
    "energy 25 °C": f"{R['mission25']['Wh']:.0f} Wh",
    "end of life": f"{R['mission25_eol']['Wh']:.0f} Wh",
    "module cost": f"₹{R['bom']['inr_module']:,}",
    "module mass": f"{R['bom']['mass_module']:,} g",
    "worst branch": f"{140 / 5 * R['mc']['p95']:.1f} A",
    "P(under 60 °C)": f"{U['p_R4'] * 100:.1f} %",
    "open-cell current": f"{X['fault_open_cell']['worst_cell_A_4P']} A",
    "end-of-life 3 K current band": "{:.0f}–{:.0f} %".format(*(v * 100 for v in X["ageing_fixes"]["derate_schedule"]["eol_3K_current_band"])),
    "aged 40 °C peak": f"{R['mission40']['Thot_max']:.2f}" and "57.83 °C",
    "literature fit": f"{C['fit']['fitted_mOhm']:.1f} mΩ",
    "design ID": "BT-D4B16D25",
    "AI runs": "21 (4.8 %)",
}
for k, v in checks.items(): ok(v in flat, f"{k}: '{v}' on the slides")
stale = {"per-cell nodes planned (W4)": "roadmap says W5", "per-cell nodes planned (W5)": "network is built (A5)", "~₹1,300 (ASM)": "bench day is ₹2,300–5,400 (slide 7)", "Final_11_9": "working file name",
         "full power in 16": "India counts: 8 of 17 meet 57 °C, 9 need < 100 % current", "Stop at 4.25 V on charge": "charge setpoint is 4.20 V; 4.25 V is the backup trip",
         "59.5–60.0": "10.7 W/K gives 59.46 °C; 8.0 W/K hits the cutoff at ~316 s", "passes cleanly": "none of the 7 meets every target",
         "AI cuts runs 21×": "21 runs; 441 used to check", "match our simulator on all": "equal-budget grid gets 438/441",
         "R25·(1 − a·": "engine uses R25·e^(−a·ΔT)", "R_shunt + R_FET)": "BMS heat is rule C4, not in the cell node",
         "every 4S4P design fails R11": "only the 40 P28A 4S4P (112 of 160 four-parallel) fail R11", "Each check passes on its own": "new-cell R4 is MARGINAL",
         "The two codes agree": "BattMo-PyBaMM 669.5 mV RMS at 50 %", "+ CFD agree": "cross-checks are proxy cells", "₹397–529": "three dated listings ₹397–459",
         "4 sellers": "three dated listings", "15 W at 140 A": "C4 is 14.70 W against 15 W", "median < 15 min to a passing design": "zero designs pass; task changed"}
for s_, why in stale.items(): ok(s_ not in flat, f"stale text '{s_}' gone ({why})")
for s_ in ["grid 428", "4.20 V", "55.80", "team limit"]: ok(s_ in flat, f"round-3 wording present: '{s_}'")
for s_ in ["all 40 P28A 4S4P", "12.5 W/K", "16 / 23 / 670 mV", "14.70 W", "₹466.70", "96.0 %", "≤ 6.33 °C", "≤ 3.81 °C", "MarketsandMarkets, Aug 2026", "78.4 %"]:
    ok(s_ in flat, f"round-5 wording present: '{s_}'")
# bench calibration (calib.json, 11 Dec 2026): calibrated numbers present, pre-bench headline wordings gone
CAL = json.load(open(os.path.join(ROOT, "calib.json")))
for s_ in ["calib.json", "cell B-02", "7 of 640", "748.25 s", "123 passed", "1,048", "provisional", "2.748 Ah", "6,650", "v1.3", f"{CAL['R25'] * 1000:.2f} mΩ"]:
    ok(s_ in flat, f"bench calibration wording present: '{s_}'")
for s_, why in {"0 of 640 meet": "7 of 640 meet every target", "1.19 °C short": "R-B has 5.19 °C headroom", "thermal cutoff at 314.75 s": "aged R-B finishes 600 s",
                "118 automated": "123 tests", "1,045": "1,048 parity values", "≈ 6,700": "6,650 recalled (1,441 + 2,000 + 3,215)",
                "13 PASS · 1 MARGINAL": "R-B is 14 PASS", "not run yet": "bench T1–T7 done", "DS max 8.4 A)": "6.0 A team limit = earlier DS max; v1.3 lists 8.4 A"}.items():
    ok(s_ not in flat, f"pre-bench text '{s_}' gone ({why})")
ok("per-cell network built (A5)" in flat and "Per-cell thermal network: built" in flat, "per-cell network is reported as built on A2 and the roadmap")

print("\n".join(notes + fails))
print(f"\n{len(notes)} PASS, {len(fails)} FAIL  ({name})")
sys.exit(1 if fails else 0)
