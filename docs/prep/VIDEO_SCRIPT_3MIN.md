# BESS-Twin: 3-minute video script and shot list (revised 12 Dec 2026, bench-calibrated)

**Status: script only. No video has been recorded from this script yet. The presenter recording is a team action.**

**Rules (Grad Partners, TELIPORT Season 4 Round 2):** MP4, at most 50 MB, about 3 minutes; the video must show both the presenter and the solution. Name the file like the deck: `Arthav_BESS TWIN_NIT Raipur.mp4`. Only the team leader uploads.

**Format**
- 1080p, at most 3:00. Presenter on camera in a small box at the bottom right throughout; the screen is the live Studio.
- Export: HandBrake "Fast 1080p30", RF 24, or `ffmpeg -i in.mp4 -c:v libx264 -crf 26 -preset veryfast -c:a aac -b:a 96k out.mp4`. Check the file is under 50 MB.
- Before recording: Studio at 110 % zoom, full screen, offline file (`bess_studio.html`) or the live site; clear downloads; rehearse once with a timer.

## Shot list (one continuous walkthrough; the coupled failure gets the most time)

| # | Time | Screen action | Spoken text |
|---|---|---|---|
| 1 | 0:00–0:20 | Presenter full frame 5 s, then Studio home: the question, 3D R-B, **640 → 7 → 7**. | "Hi, we are team BESS TWIN from NIT Raipur. Would you approve a drone battery module for a 40 degree day? BESS-Twin answers before any hardware is bought. Calibrated on our own cell bench test, it screened 640 designs: seven fit the budget with no hard failure, and all seven meet every target." |
| 2 | 0:20–0:45 | Deck slide 5 box *What the checker caught* (or Studio checker rows): R11, C12, C5, C2, C4. | "Before any purchase the checker caught five conflicts: a 4S4P pack that dies at end of life, a PCM block that does not fit, a 40T cell that cannot charge on a hot day, a 30Q cell overloaded in its branch, and a BMS path that cooks at 29 watts." |
| 3 | 0:45–1:30 | **Hero moment.** R-B checks one by one (all no hard failure), then **Compare battery age → aged, 40 °C**: 57.83 °C, MARGINAL. | "Now R-B, the design with the most headroom. Check it one rule at a time: energy at 25 degrees, end of life at 25, the hot day, the branch current. Every check passes; new cells peak at 54.8 degrees in simulation. Now combine two of them: aged cells on a 40 degree day. The margin shrinks to 2.2 degrees, marginal, and we call it provisional until the next bench test. Separate spreadsheets would never show this; the coupled model does." |
| 4 | 1:30–1:55 | Change ONE input (ambient 40 → 35 °C, or age new ↔ aged): every verdict row updates live. | "Change one input, here the ambient, and all fourteen verdicts, the runtime, the energy and the decision card re-run together. That is the platform: one change propagates everywhere, with every number traced to its source." |
| 5 | 1:55–2:30 | Stress tests → current 75/80/85 %; then the plate-conductance table (12.5 / 10.7 / 8.0 W/K). | "Aged cells keep the 3 degree margin with about 97 percent current, a 135 amp burst, and the aircraft owner must say if that is enough. New cells keep it while the coolant stays within 7.4 degrees of ambient, at the assumed 12.5 watts per kelvin of cold plate. At the FEM's 10.7 they still keep it; at 8 they need 96 percent current." |
| 6 | 2:30–3:00 | Presenter full frame; deck slide 9 table visible behind or as a cut. | "So R-B is our recommended design to build, not an approved one. The cell is measured; the cooling loop is not. The next physical step is one cooling-loop test that measures coolant rise and plate conductance, then the same decision re-runs. Thank you." |

## Timing check

Word counts are computed from the spoken text above.

| Shot | Seconds | Words |
|---|---|---|
| 1 | 20 | 53 |
| 2 | 25 | 50 |
| 3 | 45 | 80 |
| 4 | 25 | 35 |
| 5 | 35 | 64 |
| 6 | 30 | 43 |
| **Total** | **180** | **325** |

325 words in 180 s is about 108 words per minute. If you run long, cut the last sentence of shot 4 first.

## Facts behind each claim (check before recording)

| Claim | Source in this repository |
|---|---|
| 640 searched, 7 within budget with no hard failure, all 7 meet every target (3 with no warning) | `results_search.json`, `results_decision.json` |
| New R-B 40 °C: full-run peak 54.81 °C, 5.19 °C headroom, 748.25 s, 14 PASS | `results_recommended.json` |
| Aged R-B 40 °C, full current: 600 s, 57.83 °C peak, MARGINAL (provisional) | `results_decision.json`, `results_extra.json`, `CALIBRATION_UPDATE.md` |
| Aged current band (first 480 s) 78.1–96.6 %; 96.6 % keeps 3 °C over the full run (135.2 A burst) | `results_extra.json`, `results_decision.json` |
| Coolant-offset crossing 7.41 °C full run (8.09 °C first 480 s), new cells, at nominal 12.5 W/K | `results_decision.json` `assumption_crossing_RB_40C` |
| 10.7 W/K → 55.80 °C; 8.0 W/K → 58.03 °C, needs 96 % current or coolant within 3.81 °C | `results_cooling_bounds.json` (`cooling_bounds_study.py`) |
| Five conflicts the checker caught (R11, C12, C5, C2, C4) | deck slide 5, `results.json` |
| Bench calibration: Molicel P28A cell B-02, tests T1–T7, nine values | `calib.json`, `CALIBRATION_UPDATE.md` |

## Rules for the narration

- Say "simulation" in every segment that gives a temperature; say "new" or "aged" whenever a number depends on battery condition.
- Do not use "safe", "proved", "certified" or "approved". R-B is the "recommended design to build".
- Do not say the derate "fixes" the aged case: the aged 40 °C result is provisional, and whether a 135 A burst suits the aircraft is an open question for the owner.
- Do not say active learning "calls all 441 points" without the equal-budget grid result (428/441) next to it.
- Call the video "recorded" only after a real recording exists.
- Say "bench-calibrated cell, simulated module": the cooling loop and module have not been measured.
- The screen-only file `BESS-Twin_demo_screen.mp4` is silent footage; it does not satisfy the presenter rule on its own. Overlay the presenter with `docs/prep/video/add_presenter.sh`.
