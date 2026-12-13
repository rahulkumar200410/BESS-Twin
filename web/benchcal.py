"""Bench calibration for the built pages: calib.json (repository root) as a small script block, inserted right after
the inlined engine, so the Studio, the Quick Checker and the 3D Lab start in the same calibrated state as
bess_platform.py (which applies calib.json on import). Without calib.json the pages start on data-sheet values."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
REPORT = "calib.json · bench report BESS-Twin_Bench_Test_Report_T1-T7.pdf, Section 10 (Molicel P28A cell B-02, tests T1–T7)"
STILL_ASM = ["coolant offset above ambient (radiator test pending)", "cold-plate conductance (plate test pending)",
             "cell-to-cell spread (4 cells tested; at least 30 needed)"]

def meta():
    p = os.path.join(ROOT, "calib.json")
    if not os.path.exists(p): return None
    vals = {k: v for k, v in json.load(open(p, encoding="utf-8")).items() if k != "cell"}
    return dict(file="calib.json", values=vals, report=REPORT, still_asm=STILL_ASM)

def script():
    m = meta()
    if m is None: return ""
    body = "window.BESS_BENCH_CAL = " + json.dumps(m, ensure_ascii=False, separators=(",", ":")) + ";"
    assert "</script" not in body
    return "\n<script id=\"benchcal\">\n" + body + "\n</script>"

def inject(html):
    """Insert the calibration block right after the inlined engine (<script id="engine">...</script>)."""
    s = script()
    if not s: return html
    i = html.find("<script id=\"engine\">")
    if i < 0: i = html.rfind("<script", 0, html.index("const CELLS_DS"))   # engine inlined in an unnamed script block
    j = html.index("</script>", i) + len("</script>")
    return html[:j] + s + html[j:]
