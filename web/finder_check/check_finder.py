#!/usr/bin/env python3
"""End-to-end check of the Studio target finder and what-if actions against independent brute force.

  python3 web/finder_check/check_finder.py          (needs node, and `pip install playwright` + a Chrome/Chromium)

1. Node brute force (no screening step): drone with the FULL evaluate() for all 640 designs; scooter and backup
   with the quick evaluation for 960 and 1,120 designs.
2. The offline Studio (bess_studio.html) is driven in a browser with the network disabled; the finder's
   downloadable JSON must match the brute-force counts, cheapest cost and peak.
3. Product switching resets the inputs and clears the stale result; both what-if actions give the regression numbers.
Set BESS_CHROME=/path/to/chrome if Playwright cannot find a browser. Exit status 1 on any mismatch.
"""
import json, os, subprocess, sys
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
F = "file://" + os.path.join(ROOT, "bess_studio.html") + "?cal=none"   # pre-bench reference: the Node references below run the uncalibrated engine
def node(script, cases):
    return json.loads(subprocess.check_output(["node", os.path.join(HERE, script), json.dumps(cases)], text=True))
DRONE = [dict(id="nominal", prod="drone", amb=40, bud=19000, head=3), dict(id="feasible", prod="drone", amb=25, bud=19000, head=3),
         dict(id="lowbudget", prod="drone", amb=40, bud=5000, head=3), dict(id="head1", prod="drone", amb=40, bud=19000, head=1),
         dict(id="aged40", prod="drone", amb=40, bud=19000, head=3, age="eol"), dict(id="aged25", prod="drone", amb=25, bud=19000, head=3, age="eol")]
SB = [dict(id="scooter_nom", prod="scooter", amb=40, bud=100000, head=3), dict(id="backup_nom", prod="backup", amb=40, bud=200000, head=3)]
print("reference: drone, full evaluate (about a minute)…"); REF = node("finder_reference_full.js", DRONE)
print("reference: scooter and backup, quick evaluation…"); REF.update(node("finder_reference_quick.js", SB))
fails = []
def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (" | " + info if info else "")); 
    if not ok: fails.append(name)
def set_age(pg, age):
    if pg.get_attribute(f'#tg_age button[data-v="{age}"]', "aria-pressed") != "true":
        pg.click(f'#tg_age button[data-v="{age}"]'); wait(pg)
def wait(pg):
    pg.wait_for_function("!document.getElementById('target').classList.contains('pending') && document.getElementById('tgverdict').textContent.length>5", timeout=300000)
def run(pg, amb, bud, head, age="new"):
    set_age(pg, age)
    pg.fill("#tg_amb", str(amb)); pg.fill("#tg_bud", str(bud)); pg.fill("#tg_head", str(head)); pg.click("#tgrun")
    pg.wait_for_function("!document.getElementById('target').classList.contains('pending') && document.getElementById('tgverdict').textContent.length>5", timeout=300000)
    with pg.expect_download() as d: pg.click("#tgjson")
    return json.load(open(d.value.path()))
def compare(name, j, r):
    ok = (j["searched"], j["within_budget"], j["no_hard_failure"], j["meet_budget_and_hard_requirements"], j["meet_every_target"]) == (r["n"], r["nBudget"], r["nHardOk"], r["nBoth"], r["nQual"])
    if "nComplete" in r: ok = ok and j["complete_the_mission"] == r["nComplete"]
    if r["nQual"]:
        w = j["qualifying_design"]; ok = ok and w["inr"] == r["minInr"] and abs(w["peak"] - r["win"][1] if "win" in r else w["peak"] - r["winners"][0][2]) < 1e-6
    else: ok = ok and j["qualifying_design"] is None
    check(name, ok, f'searched {j["searched"]}, qualify {j["meet_every_target"]}')
