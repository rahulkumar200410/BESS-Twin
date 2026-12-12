#!/usr/bin/env python3
"""Recapture the README screenshots (docs/screenshots/) from the built, bench-calibrated pages.

    python3 web/release_check/capture_readme_shots.py          # needs playwright + Chrome at /usr/bin/google-chrome (or CHROME=...)

Opens bess_studio.html and bess_dashboard.html as shipped (calib.json applied, no ?cal=none), puts each view in the state
the README caption describes and overwrites the matching PNG. 22-module-anatomy.png (geometry, mass and cost only) and the
release-check shots 31/32 are left alone. Prints one line per file.
"""
import os, sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHOTS = os.path.join(ROOT, "docs", "screenshots")
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
STUDIO = "file://" + os.path.join(ROOT, "bess_studio.html")
CHECKER = "file://" + os.path.join(ROOT, "bess_dashboard.html")
errors = []

def out(name): return os.path.join(SHOTS, name)
def done(name, note=""): print(f"wrote docs/screenshots/{name}" + (f"  ({note})" if note else ""), flush=True)

def studio_page(b, w, h):
    pg = b.new_page(viewport={"width": w, "height": h})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(STUDIO)
    pg.wait_for_function("document.querySelector('#herofind .hfbig') && document.querySelector('#deccard .dcv')", timeout=120000)
    pg.wait_for_timeout(2500)
    pg.add_style_tag(content="header.top, #ctlform { position: static !important; }")   # keep sticky bars out of element shots
    return pg

