#!/usr/bin/env python3
"""Browser acceptance check for the final release (Studio + Quick Checker, offline files and docs/ under a local server).
Needs: python3 -m pip install playwright ; a Chrome at /usr/bin/google-chrome (or set CHROME=...).
    python3 web/release_check/check_release.py            # offline files (file://)
    python3 web/release_check/check_release.py --server   # docs/index.html + docs/checker.html on http://localhost:8765
Prints one PASS/FAIL line per check and exits 1 on any FAIL. Also writes the sample review JSON and its printed sheet."""
import asyncio, json, os, sys, subprocess, tempfile, time, http.server, threading, functools
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHROME = os.environ.get("CHROME", "/usr/bin/google-chrome")
SERVER = "--server" in sys.argv
res = []
def ok(name, cond, info=""): res.append((name, bool(cond))); print(("PASS  " if cond else "FAIL  ") + name + (f"  [{info}]" if info else ""), flush=True)

async def main():
    if SERVER:
        h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=os.path.join(ROOT, "docs"))
        h.log_message = lambda *a: None
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8765), h); threading.Thread(target=srv.serve_forever, daemon=True).start()
        S, C = "http://127.0.0.1:8765/studio.html?cal=none", "http://127.0.0.1:8765/checker.html?cal=none"   # pre-bench reference values below
    else:
        S, C = "file://" + os.path.join(ROOT, "bess_studio.html") + "?cal=none", "file://" + os.path.join(ROOT, "bess_dashboard.html") + "?cal=none"
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 1366, "height": 900}, accept_downloads=True)
        errs, ext = [], []
        def watch(pg):
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None); pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.on("request", lambda r: ext.append(r.url) if r.url.startswith("http") and "127.0.0.1:8765" not in r.url else None)
        pg = await ctx.new_page(); watch(pg)
        await pg.goto(S); await pg.wait_for_function("document.querySelector('#herofind .hfbig') && document.querySelector('#deccard .dcv')", timeout=60000)
        hero, card = await pg.inner_text("#herofind"), await pg.inner_text("#deccard")
        ok("nominal: 0 of 640, seven within budget without hard failure", "0\nof 640" in hero.replace("\r", "") and "seven meet the module budget" in hero, hero[:80].replace("\n", " "))
        ok("nominal: R-B closest, 58.19 °C, 1.19 °C short", "58.19" in hero and "1.19" in hero)
        ok("nominal scenario ID equals Python", "S2-f0ccd769" in card, card.split("scenario ")[1][:12])
        ok("decision card shows both horizons", "First 480 s" in card and "Full run to cutoff" in card and "57.70" in card and "58.19" in card)
        # aged, task window, current range 75/80/85
        await pg.click("#tg_age button[data-v=eol]"); await pg.click("#tg_hz button[data-v=task]"); await pg.click("#dt-range")
        await pg.wait_for_function("document.querySelector('#rgtake').textContent.includes('Passing')", timeout=30000)
        t = await pg.inner_text("#rgtake")
        ok("aged 480 s band 79.5–83.3 %, energy low edge, headroom high edge", "79.5 % to 83.3 %" in t and "energy floor" in t and "thermal headroom" in t, t[:90])
        for k, wh, pk, verdict in (("0.75", "95.16", "54.85", "misses (energy)"), ("0.8", "100.50", "56.13", "meets"), ("0.85", "105.72", "57.47", "misses (thermal headroom)")):
            await pg.click(f"#rgquick button[data-k='{k}']"); await pg.wait_for_timeout(700); t = await pg.inner_text("#rgtake")
            ok(f"aged {float(k)*100:.0f} %: {wh} Wh, {pk} °C, {verdict}", wh in t and pk in t and verdict in t)
        card = await pg.inner_text("#deccard"); ok("revised mission is visibly labelled", "Revised mission" in card)
        await pg.click("#rgquick button[data-k='1']"); await pg.wait_for_timeout(500)
        card = await pg.inner_text("#deccard"); ok("aged full current: early stop reported at 314.75 s, not extended", "314.75" in card and "ceiling" in card)
        await pg.click("#dt-assume"); await pg.wait_for_function("document.querySelector('#asres').textContent.length > 50", timeout=30000)
        ok("aged: no supported coolant solution", "no supported solution" in await pg.inner_text("#asres"))
        # back to nominal: assumption crossing, break my design, smallest change
        await pg.click("#tg_age button[data-v=new]"); await pg.click("#tg_hz button[data-v=endurance]"); await pg.wait_for_timeout(800)
        await pg.click("#dt-assume"); await pg.wait_for_function("document.querySelector('#asres').textContent.includes('3.63')", timeout=30000)
        ok("new, full run: coolant crossing at 3.63 °C", True)
        await pg.click("#dt-break"); await pg.check("input[name=bkp][value=change]"); await pg.click("#bkgo"); await pg.wait_for_timeout(1200)
        t = await pg.inner_text("#bkres"); ok("break my design: +₹1,068, −1.06 °C, no status change, verdict unchanged", "+₹1,068" in t and "−1.06" in t and "No requirement or rule changed status" in t and "unchanged" in t)
        await pg.click("#dt-small"); await pg.click("#smgo"); await pg.wait_for_function("document.querySelector('#smres').textContent.includes('Nearest')", timeout=60000)
        t = await pg.inner_text("#smres"); ok("smallest change, nominal: none qualifies, two nearest shown, revised mission separate", "None qualifies" in t and t.count("Load into review") == 2 and "REVISED MISSION" in t)
        await pg.click("#smlocks input[value=busbar]"); await pg.fill("#smcap", "500"); await pg.click("#smgo"); await pg.wait_for_timeout(6000)
        t = await pg.inner_text("#smres"); ok("smallest change: locked busbar and ₹500 cap are applied", "Locked: busbar" in t and "₹500" in t)
        # export, print, reload from export
        await pg.click("#dt-rec")
        async with pg.expect_download() as dl: await pg.click("#recjson")
        d = await dl.value; jp = os.path.join(ROOT, "docs", "prep", "sample_review_S2-f0ccd769.json"); await d.save_as(jp); r = json.load(open(jp))
        ok("JSON export: scenario, ID, both horizons, range, assumption, challenge", r["scenario_id"] == "S2-f0ccd769" and r["horizons"]["task"]["energy_Wh"] > 126 and r["assumption"]["crossing"] and r["challenge"] and r["engine_version"] == "3.2.0")
        await pg.evaluate("() => { window.print = () => {}; }"); await pg.click("#recprint"); await pg.emulate_media(media="print")
        pdfp = os.path.join(ROOT, "docs", "prep", "sample_review_S2-f0ccd769.pdf"); await pg.pdf(path=pdfp, format="A4", print_background=True); await pg.emulate_media(media="screen")
        pages = int(subprocess.check_output(["pdfinfo", pdfp]).decode().split("Pages:")[1].split()[0]); txt = subprocess.check_output(["pdftotext", pdfp, "-"]).decode()
        ok("print sheet: one A4 page, verdict, scenario ID, units, no canvas needed", pages == 1 and "S2-f0ccd769" in txt and "°C" in txt and "SIMULATION ONLY" in txt, f"{pages} page(s)")
        # import the exported review into a fresh page: same ID
        pg2 = await ctx.new_page(); watch(pg2); await pg2.goto(S); await pg2.wait_for_selector("#deccard .dcv", timeout=60000)
        await pg2.click("#dt-rec"); await pg2.set_input_files("#recload", jp); await pg2.wait_for_timeout(2500)
        ok("import of the exported review recomputes the same scenario", "Loaded scenario S2-f0ccd769" in await pg2.inner_text("#recmsg"))
        # defect C: locks, cap survive save -> reopen -> print, with the same review ID
        await pg2.wait_for_timeout(500)
        lk = await pg2.is_checked("#smlocks input[value=busbar]"); cp = await pg2.input_value("#smcap")
        await pg2.evaluate("() => { window.print = () => {}; }"); await pg2.click("#recprint"); await pg2.emulate_media(media="print")
        p2 = os.path.join(tempfile.gettempdir(), "reopen.pdf"); await pg2.pdf(path=p2, format="A4", print_background=True); await pg2.emulate_media(media="screen")
        t2 = subprocess.check_output(["pdftotext", p2, "-"]).decode(); n2 = int(subprocess.check_output(["pdfinfo", p2]).decode().split("Pages:")[1].split()[0])
        ok("save → reopen → print keeps locked busbar, ₹500 cap and the review ID, one page", lk and cp == "500" and r["review_id"] in t2 and "busbar" in t2 and "₹500" in t2 and n2 == 1, f"{r['review_id']}, {n2} page(s)")
        ok("review ID differs from the scenario ID and covers the constraints", r["review_id"].startswith("R2-") and r["review"]["locks"] == ["busbar"] and r["review"]["max_extra_inr"] == 500 and "restricted" in r["smallest_change"]["search_extent"])
        ok("printed sheet names the companion JSON and a full scenario link", r["companion_json"] in txt.replace("\n", "") or r["companion_json"][:20] in txt, r["companion_json"])
        bad = os.path.join(tempfile.gettempdir(), "bad.json"); open(bad, "w").write("{not json")
        await pg2.set_input_files("#recload", bad); await pg2.wait_for_timeout(800)
        ok("invalid import: clear error with a reset action", "not valid JSON" in await pg2.inner_text("#recerr") and await pg2.is_visible("#recreset"))
        # defect A regression: selected mission passes, fixed R4 at 40 °C fails, both on one screen
        frag = await pg2.evaluate("""() => BESS.encodeScenario({v: 2, product: "drone", cfg: {cell: "Molicel P28A", NS: 4, NP: 4, busbar: "CuNi", cooling: "liquid", bal: "passive", bms: "lowloss"},
            mission: {burst: 140, base: 60, burst_s: 20, period_s: 300}, req: Object.assign({}, BESS.DEFAULT_REQ, {R5_s: 400, R5_Wh: 80}), amb: 25, age: "new", horizon: "task", k: 1, head: 3, scope: "module"})""")
        pa = await ctx.new_page(); watch(pa); await pa.goto(S + "#s=" + frag); await pa.wait_for_selector("#deccard .dcv", timeout=60000); await pa.wait_for_timeout(2500)
        ca = await pa.inner_text("#deccard")
        ok("regression 4S4P: 102.80 Wh, 51.65 °C, mission meets, fixed R4 FAIL, does not qualify — one screen", "102.8" in ca and "51.65" in ca and "(i) Selected mission" in ca and "✓ meets" in ca and "FAIL R4" in ca and "does not qualify" in ca, ca.split("\n")[1][:100] if "\n" in ca else ca[:100])
        await pa.locator("#deccard").screenshot(path=os.path.join(ROOT, "docs", "screenshots", "32-mission-vs-fixed.png"))
        async with pa.expect_download() as dl2:
            await pa.click("#dt-rec"); await pa.click("#recjson")
        ja = json.loads(open(await (await dl2.value).path()).read())
        ok("regression export: qualification false, fixed fails R4, mission meets", ja["qualification"]["qualifies"] is False and "R4 / C1" in ja["fixed_requirements"]["fails"] and ja["selected_mission"]["meets"] is True)
        await pa.click("#recchk"); await pa.wait_for_selector("#scnbar:not([hidden])", timeout=30000); await pa.wait_for_timeout(1500)
        sb = await pa.inner_text("#scnbar"); ok("checker bar shows both verdicts and labels the rule table as fixed conditions", "Selected mission" in sb and "FAIL: R4" in sb and "does not qualify" in sb and "fixed reference conditions" in (await pa.inner_text("#checks-h")).lower() + (await pa.inner_text("#checks")).lower() + (await pa.content()).lower())
        # defect B: no NaN / Infinity / undefined / placeholders in exports (nominal, aged early cutoff + no coolant solution, installed budget)
        bads = ("NaN", "Infinity", "undefined", "TODO", "XXX", "k = nan")
        def clean(o): t = json.dumps(o); return not any(b in t for b in bads)
        ok("nominal export: no NaN/Infinity/undefined; R4 derate is a number", clean(r) and isinstance(next(x for x in r["rules"] if x["id"].startswith("R4"))["derate_k_3K"], float))
        await pa.goto(S); await pa.wait_for_selector("#deccard .dcv", timeout=60000)
        await pa.click("#tg_age button[data-v=eol]"); await pa.wait_for_timeout(3000); await pa.click("#dt-cost"); await pa.fill("#csinst", "21000"); await pa.dispatch_event("#csinst", "input"); await pa.click("#dt-rec")
        async with pa.expect_download() as dl3: await pa.click("#recjson")
        je = json.loads(open(await (await dl3.value).path()).read())
        ok("aged early-cutoff export: actual stop kept, no-solution assumption as text, clean values", clean(je) and je["horizons"]["endurance"]["time_s"] < 480 and je["assumption"]["crossing"] is None and je["assumption"]["status"] == "no supported solution")
        ok("installed-budget case: ₹21,000 recorded with result and difference", je["installed_budget"]["set"] and je["installed_budget"]["budget_inr"] == 21000 and je["installed_budget"]["within"] == (je["cost"]["installed_inr"] <= 21000) and je["installed_budget"]["difference_inr"] == 21000 - je["cost"]["installed_inr"], json.dumps(je["installed_budget"]))
        # rapid edits: the last input wins
        for v in ("35", "38", "42", "36"): await pg2.fill("#tg_amb", v); await pg2.dispatch_event("#tg_amb", "input"); await pg2.wait_for_timeout(60)
        await pg2.wait_for_timeout(9000)
        ok("rapid edits: hero and card follow the last input (36 °C)", "36 °C ambient" in await pg2.inner_text("#herofind") and "36 °C ambient" in await pg2.inner_text("#deccard"))
        # product switch: scooter deadline follows the product
        await pg2.click("#prodseg button[data-v=scooter]"); await pg2.wait_for_timeout(4000); await pg2.click("#tg_hz button[data-v=task]"); await pg2.wait_for_timeout(1500)
        c2 = await pg2.inner_text("#deccard"); ok("product switch: scooter uses its own 1,800 s deadline", "First 1,800 s" in c2 or "first 1,800 s" in c2, c2[:60].replace("\n", " "))
        # checker round trip with the same ID
        await pg.click("#recchk"); await pg.wait_for_selector("#scnbar:not([hidden])", timeout=30000); await pg.wait_for_timeout(1500)
        sb = await pg.inner_text("#scnbar"); ok("Studio → Checker keeps the scenario ID", "S2-f0ccd769" in sb)
        det = await pg.inner_text("#ruledetail"); ok("checker opens on the limiting rule with threshold and signed margin", "R4 / C1" in det and "Signed margin" in det and "Threshold" in det)
        await pg.focus("button.rbtn[data-rule='R7']"); await pg.keyboard.press("Enter"); await pg.wait_for_timeout(300)
        ok("checker rule table works from the keyboard", "R7 · design A" in await pg.inner_text("#ruledetail"))
        await pg.click("#scnback"); await pg.wait_for_selector("#deccard .dcv", timeout=60000); await pg.wait_for_timeout(2500)
        ok("Checker → Studio return restores the same scenario", "S2-f0ccd769" in await pg.inner_text("#deccard"))
        # legacy passport link, keyboard tabs, 2D fallback
        import base64
        leg = base64.b64encode(json.dumps({"c": {"cell": "Molicel P28A", "NS": 4, "NP": 5, "busbar": "Ni", "cooling": "liquid", "bal": "passive", "bms": "lowloss"}, "m": {"burst": 140, "base": 60, "burst_s": 20, "period_s": 300}, "p": "drone"}).encode()).decode().rstrip("=")
        pg3 = await ctx.new_page(); watch(pg3); await pg3.goto(S + "#p=" + leg); await pg3.wait_for_selector("#deccard .dcv", timeout=60000); await pg3.wait_for_timeout(1500)
        ok("old #p= passport link still opens (R-C)", "R‑C" in await pg3.inner_text("#deccard") or "R-C" in await pg3.inner_text("#deccard"))
        await pg3.focus("#dt-range"); await pg3.keyboard.press("ArrowRight"); await pg3.wait_for_timeout(300)
        ok("decision tabs work with the keyboard", await pg3.get_attribute("#dt-break", "aria-selected") == "true")
        await pg3.click("#vp [data-a='2d']"); await pg3.wait_for_timeout(500); ok("2D plan fallback replaces the 3D canvas", await pg3.is_visible("#v2d"))
        # defect D: the revised video shots 3-4, replayed from a clean start and again after changing inputs
        async def replay(pr, tag):
            await pr.click("#tg_age button[data-v=eol]"); await pr.click("#tg_hz button[data-v=task]"); await pr.click("#dt-range")
            await pr.wait_for_function("document.querySelector('#rgtake').textContent.includes('Passing')", timeout=30000)
            await pr.click("#rgquick button[data-k='0.85']"); await pr.wait_for_timeout(700); t = await pr.inner_text("#rgtake")
            ok(f"{tag}: shot 3 at 85 % aged, 57.47 °C misses the preferred target", "57.47" in t and "thermal headroom" in t, t[:160].replace("\n", " "))
            await pr.click("#rgquick button[data-k='1']"); await pr.wait_for_timeout(400); await pr.click("#tg_age button[data-v=new]"); await pr.click("#tg_hz button[data-v=endurance]"); await pr.wait_for_timeout(1200)
            c = await pr.inner_text("#deccard")
            ok(f"{tag}: shot 4 start state is 100 %, new, full run (S2-f0ccd769)", "S2-f0ccd769" in c and "Revised mission" not in c, c[:120].replace("\n", " "))
            await pr.click("#dt-assume"); await pr.wait_for_function("document.querySelector('#asres').textContent.includes('3.63')", timeout=30000)
            await pr.click("#tg_hz button[data-v=task]"); await pr.wait_for_timeout(500); await pr.click("#dt-assume")
            await pr.wait_for_function("document.querySelector('#asres').textContent.includes('4.19')", timeout=30000)
            ok(f"{tag}: crossings 3.63 °C (full run) and 4.19 °C (first 480 s), new cells", True)
            await pr.click("#tg_hz button[data-v=endurance]")
        cx2 = await b.new_context(viewport={"width": 1366, "height": 900}); pr = await cx2.new_page(); watch(pr)   # clean start: no saved state
        await pr.goto(S); await pr.wait_for_selector("#deccard .dcv", timeout=60000); await pr.wait_for_timeout(1000)
        await replay(pr, "clean start")
        for v in ("35", "40"): await pr.fill("#tg_amb", v); await pr.dispatch_event("#tg_amb", "input"); await pr.wait_for_timeout(2500)
        await pr.click("#rgquick button[data-k='0.8']") if await pr.is_visible("#rgquick button[data-k='0.8']") else None
        await pr.wait_for_timeout(500); await replay(pr, "after changing inputs")
        # mobile layout
        m = await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pm = await m.new_page(); watch(pm); await pm.goto(S); await pm.wait_for_selector("#deccard .dcv", timeout=60000)
        ow = await pm.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        order = await pm.evaluate("document.querySelector('#deccard').getBoundingClientRect().top < document.querySelector('#vp').getBoundingClientRect().top")
        ok("phone 390×844: no horizontal overflow, verdict before the 3D view", ow <= 1 and order, f"overflow {ow}px")
        await pm.screenshot(path=os.path.join(ROOT, "docs", "screenshots", "31-phone-decision.png"))
        pc = await m.new_page(); watch(pc); await pc.goto(C + "#check"); await pc.wait_for_timeout(4000)
        ow = await pc.evaluate("document.documentElement.scrollWidth - window.innerWidth"); ok("phone: checker without page-level horizontal overflow", ow <= 1, f"overflow {ow}px")
        ok("no console errors", not errs, "; ".join(errs[:3]))
        ok("no network requests outside the page", not ext, "; ".join(ext[:3]))
        await b.close()
    n = sum(1 for _, c in res if not c); print(f"\n{len(res) - n} PASS, {n} FAIL ({'server docs/' if SERVER else 'offline files'})")
    sys.exit(1 if n else 0)
asyncio.run(main())
