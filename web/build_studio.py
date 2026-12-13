#!/usr/bin/env python3
"""Build bess_studio.html: web/studio_src.html with web/engine.js inlined, so the studio runs offline
and always uses exactly the engine that web/test_parity.js checks against bess_platform.py.

    python3 web/build_studio.py          writes bess_studio.html, docs/index.html and docs/studio.html
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MARK = "<script id=\"engine\">/*ENGINE*/</script>"

def calimpact(root):
    """Pre-bench vs bench-calibrated R-B, from the committed calibration impact study (None if absent)."""
    import json
    p = os.path.join(root, "results_calibration_impact.json")
    if not os.path.exists(p): return None
    c = json.load(open(p, encoding="utf-8")); v = c["variants"]
    keep = ("RB_new_40C", "RB_eol_40C", "RB_R4", "finder_new_40C")
    return dict(prebench={k: v["prebench"][k] for k in keep}, calibrated={k: v["calibrated"][k] for k in keep},
                range=c["summary"]["RB_new_40C_peak_range_calibrated_variants"], source="results_calibration_impact.json")

def main():
    src = open(os.path.join(HERE, "studio_src.html"), encoding="utf-8").read()
    engine = open(os.path.join(HERE, "engine.js"), encoding="utf-8").read()
    if src.count(MARK) != 1:
        raise SystemExit("studio_src.html must contain the engine marker exactly once")
    if "</script" in engine:
        raise SystemExit("engine.js contains '</script', which would break inlining")
    out = src.replace(MARK, "<script id=\"engine\">\n" + engine.rstrip("\n") + "\n</script>")
    qr = open(os.path.join(HERE, "vendor", "qrcode.js"), encoding="utf-8").read()   # qrcode-generator 1.4.4, MIT
    if out.count("<script id=\"qrlib\">/*QRLIB*/</script>") != 1 or "</script" in qr:
        raise SystemExit("QR library marker missing or library not inlinable")
    out = out.replace("<script id=\"qrlib\">/*QRLIB*/</script>", "<script id=\"qrlib\">\n" + qr.rstrip("\n") + "\n</script>")
    qc = open(os.path.join(HERE, "quickcal.js"), encoding="utf-8").read()   # in-browser calibration, checked by web/test_quickcal.js
    if out.count("<script id=\"quickcal\">/*QUICKCAL*/</script>") != 1 or "</script" in qc:
        raise SystemExit("quick-calibration marker missing or file not inlinable")
    out = out.replace("<script id=\"quickcal\">/*QUICKCAL*/</script>", "<script id=\"quickcal\">\n" + qc.rstrip("\n") + "\n</script>")
    root = os.path.dirname(HERE)
    # committed study results the page shows but cannot re-run itself (labelled as such on the page)
    import json
    sc = json.load(open(os.path.join(root, "results_scenarios.json"), encoding="utf-8"))
    ai = json.load(open(os.path.join(root, "results_ai_baseline.json"), encoding="utf-8"))
    for d in ai["designs"].values():
        for k in ("fixed_3x7", "active_learning_21"): d[k].pop("training_points", None)
    res = dict(uq=sc["uncertainty_cooling_assumption"], cost=sc["cost_boundary"], four=sc["rb_four_cases"], ai=ai,
               extra=json.load(open(os.path.join(root, "results_extra.json"), encoding="utf-8")),
               litcal=json.load(open(os.path.join(root, "literature_calibration.json"), encoding="utf-8")),
               coolit=json.load(open(os.path.join(root, "results_coolant_lit.json"), encoding="utf-8")),
               synthcal=json.load(open(os.path.join(root, "bench", "selftest_synthetic", "selftest_calib.json"), encoding="utf-8")),
               calimpact=calimpact(root),
               propscr=(json.load(open(os.path.join(root, "results_propagation_screening.json"), encoding="utf-8")) if os.path.exists(os.path.join(root, "results_propagation_screening.json")) else None),
               srchext=(json.load(open(os.path.join(root, "results_search_extended.json"), encoding="utf-8")) if os.path.exists(os.path.join(root, "results_search_extended.json")) else None),
               srchx=(json.load(open(os.path.join(root, "results_search_explained.json"), encoding="utf-8")) if os.path.exists(os.path.join(root, "results_search_explained.json")) else None),
               pubds=(json.load(open(os.path.join(root, "results_public_datasets.json"), encoding="utf-8")) if os.path.exists(os.path.join(root, "results_public_datasets.json")) else None),
               litchk=(json.load(open(os.path.join(root, "results_literature_checks.json"), encoding="utf-8")) if os.path.exists(os.path.join(root, "results_literature_checks.json")) else None),
               sources=dict(uq="results_uq_RB.json + results_uq_RB_lit_conservative.json (via results_scenarios.json)", ai="results_ai_baseline.json"))
    RMARK = "<script id=\"results\">/*RESULTS*/</script>"
    if out.count(RMARK) != 1: raise SystemExit("results marker missing")
    out = out.replace(RMARK, "<script id=\"results\">\nwindow.BESS_RESULTS = " + json.dumps(res, separators=(",", ":")) + ";\n</script>")
    # fonts (SIL OFL 1.1, licences in web/vendor/fonts/) embedded as base64 so the page renders identically offline
    import base64
    FD = os.path.join(HERE, "vendor", "fonts")
    faces = [("Inter", 400, "inter-latin-400-normal.woff2"), ("Inter", 600, "inter-latin-600-normal.woff2"),
             ("Barlow Semi Condensed", 600, "barlow-semi-condensed-latin-600-normal.woff2"), ("IBM Plex Mono", 500, "ibm-plex-mono-latin-500-normal.woff2")]
    css = "".join("@font-face{font-family:'%s';font-style:normal;font-weight:%d;font-display:swap;src:url(data:font/woff2;base64,%s) format('woff2')}\n"
                  % (n, w, base64.b64encode(open(os.path.join(FD, f), "rb").read()).decode()) for n, w, f in faces)
    if out.count("/*FONTS*/") != 1: raise SystemExit("fonts marker missing")
    out = out.replace("/*FONTS*/", css)
    import benchcal; out = benchcal.inject(out)   # start in the bench-calibrated state (calib.json)
    os.makedirs(os.path.join(root, "docs"), exist_ok=True)
    # docs/ is what GitHub Pages serves: the Studio is the home page (index.html) and stays at studio.html for old links.
    # The quick checker is docs/checker.html online and bess_dashboard.html offline.
    if out.count('href="checker.html"') != 1: raise SystemExit("checker link missing")
    offline = out.replace('href="checker.html"', 'href="bess_dashboard.html"').replace('href="lab.html"', 'href="bess_lab.html"')
    for rel, page in (("bess_studio.html", offline), (os.path.join("docs", "studio.html"), out)):   # docs/index.html is the one-page site (build_app.py)
        open(os.path.join(root, rel), "w", encoding="utf-8").write(page)
    print(f"wrote bess_studio.html and docs/studio.html ({len(out) // 1024} KB)")

if __name__ == "__main__":
    main()
