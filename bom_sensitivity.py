#!/usr/bin/env python3
"""
BESS-Twin: dated BOM price sensitivity for R-B (Cu-Ni busbar) and R-C (Ni busbar).

    python3 bom_sensitivity.py        -> results_bom_sensitivity.json, tables_bom_sensitivity.md

The historical model estimate (bess_platform.bom, list prices at the modelled USD->INR rate, +-30 %) is kept unchanged.
Public retail listings read on 6 Dec 2026 are recorded beside it, each with its URL, quantity, tax treatment, stock and
exclusions. They are listings, not quotes: no supplier has confirmed price or stock for this project, and shipping is
excluded everywhere. Nothing here is an observed saving.
"""
import json
import bess_platform as bp
# simulated R-C -> R-B peak change at 40 C (new cells), from the committed decision study
DPEAK = round(json.load(open("results_decision.json"))["break_my_design_RC_to_RB"]["d_peak"], 2)

READ_ON = "2026-12-06"
RB = dict(cell="Molicel P28A", NS=4, NP=5, busbar="CuNi", cooling="liquid", bal="passive", bms="lowloss")
RC = dict(RB, busbar="Ni")
N_CELLS = RB["NS"] * RB["NP"]

# Public listings (per unit, INR). gst_included says whether 18 % GST is inside the price shown; price_incl_gst is the
# comparable figure. Shipping is excluded for every row.
LISTINGS = [
    dict(item="Molicel P28A cell", supplier="Indian Hobby Center", url="https://www.indianhobbycenter.com/products/molicel-inr-18650-p28a",
         qty=1, price_shown=397.00, gst_included=True, stock="listed (stock not confirmed)", note="'Taxes included', shipping at checkout"),
    dict(item="Molicel P28A cell", supplier="Hubtronics", url="https://hubtronics.in/molicel-inr18650-p28a",
         qty=1, price_shown=388.98, gst_included=False, stock="listed (stock not confirmed)", note="Rs 388.98 + 18 % GST, shipping at checkout"),
    dict(item="Molicel P28A cell", supplier="Zbotic", url="https://zbotic.in/shop/brand/molicel/",
         qty=1, price_shown=424.80, gst_included=True, stock="out of stock when read", note="Rs 360.00 + GST"),
    dict(item="BQ7692006PW AFE IC (part of the BMS line)", supplier="DigiKey India", url="https://www.digikey.in/en/products/detail/texas-instruments/BQ7692006PW/4896186",
         qty=1, price_shown=402.56, gst_included=False, stock="257 in stock when read", note="10 pcs: Rs 304.63 each; duties/GST and shipping extra"),
    dict(item="BQ7692006PW AFE IC (part of the BMS line)", supplier="DNA Technology", url="https://www.dnatechindia.com/bq7692006pw-battery-monitor-ic-buy-in-india.html",
         qty=1, price_shown=497.24, gst_included=True, stock="1 in stock when read", note="Rs 421.39 + GST"),
]
for L in LISTINGS:
    L["price_incl_gst"] = round(L["price_shown"] * (1 if L["gst_included"] else 1.18), 2)
    L["read_on"] = READ_ON

def module(cfg, cell_inr=None, other_scale=1.0, busbar_scale=1.0):
    """Module cost with the cell line replaced by a per-cell price and the other lines scaled."""
    b = bp.bom(bp.build(cfg)); tot = 0.0
    for it in b["items"]:
        if it["vehicle_side"]: continue
        if "cells" in it["item"]: tot += (cell_inr * N_CELLS) if cell_inr is not None else it["inr"]
        elif "busbar" in it["item"]: tot += it["inr"] * busbar_scale
        else: tot += it["inr"] * other_scale
    return round(tot)

