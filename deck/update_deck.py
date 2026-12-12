#!/usr/bin/env python3
"""Apply the bench calibration (calib.json, 11 Dec 2026) to the submission deck.

    python3 deck/make_deck_figures.py      # first: the regenerated figures
    python3 deck/update_deck.py            # rewrites "deck/Arthav_BESS TWIN_NIT Raipur.pptx" in place
    soffice --headless --convert-to pdf --outdir deck "deck/Arthav_BESS TWIN_NIT Raipur.pptx"
    python3 deck/verify_deck.py "deck/Arthav_BESS TWIN_NIT Raipur.pdf"

Every replacement must match exactly once on its slide (the script stops otherwise), so a rerun on an already
updated deck fails loudly instead of editing twice. Formatting of the first run of each replaced span is kept.
"""
import copy, os, sys
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PPTX = os.path.join(ROOT, "deck", "Arthav_BESS TWIN_NIT Raipur.pptx")
FIG = os.path.join(ROOT, "deck", "figures")
prs = Presentation(PPTX)
S = lambda n: prs.slides[n - 1]
NB = " "

def frames(slide, notes=False):
    if notes:
        yield slide.notes_slide.notes_text_frame; return
    def walk(shs):
        for sh in shs:
            if sh.shape_type == 6: yield from walk(sh.shapes)
            elif getattr(sh, "has_table", False) and sh.has_table:
                for row in sh.table.rows:
                    for c in row.cells: yield c.text_frame
            elif sh.has_text_frame: yield sh.text_frame
    yield from walk(slide.shapes)

def _replace_in_para(p, old, new):
    runs = list(p.runs); full = "".join(r.text for r in runs)
    i = full.find(old)
    if i < 0: return 0
    j = i + len(old); pos = 0; first = None
    for r in runs:
        a, b = pos, pos + len(r.text); pos = b
        if b <= i or a >= j:
            continue
        if first is None:
            first = r; r.text = r.text[:i - a] + new + (r.text[j - a:] if b >= j else "")
        else:
            r.text = r.text[j - a:] if b > j else ""
    return 1

def rep(n, old, new, notes=False, count=1, exact=False):
    hits = 0
    for tf in frames(S(n), notes):
        for p in tf.paragraphs:
            if exact:
                if "".join(r.text for r in p.runs) == old: hits += _replace_in_para(p, old, new)
                continue
            while old in "".join(r.text for r in p.runs) and hits < 50:
                hits += _replace_in_para(p, old, new)
                if old in new: break
    if hits != count:
        sys.exit(f"slide {n}{' notes' if notes else ''}: expected {count} match(es) of {old[:70]!r}, found {hits}")

def set_notes(n, text):
    tf = S(n).notes_slide.notes_text_frame
    p0 = tf.paragraphs[0]; r0 = p0.runs[0]
    r0.text = text
    for r in p0.runs[1:]: r.text = ""
    for p in tf.paragraphs[1:]:
        for r in p.runs: r.text = ""

VCOL = {"PASS": "1F8A4C", "MARGINAL": "C2570C", "FAIL": "C62828", "WARN": "C2570C", "PENDING": "5B6478", "INFO": "1F4A86"}
def table_of(n, header):
    for sh in S(n).shapes:
        if getattr(sh, "has_table", False) and sh.has_table and sh.table.cell(0, 0).text.strip() == header: return sh.table
    for sh in S(n).shapes:
        if sh.shape_type == 6:
            for g in sh.shapes:
                if getattr(g, "has_table", False) and g.has_table and g.table.cell(0, 0).text.strip() == header: return g.table
    sys.exit(f"slide {n}: no table with header {header!r}")

def set_cell(table, r, c, text):
    """Set a cell's text keeping the first run's format; a verdict word takes the format of a cell in the same
    table that already shows that verdict (fill and font), or else its standard colour."""
    cell = table.cell(r, c); tf = cell.text_frame; p0 = tf.paragraphs[0]
    runs = p0.runs
    if not runs: p0.add_run(); runs = p0.runs
    runs[0].text = text
    for x in runs[1:]: x.text = ""
    for p in tf.paragraphs[1:]:
        for x in p.runs: x.text = ""
    v = text.split(" ")[0]
    if v in VCOL:
        tpl = None
        for rr in range(len(table.rows)):
            for cc in range(len(table.columns)):
                if (rr, cc) != (r, c) and table.cell(rr, cc).text.strip() == v: tpl = table.cell(rr, cc); break
            if tpl: break
        if tpl is not None:
            src_tcPr = tpl._tc.tcPr; dst_tcPr = cell._tc.tcPr
            if src_tcPr is not None:
                new = copy.deepcopy(src_tcPr)
                if dst_tcPr is not None: cell._tc.replace(dst_tcPr, new)
                else: cell._tc.append(new)
            sr = tpl.text_frame.paragraphs[0].runs[0]._r.rPr
            if sr is not None:
                old = runs[0]._r.rPr
                if old is not None: runs[0]._r.replace(old, copy.deepcopy(sr))
                else: runs[0]._r.insert(0, copy.deepcopy(sr))
        else:
            runs[0].font.color.rgb = RGBColor.from_string(VCOL[v])

def set_row(table, key, values, start=1):
    for r in range(len(table.rows)):
        if table.cell(r, 0).text.strip().replace(NB, " ") == key.replace(NB, " "):
            for k, v in enumerate(values):
                if v is not None: set_cell(table, r, start + k, v)
            return
    sys.exit(f"row {key!r} not found")

def shape_by_id(n, sid):
    def walk(shs):
        for sh in shs:
            if sh.shape_id == sid: return sh
            if sh.shape_type == 6:
                x = walk(sh.shapes)
                if x is not None: return x
    x = walk(S(n).shapes)
    if x is None: sys.exit(f"slide {n}: shape {sid} not found")
    return x

def swap_picture(n, sid, png):
    """Replace a picture's image with a new file, same size and position (the relationship target changes)."""
    pic = shape_by_id(n, sid); path = os.path.join(FIG, png)
    if not os.path.exists(path): sys.exit(f"missing figure {path}; run deck/make_deck_figures.py first")
    img_part, rId = pic.part.get_or_add_image_part(path)
    pic._element.blipFill.blip.rEmbed = rId
    pic.crop_left = pic.crop_right = pic.crop_top = pic.crop_bottom = 0.0

def chart_of(n, sid): return shape_by_id(n, sid).chart
def set_bar(n, sid, cats, series):
    ch = chart_of(n, sid); cd = CategoryChartData(); cd.categories = cats
    for name, vals in series: cd.add_series(name, vals)
    ch.replace_data(cd)

# ================================================================== slide 1 (cover)
rep(1, "7", "3", exact=True)   # box 2: of the 7, 3 with no warning
rep(1, "0", "7", exact=True)    # big number: of 640 meet every nominal target (shape Text 5; the only text that is just '0')
rep(1, "within the ₹19,000 module", "meet it with no warning; the")
rep(1, "budget with no hard failure", "cheapest qualifies at ₹16,388")
rep(1, "58.19" + NB + "°C", "54.81" + NB + "°C", exact=True)
rep(1, "R-B, closest: 1.81" + NB + "°C headroom", "R-B, bench-calibrated: 5.19" + NB + "°C")
rep(1, "against a 3" + NB + "°C target", "headroom, 14 PASS")
rep(1, "314.75 s", "57.83" + NB + "°C", exact=True)
rep(1, "aged R-B on a 40" + NB + "°C day: thermal", "aged R-B, 40" + NB + "°C day: finishes")
rep(1, "cutoff before 480 s and 100 Wh", "600 s, MARGINAL (provisional)")
rep(1, "Closest design R-B, simulated 40" + NB + "°C day. Cell colours are illustrative: the model is one lumped thermal node plus a hot-cell factor.",
       "R-B at its simulated 40" + NB + "°C peak (54.8" + NB + "°C, bench-calibrated). Cell colours are illustrative (one lumped node + hot-cell factor).")
_pic = shape_by_id(1, 24); _cy = _pic.top + _pic.height // 2
swap_picture(1, 24, "s1_cover3d.png")
from PIL import Image as _PI
_w, _h = _PI.open(os.path.join(FIG, "s1_cover3d.png")).size
_pic.height = int(_pic.width * _h / _w); _pic.top = int(_cy - _pic.height / 2)   # same width and centre, no stretching
set_notes(1, "Opening (10 s). BESS-Twin answers one engineering question: does this battery module meet its mission before anyone builds it? "
             "Nominal target: 40 °C ambient, ₹19,000 module budget, 3 °C preferred headroom below our 60 °C hottest-cell screening ceiling. "
             "The cell model is now calibrated with our own bench test of one Molicel P28A (cell B-02, tests T1–T7, calib.json). "
             "Of 640 designs, 7 meet every target; the cheapest is ₹16,388 (Ni strip, standard BMS, a C4 warning). R-B has the most headroom: "
             "54.81 °C on a 40 °C day, 5.19 °C to spare, 14 PASS. With end-of-life cells on a 40 °C day it finishes 600 s at 57.83 °C, MARGINAL, "
             "and that result is provisional: the bench heat capacity includes sensor lag and the coolant offset is still assumed. "
             "The cooling loop is not measured yet.")

