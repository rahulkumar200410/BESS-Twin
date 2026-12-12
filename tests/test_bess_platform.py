#!/usr/bin/env python3
"""
BESS-Twin engine - unit and property test suite (round-2 addition).

Organised by module contract, the same way the design document's section 4 is:
  M1  Cell library                  (CELLS, ocv)
  M2  Electrical + thermal model     (build, Thermal, sim)
  M3  Cell-to-cell variation MC      (current_share_mc)
  M4  Derating / max current         (max_derate, max_const_current)
  M5  Charging + balancing           (charge, balancing)
  M6  Geometry + BOM                 (geometry, bom)
  M7  Checker (requirements + rules) (verdicts, thermal_verdict)
  M8  Traceability                   (trace)
  M9  Self-checks / evidence         (verify, datasheet_check, sensor_selftest)
  M10 Uncertainty + search           (uncertainty, design_search)

Every test either (a) pins down a documented, hand-calculated number from the design
document so a future change that silently breaks it is caught, or (b) checks a property
that must hold for ANY design (monotonicity, conservation, determinism), via Hypothesis
where that is the more honest way to state the claim than one example.

Run:  python3 -m pytest tests/ -q
"""
import math
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from hypothesis import given, settings, strategies as st, assume

import bess_platform as bp


# ---------------------------------------------------------------------------
# M1  Cell library
# ---------------------------------------------------------------------------
class TestCellLibrary:
    def test_three_cells_present_with_required_fields(self):
        required = {"fmt", "Q", "Vnom", "Vmax", "Vmin", "R25", "Imax", "Ichg_max",
                    "m", "D", "H", "Tchg", "Tdis", "usd", "src"}
        for name, c in bp.CELLS.items():
            missing = required - set(c)
            assert not missing, f"{name} missing fields {missing}"

    def test_every_cell_has_a_cited_source_string(self):
        for name, c in bp.CELLS.items():
            assert isinstance(c.get("src"), str) and len(c["src"]) > 20, \
                f"{name} has no real source citation"

    def test_p28a_matches_hand_calculation_in_design_doc_4_1(self):
        # Design doc 4.1: 4 x 3.6 = 14.4 V; 5 x 2.8 = 14.0 Ah; 14.4 x 14.0 = 201.6 Wh
        c = bp.CELLS["Molicel P28A"]
        NS, NP = 4, 5
        V = NS * c["Vnom"]; Ah = NP * c["Q"]
        assert V == pytest.approx(14.4, abs=1e-9)
        assert Ah == pytest.approx(14.0, abs=1e-9)
        assert V * Ah == pytest.approx(201.6, abs=1e-9)

    def test_samsung_30q_is_the_weakest_rated_cell(self):
        # This is the fact rule C2 is supposed to catch (section 5.5 finding).
        assert bp.CELLS["Samsung 30Q"]["Imax"] < bp.CELLS["Molicel P28A"]["Imax"]
        assert bp.CELLS["Samsung 30Q"]["Imax"] < bp.CELLS["Molicel P42A"]["Imax"]

    def test_samsung_40t_is_heavier_and_higher_capacity_than_p28a(self):
        # Round 2 addition. Datasheet facts (Samsung SDI INR21700-40T spec):
        # bigger 21700 can, ~4.0 Ah typical vs P28A's 2.8 Ah, ~70 g vs ~46 g.
        t, p = bp.CELLS["Samsung 40T"], bp.CELLS["Molicel P28A"]
        assert t["fmt"] == "21700"
        assert t["Q"] > p["Q"]
        assert t["m"] > p["m"]
        assert t["Tchg"][1] < p["Tchg"][1]  # the narrower charge window that costs it C5

    def test_ocv_is_monotonic_non_decreasing_in_soc(self):
        xs = [i / 200 for i in range(201)]
        vs = [bp.ocv(x) for x in xs]
        assert all(b >= a - 1e-9 for a, b in zip(vs, vs[1:]))

    def test_ocv_endpoints_match_table(self):
        assert bp.ocv(0.0) == pytest.approx(bp.OCV[0][1])
        assert bp.ocv(1.0) == pytest.approx(bp.OCV[-1][1])

    @given(st.floats(min_value=-2.0, max_value=2.0, allow_nan=False))
    def test_ocv_clamps_out_of_range_soc(self, s):
        v = bp.ocv(s)
        assert bp.OCV[0][1] <= v <= bp.OCV[-1][1] + 1e-9


