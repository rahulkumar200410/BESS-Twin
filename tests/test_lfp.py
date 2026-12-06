"""LFP cell (A123 ANR26650M1-B) added as data: checks that it uses its own chemistry and that it changes
nothing in the published NMC studies."""
import bess_platform as bp

LFP = "A123 ANR26650M1B"


def test_lfp_uses_its_own_ocv_curve_and_limits():
    c = bp.CELLS[LFP]
    assert c["chem"] == "LFP" and c["Vnom"] == 3.3 and c["Vmax"] == 3.6
    assert bp.ocv(1.0, c["ocv"]) == 3.45 and bp.ocv(0.0, c["ocv"]) == 2.80
    # the generic NMC table is still the default
    assert bp.ocv(1.0) == bp.OCV[-1][1] == 4.20
    d = bp.build(dict(cell=LFP, NS=15, NP=20, busbar="CuNi", cooling="air", bal="passive"))
    assert d["T_MAX"] == 55.0          # LFP discharge limit from its data sheet, not the 60 C NMC limit


def test_published_search_space_is_still_the_four_nmc_cells():
    assert LFP in bp.CELLS and LFP not in bp.SEARCH_SPACE["cell"]
    S = bp.SEARCH_SPACE
    n = len(S["cell"]) * len(S["NP"]) * len(S["busbar"]) * len(S["cooling"]) * len(S["bal"]) * len(S["bms"])
    assert n == 640


def test_recommended_design_is_unchanged_by_the_per_cell_ocv():
    rb = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")
    r = bp.evaluate("rb", rb, fast=True)
    assert abs(r["mission40"]["Thot_max"] - 58.19) < 0.05
    assert r["bom"]["inr_module"] == 18216


def test_lfp_backup_runs_two_hours_cool_but_misses_mass_and_volume():
    # 15S20P LFP on the home-backup mission: meets the run time even at end of life, stays far below its
    # 55 C limit, but fails the 20 kg (R6) and 15 L (R12) limits that the NMC pick meets (lfp_study.py).
    from reuse_study import PRODUCTS
    p = PRODUCTS["backup"]
    r = bp.evaluate("lfp", dict(cell=LFP, NS=15, NP=20, busbar="CuNi", cooling="air", bal="passive", bms="standard"),
                    p["mission"], p["REQ"], fast=True)
    fails = {v[0] for v in r["verdicts"] if v[2] == "FAIL" and v[0] != "C10"}
    assert fails == {"R6", "R12"}
    assert r["mission25_eol"]["t"] >= p["REQ"]["R5_s"]
    assert r["mission40"]["Thot_max"] < 50.0
    assert bp.cycles_to_retention(LFP, 0.80) > 2 * bp.cycles_to_retention("Molicel P28A", 0.80) - 1