# ================================================================== slide 2
rep(2, "BESS-Twin → M1: 760 s run, 187 Wh at 25 °C", "BESS-Twin → M1: 748 s run, 189 Wh at 25 °C")
rep(2, "BESS-Twin → M2: 58.2 °C on a 40 °C day; 17-city check", "BESS-Twin → M2: 54.8 °C on a 40 °C day; 17-city check")
rep(2, "BESS-Twin → M6: 1.30 h charge, cells +5.3 °C", "BESS-Twin → M6: 1.30 h charge, cells +5.2 °C")
rep(2, "BESS-Twin → M4: 142 Wh, 600 s at end of life", "BESS-Twin → M4: 145 Wh, 600 s at end of life")
rep(2, "BESS-Twin → M5: BQ76920; 72.8 °C gap to onset (context)", "BESS-Twin → M5: BQ76920; 76.2 °C gap to onset (context)")

# ================================================================== slide 3
rep(3, "The separate reference checks show no hard failure. Combine aged cells with a 40 °C day and the module stops before completing the mission.",
       "Bench-calibrated, every reference check passes. Combine aged cells with a 40 °C day and the margin shrinks to 2.17 °C: MARGINAL, and provisional.")
t = table_of(3, "Check")
set_row(t, "Energy and runtime (R5)", [None, "748.25 s · 188.97 Wh", "PASS"])
set_row(t, "End of life, formal (R11)", [None, "600.00 s · 145.27 Wh", "PASS"])
set_row(t, "Combined stress test", [None, "finishes 600 s · 147.56 Wh · 57.83 °C peak (2.17 °C headroom)", "MARGINAL"])
set_row(t, "Hot day (R4)", [None, "54.81 °C peak · 5.19 °C headroom to 60 °C", "PASS"])
rep(3, "Why: aged cells have 1.5× resistance, so about 1.5× the heat on a day that already used most of the headroom; 60 °C is reached at 314.75 s, before 480 s.",
       "Why: aged cells have 1.5× resistance, so about 1.5× the heat: 54.81 → 57.83 °C. Provisional: bench c_p includes sensor lag (with 950 J/kg·K: 60 °C at ≈ 320 s).")
rep(3, "What a spreadsheet misses: separate tabs pass every line above; the failure appears only when they run together on one mission.",
       "What a spreadsheet misses: separate tabs pass every line above; the thin margin appears only when they run together on one mission.")

# ================================================================== slide 4
rep(4, "MARGINAL (< 3 °C) is never rounded up; a target finder shows why no design qualifies.",
       "MARGINAL (< 3 °C) is never rounded up; a target finder names the cheapest design that qualifies, or why none does.")
rep(4, "Nominal shares of 300 simulated draws: under 60 °C 78.7 % (32.7 % on the wider coolant range); keep 3 °C 31.7 % (10.7 %).",
       "Nominal shares of 300 simulated draws (bench-calibrated): under 60 °C 98.7 % (56.0 % on the wider coolant range); keep 3 °C 75.7 % (26.7 %).")
rep(4, "Same 21-run budget: a regular grid calls 438/441 points right, the GP co-pilot 441/441 (it samples near 57 °C); physics gives every verdict. It also turns an assumption into a supplier spec (coolant ≤ 3.6 °C above ambient at 12.5 W/K).",
       "Same 21-run budget: a regular grid calls 428/441 points right, the GP co-pilot 441/441 (it samples near 57 °C); physics gives every verdict. It also turns an assumption into a supplier spec (coolant ≤ 7.4 °C above ambient at 12.5 W/K; aged cells ≤ 4.0 °C).")
rep(4, "1,045 + 163-value Python–browser parity.", "1,048 + 165-value Python–browser parity.")
rep(4, "Our edge: free and offline; 8 coupled models + 24 checks + evidence trace + physics-verified AI; says which bench test to run first; reused unchanged for 3 products (Appx A9).",
       "Our edge: free and offline; 8 coupled models + 24 checks + evidence trace + physics-verified AI; bench-calibrated; reused unchanged for 3 products (Appx A9).")
rep(4, "designs searched; 7 in budget, no hard failure", "designs searched; 7 meet every target (3 with no warning)")
rep(4, "21-run AI vs 441 simulated points (same-budget grid: 438)", "21-run AI vs 441 simulated points (same-budget grid: 428)")
rep(4, "78.7 %", "98.7 %", exact=True)
rep(4, "of 300 sim. draws under 60 °C; 31.7 % keep 3 °C", "of 300 sim. draws under 60 °C; 75.7 % keep 3 °C")
rep(4, "118", "123", exact=True)
rep(4, "tests pass; 1,045 + 163-value parity", "tests pass; 1,048 + 165-value parity")
rep(4, "~10 min", "~16 min", exact=True)

# ================================================================== slide 5
rep(5, "C10: no FAIL; meeting every target also needs no MARGINAL and no WARN.",
       "C10: no FAIL. 24 checks = R1–R12 + C1–C12; R-B shows 14 verdicts (PCM rules C9, C12 do not apply; R1, R2, R9, R10 sit in the trace).")
rep(5, "The 3 °C MARGINAL band absorbs model error until bench data exists.", "The 3 °C MARGINAL band absorbs model error; cell values are bench-calibrated, the cooling loop is not yet.")
rep(5, "R-B (ours): 13 PASS · 1 MARGINAL · 0 WARN · 0 FAIL", "R-B (ours): 14 PASS · 0 MARGINAL · 0 WARN · 0 FAIL")
t = table_of(5, "Rule")
set_row(t, "R3 / C1", [None, "PASS", "Thot 41.3 °C, ran 748 s"])
set_row(t, "R4 / C1", [None, "PASS", "Thot 54.8 °C, 748 s; 5.2 °C headroom, k = 1.00 (no derate)"])
set_row(t, "R5", [None, "PASS", "748 s, 189 Wh"])
set_row(t, "R11", [None, "PASS", "600 s, 145 Wh, Thot 44.9 °C"])
set_row(t, "C2", [None, None, "mean 28.0 A, worst 33.0 A (×1.177, p95)"])
set_row(t, "C5", [None, None, "45.3 °C at the end of CC"])
set_row(t, "C6", ["charge ≤ 6.0 A/cell at 1C (team limit = earlier DS max; DS v1.3: 8.4 A, 23–45 °C)"])
set_row(t, "R8", [None, None, "1.30 h, CC rise 5.2 °C"])
set_row(t, "R12", [None, None, "0.82 L, 242 Wh/L"])
rep(5, "58.2 °C, MARGINAL; k = 0.96 gives 3 °C", "54.8 °C, PASS; 5.2 °C headroom, k = 1.00")
rep(5, "T3 warm ambient + radiator test", "T2/T3 done (calibrated) · radiator test next")
rep(5, "earlier 4S4P P28A pick runs 471.5 s at end of life → 5th cell in parallel", "earlier 4S4P P28A pick runs 476.5 s at end of life (< 480 s) → 5th cell in parallel")

# ================================================================== slide 6
rep(6, "T1–T7 bench day", "T1–T7 done (Dec 2026)")
rep(6, "1 P28A cell ≤ 5 A · ESP32 + INA226", "P28A cell B-02 ≤ 5 A · ESP32 + INA226")
rep(6, "fit Q, R25, R_p, τ, c_p; weak fits reported", "→ calib.json: 9 values fitted")
rep(6, "Re-run every verdict", "Every verdict re-run")
rep(6, "before / after: ASM → calibrated", "R-B 58.19 → 54.81 °C: PASS")
rep(6, "Python engine = browser engine on 1,045 values", "Python engine = browser engine on 1,048 values")
rep(6, "14.4 V · 14 Ah · 202 Wh nominal · 1,434 g · ₹18,216 · 104.5 × 84.4 × 93.2 mm = 0.82 L · 245 Wh/L.",
       "14.4 V · 13.8 Ah · 198.7 Wh nominal (bench 2.760 Ah per cell) · 1,434 g · ₹18,216 · 104.5 × 84.4 × 93.2 mm = 0.82 L · 242 Wh/L.")

# ================================================================== slide 7
rep(7, "BENCH DAY: ONE MOLICEL P28A, ESP32 + INA226 LOGGER, ≤ 5 A", "BENCH DONE: MOLICEL P28A CELL B-02 (4 CELLS FOR T5a), ESP32 + INA226, ≤ 5 A")
t = table_of(7, "Test")
set_row(t, "T1 capacity + OCV", [None, None, None, "2.748 Ah (logger 2.760): PASS"])
set_row(t, "T4 pulses", ["100/50/20/15 % SOC (10 % → 15 % retest): 3 × 5 A 30 s + 2 A 30 s, 10 Hz", None, None, "91–104 mV: missed, re-fitted (19.0 mV)"])
set_row(t, "T3 warm ambient", [None, None, None, "−18.9 % / 15.8 K: 0.0124 /K"])
set_row(t, "T2 heating", [None, None, None, "+3.7 °C: missed, re-fitted (0.19 °C)"])
set_row(t, "T5 spread + busbar", [None, None, None, "18.2–19.6 mΩ (4 cells); Ni 3.23, Cu-Ni 0.81 mΩ"])
set_row(t, "T6 charge", [None, None, None, "1.44 h: PASS"])
set_row(t, "T7 sensor fault", [None, None, None, "0.1 s: PASS"])
set_row(t, "Radiator", [None, None, None, "pending (W1–W2)"])
_tsh = [sh for sh in S(7).shapes if getattr(sh, "has_table", False) and sh.has_table and sh.table.cell(0, 0).text.strip() == "Test"][0]
_w = int(914400 * 0.85); t.columns[3].width -= _w; t.columns[4].width += _w   # widen 'Measured' (pass-criterion column gives the room)
rep(7, "Calibration pipeline already tested (synthetic data, not a measurement): calibrate.py recovered the hidden test values within 1–13 % (R25 +1.1 %, τ_p −0.7 %). Predictions are frozen before the test; a result outside its pass band means that assumption was wrong and is re-fitted.",
       "Bench calibration done (report p. 13 → calib.json, 9 values). Q_cell 2.760 Ah is the logger fit; the clamp / e-load read 2.748 Ah (+0.45 % shunt): 744.5 s vs 748.25 s, both pass. Energy and run time use the generic OCV curve. T2 and T4 missed their frozen predictions and were re-fitted.")