def main():
    bRB, bRC = bp.bom(bp.build(RB)), bp.bom(bp.build(RC))
    hist = dict(RB=dict(module_inr=bRB["inr_module"], installed_inr=bRB["inr_system"], items=bRB["items"]),
                RC=dict(module_inr=bRC["inr_module"], installed_inr=bRC["inr_system"], items=bRC["items"]),
                premium_RB_over_RC_inr=bRB["inr_module"] - bRC["inr_module"], basis="model estimate, list prices at the modelled USD-INR rate, +-30 % (EST)")
    cell_model = next(i["inr"] for i in bRB["items"] if "cells" in i["item"]) / N_CELLS
    cell_prices = sorted({L["price_incl_gst"] for L in LISTINGS if "P28A" in L["item"]})
    budget = int(bp.DEFAULT_REQ["R7_inr"])
    rest_RB = bRB["inr_module"] - cell_model * N_CELLS
    breakeven_cell = (budget - rest_RB) / N_CELLS          # per-cell price (incl. GST) at which R-B reaches the module budget
    grid = []
    for cell in [None] + cell_prices:
        for other in (0.7, 1.0, 1.3):
            for bus in (0.5, 1.0, 2.0):
                rb, rc = module(RB, cell, other, bus), module(RC, cell, other, bus)
                grid.append(dict(cell_inr=round(cell_model, 2) if cell is None else cell, cell_source="model" if cell is None else "listing",
                                 other_scale=other, busbar_scale=bus, RB_module=rb, RC_module=rc, premium=rb - rc,
                                 RB_within_19000=rb <= budget, RC_within_19000=rc <= budget))
    premium_rng = (min(g["premium"] for g in grid), max(g["premium"] for g in grid))
    out = dict(read_on=READ_ON, listings=LISTINGS, historical_estimate=hist, cell_model_inr=round(cell_model, 2),
               cell_listings_incl_gst=cell_prices, module_budget_inr=budget, RB_breakeven_cell_inr=round(breakeven_cell, 2),
               simulated_advantage=dict(d_peak_C=DPEAK, source="results_decision.json break_my_design_RC_to_RB (SIM, nominal 40 C, new cells)"),
               premium_range_inr=premium_rng, grid=grid,
               exclusions="shipping, import duty (DigiKey), assembly labour, test, enclosure tooling; host-loop cost and parasitic power unknown",
               status="public listings read once; no supplier quote; prices are per unit at quantity 1 unless stated")
    json.dump(out, open("results_bom_sensitivity.json", "w"), indent=1)

    L = ["# BOM price sensitivity (dated)", "",
         f"Listings read on {READ_ON}. Listings are not quotes: price and stock are as shown on the page that day, quantity 1, shipping excluded.", "",
         "| Item | Supplier | Price shown | GST | Comparable incl. GST | Stock when read |", "|---|---|---:|---|---:|---|"]
    for x in LISTINGS:
        L.append(f"| {x['item']} | [{x['supplier']}]({x['url']}) | ₹{x['price_shown']:,.2f} | {'incl.' if x['gst_included'] else '+18 %'} | ₹{x['price_incl_gst']:,.2f} | {x['stock']} |")
    L += ["", f"Model estimate per P28A cell: ₹{cell_model:,.2f} (EST). Listings: ₹{cell_prices[0]:,.2f}–₹{cell_prices[-1]:,.2f} incl. GST.", "",
          "## Historical estimate (unchanged)", "",
          f"| | Module | Installed (dedicated loop) |", "|---|---:|---:|",
          f"| R-B (Cu-Ni) | ₹{bRB['inr_module']:,} | ₹{bRB['inr_system']:,} |", f"| R-C (Ni) | ₹{bRC['inr_module']:,} | ₹{bRC['inr_system']:,} |",
          f"| Premium R-B over R-C | ₹{hist['premium_RB_over_RC_inr']:,} | |", "",
          "## What the listings change", "",
          f"* R-B stays within the ₹{budget:,} module budget while a P28A cell costs at most **₹{breakeven_cell:,.2f} incl. GST** (other lines at the model estimate).",
          f"* The cheapest listing (₹{cell_prices[0]:,.2f}) leaves ₹{int(budget - module(RB, cell_prices[0])):,} of budget; the dearest (₹{cell_prices[-1]:,.2f}) leaves ₹{int(budget - module(RB, cell_prices[-1])):,}.",
          f"* The R-B premium over R-C depends only on the busbar line: ₹{premium_rng[0]:,}–₹{premium_rng[1]:,} for busbar prices at 0.5×–2× the estimate. No busbar listing was found; the busbar line stays EST.",
          f"* The simulated advantage bought by the premium is about {-DPEAK:.2f} °C lower peak at 40 °C with no change of requirement status (SIM). Whether that margin is worth the premium is a buyer question, not answered here.", "",
          "## Grid (module cost, ₹)", "", "| Cell ₹ (source) | Other lines | Busbar | R-B | R-C | Premium | R-B ≤ budget |", "|---|---:|---:|---:|---:|---:|---|"]
    for g in grid:
        L.append(f"| {g['cell_inr']:,.2f} ({g['cell_source']}) | ×{g['other_scale']} | ×{g['busbar_scale']} | {g['RB_module']:,} | {g['RC_module']:,} | {g['premium']:,} | {'yes' if g['RB_within_19000'] else 'no'} |")
    L += ["", f"Excluded: {out['exclusions']}.", ""]
    open("tables_bom_sensitivity.md", "w").write("\n".join(L))
    print(f"wrote results_bom_sensitivity.json; R-B breakeven cell price Rs {breakeven_cell:.2f}; premium range {premium_rng}")

if __name__ == "__main__":
    main()
