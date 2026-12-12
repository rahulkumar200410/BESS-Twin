"""Regression checks for counts and bounds quoted in the deck, read from the committed result files.
Since the bench calibration (calib.json, Dec 2026) the committed files describe the calibrated module, so these pins are
the calibrated values; the pre-bench values they replaced are in git history and in results_calibration_impact.json."""
import json, collections, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(n): return json.load(open(os.path.join(HERE, n)))

def test_search_funnel_counts():
    s = load("results_search.json")["search"]; a = s["all"]
    assert s["n"] == len(a) == 640
    assert sum(r["inr"] <= 19000 for r in a) == 440
    assert sum(not [f for f in r["fails"] if f != "R7"] for r in a) == 8      # no hard failure, cost ignored
    assert sum(not r["fails"] for r in a) == s["n_no_fail"] == 7             # within budget, no hard failure
    assert s["n_meet_every_target"] == 3                                     # ... and no WARN or MARGINAL (pre-bench: 0)

def test_four_parallel_R11_subgroups():
    a = load("results_search.json")["search"]["all"]
    p4 = [r for r in a if r["cfg"]["NP"] == 4]
    assert len(p4) == 160
    assert sum("R11" in r["fails"] for r in p4) == 112
    ok = [r for r in p4 if "R11" not in r["fails"]]
    assert len(ok) == 48
    assert collections.Counter(r["cfg"]["cell"] for r in ok) == {"Molicel P42A": 24, "Samsung 40T": 24}
    assert all(r["fails"] for r in ok)                                       # they fail other requirements
    p28 = [r for r in p4 if r["cfg"]["cell"] == "Molicel P28A"]
    assert len(p28) == 40 and all("R11" in r["fails"] for r in p28)

def test_designs_keeping_3K_without_hard_failure():
    # pre-bench: no design kept 3 K without a hard failure (cheapest 3 K design P42A 4S5P, Rs 17,338, with hard failures)
    a = load("results_search.json")["search"]["all"]
    keep3 = [r for r in a if r["margin40"] >= 3.0 and not [f for f in r["fails"] if f != "R7"]]
    assert len(keep3) == 8
    assert all(r["cfg"]["cell"] == "Molicel P28A" and r["cfg"]["NP"] == 5 and r["cfg"]["cooling"] == "liquid" for r in keep3)
    cheapest = min(keep3, key=lambda r: r["inr"])
    assert cheapest["inr"] == 16388 and cheapest["cfg"]["busbar"] == "Ni" and cheapest["cfg"]["bms"] == "standard"

def test_cooling_bounds():
    c = load("results_cooling_bounds.json")["cases"]   # pre-bench: 58.19 / 59.46 C, FEM low hit 60 C at 316 s
    assert c["twin"]["Thot"] == 54.81 and c["twin"]["current_scale_for_3K"] == 1.0
    assert abs(c["twin"]["coolant_rise_for_3K_C"] - 7.41) < 0.02
    assert c["FEM high"]["Thot"] == 55.8 and abs(c["FEM high"]["coolant_rise_for_3K_C"] - 6.33) < 0.02
    assert c["FEM low"]["reason"] == "capacity exhausted" and abs(c["FEM low"]["coolant_rise_for_3K_C"] - 3.81) < 0.02
    assert abs(c["FEM low"]["current_scale_for_3K"] - 0.9599) < 1e-3

def test_crosscheck_battmo_rms_values():
    b = load("crosscheck/results_crosscheck.json")["battmo"]["cmp"]
    assert round(b["0.2"]["rms_mV"], 2) == 16.29 and round(b["0.3"]["rms_mV"], 2) == 23.24 and round(b["0.5"]["rms_mV"], 2) == 669.54
    assert b["0.5"]["pybamm_Vmin"] <= 2.5001 and b["0.5"]["battmo_Vmin"] <= 2.5001   # both reach the cutoff at 50 %