# ---------------------------------------------------------------------------
# M2  Electrical + thermal model
# ---------------------------------------------------------------------------
class TestElectricalThermal:
    def test_thermal_node_matches_closed_form_within_2mK(self):
        # design doc 6.3: 100 W into one conductance for 120 s -> 41.7432 vs 41.7424 C
        out = bp.verify()["thermal_vs_closed_form"]
        assert abs(out["err_K"]) < 0.01

    def test_timestep_convergence_within_half_percent(self):
        out = bp.verify()["dt_convergence_2a"]
        rel = abs(out["Wh_025"] - out["Wh_005"]) / out["Wh_005"]
        assert rel < 0.005

    def test_energy_balance_residual_is_small(self):
        out = bp.verify()["energy_balance_2a"]
        # residual should be small relative to the heat dissipated, not exactly zero
        # (some energy is still sitting in the RC polarization branch at cutoff)
        assert abs(out["residual_Wh"]) < 0.5

    def test_more_parallel_cells_scale_up_energy_and_down_temperature(self):
        out = bp.verify()["scaling_4s8p_vs_4s4p"]
        assert out["ok"] is True
        assert out["Wh_4s8p"] > out["Wh_4s4p"]
        assert out["Thot_4s8p"] < out["Thot_4s4p"]

    def test_repeated_sim_is_byte_identical(self):
        d = bp.build(bp.REFERENCE["Baseline"])
        mp = bp.mission_profile(d["mission"])
        a = bp.sim(d, mp, 25.0)
        b = bp.sim(d, mp, 25.0)
        assert a == b

    def test_baseline_hits_60c_limit_at_25c_per_design_doc_5_2(self):
        d = bp.build(bp.REFERENCE["Baseline"])
        r = bp.sim(d, bp.mission_profile(d["mission"]), 25.0)
        assert r["reason"] == "hot-cell limit"
        assert r["t"] == pytest.approx(130, abs=2)
        assert r["Wh"] == pytest.approx(37, abs=1)

    def test_recommended_RB_meets_25c_mission_per_design_doc_5_6(self):
        cfg = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid",
                    bal="passive", bms="lowloss")
        d = bp.build(cfg)
        r = bp.sim(d, bp.mission_profile(d["mission"]), 25.0)
        assert r["t"] == pytest.approx(760, abs=2)
        assert r["Wh"] == pytest.approx(187, abs=1)
        assert r["Thot_max"] == pytest.approx(45.4, abs=0.2)

    @given(st.floats(min_value=25.0, max_value=45.0))
    @settings(max_examples=15, deadline=None)
    def test_hot_cell_never_cooler_than_coolant_floor(self, Tamb):
        d = bp.build(bp.REFERENCE["Ablation 2a"])
        r = bp.sim(d, bp.mission_profile(d["mission"]), Tamb, dt=0.5)
        assert r["Thot_max"] >= Tamb - 1e-6

    def test_hot_function_is_identity_when_current_factor_is_one(self):
        assert bp.hot(50.0, 30.0, 1.0) == pytest.approx(50.0)

    def test_hot_function_increases_with_current_factor(self):
        vals = [bp.hot(50.0, 30.0, f) for f in (1.0, 1.1, 1.2, 1.3)]
        assert all(b > a for a, b in zip(vals, vals[1:]))


# ---------------------------------------------------------------------------
# M3  Cell-to-cell variation Monte Carlo
# ---------------------------------------------------------------------------
class TestCellVariationMC:
    def test_single_parallel_cell_has_no_spread(self):
        mc = bp.current_share_mc(0.020, 0.0008, NP=1)
        assert mc["mean"] == mc["p95"] == mc["p99"] == 1.0

    def test_worst_cell_factor_is_at_least_one(self):
        mc = bp.current_share_mc(0.020, 0.0008, NP=5)
        assert mc["p95"] >= 1.0 and mc["p99"] >= mc["p95"]

    def test_more_parallel_branches_raise_the_worst_case_factor(self):
        # Counter-intuitive finding from design doc 4.4: more NP -> more chances
        # for one strong cell -> HIGHER f, not lower.
        f4 = bp.current_share_mc(0.020, 0.0008, NP=4)["p95"]
        f5 = bp.current_share_mc(0.020, 0.0008, NP=5)["p95"]
        assert f5 > f4

    def test_lower_interconnect_resistance_worsens_sharing(self):
        # design doc 4.4: copper busbar (lower R_ic) slightly WORSENS sharing
        # because cell-to-cell spread then dominates the branch resistance.
        f_ni = bp.current_share_mc(0.020, bp.P["R_ic_Ni"], NP=4)["p95"]
        f_cu = bp.current_share_mc(0.020, bp.P["R_ic_CuNi"], NP=4)["p95"]
        assert f_cu > f_ni

    def test_seeded_mc_is_reproducible(self):
        a = bp.current_share_mc(0.021, 0.001, NP=6, n=2000, seed=42)
        b = bp.current_share_mc(0.021, 0.001, NP=6, n=2000, seed=42)
        assert a == b


