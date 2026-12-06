# BESS-Twin: 3-minute video script and shot list (final release)

**Status: script only. No video has been recorded from this script yet.** Revised for the final release: shot 3 states the 85 % result against the preferred target and the ceiling separately; shot 4 starts by restoring 100 % current, new cells and the full run before the coolant crossing is shown. Both shots are replayed by `web/release_check/check_release.py` from a clean offline start and again after changing inputs.

**Format**
- MP4, 1080p, at most 3:00, under 50 MB.
- One continuous screen recording of the offline Studio (`bess_studio.html`) and Quick Checker (`bess_dashboard.html`), kept side by side in the same folder.
- The presenter appears in a small camera box at the bottom right throughout.

**Export**
- Use HandBrake "Fast 1080p30" at RF 24, or `ffmpeg -i in.mp4 -c:v libx264 -crf 26 -preset veryfast -c:a aac -b:a 96k out.mp4`.
- Check that the file is under 50 MB.

**Before recording**
- Set the Studio to 110 % browser zoom, full screen, with the network off (this shows it runs offline).
- Clear the downloads folder. Rehearse once with a timer.

## Shot list (one continuous walkthrough)

| # | Time | Screen action | Spoken text |
|---|---|---|---|
| 1 | 0:00–0:25 | Open `bess_studio.html`. Point at **0 of 640**, then the decision card beside the 3D R-B module. | "Hi, we're team BESS TWIN from NIT Raipur. The question: would you approve this drone module on a 40 degree day? Of 640 simulated designs, seven fit the nineteen thousand rupee budget without a hard failure. Zero keep the 3 degree headroom we asked for. R-B comes closest, 1.19 degrees short. So we study R-B; we do not approve it." |
| 2 | 0:25–0:55 | Click **Decide → Break my design**. Read the question, pick "It would change my approval", click **Switch the busbar and reveal**. Hold on the table for 3 s. | "Would you pay 1,068 rupees more for about one degree of simulated headroom? We switch only the busbar, from R-C to R-B. The peak falls by 1.06 degrees, but no requirement changes status. The money buys margin, not approval." |
| 3 | 0:55–1:35 | In the mission bar click **End-of-life** and **First 480 s**. Open **Current range**; click **75 %**, **80 %**, **85 %**, holding each for 3 s. | "Now aged cells, same hot day, in simulation. At full current the hottest cell hits the 60 degree ceiling at 314.75 seconds, short of the mission. Over 480 seconds, 75 percent misses the energy floor. 85 percent peaks at 57.47 degrees: above our preferred 57, below the 60 ceiling. Only about 80 to 83 percent passes. That is a revised mission; the drone team must say whether 112 amps is enough." |
| 4 | 1:35–2:15 | **Click 100 % (original current) → New → Full run to cutoff.** Pause 1 s and confirm the card reads "new cells", "full run to cutoff" and scenario **S2-f0ccd769**. Open **Smallest change**, click **Search**. Then open **Which assumption?** and wait for **3.63 °C**. | "Back to full current, new cells, full run. The smallest-change search finds nothing that qualifies; it shows the two nearest designs and their shortfall, not fixes. What would change the verdict? The coolant, assumed 5 degrees above ambient. New R-B crosses at 3.63 degrees over the full run, 4.19 over the first 480 seconds. Aged cells at full current: no solution in the supported range." |
| 5 | 2:15–3:00 | Click **Rule evidence (checker)** in the decision card. The checker opens with the same scenario ID; show the R4 rule detail. Click **← Return to the Studio**, open **Cost boundary**, then **Decision record → Print / Save PDF**. | "The same scenario opens in the quick checker with the same ID. Here is the limiting rule: actual, threshold, margin, and the test that would confirm it. Back in the Studio, the module is 18,216 rupees; with its own cooling loop, 21,541. Then we print the one-page decision. Everything here is simulation. Our next step is to measure the coolant offset; until then, the liquid-cooled module's real temperature error is unknown. Thank you." |

## Timing check

Spoken word counts are computed from the table above (whitespace-separated words inside the quotes).

| Shot | Seconds | Words |
|---|---|---|
| 1 | 25 | 60 |
| 2 | 30 | 39 |
| 3 | 40 | 71 |
| 4 | 40 | 65 |
| 5 | 45 | 73 |
| **Total** | **180** | **308** |

308 words in 180 s is about 103 words per minute, which leaves pauses while the screen is read.

## If time runs short

Keep shot 1 (original verdict), shot 3 (one reproducible counterexample and the revised verdict) and the last sentence of shot 5. Drop shots 2 and 4 first.

## Rules for the narration

- Say "new" or "aged" (end-of-life) every time a number depends on battery condition.
- Say "simulation" at least once in each segment that gives a temperature.
- Don't use "safe", "proved" or "certified". Don't call R-B "recommended" or "approved": it is the "closest design".
- Only Arthav uploads. Call the video "recorded" only after a real recording exists.