rep(7, "THE ENGINE PRINTS EVERY VERDICT (R-B, RERUN 8 DEC 2026)", "THE ENGINE PRINTS EVERY VERDICT (R-B, BENCH-CALIBRATED, 12 DEC 2026)")
rep(7, "python3 reproduce.py → all checks pass, ~10 min · pytest → 118 passed", "python3 reproduce.py → all checks pass, ~16 min · pytest → 123 passed")
for sid in (28,): shape_by_id(7, sid).text_frame.paragraphs[0].runs[0].text = "Live site"   # QR encodes the site root (home = Studio)
swap_picture(7, 21, "s7_engine_print.png")

# ================================================================== slide 8
rep(8, "FROM A FAILED CANDIDATE TO R-B: 640 SEARCHED, 0 MEET ALL", "FROM A FAILED CANDIDATE TO R-B: 640 SEARCHED, 7 MEET ALL")
rep(8, "The earlier 4S4P pick ran out at 471.5 s at end of life. A fifth cell per group fixed it; no design that keeps the 3 °C margin avoids a hard failure.",
       "The earlier 4S4P pick ran out at 476.5 s at end of life. A fifth cell per group fixed it; bench-calibrated, 7 designs meet every target and R-B has the most headroom.")
rep(8, "end of life 472 s < 480 s (R11); 40 °C day hits 60 °C", "end of life 476.5 s < 480 s (R11); 40 °C day 58.9 °C")
rep(8, "472 s", "476.5 s", exact=True)
rep(8, "7 fit the budget with no hard failure, 0 meet every target; all are 4S5P P28A liquid", "7 fit the budget with no hard failure, all 7 meet every target; all are 4S5P P28A liquid")
rep(8, "Cu-Ni busbar: +1.06 °C hot-day margin over R-C for ₹1,068", "Cu-Ni busbar: +1.12 °C hot-day margin over R-C for ₹1,068")
rep(8, "+1.06 °C", "+1.12 °C", exact=True)
rep(8, "under 60 °C: 78.7 % [74–83]; keeps 3 °C: 31.7 %", "under 60 °C: 98.7 % [97–100]; keeps 3 °C: 75.7 %")
rep(8, "78.7 %", "98.7 %", exact=True)
rep(8, "coolant must stay ≤ 3.6 °C above ambient → supplier spec", "coolant ≤ 7.4 °C above ambient (aged ≤ 4.0 °C) → supplier spec")
rep(8, "≤ 3.6 °C", "≤ 7.4 °C", exact=True)
rep(8, "avg day: 8/17 ≤ 57 °C at full current, 9 need < 100 %; record day: all 17", "avg day: 16/17 ≤ 57 °C at full current (Nagpur 97 %); record day: 14 need < 100 %")
rep(8, "8 / 17", "16 / 17", exact=True)
rep(8, "T1–T7 on one cell (≤ ₹5,400) turns ASM into calibrated", "T1–T7 done on one cell: 9 values calibrated; cooling loop next")
rep(8, "≤ ₹5,400", "9 values", exact=True)
t = table_of(8, "Design")
set_row(t, "2a · 4S4P, Cu-Ni, liquid, active", [None, None, None, "476.5 s", "58.91 °C", "FAIL R11 · MARGINAL R4 · WARN C2, C4"])
set_row(t, "R-A · 4S5P", [None, None, None, None, "54.81 °C", "WARN C4"])
set_row(t, "R-B · 4S5P, low-loss BMS", [None, None, None, None, "54.81 °C", "PASS (14 PASS)"])
set_row(t, "R-C · 4S5P, Ni-strip busbar", [None, None, None, None, "55.93 °C", "PASS (4.07 °C headroom)"])
rep(8, "R-C: Ni-strip busbar, ₹1,068 cheaper but 1.06 °C less headroom.", "R-C: Ni-strip busbar, ₹1,068 cheaper but 1.12 °C less headroom.")
rep(8, "Of 640 designs searched, 7 meet the module budget with no hard failure; 0 meet every selected target. All 7 are 4S5P P28A, liquid-cooled. All 40 P28A 4S4P fail R11 (112 of 160 four-parallel designs do; the 48 P42A / 40T fail other rules). Cheapest design keeping 3 °C: P42A 4S5P, ₹17,338, but fails mass, volume and the 40 °C charge window.",
       "Of 640 designs searched, 7 meet the module budget with no hard failure, and bench-calibrated all 7 meet every selected target (3 with no warning). All 7 are 4S5P P28A, liquid-cooled. All 40 P28A 4S4P fail R11 (112 of 160 four-parallel designs do; the 48 P42A / 40T fail other rules). Cheapest qualifying: the R-C layout with a standard BMS, ₹16,388, C4 WARN (29 W).")
rep(8, "Proposed for prototyping (closest design, not approved): R-B, if the loop test shows coolant within 3.6 °C of ambient and plate conductance near the assumed 12.5 W/K (FEM: 8.0–10.7). Simulated today: 58.19 °C peak, 1.19 °C short of the 3 °C target.",
       "Proposed for prototyping: R-B, the most headroom: 54.81 °C, 5.19 °C to spare, PASS in every sensitivity variant (54.8–56.7 °C). The aged 40 °C result (57.83 °C) is provisional: c_p includes can-NTC lag and the +5 °C coolant offset is ASM until T2 is repeated with paste and the radiator test is run.")
rep(8, "meet every target", "with no warning", exact=True)
rep(8, "in budget, no hard failure", "meet every target", exact=True)
rep(8, "0", "3", exact=True)   # big number above it (shape Text 77)
rep(8, "58.19 °C", "54.81 °C", exact=True)
rep(8, "1.19 °C", "5.19 °C", exact=True)
rep(8, "short of the 3 °C margin", "headroom (target 3 °C)", exact=True)
set_bar(8, 63, ["R4 40 °C heat", "C5 charge window", "R11 end of life", "R6 mass", "C2 branch", "C9 PCM melts", "R12 volume", "R3 25 °C heat", "R7 cost", "R5 energy"],
        [("designs failing", [380, 360, 328, 322, 280, 256, 224, 220, 200, 184])])
set_bar(8, 67, ["searched", "within ₹19,000", "no hard fail (cost ignored)", "budget + no hard fail", "… + completes mission", "meet every target"],
        [("designs", [640, 440, 8, 7, 7, 7])])
swap_picture(8, 59, "s8_scatter.png")

# ================================================================== slide 9
rep(9, "AGED HOT DAY: ~80 % CURRENT PASSES; WHAT-IF A AND B", "AGED HOT DAY: MARGINAL AT FULL CURRENT; WHAT-IF A AND B")
rep(9, "Same R-B, same cooling: aged cells at 40 °C stop at 314.75 s on full current. Which reduced current passes both limits?",
       "Same R-B, same cooling: aged cells at 40 °C finish 600 s at 57.83 °C on full current, 2.17 °C headroom (provisional). Which current keeps the 3 °C margin?")
t = table_of(9, "R-B")
set_row(t, "New, 25 °C", ["188.97 Wh", "41.32 °C", None])
set_row(t, "EOL, 25 °C", ["145.27 Wh", "44.92 °C", None])
set_row(t, "New, 40 °C", ["191.03 Wh", "54.81 °C", "meets mission and the 3 °C margin"])
set_row(t, "EOL, 40 °C", ["147.56 Wh", "57.83 °C", "meets mission, misses 3 °C margin"])
rep(9, "New cells at 40 °C: 57.70 °C over the first 480 s, 58.19 °C over the full run.", "New cells at 40 °C: 54.28 °C over the first 480 s, 54.81 °C over the full run.")
rep(9, "95.16 Wh", "96.63 Wh"); rep(9, "54.85 °C peak", "52.34 °C peak")
rep(9, "100.50 Wh", "102.15 Wh"); rep(9, "56.13 °C peak", "53.33 °C peak")
rep(9, "105.72 Wh", "107.57 Wh"); rep(9, "57.47 °C peak", "54.38 °C peak")
rep(9, "✕ above 57 °C, below 60 °C", "✓ meets both limits")
rep(9, "Passing band 79.5–83.3 % over the first 480 s (full run to cutoff: 81.3 %) (lower edge: energy; upper edge: thermal headroom). Full current: thermal cutoff at 314.75 s, 83.84 Wh. Any reduced current is a revised mission; 80 % gives a 112 A burst, and whether that can fly the aircraft is the owner's decision.",
       "Passing band 78.1–96.6 % over the first 480 s (lower edge: energy; upper edge: thermal headroom). Full current: 57.83 °C, 2.17 °C headroom (MARGINAL, provisional). Any reduced current is a revised mission; 96.6 % keeps 3 °C, and whether that can fly the aircraft is the owner's decision.")