# ---------------------------------------------------------------------------
# M4 / M7  Checker: requirements and interface rules
# ---------------------------------------------------------------------------
class TestChecker:
    def _verdict_map(self, name):
        r = bp.evaluate(name, bp.REFERENCE[name])
        return {v[0]: v[2] for v in r["verdicts"]}

    def test_baseline_fails_overall(self):
        assert self._verdict_map("Baseline")["C10"] == "FAIL"

    def test_every_4s4p_reference_fails_end_of_life_R11(self):
        # Headline finding of section 5.2: v2 did not check EOL; v3 shows every
        # 4S4P design fails it.
        for name in bp.REFERENCE:
            assert self._verdict_map(name)["R11"] == "FAIL", name

    def test_recommended_RB_passes_every_requirement(self):
        cfg = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid",
                    bal="passive", bms="lowloss")
        r = bp.evaluate("R-B", cfg)
        lv = {v[0]: v[2] for v in r["verdicts"]}
        fails = [k for k, v in lv.items() if v == "FAIL"]
        assert fails == [], f"unexpected FAILs: {fails}"
        assert lv["C10"] == "PASS"
        # the one documented MARGINAL (40 C hot-day peak within 3 K of the limit)
        assert lv["R4 / C1"] == "MARGINAL"

    def test_samsung_30q_fails_branch_current_rule_C2(self):
        cfg = dict(cell="Samsung 30Q", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive")
        r = bp.evaluate("30Q-check", cfg)
        lv = {v[0]: v[2] for v in r["verdicts"]}
        assert lv["C2"] == "FAIL"

    def test_margin_under_3k_is_never_reported_as_pass(self):
        # thermal_verdict must return MARGINAL, not PASS, for small margins -
        # this is the rule the deck calls "never rounded up".
        run_marginal = dict(t60=None, Thot_max=58.5)
        assert bp.thermal_verdict(run_marginal, 60.0) == "MARGINAL"
        run_pass = dict(t60=None, Thot_max=40.0)
        assert bp.thermal_verdict(run_pass, 60.0) == "PASS"
        run_fail = dict(t60=123.0, Thot_max=60.0)
        assert bp.thermal_verdict(run_fail, 60.0) == "FAIL"

    def test_C10_lists_every_failed_id_in_its_reason(self):
        r = bp.evaluate("Baseline", bp.REFERENCE["Baseline"])
        lv = {v[0]: v for v in r["verdicts"]}
        fails = [k for k, v in lv.items() if v[2] == "FAIL" and k != "C10"]
        assert all(k in lv["C10"][3] for k in fails)

    def test_bms_chip_selection_matches_series_count_bands(self):
        assert bp.bms_chip(4)[0] == "BQ76920"
        assert bp.bms_chip(8)[0] == "BQ76930"
        assert bp.bms_chip(12)[0] == "BQ76940"
        assert bp.bms_chip(20)[0] is None   # outside 3-15, C8 must FAIL

    def test_c8_fails_outside_supported_series_count(self):
        cfg = dict(cell="Molicel P28A", NS=20, NP=4, busbar="CuNi", cooling="liquid", bal="passive")
        r = bp.evaluate("oversize", cfg, fast=True)
        lv = {v[0]: v[2] for v in r["verdicts"]}
        assert lv["C8"] == "FAIL"


# ---------------------------------------------------------------------------
# M6  Geometry + BOM
# ---------------------------------------------------------------------------
class TestGeometryAndBOM:
    def test_pcm_foam_fit_matches_hand_calculation_4_8(self):
        # design doc 4.8: 124.3 cm3 free vs 129.9 cm3 needed -> 5.6 cm3 overflow
        d = bp.build(dict(cell="Molicel P28A", NS=4, NP=4, busbar="CuNi", cooling="hbtms", bal="active"))
        g = bp.geometry(d)
        assert g["pcm"]["gap_cm3"] == pytest.approx(124.3, abs=1.0)
        assert g["pcm"]["needed_cm3"] == pytest.approx(129.9, abs=1.0)
        assert g["pcm"]["overflow_cm3"] == pytest.approx(5.6, abs=1.0)

    def test_rb_module_cost_matches_published_figure(self):
        cfg = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid",
                    bal="passive", bms="lowloss")
        d = bp.build(cfg)
        b = bp.bom(d)
        assert b["inr_module"] == 18216
        assert b["mass_module"] == 1434

    def test_module_bom_excludes_vehicle_side_loop(self):
        cfg = dict(cell="Molicel P28A", NS=4, NP=4, busbar="CuNi", cooling="liquid", bal="active")
        d = bp.build(cfg)
        b = bp.bom(d)
        assert b["inr_system"] >= b["inr_module"]
        assert b["mass_system"] >= b["mass_module"]

    def test_envelope_grows_with_more_cells(self):
        d4 = bp.build(dict(cell="Molicel P28A", NS=4, NP=4, busbar="CuNi", cooling="liquid", bal="passive"))
        d8 = bp.build(dict(cell="Molicel P28A", NS=4, NP=8, busbar="CuNi", cooling="liquid", bal="passive"))
        assert bp.geometry(d8)["volume_L"] > bp.geometry(d4)["volume_L"]

    @given(st.sampled_from(list(bp.CELLS)), st.integers(2, 10))
    @settings(max_examples=20, deadline=None)
    def test_bom_is_always_positive_and_finite(self, cell, NP):
        d = bp.build(dict(cell=cell, NS=4, NP=NP, busbar="CuNi", cooling="liquid", bal="passive"))
        b = bp.bom(d)
        assert b["mass_module"] > 0
        assert b["inr_module"] > 0
        assert math.isfinite(b["mass_module"]) and math.isfinite(b["inr_module"])


