# BESS-Twin: 3-minute video script and shot list

**Status: script only. No video has been recorded from this script yet.**

**Format**
- MP4, 1080p, at most 3:00, under 50 MB.
- Screen recording of the offline Studio (`bess_studio.html`) plus three deck slides.
- The presenter appears in a small camera box at the bottom right throughout.

**Speaking pace:** see the timing check at the end. About 2 min 40 s of speech at a comfortable pace, which leaves pauses for reading the screen.

**Export**
- Use HandBrake "Fast 1080p30" at RF 24, or `ffmpeg -i in.mp4 -c:v libx264 -crf 26 -preset veryfast -c:a aac -b:a 96k out.mp4`.
- Check that the file is under 50 MB.

**Before recording**
- Set the Studio to 110 % browser zoom, full screen, with the network off (this shows it runs offline).
- Clear the downloads folder.
- Rehearse once with a timer.

## Shot list

| # | Time | Screen action | Spoken text |
|---|---|---|---|
| 1 | 0:00–0:10 | Deck slide 1 (cover), presenter visible. | "Hi, we're team BESS TWIN from NIT Raipur. BESS-Twin answers one question: does this battery module meet its mission on a hot day, before anyone builds it?" |
| 2 | 0:10–0:18 | Double-click `bess_studio.html`. The page opens on "Does this module meet my mission on a 40 °C day?" with the 3D R-B module and **0 of 640** beside it. Drag once to rotate the module. | "This is the working Studio, running offline in one file." |
| 3 | 0:18–0:45 | Point at the big **0**, then the condition line, then the R-B sentence. Click **Cold plates** under the viewport and hold on the "Why this assumption matters" box for 3 s. | "Our drone module target: a 40 degree day, nineteen thousand rupees for the module, and three degrees of headroom below our 60 degree hottest-cell ceiling. The search ran 640 designs. Seven fit the budget without a hard failure. Zero meet every target. R-B comes closest, at 58.19 degrees in the simulation, 1.19 degrees short." |
| 4 | 0:45–0:55 | Click **Finder details** (or **See the finder**). Show the count tiles, then click the teal-ringed R-B point on the cost-against-headroom chart to show its module and installed cost. | "So R-B is the design to study, not an approved design. The tool names the constraint responsible: the thermal target." |
| 5 | 0:55–1:25 | Scroll back up and click **Compare battery age**. Click **Jump to the aged cutoff** and hold on the curves and the table for 4 s. Then click **End-of-life** in the mission bar so the search and what-ifs use aged cells. | "Now the important case: an aged battery on a hot day. End of life means 80 percent capacity and one and a half times the resistance. New cells at 40 degrees finish the mission. Aged cells hit the ceiling at 314 seconds, before 480 seconds and 100 watt-hours. At 25 degrees, our formal end-of-life check, the aged module still passes. Only the combination fails." |
| 6 | 1:25–1:57 | Click **Explore a what-if**, then **Reduce mission current**, and hold on the table for 4 s. Then click **Keep full mission current**. | "What would an engineer change? With aged cells, cutting current to 81 percent finishes the mission at 57 degrees. But that is a revised mission, and the drone team must decide whether 114 amps is enough. The new-cell setting of 95.6 percent doesn't work here: it stops at 318 seconds. Keeping full current and improving cooling has no supported solution. It would need coolant below ambient, at an unknown cost." |
| 7 | 1:57–2:07 | Click **Download result (JSON)**. Briefly show `battery_condition: eol` and the `age_comparison` block. | "Every result exports with its condition and definitions, so the deck and the code tell the same story." |
| 8 | 2:07–2:32 | Deck slide 7 (equal-budget AI). | "Where does AI help? We fitted the same model twice, each time with the same 21 simulations. Evenly spaced runs got 438 of 441 reference points right. Choosing each next run got all 441. The gain is near the decision line. The AI only chooses what to simulate; physics and fixed rules decide." |
| 9 | 2:32–2:50 | Deck slide 8 (uncertainty chart). | "Our biggest open assumption is how far the coolant runs above ambient. Widen just that range, and the share of simulated draws under the ceiling drops from 79 to 33 percent." |
| 10 | 2:50–3:00 | Deck slide 10, presenter full frame. | "So our next step is a cooling-loop test. Until then, the liquid-cooled module's real temperature error is unknown. Thank you." |

## Timing check

Spoken word counts per shot are computed from the table above.

| Shots | Seconds | Words |
|---|---|---|
| 1–2 | 18 | 37 |
| 3–4 | 37 | 74 |
| 5 | 30 | 64 |
| 6 | 32 | 70 |
| 7 | 10 | 18 |
| 8 | 25 | 53 |
| 9–10 | 28 | 51 |
| **Total** | **180** | **367** |

367 words in 180 s is about 122 words per minute. That leaves room for the pauses while the screen is read.

## Rules for the narration

- Say "new" or "aged" (end-of-life) every time a number depends on battery condition.
- Say "simulation" at least once in each segment that gives a temperature.
- Don't use "safe", "proved" or "certified". Don't call R-B "recommended" or "approved": it is the "closest design".
- Only Arthav uploads. Call the video "recorded" only after a real recording exists.