rep(9, "No supported solution for aged cells (coolant ≥ 2 °C above ambient is the coolest supported). New cells: 3.63 °C (full run) or 4.19 °C (first 480 s) above ambient, both only at the assumed 12.5 W/K plates.",
       "Aged cells: coolant ≤ 4.02 °C above ambient keeps the 3 °C margin (≈ 24 W/K radiator). New cells: 7.41 °C (full run) or 8.09 °C (first 480 s) above ambient, both at the assumed 12.5 W/K plates.")
rep(9, "WHAT-IF A: REVISED MISSION (NEW, 40 °C)", "WHAT-IF A: REVISED MISSION (AGED, 40 °C)")
rep(9, "WHAT-IF B: COOLER COOLANT, FULL CURRENT (AT 12.5 W/K)", "WHAT-IF B: COOLER COOLANT, FULL CURRENT (AGED, 12.5 W/K)")
ta = [sh.table for sh in S(9).shapes if getattr(sh, "has_table", False) and sh.has_table and sh.table.cell(0, 2).text.strip() == "Revised mission"][0]
set_row(ta, "Burst / base current", ["140 / 60 A", "135.2 / 57.9 A"])
set_row(ta, "Peak at 40 °C", ["57.83 °C", "57.00 °C"])
set_row(ta, "Headroom to 60 °C", ["2.17 °C", "3.00 °C"])
set_row(ta, "Runtime / energy", ["10.0 min, 148 Wh", "10.0 min, 145 Wh"])
tb = [sh.table for sh in S(9).shapes if getattr(sh, "has_table", False) and sh.has_table and sh.table.cell(0, 2).text.strip() == "Revised cooling"][0]
set_row(tb, "Coolant above ambient", ["5.0 °C", "4.0 °C"])
set_row(tb, "Peak at 40 °C", ["57.83 °C", "57.00 °C"])
set_row(tb, "Headroom to 60 °C", ["2.17 °C", "3.00 °C"])
set_row(tb, "Hot-day check R4", ["MARGINAL", "PASS"])
for r in range(len(tb.rows)):
    if tb.cell(r, 0).text.strip() == "Hot-day check R4": set_cell(tb, r, 0, "Aged 40 °C stress check")
t = table_of(9, "Plate conductance")
set_row(t, "Peak, full current", ["54.81 °C PASS", "55.80 °C PASS", "58.03 °C MARGINAL"])
set_row(t, "Current for 3 °C", ["100 %", "100 %", "96.0 %"])
set_row(t, "Coolant rise for 3 °C", ["≤ 7.41 °C", "≤ 6.33 °C", "≤ 3.81 °C"])
rep(9, "R-C → R-B: ₹1,068 buys 1.06 °C (headroom 0.76 → 1.81 °C); both run 12.7 min and both miss 57 °C. Under 60 °C: 63.7 % → 78.7 %; keeps 3 °C: 13.0 % → 31.7 %.",
       "R-C → R-B: ₹1,068 buys 1.12 °C (headroom 4.07 → 5.19 °C); both run 12.5 min and both meet 57 °C. Under 60 °C: 94.7 % → 98.7 %; keeps 3 °C: 50.3 % → 75.7 %.")
rep(9, "Fix options: derate to 95.6 % current (a revised mission) or hold coolant within 3.6 °C of ambient; both hold only at 12.5 W/K (table left).",
       "Aged cells: derate to 96.6 % current (a revised mission) or hold coolant within 4.0 °C of ambient; both at 12.5 W/K.")
rep(9, "Module ₹18,216, 1.434 kg; with the vehicle-side loop ₹21,541, 1.744 kg. All simulation results; no bench data yet.",
       "Module ₹18,216, 1.434 kg; with the vehicle-side loop ₹21,541, 1.744 kg. Simulation with bench-calibrated cell values; cooling loop not measured.")
rep(9, "Radiator-to-air (≈ 25 W/K) is a separate number.", "Radiator-to-air (≈ 10 W/K new, ≈ 24 W/K aged) is a separate number.")
set_bar(9, 7, ["New, 25 °C", "EOL, 25 °C (R11)", "New, 40 °C", "EOL, 40 °C (stress)"], [("runtime (s)", [748.25, 600.0, 748.25, 600.0])])
set_bar(9, 45, ["R-C", "R-B", "R-B aged", "R-B aged, 96.6 % current"], [("Peak, °C", [55.93, 54.81, 57.83, 57.0])])

# ================================================================== slide 10
rep(10, "The 95.6 % current result is separate and deterministic.", "The aged 96.6 % current result is separate and deterministic.")
rep(10, "Measure the cooling loop first: coolant rise above ambient AND plate/contact conductance, then re-run the same decision. ≤ 3.6 °C holds only at 12.5 W/K (≤ 2.1 °C at FEM 10.7; none at 8.0). Radiator ≈ 25 W/K to air [31][32]. Aged R-B still needs the derate.",
        "Measure the cooling loop first: coolant rise above ambient AND plate/contact conductance, then re-run the same decision. New R-B keeps 3 °C up to 7.41 °C at 12.5 W/K (≤ 6.33 at FEM 10.7; ≤ 3.81 at 8.0); aged cells need ≤ 4.0 °C. Then repeat T2 with thermal paste (20 min).")
rep(10, "118 automated tests pass, incl. the strict 480 s boundary; reproduce.py regenerates and compares the committed results.",
        "123 automated tests pass, incl. the strict 480 s boundary; reproduce.py regenerates and compares the committed results.")
rep(10, "P28A capacity at 0.56–20 A: within 2 % of the data sheet and independent tests.",
        "P28A capacity at 0.56 A: model 2.760 Ah vs our bench 2.748 Ah and independent tests 2.745–2.787 Ah.")
rep(10, "Literature fit: an independent 10–30 A test [30] gives cell R 22.9 mΩ (DS 20); R-B at 40 °C: 58.9 °C at 480 s vs 57.7 °C default (A6).",
        "Bench (cell B-02, T1–T7): R25 17.08 mΩ, c_p 1246 J/kg·K (incl. sensor lag); literature fit 22.9 mΩ (A6).")
rep(10, "Proxy cells (no P28A set): PyBaMM 58–61 °C; BattMo–PyBaMM 16 / 23 / 670 mV RMS at 20 / 30 / 50 % (50 % gap open). Network p95 55.8 vs lumped 58.19 °C.",
        "Proxies (pre-bench): PyBaMM 58–61 °C; BattMo 16 / 23 / 670 mV RMS.")
rep(10, "No hardware measurement of this module; coolant offset, cold-plate conductance and end-of-life values are ASM.",
        "No module, cooling-loop or aged-cell measurement; coolant offset, cold-plate conductance and end-of-life values are ASM.")
rep(10, "Twin assumes 12.5 W/K; 3D FEM gives 8.0–10.7. New R-B, 40 °C: 59.46 °C at 10.7; 60 °C cutoff at ≈ 316 s at 8.0. The 3 °C margin then needs 83–91 % current (Appx A8).",
        "Plates: twin 12.5 W/K, 3D FEM 8.0–10.7: new R-B 55.80 / 58.03 °C (A8).")
rep(10, "72.8 °C gap to a published runaway onset (131 °C − 58.19 °C) is context only.",
        "Aged R-B, 40 °C (57.83 °C) is provisional: c_p 950 + 18–18.8 mΩ → 60 °C at ≈ 320 s.")
rep(10, "New stress tests (Appx A6): at 40 °C R-B meets the 480 s task only down to ≈ 89 % capacity (≈ 150 cycles, ASM); 93 % current keeps it under the 60 °C ceiling by end of life; the 57 °C target needs ≈ 80–83 %. One open cell fails the hot day.",
        "One open cell (A6): hot day MARGINAL 57.4 °C, end of life FAIL 475.5 s.")
t = table_of(10, "#")
set_row(t, "A1", [None, None, "2.760 vs 2.745–2.787 Ah (bench 2.748)", "PASS"])
set_row(t, "A2", [None, None, "1,048 values, max diff 4.4×10⁻⁴", "PASS"])
set_row(t, "A3", [None, None, "every check (~16 min)", "PASS"])
set_row(t, "A4", [None, None, "14 PASS, 0 MARGINAL", "PASS"])
set_row(t, "A5", [None, None, "5.19 °C (aged 2.17 °C, provisional)", "PASS"])
set_row(t, "A6", [None, None, "98.7 % [97.3–99.7]", "PASS"])
set_row(t, "A7", [None, None, "441 / 441 (grid 428)", "PASS"])
set_row(t, "A10", [None, None, "76.2 °C (context)", "INFO"])
set_row(t, "A12", [None, None, "done (cell B-02)", "PASS"])
rep(10, "8 PASS · 2 FAIL · 1 PENDING of 11 checks (A10 context). Both FAILs are the thin hot-day margin.",
        "11 PASS · 0 FAIL of 11 (A10 context). Cooling loop still to measure.")
rep(10, "Worst branch carries 1.178× the average (33.0 A of 35 A).", "Worst branch carries 1.177× the average (33.0 A of 35 A).")
set_bar(10, 7, ["below the 60 °C ceiling", "keep the full 3 °C headroom"], [("coolant 3–7 °C (nominal)", [98.7, 75.7]), ("coolant 3–15 °C (wider)", [56.0, 26.7])])
swap_picture(10, 32, "s10_hotcell.png"); swap_picture(10, 36, "s10_peak_vs_ambient.png")
swap_picture(10, 40, "s10_derate.png"); swap_picture(10, 44, "s10_voltage.png"); swap_picture(10, 48, "s10_spread.png")