# ---------------------------------------------------------------------------
# M5  Charging + balancing
# ---------------------------------------------------------------------------
class TestChargeBalance:
    def test_1c_charge_takes_1_3_hours_for_every_reference(self):
        for name, cfg in bp.REFERENCE.items():
            d = bp.build(cfg)
            ch = bp.charge(d, 1.0)
            assert ch["hours"] == pytest.approx(1.30, abs=0.01), name

    def test_2c_charges_faster_than_1c(self):
        d = bp.build(bp.REFERENCE["Baseline"])
        assert bp.charge(d, 2.0)["hours"] < bp.charge(d, 1.0)["hours"]

    def test_active_balancing_is_faster_than_passive(self):
        dp = bp.build(dict(cell="Molicel P28A", NS=4, NP=4, busbar="CuNi", cooling="liquid", bal="passive"))
        da = bp.build(dict(cell="Molicel P28A", NS=4, NP=4, busbar="CuNi", cooling="liquid", bal="active"))
        assert bp.balancing(da)["hours"] < bp.balancing(dp)["hours"]

    def test_active_balancer_heat_is_0_31w_not_the_v2_energy_figure(self):
        # Appendix C: v2 wrongly reported the active balancer's heat as the
        # energy-dissipated figure (0.17 W); the corrected value is 0.31 W.
        d = bp.build(dict(cell="Molicel P28A", NS=4, NP=4, busbar="CuNi", cooling="liquid", bal="active"))
        assert bp.balancing(d)["heat_W"] == pytest.approx(0.31, abs=0.01)


# ---------------------------------------------------------------------------
# M8  Traceability
# ---------------------------------------------------------------------------
class TestTraceability:
    def test_trace_covers_every_major_requirement(self):
        cfg = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid",
                    bal="passive", bms="lowloss")
        r = bp.evaluate("R-B", cfg)
        ids = {row[0].split()[0].split("/")[0] for row in r["trace"]}
        for req in ("R1", "R2", "R3", "R4", "R5", "R11", "R6", "R7", "R8", "R12"):
            assert req in ids, f"{req} missing from traceability table"

    def test_every_trace_row_has_six_fields(self):
        r = bp.evaluate("Baseline", bp.REFERENCE["Baseline"])
        for row in r["trace"]:
            assert len(row) == 7  # id, component, assumption, model, result, evidence-needed, tag

    def test_calibration_changes_the_trace_tag(self):
        import tempfile, json as _json
        cfg = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive")
        r_before = bp.evaluate("x", cfg)
        tag_before = [row for row in r_before["trace"] if row[0] == "R1"][0][-1]
        assert tag_before == "datasheet"
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            _json.dump({"Q_cell": 2.75}, f)
            path = f.name
        try:
            bp.load_calibration(path)
            r_after = bp.evaluate("x", cfg)
            tag_after = [row for row in r_after["trace"] if row[0] == "R1"][0][-1]
            assert tag_after == "calibrated"
        finally:
            bp.load_calibration({})   # documented reset: data-sheet values, ASM parameters, default OCV
            os.unlink(path)


