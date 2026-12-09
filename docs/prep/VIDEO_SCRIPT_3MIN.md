# BESS-Twin: 3-minute video script and shot list (final, 9 Dec 2026)

**Status: script only. No video has been recorded from this script yet.**

**Rules (Grad Partners, TELIPORT Season 4 Round 2):** MP4, at most 50 MB, about 3 minutes; the video must show both the presenter and the solution. Name the file like the deck: `Arthav_BESS TWIN_NIT Raipur.mp4`. Only the team leader uploads.

**Format**
- 1080p, at most 3:00. Presenter on camera in a small box at the bottom right throughout; the screen is the live Studio.
- Export: HandBrake "Fast 1080p30", RF 24, or `ffmpeg -i in.mp4 -c:v libx264 -crf 26 -preset veryfast -c:a aac -b:a 96k out.mp4`. Check the file is under 50 MB.
- Before recording: Studio at 110 % zoom, full screen, offline file (`bess_studio.html`) or the live site; clear downloads; rehearse once with a timer.

## Shot list (one continuous walkthrough)

| # | Time | Screen action | Spoken text |
|---|---|---|---|
| 1 | 0:00–0:20 | Presenter full frame for 5 s, then the Studio home: question, 3D R-B, **0 of 640**. | "Hi, we are team BESS TWIN from NIT Raipur. TELIPORT asks for AI-first design and product engineering. Our answer: BESS-Twin, a battery design twin that says whether a module meets its mission before any hardware is built." |
| 2 | 0:20–0:55 | **More analyses → AI Co-pilot.** Click **Run the AI**, then **Check against 441 physics runs**. | "AI-first, but not AI-trusted. A Gaussian-process co-pilot chooses which simulations to run: 21 instead of a 441-point sweep, 4.8 percent, and it calls all 441 points correctly. The AI only decides what to simulate. Physics and twelve fixed rules give every verdict, so the safety call never rests on a model guess." |
| 3 | 0:55–1:30 | Back to the review: click **Search** (target finder), then **Play** on R-B. Point at 58.19 °C and the decision card. | "The finder runs all 640 designs through the same physics and checker. Seven fit the 19,000 rupee budget with no hard failure; none keeps our 3 degree margin. R-B comes closest: 58.19 degrees on a 40 degree day, 1.8 degrees of headroom. That is why acceptance checks A5 and A6 fail: margin below 3 degrees, and 78.7 percent of 300 uncertainty draws under 60, against a 90 percent target. We report that; we do not hide it." |
| 4 | 1:30–2:05 | Click **Compare new vs aged R-B → Jump to the aged cutoff**; then the derate fix in **Stress tests**. Open **Evidence** at the FEM row. | "Aged cells on the same hot day hit 60 degrees at 314.75 seconds. A firmware derate fixes it, with no new hardware. The biggest uncertainty is cooling. Our lumped model assumes 12.5 watts per kelvin; a 3D FEM of real cold plates gives 8 to 10.7, which pushes the peak to about 60. So the first purchase is the cooling-loop test, radiator plus cold plate, about 4,000 rupees, before the cell bench day." |
| 5 | 2:05–2:40 | **More analyses → Battery Passport**; show design reference **BT-D4B16D25** and the QR. | "Where this fits Tata Elxsi: BESS-Twin is the pre-hardware front end. It writes a BPAN-ready design sheet: specs and predicted baseline, with design reference BT-D4B16D25. That is not a BPAN; the producer issues that. The draft Battery Pack Aadhaar covers EV batteries and industrial packs above 2 kilowatt-hours, so a design-stage record could feed MOBIUS-plus and Battery Aadhaar, ahead of Tata Elxsi's AI multiphysics BMS and HIL validation. FMU export for co-simulation is our next integration step." |
| 6 | 2:40–3:00 | **More analyses → Your own cell, mission or bench data**; load the bench CSVs (or the synthetic example, label visible). Presenter full frame for the last line. | "Bring your own cell, mission or bench logs, and every verdict re-runs. Everything you saw is simulation; the bench day turns assumptions into calibrated values. Thank you." |

## Timing check

Spoken word counts are from the table above (whitespace-separated words inside the quotes).

| Shot | Seconds | Words |
|---|---|---|
| 1 | 20 | 37 |
| 2 | 35 | 52 |
| 3 | 35 | 77 |
| 4 | 35 | 73 |
| 5 | 35 | 77 |
| 6 | 20 | 27 |
| **Total** | **180** | **343** |

343 words in 180 s is about 114 words per minute: speak steadily and let the screen carry the numbers. If you run long, cut the second sentence of shot 3 and the last sentence of shot 4 first.

## Facts behind each claim (check before recording)

| Claim | Source in this repository / deck |
|---|---|
| 21 runs vs 441, 4.8 %, 441/441 | `results_ai_RB.json`, `results_ai_baseline.json`; deck A7 |
| 640 designs, 7 within budget with no hard failure, 0 meet the 3 °C margin | `results_search.json`, `results_decision.json`; deck slide 8 |
| 58.19 °C, 1.8 °C headroom; A5 and A6 FAIL; 78.7 % | `results_recommended.json`, `results_uq_RB.json`; deck slide 10 |
| aged cutoff 314.75 s; derate fix | `results_decision.json`, `results_extra.json`; deck slide 9, A6 |
| 12.5 W/K twin vs 8.0–10.7 W/K FEM, peak 59.5–60.0 °C | deck slide 10, A4 |
| cooling-loop test ≈ ₹4,000 (radiator ₹1,500 + cold plate ₹2,500, W1–W2); cell bench day ₹2,300–5,400 (W3) | deck slide 11 roadmap and slide 7 |
| BT-D4B16D25 = design reference of R-B, not a BPAN | `web/engine.js` `designId`; deck A7/A8 ("No BPAN is issued here") |
| Draft BPAN scope: EV batteries (L, M, N) and industrial batteries > 2 kWh | MoRTH draft Guidelines for Implementation of Battery Pack Aadhaar System; deck ref 25 |
| Tata Elxsi: Battery Aadhaar on MOBIUS+ (Battery Summit 2025), AI multiphysics predictive BMS, BMS HILs | deck refs 10, 24; tataelxsi.com battery-pack development page |
| FMU export | **not built**: `BESS-Twin_Design_Document.md` lists it as a later step. Say "next step", never "exports FMU" |

## Rules for the narration

- Say "simulation" in every segment that gives a temperature; say "new" or "aged" whenever a number depends on battery condition.
- Do not use "safe", "proved", "certified" or "approved". R-B is the "closest design".
- Do not say BESS-Twin "feeds" MOBIUS+ today: there is no integration. Say "could feed" or "BPAN-ready".
- Call the video "recorded" only after a real recording exists.
