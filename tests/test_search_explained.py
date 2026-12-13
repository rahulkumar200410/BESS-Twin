"""Search cascade (13 Dec 2026, night): the committed funnel matches the deck and the survivors are one family."""
import json, os
R = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results_search_explained.json")))


def test_cascade_matches_the_headline_counts():
    c = {k: [s["left"] for s in v["cascade"]] for k, v in R["bases"].items()}
    assert c["design_basis_10.7"][-2:] == [3, 1] and c["optimistic_12.5"][-2:] == [7, 3]
    for v in c.values():
        assert all(a >= b for a, b in zip(v, v[1:]))


def test_every_survivor_is_one_family_and_every_rejection_is_named():
    for v in R["bases"].values():
        assert len(v["families_with_no_hard_failure"]) == 1
        assert sum(s["removed"] for s in v["cascade"][:6]) == R["n"] - len(v["no_hard_failure"])


E = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results_search_extended.json")))


def test_extended_search_keeps_the_published_counts():
    p = E["published_640"]
    assert (p["n"], p["no_hard_failure"], p["meets_every_target"], p["no_warning"]) == (640, 7, 3, 1)
    assert E["extended_total"]["n"] == 1400 and E["extended_total"]["meets_every_target"] >= p["meets_every_target"]


def test_no_single_rule_explains_the_scarcity():
    assert max(v["meets_every_target"] for v in E["drop_one_rule_640"].values()) <= 20