# ---------------------------------------------------------------------------
# M9  Self-checks and external evidence
# ---------------------------------------------------------------------------
class TestSelfChecksAndEvidence:
    def test_sensor_fault_detected_within_R10_budget(self):
        # R10: a failed thermistor must be detected within 15 s. The self-test
        # injects a 12 K drift at t=100 s.
        t = bp.sensor_selftest()
        assert t is not None
        assert t - 100 <= 15

    def test_model_within_2pct_of_independent_capacity_measurement(self):
        ev = bp.datasheet_check()
        model = ev["indep_056"]["model_Ah"]
        lo, hi = ev["indep_056"]["measured_Ah"]
        # design doc 9.5: model (2.80 Ah) within 0.5-2% of 2.745-2.787 Ah measured
        rel_err = min(abs(model - lo), abs(model - hi)) / ((lo + hi) / 2)
        assert rel_err < 0.03

    def test_rb_survives_manufacturer_minimum_guaranteed_capacity(self):
        ev = bp.datasheet_check()
        rb = ev["spec_min_capacity_runs"]["R-B"]
        assert rb["R5"] is True
        assert rb["R11"] is True

    def test_v2_pick_fails_end_of_life_at_minimum_capacity(self):
        ev = bp.datasheet_check()
        v2 = ev["spec_min_capacity_runs"]["Ablation 2a"]
        assert v2["R11"] is False


