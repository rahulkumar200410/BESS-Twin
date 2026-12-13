#!/usr/bin/env python3
"""Build the single-file BESS-Twin site: Studio, Quick Checker and 3D Lab in one page with one tab bar.
Each built page is gzipped and stored base64 inside the shell; a tab is unpacked only when first opened,
so the start-up cost is one page, not three. Run after build_studio.py, build_dashboard.py and build_lab.py.

    python3 web/build_app.py      writes docs/index.html (site home) and BESS-Twin.html (offline single file)
"""
import os, re, gzip, base64
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
BRIDGE = r"""<script>
// Inside the one-page site: links to the other tools switch tabs instead of loading a missing file.
(function () { if (window.parent === window) return; document.documentElement.classList.add("in-app");
  function go(u) { var m = String(u).match(/^(?:\.\/|(studio|checker|lab|index)\.html)(?:\?[^#]*)?(#.*)?$/); if (!m) return false;
    parent.postMessage({bessApp: (m[1] === "index" || !m[1]) ? "studio" : m[1], hash: m[2] || ""}, "*"); return true; }
  window.__bessGo = function (u) { if (!go(u)) location.href = u; };
  document.addEventListener("click", function (e) { var a = e.target.closest && e.target.closest("a[href]"); if (!a) return;
    var h = a.getAttribute("href");
    if (go(h)) { e.preventDefault(); e.stopPropagation(); return; }
    // in-page anchors: a srcdoc page would resolve "#x" against the outer page, so move the fragment by hand
    if (h.charAt(0) === "#" && !e.defaultPrevented && a.target !== "_blank") { e.preventDefault(); if (location.hash !== h) location.hash = h; else { var t = document.getElementById(h.slice(1)); if (t) t.scrollIntoView(); } } }, true);
  addEventListener("message", function (e) { if (!e.data) return; if (e.data.bessSetHash) location.hash = e.data.bessSetHash; if ("bessVisible" in e.data) window.__bessHidden = !e.data.bessVisible; });
})();
</script>"""
LINKS = {"studio.html": "#app-studio", "./": "#app-studio", "checker.html": "#app-checker", "lab.html": "#app-lab"}

def pack(path):
    html = open(path, encoding="utf-8").read()
    html = html.replace("location.href = checkerURL()", "window.__bessGo(checkerURL())")
    i = html.index("<head>") + len("<head>")
    html = html[:i] + "\n" + BRIDGE + html[i:]
    return base64.b64encode(gzip.compress(html.encode("utf-8"), 9, mtime=0)).decode()   # mtime=0: rebuilds are byte-identical