def union_clip(pg, selectors, pad=0):
    boxes = [pg.locator(s).first.bounding_box() for s in selectors]
    x0 = min(bx["x"] for bx in boxes) - pad; y0 = min(bx["y"] for bx in boxes) - pad
    x1 = max(bx["x"] + bx["width"] for bx in boxes) + pad; y1 = max(bx["y"] + bx["height"] for bx in boxes) + pad
    return dict(x=x0, y=y0, width=x1 - x0, height=y1 - y0)

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])

    # ---- Studio: opening view (two widths, as before)
    for name, (w, h) in (("23-decision-hero.png", (1792, 1007)), ("15-review-hero.png", (1600, 899))):
        pg = studio_page(b, w, h); pg.screenshot(path=out(name))
        done(name, pg.inner_text("#herofind").split("\n")[0] + " of 640"); pg.close()

    pg = studio_page(b, 1600, 900)
    # cold plate selected in the part inspector
    pg.locator("#insparts button", has_text="Cold plates").first.click(); pg.wait_for_timeout(800)
    pg.locator("#insp").scroll_into_view_if_needed(); pg.wait_for_timeout(300)
    row = pg.locator("#insp").locator("xpath=..")
    row.screenshot(path=out("16-coldplate-inspector.png")); done("16-coldplate-inspector.png")

    # battery age: new against end of life at 40 C, cursor at the aged end of run
    pg.locator("#compare-age").scroll_into_view_if_needed(); pg.wait_for_timeout(2500)
    if pg.locator("#agecut").is_visible(): pg.click("#agecut"); pg.wait_for_timeout(1200)
    pg.locator("#compare-age").screenshot(path=out("18-age-new-vs-eol.png")); done("18-age-new-vs-eol.png")
    pg.locator("#agetab").screenshot(path=out("13-pinned-new-vs-eol.png")); done("13-pinned-new-vs-eol.png")

    # AI co-pilot after its 21-run loop
    pg.locator("#ai").scroll_into_view_if_needed()
    if pg.locator("#airun").is_visible(): pg.click("#airun")
    pg.wait_for_function("document.querySelector('#ai h2').textContent.includes('In 21 simulations')", timeout=180000); pg.wait_for_timeout(2500)
    pg.locator("#ai").screenshot(path=out("10-ai-copilot.png")); done("10-ai-copilot.png")
    pg.close()

    # aged cells, first 480 s: current range at 80 % (a revised mission)
    pg = studio_page(b, 1366, 900)
    pg.click("#tg_age button[data-v=eol]"); pg.click("#tg_hz button[data-v=task]"); pg.click("#dt-range")
    pg.wait_for_function("document.querySelector('#rgtake').textContent.includes('Passing')", timeout=60000)
    pg.click("#rgquick button[data-k='0.8']"); pg.wait_for_timeout(1200)
    pg.locator("#dp-range").screenshot(path=out("25-current-range-aged-480s.png")); done("25-current-range-aged-480s.png")
    pg.close()

    # what-if for end-of-life cells at 40 C
    pg = studio_page(b, 1794, 1000)
    pg.click("#tg_age button[data-v=eol]"); pg.wait_for_timeout(1500)
    pg.click("#gowi"); pg.wait_for_selector("#wipanel:not([hidden])", timeout=30000)
    pg.click("#wi_cur")                                   # action 1: reduce mission current (the README caption)
    pg.wait_for_function("document.querySelector('#wires') && document.querySelector('#wires').offsetParent && document.querySelector('#wires').textContent.length > 40", timeout=180000); pg.wait_for_timeout(2500)
    pg.locator("#wipanel").screenshot(path=out("14-whatif-aged.png")); done("14-whatif-aged.png")
    pg.close()

    # ---- Quick Checker: overview (home) and the checker view
    ctx = b.new_context(viewport={"width": 1440, "height": 700}, reduced_motion="reduce")   # hero frozen at the 40 C peak
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(CHECKER); pg.wait_for_function("document.querySelector('#ro-T').textContent !== '40.0'", timeout=60000); pg.wait_for_timeout(1500)
    pg.screenshot(path=out("01-overview.png")); done("01-overview.png", "hot cell " + pg.inner_text("#ro-T") + " °C")
    pg.set_viewport_size({"width": 1200, "height": 900}); pg.wait_for_timeout(800)
    pg.locator("section.sheet2").screenshot(path=out("02-overview-spec-and-confidence.png")); done("02-overview-spec-and-confidence.png")
    pg.locator("section.panel", has=pg.locator("#log")).screenshot(path=out("03-overview-checker-log.png")); done("03-overview-checker-log.png")
    pg.goto(CHECKER + "#checker"); pg.wait_for_timeout(1000)
    pg.wait_for_function("document.querySelector('#failcount') && document.querySelector('#failcount').textContent.includes('of 640')", timeout=180000)
    pg.wait_for_function("document.querySelector('#uq') && /\\d+\\s*%/.test(document.querySelector('#uq').textContent)", timeout=180000)
    pg.wait_for_timeout(2500)
    pg.locator("#designs").screenshot(path=out("05-checker-A-vs-B-3d.png")); done("05-checker-A-vs-B-3d.png")
    pg.locator("section.panel", has=pg.locator("#checks")).screenshot(path=out("06-rule-checks.png")); done("06-rule-checks.png")
    pg.locator("section.panel", has=pg.locator("#cS")).screenshot(path=out("07-search-640-designs.png")); done("07-search-640-designs.png")
    pg.locator("section.panel", has=pg.locator("#uq")).screenshot(path=out("08-confidence-300-samples.png")); done("08-confidence-300-samples.png")
    pg.locator("section.panel:has(#trace)").scroll_into_view_if_needed(); pg.wait_for_timeout(500)
    clip = union_clip(pg, ["section.panel:has(#trace)", "section.panel:has(#bom)"])
    sy = pg.evaluate("window.scrollY"); clip["y"] += sy                 # bounding boxes are viewport-relative; the clip is page-relative
    pg.screenshot(path=out("09-traceability-and-bom.png"), clip=clip, full_page=True); done("09-traceability-and-bom.png")
    b.close()

print("page errors:", errors if errors else "none")
sys.exit(1 if errors else 0)