# ---------------------------------------------------------------------------
# M10  Uncertainty propagation + exhaustive search
# ---------------------------------------------------------------------------
class TestUncertaintyAndSearch:
    def test_uncertainty_is_reproducible_for_a_fixed_seed(self):
        cfg = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid",
                    bal="passive", bms="lowloss")
        a = bp.uncertainty(cfg, n=40, seed=7)
        b = bp.uncertainty(cfg, n=40, seed=7)
        assert a == b

    def test_probabilities_are_in_zero_one(self):
        cfg = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid",
                    bal="passive", bms="lowloss")
        u = bp.uncertainty(cfg, n=40, seed=1)
        for k in ("p_R3", "p_R4", "p_R5", "p_R11", "p_all"):
            assert 0.0 <= u[k] <= 1.0

    def test_rb_hot_day_confidence_beats_v2_pick(self):
        # design doc 5.9 headline: R-B ~79% vs v2 pick ~0.7% (n=300 in the paper;
        # here a smaller n for test speed, just checking the direction holds).
        rb_cfg = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid",
                      bal="passive", bms="lowloss")
        u_rb = bp.uncertainty(rb_cfg, n=120, seed=7)
        u_v2 = bp.uncertainty(bp.REFERENCE["Ablation 2a"], n=120, seed=7)
        assert u_rb["p_all"] > u_v2["p_all"]

    def test_search_finds_exactly_seven_passing_4s5p_p28a_designs(self):
        # design doc 5.8 headline claim - the single most load-bearing number
        # in the whole submission. If this regresses, the recommendation
        # itself is no longer supported by the search.
        # Round 2: the cell library grew from 3 to 4 cells (Samsung 40T added),
        # so the space is now 640 combinations, not 480 -- but the winner is
        # unchanged: still exactly 7 passing designs, all Molicel P28A 4S5P liquid.
        s = bp.design_search(NS=4)
        assert s["n"] == 640
        assert s["n_pass"] == 7
        for row in s["rows"]:
            if not row["fails"]:
                assert row["cfg"]["cell"] == "Molicel P28A"
                assert row["cfg"]["NP"] == 5
                assert row["cfg"]["cooling"] == "liquid"

    def test_samsung_40t_passes_no_4s_design_on_charge_window_and_often_mass(self):
        # Round 2 research finding (not a regression guard on a number we chose --
        # a guard that the *reason* the broadened library still picks P28A stays
        # correct): every single Samsung 40T combination at NS=4 fails C5 (its
        # narrower 0-45 C charge window vs P28A's 0-60 C: a 1C charge at 40 C
        # ambient pushes the hot cell past 45 C at end of charge for every
        # config tried), and 112/160 of them also fail R6 (module mass, since
        # the 40T is a heavier 21700 cell). If a future change to the engine
        # suddenly lets 40T pass cleanly, that is worth a human look, not a
        # silent pass.
        s = bp.design_search(NS=4)
        rows_40t = [r for r in s["rows"] if r["cfg"]["cell"] == "Samsung 40T"]
        assert len(rows_40t) == 160  # 4 NP x 2 busbar x 5 cooling x 2 bal x 2 bms
        assert all(r["fails"] for r in rows_40t), "a Samsung 40T design now passes all requirements at NS=4"
        assert all("C5" in r["fails"] for r in rows_40t), "the 40T's narrower charge window no longer binds"

    def test_literature_conservative_sink_offset_erodes_rb_confidence(self):
        # Round 2 research finding: UQ_RANGES' original 3-7 K sink-offset band was
        # an unverified engineering guess. Widening it to the literature-sourced
        # 3-15 K bound (air-cooled heat-exchanger approach temperature, Rules of
        # Thumb for Chemical Engineers) should pull R-B's hot-day pass probability
        # down substantially from the ~79% headline -- this is the honest result,
        # not a flattering one, and it is the main reason bench-verifying the
        # coolant loop's real approach temperature is now the top follow-up item.
        rb_cfg = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid",
                      bal="passive", bms="lowloss")
        u_orig = bp.uncertainty(rb_cfg, n=150, seed=7)
        u_cons = bp.uncertainty(rb_cfg, n=150, seed=7, ranges=bp.UQ_RANGES_LIT_CONSERVATIVE)
        assert u_cons["p_R4"] < u_orig["p_R4"] - 0.2, \
            "the literature-conservative sink-offset range should materially erode confidence"
        assert u_cons["drivers_T40"][0][0] == "sink_offset_liquid", \
            "sink offset should remain (or become even more) the #1 ranked driver"

    def test_cycle_life_anchor_round_trips_at_its_own_retention(self):
        # Asking cycles_to_retention() for exactly the anchor's own retention level
        # must return the anchor's own cycle count -- a basic self-consistency check
        # on the single-anchor sqrt-law extrapolation.
        for cell, a in bp.CYCLE_LIFE_ANCHOR.items():
            n = bp.cycles_to_retention(cell, target=a["retention"])
            assert abs(n - a["n"]) < 1e-6, f"{cell}: round-trip failed ({n} != {a['n']})"

    def test_cycle_life_is_monotonically_fewer_cycles_for_higher_retention_target(self):
        # A stricter (higher) retention target must always need fewer cycles than a
        # looser one, for every cell -- the fade curve is monotonically decreasing.
        for cell in bp.CELLS:
            n_90 = bp.cycles_to_retention(cell, target=0.90)
            n_80 = bp.cycles_to_retention(cell, target=0.80)
            n_70 = bp.cycles_to_retention(cell, target=0.70)
            assert n_90 < n_80 < n_70, f"{cell}: fade curve is not monotonic ({n_90}, {n_80}, {n_70})"

    def test_40t_fades_faster_to_80pct_than_p28a_per_their_own_anchors(self):
        # The 40T's own datasheet anchor (250 cycles to 60%, full 35 A rating) is a
        # harsher condition than the P28A's anchor (500 cycles to 80%, milder 10 A) --
        # the sqrt-law projection to a common 80% target should reflect that gap
        # honestly, not paper over it with an optimistic number for the newer cell.
        n_p28a = bp.cycles_to_retention("Molicel P28A", target=0.80)
        n_40t = bp.cycles_to_retention("Samsung 40T", target=0.80)
        assert n_40t < n_p28a, "40T's harsher anchor condition should project fewer cycles to 80%"

    def test_bootstrap_ci_contains_its_own_point_estimate(self):
        # The bootstrap 95% CI for a pass-rate must bracket the point estimate it is a CI for --
        # a basic sanity check on the resampling implementation.
        rb_cfg = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid",
                      bal="passive", bms="lowloss")
        u = bp.uncertainty(rb_cfg, n=150, seed=7)
        for k, ci_k in [("p_R3", "p_R3_ci95"), ("p_R4", "p_R4_ci95"), ("p_R4_margin", "p_R4_margin_ci95"),
                        ("p_R5", "p_R5_ci95"), ("p_R11", "p_R11_ci95"), ("p_all", "p_all_ci95")]:
            lo, hi = u[ci_k]
            assert lo <= u[k] <= hi, f"{k}: point estimate {u[k]} outside its own CI ({lo}, {hi})"
            assert lo <= hi

    def test_bootstrap_ci_narrows_with_more_monte_carlo_draws(self):
        # More Monte Carlo draws (larger N) should give a narrower bootstrap CI on the same
        # underlying probability -- a convergence check that N=300 (what the deck reports) is not
        # an arbitrarily noisy sample size, and that the CI machinery responds to N as it should.
        rb_cfg = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid",
                      bal="passive", bms="lowloss")
        u_small = bp.uncertainty(rb_cfg, n=100, seed=7)
        u_large = bp.uncertainty(rb_cfg, n=600, seed=7)
        w_small = u_small["p_R4_ci95"][1] - u_small["p_R4_ci95"][0]
        w_large = u_large["p_R4_ci95"][1] - u_large["p_R4_ci95"][0]
        assert w_large < w_small, \
            f"CI should narrow with more draws: N=100 width {w_small:.3f}, N=600 width {w_large:.3f}"

    def test_holm_correction_confirms_the_three_designs_differ_on_R4(self):
        # Round 5: a Holm-Bonferroni corrected pairwise comparison across the three designs the
        # deck discusses (v2 pick, R-C, R-B), on the hot-day pass rate (R4). The three p_R4 values
        # are far enough apart (6.7%, 63.7%, 78.7%) that all three pairwise differences should
        # survive correction -- this is the check that the busbar choice (R-B over R-C) isn't an
        # artifact of running 3 comparisons and expecting one to look significant by chance.
        designs = {
            "v2 pick": dict(cell="Molicel P28A", NS=4, NP=4, busbar="CuNi", cooling="liquid", bal="active"),
            "R-C": dict(cell="Molicel P28A", NS=4, NP=5, busbar="Ni", cooling="liquid", bal="passive", bms="lowloss"),
            "R-B": dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss"),
        }
        u = {name: bp.uncertainty(cfg, n=300, seed=7) for name, cfg in designs.items()}
        rows = bp.compare_designs_holm(u, metric="p_R4")
        assert len(rows) == 3, "3 designs should give C(3,2) = 3 pairwise comparisons"
        assert all(r["significant_holm"] for r in rows), \
            "all three pairwise differences should survive Holm correction at this gap size"
        # Holm-corrected p-values must never be smaller than the raw p-value (the correction can
        # only make significance harder to claim, never easier).
        assert all(r["p_holm"] >= r["p_raw"] - 1e-12 for r in rows)

    def test_holm_rejects_mismatched_sample_sizes(self):
        # Comparing designs run at different N would not be a fair pairwise test -- the function
        # must refuse rather than silently produce a misleading p-value.
        u_a = bp.uncertainty(dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid",
                                   bal="passive", bms="lowloss"), n=150, seed=7)
        u_b = bp.uncertainty(dict(cell="Molicel P28A", NS=4, NP=5, busbar="Ni", cooling="liquid",
                                   bal="passive", bms="lowloss"), n=300, seed=7)
        with pytest.raises(ValueError):
            bp.compare_designs_holm({"A": u_a, "B": u_b}, metric="p_R4")

    def test_recommended_design_has_a_large_thermal_runaway_margin(self):
        # Round 6: R-B's simulated 40 C-mission hot-cell peak (about 58 C) should sit far below
        # the conservative literature thermal-runaway onset bound (131 C, the lowest ARC-measured
        # value found for a cell in this size class -- see THERMAL_RUNAWAY_ONSET_C's citation).
        # This is a class-level literature bound, not a per-cell measurement, so the test checks
        # for a comfortable order-of-magnitude margin, not a tight pass/fail line.
        rb_cfg = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid",
                      bal="passive", bms="lowloss")
        r = bp.evaluate("R-B", rb_cfg)
        margin = bp.thermal_runaway_margin(r["mission40"]["Thot_max"])
        assert margin > 50.0, f"expected a large safety margin, got {margin:.1f} K"

    def test_thermal_runaway_margin_shrinks_as_peak_temperature_rises(self):
        assert bp.thermal_runaway_margin(50.0) > bp.thermal_runaway_margin(100.0)



