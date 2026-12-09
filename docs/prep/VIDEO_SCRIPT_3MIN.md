# BESS-Twin: 3-minute video script and shot list (final, 9 Dec 2026)

**Status: script only. No video has been recorded from this script yet. The presenter recording is a team action.**

**Rules (Grad Partners, TELIPORT Season 4 Round 2):** MP4, at most 50 MB, about 3 minutes; the video must show both the presenter and the solution. Name the file like the deck: `Arthav_BESS TWIN_NIT Raipur.mp4`. Only the team leader uploads.

**Format**
- 1080p, at most 3:00. Presenter on camera in a small box at the bottom right throughout; the screen is the live Studio.
- Export: HandBrake "Fast 1080p30", RF 24, or `ffmpeg -i in.mp4 -c:v libx264 -crf 26 -preset veryfast -c:a aac -b:a 96k out.mp4`. Check the file is under 50 MB.
- Before recording: Studio at 110 % zoom, full screen, offline file (`bess_studio.html`) or the live site; clear downloads; rehearse once with a timer.

## Shot list (one continuous walkthrough)

| # | Time | Screen action | Spoken text |
|---|---|---|---|
| 1 | 0:00–0:25 | Presenter full frame for 5 s, then the Studio home: the question, 3D R-B, **640 → 7 → 0**. | "Hi, we are team BESS TWIN from NIT Raipur. Would you approve a drone battery module for a 40 degree day? BESS-Twin answers that before hardware. It screened 640 designs. Seven fit the 19,000 rupee module budget with no hard failure. Zero met every target." |
| 2 | 0:25–0:55 | **Search** (target finder): the 4S4P candidate's end-of-life failure, then **Play** on R-B; point at 58.19 °C and the decision card. | "Our first candidate, 4S4P, fails at end of life: four cells per group cannot carry the mission. R-B, 4S5P, comes closest. In simulation, new cells on a 40 degree day peak at 58.19 degrees: under the 60 degree ceiling, but 1.19 degrees short of our preferred 3 degree headroom." |
| 3 | 0:55–1:40 | **Compare new vs aged R-B → Jump to the aged cutoff**; then **Stress tests** current scale at 75, 80 and 85 %. | "Now age the cells and keep the hot day. At full current the module hits its 60 degree cutoff at 314.75 seconds, with 83.8 watt-hours delivered. Scale the current. At 75 percent it stays cool but misses the 100 watt-hour floor. At 80 percent, a 112 amp burst, it meets the 480-second task and the 57 degree target, with only half a watt-hour to spare. At 85 percent it is above 57. So our question for the aircraft owner is: is a 112 amp burst enough for the real task?" |
| 4 | 1:40–2:15 | Back to new cells, full current. **Cooling** panel: coolant offset, then plate conductance 12.5 → 10.7 → 8.0 W/K. | "Back to new cells at full current. Two cooling inputs can flip the verdict. With nominal plate conductance, the full-run target is met only if the coolant runs within about 3.6 degrees of ambient. Our model assumes 12.5 watts per kelvin; a 3D FEM of the real plates gives 8 to 10.7. At 10.7 the peak is 59.5 degrees; at 8 it hits the cutoff at 316 seconds. These are the first two numbers to measure." |
| 5 | 2:15–2:40 | **More analyses → AI Co-pilot**: the equal-budget result; then **Export** the decision record (JSON or print). | "AI chooses which simulations to run; physics gives every verdict. With the same 21 runs, a regular grid classifies 438 of 441 reference points correctly and active learning 441, because it samples near the 57 degree boundary. Every decision exports as a record." |
| 6 | 2:40–3:00 | Presenter full frame. | "We screened 640 designs. Seven fit the budget, none met every target. R-B came closest. It fails when cells age or cooling is weaker than assumed, and one coolant and plate test would change our recommendation. Thank you." |

## Timing check

Spoken word counts are from the table above (whitespace-separated words inside the quotes).

| Shot | Seconds | Words |
|---|---|---|
| 1 | 25 | 45 |
| 2 | 30 | 49 |
| 3 | 45 | 90 |
| 4 | 35 | 76 |
| 5 | 25 | 43 |
| 6 | 20 | 38 |
| **Total** | **180** | **341** |

341 words in 180 s is about 114 words per minute: speak steadily and let the screen carry the numbers. If you run long, cut "At 85 percent it is above 57." in shot 3 and the last sentence of shot 5 first.

## Facts behind each claim (check before recording)

| Claim | Source in this repository |
|---|---|
| 640 searched, 7 within budget with no hard failure, 0 meet every target | `results_search.json`, `results_decision.json` |
| New R-B 40 °C: full-run peak 58.19 °C, 1.81 °C headroom, 1.19 °C short of 3 °C | `results_recommended.json` |
| Aged R-B 40 °C, full current: cutoff 314.75 s, 83.84 Wh | `results_decision.json`, `results_extra.json` |
| 75 / 80 / 85 % (first 480 s): 105 A, 95.16 Wh, 54.85 °C / 112 A, 100.50 Wh, 56.13 °C / 119 A, 105.72 Wh, 57.47 °C | `results_extra.json`, `results_decision.json` |
| Coolant-offset crossing 3.63 °C full run (4.19 °C first 480 s), at nominal 12.5 W/K | `results_decision.json` `assumption_crossing_RB_40C` |
| 10.7 W/K → 59.46 °C; 8.0 W/K → cutoff at about 316 s (new cells, same mission) | engine run, deck A4 |
| Equal budget, 21 runs each: grid 438/441, active learning 441/441; RMSE 0.27 vs 0.87 °C | `results_ai_baseline.json` |
| "21 runs instead of 441": 441 reference runs were still used to check agreement | `results_ai_RB.json` |

## Rules for the narration

- Say "simulation" in every segment that gives a temperature; say "new" or "aged" whenever a number depends on battery condition.
- Do not use "safe", "proved", "certified" or "approved". R-B is the "closest design".
- Do not say the 80 % derate "fixes" the aged case: it meets the simulated task with 0.50 Wh margin, and whether 112 A suits the aircraft is an open question for the owner.
- Do not say active learning "calls all 441 points" without the equal-budget grid result (438/441) next to it.
- Call the video "recorded" only after a real recording exists.