# ================================================================== slide 11
t = table_of(11, "When")
set_row(t, "Done", [None, "123 tests; 1,048 + 31 + 35 + 165-value parity; 24 checks", None])
set_row(t, "W3", ["Cell bench T1–T7 on P28A cell B-02, ≤ 5 A (T5a on 4 cells); done Dec 2026", "logged CSV + calib.json; acceptance A12 PASS", None])
set_row(t, "W4", ["calibrate.py, every verdict re-run (done)", "reproduce.py all checks on calibrated values: PASS", None])
rep(11, "2022 fires: cell, BMS, casing faults; ≈ 6,650 scooters recalled [29]", "2022 fires: cell, BMS, casing faults; ≈ 6,650 scooters recalled (1,441 + 2,000 + 3,215) [29]")
shape_by_id(11, 56).text_frame.paragraphs[0].runs[0].text = "Live site"   # QR encodes the site root (home = Studio)
rep(11, "Open the Studio (one offline HTML file).", "Open the Studio (one offline HTML file; starts bench-calibrated).")
rep(11, "Nominal target: see why zero of 640 qualify.", "Nominal target: 7 of 640 qualify; cheapest ₹16,388.")
rep(11, "Pick R-B, End-of-life at 40 °C: thermal cutoff at 314.75 s.", "Pick R-B, End-of-life at 40 °C: 57.83 °C, MARGINAL (provisional).")
rep(11, "Current range 75 / 80 / 85 %, then Which assumption? (3.63 °C coolant).", "Current range 75 / 80 / 85 %, then Which assumption? (4.02 °C aged, 7.41 °C new).")

# ================================================================== slide 12 (A1)
rep(12, "Totals: 118 automated tests pass", "Totals: 123 automated tests pass")
rep(12, "web/test_parity.js compares 1,045 values across 10 designs", "web/test_parity.js compares 1,048 values across 10 designs")
rep(12, "No lab data yet", "One bench cell (B-02)")
rep(12, "Every value tagged DS/ASM; MARGINAL band absorbs error; bench day T1–T7 replaces ASM.", "Cell values bench-calibrated (T1–T7, calib.json); cooling loop still ASM; MARGINAL band absorbs error.")

# ================================================================== slide 13 (A2)
t = table_of(13, "Indicator / rule")
set_row(t, "Energy at 25 °C, Wh", ["67", "83", "147", "147", "189"])
set_row(t, "Run time at 25 °C, s", ["255", "312", "600", "600", "748"])
set_row(t, "Run time at 40 °C, s", ["123", "160", "600", "600", "748"])
set_row(t, "Hot cell at 40 °C, °C", ["60.0", "60.0", "58.1", "58.9", "54.8"])
set_row(t, "End-of-life energy, Wh", ["44", "63", "113", "114", "145"])
set_row(t, "R4 / C1 · hot cell < 60 °C, 40 °C", ["FAIL", "FAIL", "MARGINAL", "MARGINAL", "PASS"])
t = table_of(13, "Sub-problem")
set_row(t, "Cooling", [None, "air: 60 °C after 255 s; PCM 35 °C: melts below a 40 °C day (C9); hybrid PCM: does not fit (C12)"])
set_row(t, "Parallel count", [None, "4P: 25 % more current per cell; all 40 P28A 4S4P fail R11 (pick: 476.5 s < 480 s)"])
set_row(t, "Busbar", [None, "Ni strip: +1.12 °C hot-day peak (R-C 55.9 vs 54.8 °C), 94.7 % vs 98.7 % under 60 °C"])
set_row(t, "Confidence", [None, "single deterministic run: hides the 98.7 % → 56.0 % spread (under the 60 °C ceiling)"])
t = table_of(13, "#")
set_row(t, "1", [None, "Earlier 4S4P P28A pick fails at end of life (476.5 s)"])
set_row(t, "6", [None, None, "3–15 °C stress range; 56.0 % under 60 °C reported"])

# ================================================================== slide 14 (A3)
rep(14, "Every combination searched (of 640): 7 in budget with no hard failure (8 if cost is ignored), 0 meet every target",
        "Every combination searched (of 640): 7 in budget with no hard failure (8 if cost is ignored), all 7 meet every target")
rep(14, "Trade-off front (no FAIL or WARN; R-B and R-C still thermally MARGINAL)", "Trade-off front (no FAIL or WARN; R-B and R-C keep the 3 °C margin)")
t = table_of(14, "Design")
set_row(t, "4S5P P28A, Ni busbar, liquid, low-loss BMS", [None, None, "4.1 °C"])
set_row(t, "4S5P P28A, Cu-Ni busbar, liquid, low-loss BMS", [None, None, "5.2 °C"])
rep(14, "R-B buys 1.06" + NB + "°C more hot-day margin than R-C for ₹1,068 (Cu-Ni busbar); both miss the 57 °C ceiling.",
        "R-B buys 1.12" + NB + "°C more hot-day margin than R-C for ₹1,068 (Cu-Ni busbar); both meet the 57 °C target.")
t = table_of(14, "Requirement")
set_row(t, "R4 under 60 °C at 40 °C", ["98.7 %", "97–100 %", "56.0 %"])
set_row(t, "R4 with 3 °C margin", ["75.7 %", "71–80 %", "26.7 %"])
set_row(t, "R11 end of life", [None, None, "100 %"])
rep(14, "Seeded draws (seed 7) of 11 inputs: coolant offset, cooling scale, cell R, spread, R_p, τ_p, c_p, …",
        "Seeded draws (seed 7) of 11 inputs: coolant offset, cooling scale, cell R, spread, R_p, τ_p, c_p, … (bench values at the centre).")
rep(14, "Top driver of the 40 °C peak: coolant offset (r = +0.53), then cooling (−0.47).",
        "Top driver: coolant offset (r = +0.62), then cooling (−0.53), spread (+0.50); its 3–7 °C range (±40 %) is wider than the tornado's ±20 %.")
rep(14, "Paired exact tests on the same draws (Holm): R-B beats R-C in 45 draws and loses in none (p ≈ 1×10⁻¹³); for the 3" + NB + "°C margin 56 vs 0 (p ≈ 8×10⁻¹⁷). Both beat the earlier 4S4P candidate (6.7 % / 0 %).",
        "Paired exact tests (Holm): R-B beats R-C 12–0 (p ≈ 5×10⁻⁴); 3" + NB + "°C margin 76–0 (p ≈ 5×10⁻²³). Both beat the earlier 4S4P (43 % / 3.7 %).")
rep(14, "The earlier '7 pass, 3 clean' counts are kept under their original definitions: 'clean' meant no WARN, so R-B and R-C were 'clean' while thermally MARGINAL. The 0 holds over the full run and over the first 480 s (R-B 0.70 °C short there). Other inputs give their own computed counts.",
        "'Clean' means no WARN: 3 of the 7 (R-C, R-B, R-C with active balancing). Bench-calibrated, the 7 hold over the full run and over the first 480 s (R-B 5.72 °C headroom there). Other inputs give their own computed counts.")
rep(14, "3 What-if: Two simulated fixes: current to 95.6 %, or coolant within 3.6 °C of ambient (at 12.5 W/K).",
        "3 What-if: aged cells at 40 °C: current to 96.6 %, or coolant within 4.0 °C of ambient (at 12.5 W/K).")
rep(14, "4 Trust it: 300 simulated hot days: 78.7 % stay under 60 °C (nominal ranges); the AI turns the gap into a supplier spec.",
        "4 Trust it: 300 simulated hot days: 98.7 % stay under 60 °C (nominal ranges); the AI turns the coolant into a supplier spec.")
rep(14, "Green: no hard failure (none meets all targets).", "Green: no hard failure (all 7 meet every target).")
set_notes(14, "Appendix A3 (search and confidence). All 640 combinations were searched with the bench-calibrated cell: 7 fit the ₹19,000 module budget with no hard failure, "
              "and all 7 meet every selected target; 3 of them have no warning. All 7 are 4S5P P28A with liquid cooling. Monte Carlo, 300 seeded draws, new R-B on a 40 °C day: "
              "98.7 % stay under the 60 °C ceiling and 75.7 % keep the 3 °C headroom; with the wider 3–15 °C coolant range these fall to 56.0 % and 26.7 %. "
              "Calibrated inputs are drawn around their bench values; the coolant offset, plate conductance and cell spread keep their assumed ranges, so the coolant offset leads. "
              "These are fractions of simulated scenarios, not measured probabilities. The formulas on this page are the ones in bess_platform.py; BMS FET and shunt heat is checked separately by rule C4.")
import json
U = json.load(open(os.path.join(FIG, "s14_mc_hist.json")))
set_bar(14, 28, U["cats"], [("draws", U["counts"])])
_FC = {k.split()[0]: v for k, v in json.load(open(os.path.join(ROOT, "results_search.json")))["search"]["fail_count"].items()}
_cats = list(chart_of(14, 21).plots[0].categories)
_rows = sorted(((c, _FC.get(c.split()[0], 0)) for c in _cats), key=lambda kv: kv[1])
set_bar(14, 21, [c for c, _ in _rows], [("designs failing", [v for _, v in _rows])])
swap_picture(14, 41, "s14_studio.jpg")