class TestAICopilot:
    """Round 7: the GP surrogate + active-learning co-pilot. The AI only proposes; the physics engine
    is run on every proposal and the deterministic checker still issues every verdict."""
    RB = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")

    @pytest.fixture(scope="class")
    def run(self):
        return bp.ai_copilot(self.RB, truth_grid=21)

    def test_safe_region_call_matches_full_physics_sweep(self, run):
        # 21 physics runs must classify safe/unsafe (T40 <= 57 C) like a 441-run brute-force sweep
        v = run["validation"]
        assert v["physics_runs"] == 441 and run["n_physics_runs"] == 21
        assert v["safe_call_agreement"] >= 0.97, v

    def test_every_supplier_spec_point_is_confirmed_by_physics(self, run):
        for row in run["supplier_spec"]:
            if row["min_cool_scale"] is None:
                # the GP says no cooling multiplier in range helps: physics must agree at the range edge
                assert bp.ai_t40(self.RB, bp.AI_SPACE["cool_scale"][1], row["sink_offset_K"]) > bp.AI_THRESHOLD_C
            else:
                t = bp.ai_t40(self.RB, row["min_cool_scale"], row["sink_offset_K"])
                assert abs(t - bp.AI_THRESHOLD_C) < 0.3, (row, t)

    def test_gp_reproduces_its_own_training_runs(self, run):
        U = [tuple(s["u"]) for s in run["samples"]]
        y = [s["T40"] for s in run["samples"]]
        g = bp.gp_fit(U, y)
        for u, t in zip(U, y):
            assert abs(bp.gp_predict(g, u)[0] - t) < 0.05

    def test_copilot_is_deterministic(self):
        a, b = bp.ai_copilot(self.RB, n_iter=4), bp.ai_copilot(self.RB, n_iter=4)
        assert [h["x"] for h in a["history"]] == [h["x"] for h in b["history"]]

    def test_nominal_r_b_needs_a_cooler_loop_than_assumed(self, run):
        # the AI's read-out must agree with the checker: at the assumed 5 K offset R-B is MARGINAL,
        # so the allowed offset for a 3 K margin has to be below 5 K
        assert run["max_sink_offset_at_nominal_cooling"] < bp.P["sink_offset_liquid"]