def fill_home(out):
    """Home-page numbers come from the committed results, so the page cannot drift from the engine."""
    import json
    r = json.load(open(os.path.join(ROOT, "results_recommended.json"), encoding="utf-8"))["designs"]["R-B 4S5P low-loss"]
    a = json.load(open(os.path.join(ROOT, "results_ais156.json"), encoding="utf-8"))
    pk = r["mission40"]["Thot_max"]; ks = [r["derate40_3K"]] + [x["k3"] for x in a["fem_bounded"]]
    pct = lambda t: max(0.0, min(100.0, (t - 40.0) / 20.0 * 100.0))
    vals = {"PEAK40": f"{pk:.1f}", "MARGIN": f"{r['T_MAX'] - pk:.1f}", "PINPCT": f"{pct(pk):.1f}", "LIMPCT": f"{pct(r['T_MAX'] - 3.0):.1f}",
            "KLO": f"{min(ks) * 100:.0f}", "KHI": f"{min(1.0, max(ks)) * 100:.0f}",
            "WH": f"{r['mission25']['Wh']:.0f}", "WHEOL": f"{r['mission25_eol']['Wh']:.0f}", "KG": f"{r['bom']['mass_module'] / 1000:.3f}",
            "INR": f"{r['bom']['inr_module']:,}", "VOL": f"{r['geom']['volume_L']:.2f}", "WHL": f"{r['geom']['Wh_per_L']:.0f}",
            "OFFSET": f"{a['ais156']['sensor_offset_K']:.1f}"}
    # verdict wording follows the committed numbers (bench-calibrated since 11 Dec 2026)
    imp = json.load(open(os.path.join(ROOT, "results_calibration_impact.json"), encoding="utf-8"))
    eol40 = imp["variants"]["calibrated"]["RB_eol_40C"] if "variants" in imp else imp["calibrated"]["RB_eol_40C"]
    head = r["T_MAX"] - pk
    fem = sorted(x["Thot"] for x in a["fem_bounded"])
    vals["FEMLO"], vals["FEMHI"] = f"{fem[0]:.1f}", f"{fem[-1]:.1f}"
    vals["B40CLS"], vals["B40TXT"] = ("green", "40 °C day: PASS") if head >= 3.0 else ("amber", "40 °C day: MARGINAL")
    eol_head = r["T_MAX"] - eol40["peak"]
    vals["SAY"] = (f"On a 40 °C day the hottest cell reaches {pk:.1f} °C, {head:.1f} °C below the 60 °C ceiling: more than the 3 °C headroom we ask for. "
                   f"With end-of-life cells the margin shrinks to {eol_head:.1f} °C ({eol40['peak']:.1f} °C, MARGINAL), and <b>{min(ks) * 100:.0f}–{min(1.0, max(ks)) * 100:.0f} %</b> of the mission current keeps 3 °C if the cold plates conduct only as well as the 3D FEM says. "
                   "Cell values come from our bench test. Cooling is sized at the 3D FEM's 10.7 W/K (55.8 °C, PASS; this page shows the optimistic 12.5 W/K) and handed to suppliers as a spec with acceptance tests AT-1 / AT-2.")
    d4 = json.load(open(os.path.join(ROOT, "results.json"), encoding="utf-8"))["designs"]
    vals["EOL4P"] = f"{d4['Ablation 2a']['mission25_eol']['t']:g}"
    # replay data: the engine's 40 C run, every 4 s: t, average cell, hottest cell, current (bursts of 140 A for 20 s every 300 s)
    P = r["mission40"]["curve"]; f = r["current_factor"] if isinstance(r.get("current_factor"), (int, float)) else r["mc"]["p95"]
    import math
    sink = 40.0 + 5.0
    rows = []
    for t, Th, V in P[3::4]:          # the stored curve is the hottest cell; invert the hot-cell rule for the average
        Ta = (Th + (f * f - 1.0) * sink) / (f * f) if Th > sink else Th
        I = 140.0 if (t % 300.0) < 20.0 else 60.0
        rows.append([round(t), round(Ta, 2), round(Th, 2), I])
    vals["REPLAY"] = json.dumps(rows, separators=(",", ":"))
    for k, v in vals.items(): out = out.replace("{{" + k + "}}", v)
    assert "{{" not in out.split("<!--PAGES-->")[0] if "<!--PAGES-->" in out else True
    return out

def main():
    shell = open(os.path.join(HERE, "app_src.html"), encoding="utf-8").read()
    blocks = "\n".join(f'<script type="application/octet-stream" id="pg-{n}">{pack(os.path.join(ROOT, "docs", f))}</script>'
                       for n, f in (("studio", "studio.html"), ("checker", "checker.html"), ("lab", "lab.html")))
    assert shell.count("<!--PAGES-->") == 1
    out = shell.replace("<!--PAGES-->", blocks)
    FD = os.path.join(HERE, "vendor", "fonts")
    css = "".join("@font-face{font-family:'%s';font-style:normal;font-weight:%d;font-display:swap;src:url(data:font/woff2;base64,%s) format('woff2')}\n"
                  % (n, w, base64.b64encode(open(os.path.join(FD, f), "rb").read()).decode())
                  for n, w, f in [("Inter", 400, "inter-latin-400-normal.woff2"), ("Inter", 600, "inter-latin-600-normal.woff2"), ("Barlow Semi Condensed", 600, "barlow-semi-condensed-latin-600-normal.woff2")])
    out = out.replace("/*FONTS*/", css)
    out = fill_home(out)
    eng = open(os.path.join(HERE, "engine.js"), encoding="utf-8").read()
    assert "</script" not in eng and out.count("/*ENGINE*/") == 1
    out = out.replace("/*ENGINE*/", eng)
    import sys; sys.path.insert(0, HERE); import benchcal; out = benchcal.inject(out)   # the home simulator starts bench-calibrated too
    for rel in (os.path.join("docs", "index.html"), "BESS-Twin.html"):
        open(os.path.join(ROOT, rel), "w", encoding="utf-8").write(out)
    print(f"wrote docs/index.html and BESS-Twin.html ({len(out) // 1024} KB, three tools in one page)")

if __name__ == "__main__":
    main()
