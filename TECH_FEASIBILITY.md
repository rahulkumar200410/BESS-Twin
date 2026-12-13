# Can R-B be built? Technical feasibility check (12 Dec 2026)

The brief asks for a design that is "simple, safe and achievable". This page checks R-B (4S5P Molicel P28A, Cu-Ni busbar, liquid cold plates, BQ76920 low-loss BMS) against four questions: is it safe to build, can the parts be bought in India, can the cooling loop do its job, and what is still unproven. Simulation results come from the bench-calibrated engine (`calib.json`); public figures are linked.

## 1. Safe to build in a student lab

| Check | R-B | Limit | Source |
|---|---|---|---|
| Module voltage | 16.8 V max (4 × 4.2 V) | ≤ 60 V DC: the touch-voltage limit for ES1 / SELV in dry locations | [IEEE 802.3 summary of IEC 62368-1, IEC 60364-4-41](https://www.ieee802.org/3/ad_hoc/PDCC/public/2021/ES1_LPS_SELV_1_0821.pdf) |
| Cell current, 140 A burst | 28 A per cell on average (140 ÷ 5); 23.2–32.4 A across cells in the per-cell network (one seeded spread draw) | 35 A continuous (P28A data sheet) | `engine.js cellNetwork`, data sheet |
| Hottest cell, 40 °C day, new | 54.81 °C (lumped rule), 52.91 °C (per-cell network, one seeded draw) | 60 °C ceiling, 3 °C headroom | `results_recommended.json` |
| Bench test current | ≤ 5 A on one cell | — | bench report |

At 16.8 V the module stays far below the extra-low-voltage limit, so the shock risk is low; the hazards that remain are short-circuit current and heat, which the BMS (BQ76920, current and temperature trips) and a fuse address.

## 2. Every key part can be bought in India today

| Part | Listing (read 12 Dec 2026) | Status |
|---|---|---|
| Molicel P28A cell | ₹397 incl. GST ([Indian Hobby Center](https://www.indianhobbycenter.com/products/molicel-inr-18650-p28a)); ₹459 incl. GST ([Hubtronics](https://hubtronics.in/molicel-inr18650-p28a)) | listed |
| BQ7692006PW AFE IC | ₹475.02 incl. GST, 257 in stock on 6 Dec ([DigiKey India](https://www.digikey.in/en/products/detail/texas-instruments/BQ7692006PW/4896186)) | listed |
| Nickel strip for spot welding (R-C busbar; R-B tab material) | pure-nickel strip, 0.15 mm ([The Engineer Store](https://www.theengineerstore.in/products/nickel-strips-0-15mm-x-5mm-1-meter-plane-coated-nickel-welding-strip-for-18650-lithium-battery-pack), [Quartz Components](https://quartzcomponents.com/products/nickel-strip-pure-18650-h-type-cd-20-2-mm)) | listed |
| Cu-Ni (copper + nickel) busbar | no Indian listing found | **EST**: make from copper sheet + nickel tabs, or source abroad |
| 12 V coolant pump | 240 L/h brushless, ₹535.72 incl. GST ([Zbotic](https://zbotic.in/product/ultra-quiet-dc-12v-3m-240l-h-brushless-submersible-water-pump/)) | listed |
| Aluminium water block (cold-plate stand-in) | 6061 aluminium, serpentine channel ([The Engineer Store](https://www.theengineerstore.in/products/40mm-aluminium-alloy-water-cooling-block)) | listed (size to be matched) |
| 240 mm radiator | ₹5,060 (MD Computers, Dec 2026, deck slide 9) | listed |

Only the Cu-Ni busbar has no ready listing. R-C (pure-nickel busbar, ₹1,068 cheaper, 4.07 °C headroom) is fully buyable and is the fallback if the Cu-Ni busbar cannot be made.

## 3. Can the cooling loop do its job? Radiator sizing

The engine assumes the coolant runs 5 °C above the air. Whether a real radiator can hold that is the biggest open question. From the engine (R-B, 40 °C day, `bess_platform.condition_run`):

| Case | Heat over the mission | Mean heat | Radiator needed (UA = mean heat ÷ allowed coolant rise) |
|---|---|---|---|
| New cells | 50.0 kJ in 748 s | 66.8 W | ≥ 9.0 W/K to stay under the 7.41 °C crossing; 13.4 W/K for the assumed +5 °C |
| Aged cells | 52.2 kJ in 600 s | 87.0 W | ≈ 21.6 W/K to keep the 3 °C margin (coolant ≤ 4.02 °C above air); 17.4 W/K for +5 °C |

The coolant, plates and radiator together hold about 1 kJ/K, so with these radiators the coolant settles within about two minutes; using the mean heat is a fair, slightly pessimistic estimate.

What measured radiators deliver:

| Radiator | Measured | W/K | Source |
|---|---|---|---|
| XSPC RS240 (slim, 35.5 mm, 564 g) | 200 W at a 4.4 °C water-to-air difference, 2,930 rpm fans; 1,000 rpm fans about 2.6× worse | ≈ 45 at 2,930 rpm; ≈ 17 at 1,000 rpm | [Martin's Liquid Lab](https://www.techpowerup.com/MartinsLiquidLab/XSPC-RS240-Radiator-Review.html) |
| EK XE 240 (thick) | 350 W per 10 °C at 1,800 rpm | ≈ 35 | [EKWB](https://www.ekwb.com/?p=7872) |

**Result:**
- New cells: a slim 240 mm radiator with slow fans (≈ 17 W/K) beats the 9 W/K needed with almost 2× margin and holds the +5 °C assumption.
- Aged cells: ≈ 22 W/K needs medium-speed fans, a thicker radiator or the propeller downwash of the drone. Without it, the 96.6 % current derate covers the aged case.
- **New risk found:** the measured slim radiator weighs 564 g, against 250 g for radiator + reservoir in our BOM. The module itself stays at 1.434 kg, but the module plus loop rises from 1.744 kg to about 2.06 kg. The vehicle owner must accept that, use a lighter radiator, or reuse a loop the vehicle already has.

## 4. What is proven and what is not

| Item | Status |
|---|---|
| Cell behaviour (capacity, resistance, heat, temperature slope) | measured on our bench (T1–T7), in `calib.json` |
| Module simulation, Python = browser | 1,885 compared values, 0 mismatches; 190 tests |
| Radiator able to hold +5 °C | supported by two measured radiators (this page); not measured in our loop |
| Cold-plate conductance 12.5 W/K | assumed; FEM gives 8.0–10.7 W/K, and R-B still meets the targets at 10.7 W/K |
| Radiator mass in the drone | open: 564 g measured vs 250 g assumed |
| Cu-Ni busbar supply | open: no Indian listing |

Next physical step (deck roadmap W1–W2, about ₹4,000): heater (≈ 85 W) on a cold plate, pump, 240 mm radiator; log coolant return, room air and plate face. That one test measures the coolant rise and the plate conductance together and settles sections 3 and 4.
