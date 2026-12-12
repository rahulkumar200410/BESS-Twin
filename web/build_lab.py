#!/usr/bin/env python3
"""Build the 3D Lab: web/lab_src.html with three.js (MIT, web/vendor), the engine and the committed
cross-check results inlined, so the page runs offline and uses exactly the parity-tested engine.

    python3 web/build_lab.py          writes bess_lab.html and docs/lab.html
"""
import os, json, base64
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

def main():
    src = open(os.path.join(HERE, "lab_src.html"), encoding="utf-8").read()
    parts = {"<script id=\"three\">/*THREE*/</script>": ("three", open(os.path.join(HERE, "vendor", "three.min.js"), encoding="utf-8").read()),
             "<script id=\"engine\">/*ENGINE*/</script>": ("engine", open(os.path.join(HERE, "engine.js"), encoding="utf-8").read())}
    xc_path = os.path.join(ROOT, "crosscheck", "results_crosscheck.json")
    xc = json.load(open(xc_path, encoding="utf-8")) if os.path.exists(xc_path) else None
    parts["<script id=\"xcdata\">/*XC*/</script>"] = ("xcdata", "window.BESS_XC = " + json.dumps(xc, separators=(",", ":")) + ";")
    out = src
    for mark, (sid, body) in parts.items():
        if out.count(mark) != 1: raise SystemExit(f"marker {sid} missing")
        if "</script" in body: raise SystemExit(f"{sid} contains '</script'")
        out = out.replace(mark, f"<script id=\"{sid}\">\n" + body.rstrip("\n") + "\n</script>")
    FD = os.path.join(HERE, "vendor", "fonts")
    faces = [("Inter", 400, "inter-latin-400-normal.woff2"), ("Inter", 600, "inter-latin-600-normal.woff2"),
             ("Barlow Semi Condensed", 600, "barlow-semi-condensed-latin-600-normal.woff2"), ("IBM Plex Mono", 500, "ibm-plex-mono-latin-500-normal.woff2")]
    css = "".join("@font-face{font-family:'%s';font-style:normal;font-weight:%d;font-display:swap;src:url(data:font/woff2;base64,%s) format('woff2')}\n"
                  % (n, w, base64.b64encode(open(os.path.join(FD, f), "rb").read()).decode()) for n, w, f in faces)
    if out.count("/*FONTS*/") != 1: raise SystemExit("fonts marker missing")
    out = out.replace("/*FONTS*/", css)
    import benchcal; out = benchcal.inject(out)   # start in the bench-calibrated state (calib.json)
    offline = out.replace('href="studio.html"', 'href="bess_studio.html"').replace('href="checker.html"', 'href="bess_dashboard.html"')
    open(os.path.join(ROOT, "docs", "lab.html"), "w", encoding="utf-8").write(out)
    open(os.path.join(ROOT, "bess_lab.html"), "w", encoding="utf-8").write(offline)
    print(f"wrote docs/lab.html and bess_lab.html ({len(out) // 1024} KB, cross-check data {'embedded' if xc else 'MISSING'})")

if __name__ == "__main__":
    main()