# ================================================================== slide 15 (A4)
rep(15, "give G = 8.0–10.7 W/K and a hottest cell of 55.2–57.6 °C (uniform heating; 57.0–59.4 °C in the hot125 case), near the twin's 58.19 °C.",
        "give G = 8.0–10.7 W/K and a hottest cell of 55.2–57.6 °C (uniform heating; 57.0–59.4 °C in the hot125 case), near the pre-bench twin's 58.19 °C (FEM run on the pre-bench heat trace; bench-calibrated twin 54.81 °C).")
t = table_of(15, "Target offset")
set_row(t, "5 °C (today's assumption, radiator-to-air UA)", ["14 W/K", "140 W"])
for r in range(len(t.rows)):
    if t.cell(r, 0).text.startswith("4.19"): set_cell(t, r, 0, "7.41 °C (new cells, full run)"); set_cell(t, r, 1, "about 10 W/K"); set_cell(t, r, 2, "about 100 W")
    elif t.cell(r, 0).text.startswith("3.63"): set_cell(t, r, 0, "4.02 °C (aged cells, full run)"); set_cell(t, r, 1, "about 24 W/K"); set_cell(t, r, 2, "about 240 W")
rep(15, "Offset is about (85 W + 5 W pump) divided by the radiator UA (85 W = average heat over the 760 s mission). Published ratings (W at 10 K above air) put a 240 mm-class radiator near 3.63 °C and a slim 280 mm near 4.5 °C",
        "Offset is about (module heat + 5 W pump) divided by the radiator UA (66 W new / 90 W aged: average heat over the first 480 s, bench-calibrated). Published ratings (W at 10 K above air) put a slim 240 mm radiator at 2–5 °C (new) and 2–6 °C (aged), by fan speed")
rep(15, "3.63 °C: new cells, full run. R-B keeps 3 °C headroom at or below this offset. 4.19 °C: same flip for the first 480 s.",
        "7.41 °C: new cells, full run. R-B keeps 3 °C headroom at or below this offset. 8.09 °C: same flip for the first 480 s.")
rep(15, "5 °C is what the model assumes today: peak 58.19 °C, headroom 1.81 °C, 1.19 °C short of the target.",
        "5 °C is what the model assumes today: peak 54.81 °C, headroom 5.19 °C (PASS, bench-calibrated cell).")
rep(15, "Aged cells: no offset from 2 to 15 °C gives a qualifying run on a 40 °C day. The limit there is the cells, not the coolant.",
        "Aged cells: the flip is at 4.02 °C (57.83 °C at 5 °C: MARGINAL, provisional until T2 is repeated with paste).")
rep(15, "So the hot-day verdict is conditional: R-B qualifies only if the loop holds the offset below 3.63 °C AND the plates reach the assumed 12.5 W/K (at FEM 10.7 W/K: ≤ 2.12 °C; at 8.0 W/K: no offset works).",
        "So the new-cell verdict holds while the loop keeps the offset below 7.41 °C AND the plates reach the assumed 12.5 W/K (at FEM 10.7 W/K: ≤ 6.33 °C; at 8.0 W/K: ≤ 3.81 °C).")
set_notes(15, "Appendix A4 (3D FEM, CFD, coolant offset). The 3D FEM showed that side plates cannot carry the heat across five cells (0.28–0.51 W/K), so the cold plates were moved under and over the cells: "
              "8.0–10.7 W/K and a 55.2–57.6 °C hottest cell (run on the pre-bench heat trace). The twin assumes 12.5 W/K, so it is slightly optimistic. Bench-calibrated, new R-B keeps the 3 °C headroom "
              "while the coolant stays within 7.41 °C of ambient over the full run (8.09 °C over the first 480 s); the model assumes 5 °C. Aged cells need 4.02 °C. "
              "That is why the cooling-loop test is the next bench test.")
swap_picture(15, 31, "s15_offset.png")

# ================================================================== slide 16 (A5)
rep(16, "Matched to the data-sheet 20 mΩ, peaks are 58.0–60.6 °C; the twin's 58.19 °C sits inside. None gives 3 K headroom.",
        "Matched to the data-sheet 20 mΩ, peaks are 58.0–60.6 °C; the pre-bench twin's 58.19 °C sat inside (bench-calibrated twin: 54.81 °C with 17.08 mΩ).")
rep(16, "Run time: models 712–744 s vs twin 760 s, so the twin is a few % optimistic;", "Run time: models 712–744 s vs pre-bench twin 760 s (calibrated 748 s), so the twin is a few % optimistic;")
t = table_of(16, "Property")
set_row(t, "Capacity, Ah", ["2.76 (bench)", None, None, None])
set_row(t, "DC resistance R25, mΩ", ["17.08 (bench)", None, None, None])
set_row(t, "Module mission energy, 25 °C", ["189 Wh", "289 Wh", "199 Wh", "279 Wh"])
set_row(t, "Hot cell, 40 °C day", ["54.8 °C", "53.3 °C", "58.3 °C", "51.7 °C"])
set_row(t, "Checks not passed", ["none (14 PASS)", None, "R4 MARGINAL, C2 FAIL, R7 FAIL", None])
rep(16, "Only all-rounder: 13 PASS, 1 MARGINAL at 4S5P, 1,434 g, ₹18,216.", "Only all-rounder: 14 PASS at 4S5P, 1,434 g, ₹18,216.")
rep(16, "30Q: 15 A cell in a 28 A branch fails C2 and reaches 60 °C (R4).", "30Q: 15 A cell in a 28 A branch fails C2 and runs 58.3 °C (R4 MARGINAL).")
rep(16, "P28A 6 A: our limit (DS 8.4 A).", "P28A 6 A: our limit (= earlier DS max; DS v1.3 lists 8.4 A at 23–45 °C); P28A Q and R25 from our bench.")
t = table_of(16, "Home backup, 48 V, 20 A for 2 h")
set_row(t, "Design (cheapest that qualifies / closest)", ["13S20P, Cu-Ni, natural air", None])
set_row(t, "Energy and run time at end of life", ["1,942 Wh, 2.0 h", "1,952 Wh, 2.0 h"])
set_row(t, "Hot-cell peak at 40 °C (screening ceiling)", ["41.4 °C (60 °C)", "40.8 °C (55 °C)"])
set_row(t, "Module mass (limit 20 kg)", ["14.0 kg", None])
set_row(t, "Module envelope (limit 15 L)", ["9.5 L", None])
set_row(t, "Module cost (₹, ASM prices)", ["₹142,928", None])
set_row(t, "Estimated cost per rated cycle (stated assumptions)", ["₹286", "₹179 (≈ 37 % lower)"])
set_row(t, "Verdict on the backup limits", ["PASS (0 FAIL)", None])
t = table_of(16, "Continuous current, from 23 °C to 2.5 V")
for row, (a, b) in zip(("20 A", "25 A", "30 A", "35 A"), (("67.5 °C", "2.76 Ah"), ("78.1 °C", "2.76 Ah"), ("87.8 °C", "2.76 Ah"), ("97.3 °C", "2.75 Ah"))):
    set_row(t, row, [a, b])
rep(16, "Model vs published: the model predicts ≈ 135 °C, about 30–35 °C hotter. In this one high-current, still-air, single-cell comparison the model predicted a higher temperature. The liquid-cooled module's temperature error remains unknown.",
        "Model vs published: bench-calibrated, the model predicts ≈ 97 °C at 35 A, close to the reported ≈ 100 °C (pre-bench ≈ 135 °C, 30–35 °C hotter). The liquid-cooled module's temperature error remains unknown.")
rep(16, "Likely cause: the still-air heat path of a lone cell (0.06 W/K) is an assumption (ASM). Bench test T2 measures it.",
        "Why it moved: the bench R25 (17.08 mΩ) and heat capacity; the still-air path of a lone cell (0.06 W/K) is still ASM.")
rep(16, "The lumped hot-cell rule is about 2.4 K conservative; verdicts stay on the lumped rule until bench T2/T5.",
        "The lumped hot-cell rule is about 1.6 K conservative; verdicts stay on the lumped rule until a module test and T5 on 30 cells.")
t = table_of(16, "Case (R-B, 40 °C)")
set_row(t, "New cells, G 12.5 W/K", ["54.81 °C", "53.18 °C"])
set_row(t, "New cells, FEM G 10.7 W/K", ["55.80 °C", "53.96 °C"])
set_row(t, "New cells, FEM G 8.0 W/K", ["58.03 °C", "55.69 °C"])
set_row(t, "Aged cells, G 12.5 W/K", ["57.83 °C, 600 s", "55.89 °C, 600 s"])
set_row(t, "+ BMS heat in cells (3.5 W avg)", [None, "53.57 °C"])
ch = chart_of(16, 27); cd = CategoryChartData(); cd.categories = ["Energy / kg", "Power (A)", "Low resistance", "Cycle life", "Low cost / Ah", "Hot-day charge"]
for name, vals in (("Molicel P28A", [96, 78, 70, 100, 73, 100]), ("Molicel P42A", [96, 100, 75, 100, 100, 75]),
                   ("Samsung 30Q", [100, 33, 46, 27, 71, 83]), ("Samsung 40T", [91, 78, 100, 12, 79, 75])): cd.add_series(name, vals)
