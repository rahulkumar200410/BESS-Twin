"""13 Dec additions on top of the 10.7 W/K design basis: AIS-156 GAP closure and the design-basis Monte Carlo.
Read from the committed (bench-calibrated) result files; reproduce.py regenerates them."""
import json, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(n): return json.load(open(os.path.join(HERE, n)))


def test_ais_fixes_close_gaps_without_overclaiming():
    f = load("results_ais156_fixes.json"); base = load("results_ais156.json")["ais156"]
    assert f["before"] == base["count"] == {"MET": 5, "GAP": 3, "OPEN": 3}
    assert f["after"] == {"MET": 7, "GAP": 0, "OPEN": 4}
    st = {r["id"]: r["status"] for r in f["rows_after"]}
    assert st["A3"] == "MET" and st["A4"] == "MET"
    assert st["A5"] == ("MET" if f["A5"]["breaking_ok_with_MIDI"] else "OPEN")   # never MET without breaking capacity


def test_sensor_trip_covers_both_plate_values_and_no_nuisance():
    a4 = load("results_ais156_fixes.json")["A4"]; off = a4["offset_by_case_K"]
    assert any(k.endswith("G10.7") for k in off) and any(k.endswith("G12.5") for k in off)
    assert a4["worst_offset_K"] == max(off.values())
    assert abs(a4["sensor_trip_C"] - round(60.0 - a4["worst_offset_K"], 1)) < 1e-9
    assert not a4["nuisance_trip_in_any_mission"]
    assert all(m > 0 for m in a4["sensor_margin_to_trip_K"].values())


def test_fuse_option_costs_and_short_circuit():
    f = load("results_ais156_fixes.json"); o = f["cost_options"]; a5 = f["A5"]
    assert o["A_fuse_in_holder"]["R7"] == "FAIL" and o["B_fuse_bolted_on_terminal"]["R7"] == "PASS"
    assert f["chosen_option"] == "B_fuse_bolted_on_terminal"
    assert o["B_fuse_bolted_on_terminal"]["inr_module"] <= 19000 and o["B_fuse_bolted_on_terminal"]["mass_g"] <= 1500
    sc = a5["prospective_short_circuit_A"]
    assert sc["worst_R0"] > sc["nominal_R25"] > a5["rating_A"] * 4
    assert a5["burst_fraction_of_rating"] <= 0.75
    assert a5["breaking_capacity_needed_A"] >= 1.5 * sc["worst_R0"] - 50


def test_design_basis_monte_carlo_is_lower_than_optimistic_and_still_meets_A6():
    db = load("results_design_basis_extras.json"); tw = load("results_uq_RB.json")["uncertainty"]["R-B 4S5P low-loss"]
    n, w = db["nominal_coolant"], db["wider_coolant"]
    assert n["n"] == 300 and w["n"] == 300
    assert n["p_R4"] < tw["p_R4"] and n["p_R4_margin"] < tw["p_R4_margin"]     # cooler plates, fewer passes
    assert n["p_R4"] >= 0.90                                                       # acceptance check A6 still holds
    assert w["p_R4"] <= n["p_R4"] and w["p_R4_margin"] <= n["p_R4_margin"]
    lo, hi = db["cool_scale_range"]["design_basis"]; tlo, thi = db["cool_scale_range"]["twin"]
    assert abs(lo / tlo - 10.7 / 12.5) < 1e-9 and abs(hi / thi - 10.7 / 12.5) < 1e-9


def test_design_basis_headline_numbers():
    c = load("results_design_basis.json")["cases"]["design basis (FEM, chosen layout)"]
    assert c["G_W_per_K"] == 10.7 and c["R_B_new"]["Thot"] == 55.8 and c["R_B_new"]["status"] == "PASS"
    assert c["R_B_end_of_life"]["status"] == "MARGINAL" and c["R_C_new"]["status"] == "MARGINAL"


def test_india_check_at_design_basis_is_stricter_and_consistent():
    c = load("results_design_basis_extras.json")["climate"]; old = load("results_climate_RB.json")["summary"]
    s = c["summary"]
    assert s["normal"]["n"] == s["record"]["n"] == 17
    assert s["normal"]["PASS"] <= old["normal"]["PASS"] and s["record"]["FAIL"] >= old["record"]["FAIL"]
    assert s["normal"]["FAIL"] == 0                                   # no average day reaches 60 C
    for r in c["rows"]:
        assert (r["level"] == "PASS") == (r["k3"] >= 1.0 and r["margin_K"] >= 3.0) or r["level"] != "PASS"
        assert r["charge_ok"]
    assert c["record_heat_scan"]["n_survive_within_mass_and_cost"] == 0
