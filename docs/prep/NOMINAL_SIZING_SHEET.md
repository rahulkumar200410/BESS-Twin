# Nominal sizing sheet (comparison baseline for user sessions)

This is the arithmetic a designer would do without a simulation. It is the "before" picture for the user-session comparison. It is not a BESS-Twin result.

| Quantity | Arithmetic | Value |
|---|---|---:|
| Cells | 4S × 5P of Molicel P28A (2.8 Ah, 3.6 V nominal) | 20 |
| Nominal energy | 20 × 2.8 Ah × 3.6 V | 201.6 Wh |
| Mission | 140 A burst for 20 s every 300 s, 60 A base | |
| Mean burst current per parallel branch | 140 A ÷ 5 | 28 A |
| Cell continuous rating (data sheet) | | 35 A |
| Mission energy floor | | 100 Wh in ≥ 480 s |
| Module cost (estimated BOM) | | ₹18,216 |
| Module budget | | ₹19,000 |

Reading the sheet alone: energy is about twice the floor, branch current is below the cell rating and cost is under budget. **What the sheet cannot show:** the hottest-cell temperature on a 40 °C day, the effect of aged cells, or the uneven current between parallel branches. In the bench-calibrated BESS-Twin simulation the same design peaks at 54.81 °C with new cells, but with aged cells at 40 °C the margin drops to 2.17 °C (57.83 °C, MARGINAL, provisional) at full current; about 78–97 % of the original current meets both the energy floor and the preferred thermal target over 480 s.