ch.replace_data(cd)
set_notes(16, "Appendix A5 (cross-checks, cell library, LFP). PyBaMM cell heat run through the twin's thermal network gave a 40 °C peak of 58.0–60.6 °C with the data-sheet 20 mΩ; "
              "the pre-bench twin's 58.19 °C sat inside. With our bench values (R25 17.08 mΩ) the twin gives 54.81 °C. liionpack shows the twin's worst-cell heat factor is on the safe side. "
              "In the cell library only the P28A works as a 4S5P all-rounder. LFP was added as data only; for home backup it fails mass and volume. "
              "The published 35 A still-air single-cell test (about 100 °C) is now matched within a few degrees (97 °C; pre-bench 135 °C). "
              "A 20-node per-cell thermal network reproduces the twin's average cell exactly and puts the hottest cell at 53.2 °C (p95) against the lumped rule's 54.81 °C; "
              "at the FEM's 8.0 W/K 55.7 °C, and aged cells at 40 °C run 600 s at 55.9 °C. So the lumped verdicts are on the safe side.")

# ================================================================== slide 17 (A6)
rep(17, "Split over 5 branches × p95 factor 1.178 (M3)", "Split over 5 branches × p95 factor 1.177 (M3)")
rep(17, "187 Wh", "189 Wh", exact=True); rep(17, "760 s mission, 25 °C", "748 s mission, 25 °C", exact=True); rep(17, "58.2 °C", "54.8 °C", exact=True); rep(17, "142 Wh", "145 Wh", exact=True)
t = table_of(17, "Parameter")
set_row(t, "P28A capacity / cut-off / limit", ["2.76 Ah / 2.5 V / 60 °C", "bench T1; DS [6]"])
set_row(t, "R_p, τ_p (polarisation)", ["3.58 mΩ, 17.6 s", "bench T4 (calibrated)"])
t = table_of(17, "Claim on the slides")
for r in range(len(t.rows)):
    c0 = t.cell(r, 0).text
    if c0.startswith("0 of 640"): set_cell(t, r, 0, "7 of 640 meet every target; 7 within budget, no FAIL (40 °C, new, bench-calibrated)")
    elif c0.startswith("Aged R-B, 40 °C, 480 s"): set_cell(t, r, 0, "Aged R-B, 40 °C, 480 s: 75 / 80 / 85 % → 96.63 / 102.15 / 107.57 Wh")
    elif c0.startswith("Coolant crossing"): set_cell(t, r, 0, "Coolant crossing 7.41 °C (full run), 8.09 °C (480 s); aged: 4.02 °C")
    elif c0.startswith("Python = browser engine"): set_cell(t, r, 3, "1,048 + 31 + 35 + 165 comparisons, 0 mismatches")
    elif c0.startswith("Every committed result"): set_cell(t, r, 3, "every check passes (~16 min)")
    elif c0.startswith("Automated tests"): set_cell(t, r, 3, "123 passed")
    elif c0.startswith("Single-cell check pipeline"): set_cell(t, r, 2, "bench T1–T7, cell B-02 (calib.json); held-out test not run")
rep(17, "Status: simulation and software checks only. No hardware measurement, user session, independent review or recording is claimed. Counts were rerun on this release.",
        "Status: simulation and software checks, with cell values calibrated on our own bench (one P28A, T1–T7). No module or cooling-loop measurement, user session, independent review or recording is claimed. Counts were rerun on this release.")
t = table_of(17, "Check")
set_row(t, "R-B peak at 40 °C", ["≈ 54.8 °C", "54.81 °C", "54.8086 (Python engine)"])
set_row(t, "Headroom / shortfall at 3 °C", ["5.2 °C / none", "5.19 °C / —", "5.1914 / —"])
set_row(t, "Current scaling that meets 57 °C", ["100 % (aged ≈ 97 %)", "100 % (aged 96.6 %)", "100 % (aged 96.57 %, Python bisection)"])
set_row(t, "Coolant above ambient needed", ["≈ 7.4 °C", "7.4 °C", "7.41 °C"])
set_row(t, "Nominal drone search", ["7 of 640 meet every target", "640 searched, 7 qualify", "full-engine brute force: 8 without hard failure, 7 within ₹19,000, best headroom 5.19 °C"])
set_row(t, "Drone at 25 °C ambient", [None, "₹16,388, 42.39 °C", None])
set_row(t, "Scooter, nominal", [None, "960 searched, 27 qualify, ₹79,016", None])
set_row(t, "Backup, nominal", [None, "1,120 searched, 41 qualify, ₹1,29,034", None])
rep(17, "All temperatures are simulation results; bench calibration (T1–T7) is still to be done.", "All temperatures are simulation results; cell values are bench-calibrated (T1–T7, cell B-02), the cooling loop is not yet measured.")
rep(17, "Rerun on 8 Dec 2026 (this release): python3 reproduce.py regenerates and compares every committed results_*.json except results_test_value_RB.json: every check PASS, ALL RESULTS REPRODUCED in 460 s; parity 1,045 + 31 + 35 + 163 comparisons, 0 mismatches; python3 -m pytest tests -q: 118 passed.",
        "Rerun on 12 Dec 2026 (bench-calibrated release): python3 reproduce.py regenerates and compares every committed results_*.json except results_test_value_RB.json: every check PASS, ALL RESULTS REPRODUCED in " + os.environ.get("REPRO_S", "984") + " s; parity 1,048 + 31 + 35 + 165 comparisons, 0 mismatches; python3 -m pytest tests -q: 123 passed.")
rep(17, "Ageing: at 40 °C R-B finishes the 480 s task down to 89 % capacity (≈ 150 cycles), then hits 60 °C. Fix, firmware only: derate 100 → 93 % current keeps < 60 °C by end of life (57 °C target: ≈ 80–83 %). 4S6P also fixes it but breaks R6, R7, R12.",
        "Ageing: at 40 °C R-B finishes the 480 s task below 60 °C at every capacity down to 80 % (end of life). The 3 °C margin at end of life needs 79–96 % current (firmware derate); 4S6P also gives it but breaks R6, R7, R12.")
rep(17, "After a 1C charge at 40 °C: 57.75 vs 57.70 °C from cold (τ ≈ 70 s): no rest needed. Tornado: cell R and cold-plate G move the peak most (≈ ±1.8 °C).",
        "After a 1C charge at 40 °C: 54.46 vs 54.28 °C from cold (τ ≈ 92 s): no rest needed. Tornado (±20 % each): cell R and cold-plate G move the peak most (≈ ±1.5 °C); the Monte Carlo ranks the coolant offset first because its own range (3–7 °C, ±40 %) is wider.")
rep(17, "Literature fit of cell R (independent energy test, 10–30 A [30]): 22.9 vs 20 mΩ, rms error 8.9 → 6.6 %. New R-B at 40 °C: 58.9 °C, still passes; derate from ≈ 96 % capacity, 88 % current at end of life.",
        "Literature fit of cell R (pre-bench, independent energy test, 10–30 A [30]): 22.9 vs 20 mΩ effective, rms error 8.9 → 6.6 %. The engine now uses the bench 17.08 mΩ.")
t = table_of(17, "Case")
set_row(t, "New, 40 °C", ["PASS 54.8 °C", "MARGINAL 57.4 °C"])
set_row(t, "End of life, 25 °C", [None, "FAIL 475.5 s < 480"])
set_row(t, "Detect it by", [None, "+125 mV at burst"])
X = json.load(open(os.path.join(ROOT, "results_extra.json")))
path = X["ageing_path"]
set_bar(17, 116, [f"{p['capacity'] * 100:g}" for p in path],
        [("480-s peak, 40 °C", [p["at40"]["task_peak480"] for p in path]), ("60 °C limit", [60.0] * len(path)), ("57 °C target", [57.0] * len(path))])
lab = {"R25": "Cell resistance (bench)", "cool_scale": "Cold-plate G", "cp_cell": "Cell heat capacity (bench)", "cell_sigma": "Cell spread", "sink_offset_liquid": "Coolant offset", "R_T_slope": "R vs temperature (bench)"}
items = [i for i in X["tornado_40C"]["items"] if i["param"] in lab]
set_bar(17, 117, [lab[i["param"]] for i in items], [("−20 %", [i["minus20"] for i in items]), ("+20 %", [i["plus20"] for i in items])])

# ================================================================== slide 18 (A7)
t = table_of(18, "Measurement")
set_row(t, "Predicted peak, RMS error (whole map)", [None, "0.37 °C", "PASS"])
t = table_of(18, "Coolant above ambient")
set_row(t, "+3 °C", ["×0.59", "today's cold plates are enough (41 % spare)"])
set_row(t, "+5 °C (assumed)", ["×0.73", "today's cold plates are enough (27 % spare)"])
set_row(t, "+7 °C", ["×0.94", "today's cold plates are just enough"])
set_row(t, "+10 °C", ["×1.67", "+67 % better plates or pads"])
rep(18, "Read-out: with today's cold plates the coolant must stay within 3.6" + NB + "°C of ambient; the model assumes 5" + NB + "°C, which is exactly why R-B is MARGINAL.",
        "Read-out: with today's cold plates the coolant may run up to 7.4" + NB + "°C above ambient (physics: 7.41" + NB + "°C); the model assumes 5" + NB + "°C, so new R-B passes. Aged cells need ≤ 4.0" + NB + "°C.")