with sync_playwright() as p:
    kw = dict(args=["--no-sandbox"]);
    if os.environ.get("BESS_CHROME"): kw["executable_path"] = os.environ["BESS_CHROME"]
    elif os.path.exists("/usr/bin/google-chrome"): kw["executable_path"] = "/usr/bin/google-chrome"
    b = p.chromium.launch(**kw); c = b.new_context(viewport={"width": 1366, "height": 900}, accept_downloads=True); c.set_offline(True); pg = c.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: m.type == "error" and errs.append(m.text))
    reqs = []; pg.on("request", lambda r: reqs.append(r.url) if r.url.startswith("http") else None)
    pg.goto(F)
    pg.wait_for_function("document.getElementById('herofind').textContent.indexOf('designs meet every selected target')>-1", timeout=300000)
    hero = pg.inner_text("#herofind")
    check("opening view: zero of 640 meet every target, R-B shown beneath as closest",
          hero.strip().startswith("0") and "of 640 designs meet every selected target" in hero and "Zero meet every selected target." in hero
          and "R\u2011B comes closest, with a simulated peak of 58.19 °C and 1.81 °C headroom. It misses the requested margin by 1.19 °C." in hero, hero[:300])
    for d in DRONE:
        j = run(pg, d["amb"], d["bud"], d["head"], d.get("age", "new"))
        check("drone %s exported battery condition" % d["id"], j["target"]["battery_condition"] == d.get("age", "new"))
        compare("drone " + d["id"], j, REF[d["id"]])
    # the four new/aged x 25/40 C cases for the pinned R-B (tolerance: 0.01 s, 0.01 Wh, 0.01 degC)
    aged = run(pg, 40, 19000, 3, "eol")
    want = {("new", 25): (760.25, 187.04, 45.38, "Capacity exhausted after meeting the minimum mission"), ("eol", 25): (600.00, 141.74, 49.83, "Voltage cutoff after meeting the minimum mission"),
            ("new", 40): (760.25, 189.79, 58.19, "Meets minimum duration and energy, misses preferred thermal margin"), ("eol", 40): (314.75, 83.84, 60.00, "Thermal cutoff before 480 s and 100 Wh")}
    for z in aged["pinned_comparison"]:
        w = want[(z["battery"], z["ambient_C"])]
        check(f"pinned R-B {z['battery']} {z['ambient_C']} C", abs(z["runtime_s"] - w[0]) <= 0.01 and abs(z["energy_Wh"] - w[1]) <= 0.01 and abs(z["hottest_cell_peak_C"] - w[2]) <= 0.01 and z["outcome_text"] == w[3],
              f"{z['runtime_s']:.2f} s {z['energy_Wh']:.2f} Wh {z['hottest_cell_peak_C']:.2f} C {z['outcome_text']}")
    check("aged 40 C: zero complete the mission, closest is R-B with a thermal cutoff", aged["complete_the_mission"] == 0 and aged["meet_every_target"] == 0 and abs(aged["closest_design"]["t"] - 314.75) < 0.01 and aged["closest_design"]["outcome"] == "thermal_cutoff")
    pg.click("#wi_cur"); pg.wait_for_function("document.getElementById('wires').textContent.length>20", timeout=60000)
    t = pg.inner_text("#wires")
    check("aged what-if A: 81.3 %, 113.8 A / 48.8 A, completes; the new-cell 95.6 % stops at 318.50 s", "81.3 %" in t and "113.8 A" in t and "48.8 A" in t and "95.6 %" in t and "318.50 s" in t and "Capacity exhausted after meeting the minimum mission" in t, t[:200])
    with pg.expect_download() as dl: pg.click("#tgjson")
    ja = json.load(open(dl.value.path()))
    check("export carries the aged what-if", ja["what_if"]["battery"] == "eol" and abs(ja["what_if"]["scaling"] - 0.8127) < 0.001 and abs(ja["what_if"]["new_cell_setting_on_this_condition"]["runtime_s"] - 318.5) < 0.01)
    pg.click("#wi_cool"); pg.wait_for_function("document.getElementById('wires').textContent.indexOf('SUPPORTED SOLUTION')>-1", timeout=60000)
    t = pg.inner_text("#wires")
    check("aged what-if B: no supported coolant solution, cost unknown, budget unverified", "NO SUPPORTED SOLUTION" in t and "below" in t and "unknown" in t and "unverified" in t)
    before = pg.inner_text("#tgverdict"); pg.click("#wiback")
    check("return from a what-if restores the original result", pg.evaluate("document.getElementById('wibody').hidden") and pg.inner_text("#tgverdict") == before)
    nom = run(pg, 40, 19000, 3, "new")
    check("switching back to new cells refreshes: nominal, closest 1.8135 degC headroom", nom["meet_every_target"] == 0 and abs(nom["closest_design"]["head"] - 1.8135) < 0.001 and nom["target"]["battery_condition"] == "new")
    check("what-if panel appears for the miss", not pg.evaluate("document.getElementById('wipanel').hidden"))
    pg.click("#wi_cur"); pg.wait_for_function("document.getElementById('wires').textContent.length>20", timeout=60000)
    t = pg.inner_text("#wires"); check("what-if A: 95.6 % current, 133.8 A / 57.3 A, peak 57.00", "95.6 %" in t and "133.8 A" in t and "57.3 A" in t and "57.00" in t)
    pg.click("#wi_cool"); pg.wait_for_function("document.getElementById('wires').textContent.indexOf('cooling')>-1 || document.getElementById('wires').textContent.indexOf('COOLING')>-1", timeout=60000)
    t = pg.inner_text("#wires"); check("what-if B: coolant about 3.6 K above ambient, cost unknown, budget unverified", "3.6" in t and "unknown" in t and "unverified" in t)
    set_age(pg, "eol")
    pg.click('#prodseg button[data-v="backup"]')
    st = pg.evaluate("({p:document.getElementById('target').classList.contains('pending'),v:document.getElementById('tgverdict').textContent,b:document.getElementById('tg_bud').value})")
    check("product switch clears the stale result and resets the budget", st["p"] and st["v"] == "" and st["b"] == "200000", str(st))
    check("product switch resets the battery condition to new", pg.get_attribute('#tg_age button[data-v="new"]', "aria-pressed") == "true")
    pg.wait_for_function("!document.getElementById('target').classList.contains('pending') && document.getElementById('tgverdict').textContent.length>5", timeout=300000)
    with pg.expect_download() as dl: pg.click("#tgjson")
    compare("backup nominal (after switch)", json.load(open(dl.value.path())), REF["backup_nom"])
    pg.click('#prodseg button[data-v="scooter"]'); pg.wait_for_function("!document.getElementById('target').classList.contains('pending') && document.getElementById('tgverdict').textContent.length>5", timeout=300000)
    with pg.expect_download() as dl: pg.click("#tgjson")
    compare("scooter nominal (after switch)", json.load(open(dl.value.path())), REF["scooter_nom"])
    check("no console errors", not errs, str(errs)); check("no network request while offline", not reqs, str(reqs))
    b.close()
print("\n%d check(s) failed" % len(fails) if fails else "\nall finder checks passed"); sys.exit(1 if fails else 0)
