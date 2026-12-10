# BESS-Twin: 3-minute video script and shot list (revised 10 Dec 2026)

**Status: script only. No video has been recorded from this script yet. The presenter recording is a team action.**

**Rules (Grad Partners, TELIPORT Season 4 Round 2):** MP4, at most 50 MB, about 3 minutes; the video must show both the presenter and the solution. Name the file like the deck: `Arthav_BESS TWIN_NIT Raipur.mp4`. Only the team leader uploads.

**Format**
- 1080p, at most 3:00. Presenter on camera in a small box at the bottom right throughout; the screen is the live Studio.
- Export: HandBrake "Fast 1080p30", RF 24, or `ffmpeg -i in.mp4 -c:v libx264 -crf 26 -preset veryfast -c:a aac -b:a 96k out.mp4`. Check the file is under 50 MB.
- Before recording: Studio at 110 % zoom, full screen, offline file (`bess_studio.html`) or the live site; clear downloads; rehearse once with a timer.

## Shot list (one continuous walkthrough; the coupled failure gets the most time)

| # | Time | Screen action | Spoken text |
|---|---|---|---|
| 1 | 0:00–0:20 | Presenter full frame 5 s, then Studio home: the question, 3D R-B, **640 → 7 → 0**. | "Hi, we are team BESS TWIN from NIT Raipur. Would you approve a drone battery module for a 40 degree day? BESS-Twin answers before any hardware is bought. In simulation it screened 640 designs: seven fit the budget with no hard failure, zero meet every target." |
| 2 | 0:20–0:45 | Deck slide 5 box *What the checker caught* (or Studio checker rows): R11, C12, C5, C2, C4. | "Before any purchase the checker caught five conflicts: a 4S4P pack that dies at end of life, a PCM block that does not fit, a 40T cell that cannot charge on a hot day, a 30Q cell overloaded in its branch, and a BMS path that cooks at 29 watts." |
| 3 | 0:45–1:30 | **Hero moment.** R-B checks one by one (all no hard failure), then **Compare battery age → aged, 40 °C**: cutoff at 314.75 s. | "Now the closest design, R-B. Check it one rule at a time: energy at 25 degrees, end of life at 25, the hot day, the branch current. No hard failure anywhere. Now combine two of them: aged cells on a 40 degree day. The simulated module hits its 60 degree cutoff at 314.75 seconds, before the 480 second mission. Separate spreadsheets would never show this; the coupled model does." |
| 4 | 1:30–1:55 | Change ONE input (ambient 40 → 35 °C, or age new ↔ aged): every verdict row updates live. | "Change one input, here the ambient, and all fourteen verdicts, the runtime, the energy and the decision card re-run together. That is the platform: one change propagates everywhere, with every number traced to its source." |
| 5 | 1:55–2:30 | Stress tests → current 75/80/85 %; then the plate-conductance table (12.5 / 10.7 / 8.0 W/K). | "Aged cells pass only with about 80 percent current, a 112 amp burst, and the aircraft owner must say if that is enough. For new cells the 3 degree margin needs coolant within 3.6 degrees of ambient, but only if the cold plates reach the assumed 12.5 watts per kelvin. Our 3D FEM says 8 to 10.7, which needs 83 to 91 percent current instead." |
| 6 | 2:30–3:00 | Presenter full frame; deck slide 9 table visible behind or as a cut. | "So R-B is the closest design, not an approved one. Our predictions are locked. The next physical step is one cooling-loop test that measures coolant rise and plate conductance, then the same decision re-runs. Thank you." |

## Timing check

Word counts are computed from the spoken text above.

| Shot | Seconds | Words |
|---|---|---|
| 1 | 20 | 46 |
| 2 | 25 | 50 |
| 3 | 45 | 69 |
| 4 | 25 | 35 |
| 5 | 35 | 65 |
| 6 | 30 | 36 |
| **Total** | **180** | **301** |

301 words in 180 s is about 100 words per minute. If you run long, cut the last sentence of shot 4 first.

## Facts behind each claim (check before recording)

| Claim | Source in this repository |
|---|---|
| 640 searched, 7 within budget with no hard failure, 0 meet every target | `results_search.json`, `results_decision.json` |
| New R-B 40 °C: full-run peak 58.19 °C, 1.81 °C headroom, 1.19 °C short of 3 °C | `results_recommended.json` |
| Aged R-B 40 °C, full current: cutoff 314.75 s, 83.84 Wh | `results_decision.json`, `results_extra.json` |
| 75 / 80 / 85 % (first 480 s): 105 A, 95.16 Wh, 54.85 °C / 112 A, 100.50 Wh, 56.13 °C / 119 A, 105.72 Wh, 57.47 °C | `results_extra.json`, `results_decision.json` |
| Coolant-offset crossing 3.63 °C full run (4.19 °C first 480 s), at nominal 12.5 W/K | `results_decision.json` `assumption_crossing_RB_40C` |
| 10.7 W/K → 59.46 °C; 8.0 W/K → cutoff at about 316 s; current for 3 °C 91.2 % / 82.7 %; coolant rise for 3 °C ≤ 2.12 °C / none | `results_cooling_bounds.json` (`cooling_bounds_study.py`) |
| Five conflicts the checker caught (R11, C12, C5, C2, C4) | deck slide 5, `results.json` |
| R-B separate checks: R5, R11, R4 MARGINAL, C2 PASS; combined aged + 40 °C stops at 314.75 s | deck slide 3, `results_decision.json` |
| Equal budget, 21 runs each: grid 438/441, active learning 441/441; RMSE 0.27 vs 0.87 °C | `results_ai_baseline.json` |
| "21 runs instead of 441": 441 reference runs were still used to check agreement | `results_ai_RB.json` |

## Rules for the narration

- Say "simulation" in every segment that gives a temperature; say "new" or "aged" whenever a number depends on battery condition.
- Do not use "safe", "proved", "certified" or "approved". R-B is the "closest design".
- Do not say the 80 % derate "fixes" the aged case: it meets the simulated task with 0.50 Wh margin, and whether 112 A suits the aircraft is an open question for the owner.
- Do not say active learning "calls all 441 points" without the equal-budget grid result (438/441) next to it.
- Call the video "recorded" only after a real recording exists.
- Say "no hard failure", never "all PASS": R4 for new cells is already MARGINAL.
- The screen-only file `BESS-Twin_demo_screen.mp4` is silent footage; it does not satisfy the presenter rule on its own. Overlay the presenter with `docs/prep/video/add_presenter.sh`.