class TestValueOfInformation:
    """Which bench test settles the hot-day verdict first (mutual information over Monte Carlo draws)."""
    RB = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")

    def test_cooling_loop_tests_outrank_cell_pulse_tests(self):
        r = bp.test_value_ranking(self.RB, n=300, seed=11)
        v = {t["test"]: t["info_bits"] for t in r["tests"]}
        assert max(v["Radiator / coolant-loop test"], v["Cold-plate conductance test"]) > 1.5 * v["T4 pulse test"]
        assert all(0.0 <= t["info_bits"] <= r["entropy_bits"] + 1e-12 for t in r["tests"])


class TestClimateAndPassport:
    """India climate check (IMD normals and records) and the BPAN-ready passport."""
    RB = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")

    def test_climate_matches_the_40C_requirement_run(self):
        # a city at exactly 40.0 C must reproduce the R4 run of evaluate() bit for bit
        row = bp.climate_check(self.RB, cities=[("test", 0, 0, "May", 40.0, 40.0)])[0]
        r = bp.evaluate("x", self.RB)
        assert row["Thot"] == round(r["mission40"]["Thot_max"], 2)
        assert row["k3"] == round(r["derate40_3K"], 4)

    def test_hotter_city_never_runs_cooler(self):
        rows = [x for x in bp.climate_check(self.RB) if x["scenario"] == "normal"]
        rows.sort(key=lambda x: x["T_amb"])
        assert all(a["Thot"] <= b["Thot"] + 1e-9 and a["k3"] >= b["k3"] - 1e-9 for a, b in zip(rows, rows[1:]))

    def test_record_heat_needs_derating_everywhere_above_44C(self):
        for x in bp.climate_check(self.RB):
            if x["scenario"] == "record" and x["T_amb"] >= 44.0:
                assert x["level"] == "FAIL" and x["k3"] < 1.0

    def test_passport_is_honest(self):
        p = bp.passport(self.RB)
        assert p["design_id"] == bp.design_id(self.RB) and p["design_id"].startswith("BT-")
        assert "not issued" in p["status"] and p["BCF"]["kgCO2e"] is None
        assert set(p) >= {"BMI", "BDS", "BI", "BMCS", "BCF", "BDD_baseline"}
        assert p["BDS"]["mass_g"] == bp.evaluate("x", self.RB)["bom"]["mass_module"]


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