rep(18, "Live in the prototype: the 16 AI picks (pink, numbered) hug the 57 °C line; R-B as assumed (diamond) sits on the side that misses the target.",
        "Live in the prototype: the 16 AI picks (pink, numbered) hug the 57 °C line; R-B as assumed (diamond) sits on the side that meets the target.")
t = table_of(18, "City")
CL = json.load(open(os.path.join(ROOT, "results_climate_RB.json")))["rows"]
cities = {}
for r in CL: cities.setdefault(r["city"], {})[r["scenario"]] = r
for c, v in cities.items():
    n_, rc = v["normal"], v["record"]
    set_row(t, c, [f"{n_['T_amb']:.1f}", n_["level"], f"{round(n_['k3'] * 100)} %", f"{rc['T_amb']:.1f}", rc["level"], f"{round(rc['k3'] * 100)} %"])
rep(18, "Python scan: 0 of 640 designs keep < 60 °C at 49.0 °C and full current.", "Python scan: 36 of 640 designs keep < 60 °C at 49.0 °C and full current; none within mass and cost.")
t = table_of(18, "")
for r in range(len(t.rows)):
    k = (t.cell(r, 0).text.strip(), t.cell(r, 1).text.strip())
    if k == ("R-B", "3 × 7 even grid"): [set_cell(t, r, c, v) for c, v in zip(range(2, 7), ("428 / 441", "0", "13", "1.48 °C", "0.47 °C"))]
    elif k == ("R-B", "active learning"): set_cell(t, r, 6, "0.37 °C")
    elif k == ("R-C", "3 × 7 even grid"): [set_cell(t, r, c, v) for c, v in zip(range(2, 7), ("430 / 441", "0", "11", "1.53 °C", "0.49 °C"))]
    elif k == ("R-C", "active learning"): set_cell(t, r, 6, "0.48 °C")
rep(18, "R-C repeats the result: 440 vs 441, one false pass 0.064" + NB + "°C over the line.", "R-C repeats the result: 430 vs 441, no false pass, 11 false fails.")
rep(18, "Gain: 3 boundary calls; the even grid fits the whole map better (RMSE 0.27 vs 0.87 °C).", "Gain: 13 boundary calls; active learning also fits the whole map better (RMSE 0.37 vs 0.47 °C).")
rep(18, "Average day (hottest-month mean max): 8 of 17 stay ≤ 57 °C at full current; 9 need < 100 % current (8 MARGINAL; Nagpur 43.1 °C FAIL, 83 %).",
        "Average day (hottest-month mean max): 16 of 17 stay ≤ 57 °C at full current; Nagpur (43.1 °C) is MARGINAL and needs 97 % current.")
rep(18, "Record day: all 17 need < 100 % current for the 3 °C margin (Jaipur 46 %); 15 reach 60 °C at full current.",
        "Record day: 14 of 17 need < 100 % current for the 3 °C margin (Jaipur 56 %); 10 reach 60 °C at full current.")
rep(18, "Bigger battery? No: 0 of 640 searched designs stay < 60 °C at 49.0 °C and full current. The BMS derate per city is the answer.",
        "Bigger battery? 36 of 640 stay < 60 °C at 49.0 °C and full current, but none within 1.5 kg and ₹19,000. The BMS derate per city is the answer.")
rep(18, "Record day: all 17 need < 100 % current; Bengaluru and Guwahati stay under 60 °C.", "Record day: 14 of 17 need < 100 % current; 7 stay under 60 °C at full current.")
swap_picture(18, 47, "s18_equal_budget.png"); swap_picture(18, 28, "s18_gp_map.png"); swap_picture(18, 43, "s18_india_record.png")

# ================================================================== slide 19 (A8)
t = table_of(19, "ID")
set_row(t, "A4", [None, None, "at 40 °C a sensor on an average cell reads 2.7 K below the hottest cell; trip at 57.3 °C on the sensor, or put one sensor where the FEM map shows the hottest cell"])
set_row(t, "A11", [None, None, "end of life 145 Wh, 138 Wh after a 5 % reserve, against 100 Wh"])
rep(19, "route thermistors to the MCU, trip 3.7 K lower on the sensor, add a pack fuse", "route thermistors to the MCU, trip 2.7 K lower on the sensor, add a pack fuse")
rep(19, "At 10.7 W/K the hottest cell reaches 59.5 °C (MARGINAL); at 8.0 W/K it reaches 60.0 °C at 316 s and the mission stops (FAIL).",
        "Bench-calibrated: at 10.7 W/K the hottest cell reaches 55.8 °C (PASS); at 8.0 W/K 58.0 °C (MARGINAL) and the mission completes.")
rep(19, "Honest statement: R-B meets R4 on a 40 °C day only with BMS derating, to 83–96 % of the mission current, depending on how well the cold plates are bonded. The bench heating test (T2) and a plate contact check decide where in this range the module sits.",
        "Honest statement: R-B meets R4 on a 40 °C day at every plate value; the 3 °C margin holds at 12.5 and 10.7 W/K and needs 96 % current at 8.0 W/K. A plate contact test decides where the module sits.")
rep(19, "Sensing: a thermistor on an average cell reads 3.7 K below the hottest cell at the 40 °C peak, so the over-temperature trip on the sensor is set at 56.3 °C,",
        "Sensing: a thermistor on an average cell reads 2.7 K below the hottest cell at the 40 °C peak, so the over-temperature trip on the sensor is set at 57.3 °C,")
t = table_of(19, "Dimension")
set_row(t, "Model fidelity", ["lumped thermal; cell bench-calibrated, loop ASM", None])
set_row(t, "Validation", ["bench T1–T7 on one P28A; independent P28A data", None])
rep(19, "a 20-cell per-cell thermal network (Appx A5) is built and shows the lumped rule is ~2.4 K conservative.", "a 20-cell per-cell thermal network (Appx A5) is built and shows the lumped rule is ~1.6 K conservative.")
rep(19, "Absolute temperatures may be off by several kelvin until calibration; rankings are more reliable.", "Cooling loop still ASM: absolute temperatures may be off by a few K.")
rep(19, "No bench measurement or user interview of our own yet.", "Bench: one cell (B-02); no module, loop or user data yet.")
rep(19, "ASM values → bench day T1–T7", "Cell ASM → bench T1–T7 (done); loop → W1–W2")
rep(19, "R-B 40 °C peak 58.2 °C vs lowest published 21700 onset 131 °C (ARC) → 72.8" + NB + "°C margin.", "R-B 40 °C peak 54.8 °C vs lowest published 21700 onset 131 °C (ARC) → 76.2" + NB + "°C margin.")
rep(19, "58.2 °C peak", "54.8 °C peak", exact=True)
rep(19, "72.8" + NB + "°C margin", "76.2" + NB + "°C margin", exact=True)
rep(19, "Live module checker (R-B vs baseline, engine v3.2): same verdicts as the table: 13 PASS · 1 MARGINAL vs 8 PASS · 2 WARN · 4 FAIL.",
        "Live module checker (R-B vs baseline, engine v3.2, bench-calibrated): same verdicts as the table: 14 PASS vs 8 PASS · 2 WARN · 4 FAIL.")
set_notes(19, "Appendix A8 (AIS-156, passport, limits). Design-stage readiness: 5 met, 3 gaps, 3 open. The gaps are cheap: route 7 of the 8 thermistors to MCU ADC channels, "
              "trip 2.7 K lower on the sensor, and add a pack fuse. Bench-calibrated, at the FEM's 8.0–10.7 W/K the 40 °C peak is 55.8–58.0 °C and the mission completes; "
              "the 3 °C margin needs 96 % current at 8.0 W/K. The passport is design-stage data only; no BPAN is issued. Module ₹18,216 and 1.434 kg; with the vehicle-side loop ₹21,541 and 1.744 kg.")
swap_picture(19, 20, "s19_fem_bounds.png"); swap_picture(19, 72, "s19_passport.png"); swap_picture(19, 70, "s19_checker.jpg")

# ================================================================== slide 20 (A9)
t = table_of(20, "Decision")
set_row(t, "Catch an end-of-life failure before building", [None, "Earlier 4S4P candidate rejected in software: 476.5 s at end of life, needs 480 s", None])
set_row(t, "Choose the first lab test", [None, "Cooling-loop tests settle ≈ 16–17 % each of the hot-day verdict uncertainty, the cell pulse test 3 %; the cell tests are done (Appx A9)", None])
set_row(t, "Write the cooling spec", [None, "Coolant ≤ 7.4 °C above ambient at 12.5 W/K (new cells), ≤ 4.0 °C aged; 21 runs instead of 441", None])
set_row(t, "Fix a near-miss", [None, "What-if: aged cells meet 57 °C at 96.6 % current; ₹1,068 buys ≈ 1.1 °C (R-B vs R-C)", None])
t = table_of(20, "#")
for tb_ in [sh.table for sh in S(20).shapes if getattr(sh, "has_table", False) and sh.has_table and sh.table.cell(0, 0).text.strip() == "#"]:
    for r in range(len(tb_.rows)):
        if tb_.cell(r, 0).text.strip() == "29":
            set_cell(tb_, r, 1, "Business Insider India, 25 Apr 2022: Ola 1,441, Pure EV 2,000, Okinawa 3,215 scooters recalled (≈ 6,650)")
swap_picture(20, 11, "s20_test_value.png"); swap_picture(20, 15, "s20_risk.png"); swap_picture(20, 3, "s20_products.png")

prs.save(PPTX)
print("updated", PPTX)
