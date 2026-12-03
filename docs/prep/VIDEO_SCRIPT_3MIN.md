# BESS-Twin: 3-minute video script and shot list (final release)

**Status: script only. No video has been recorded from this script yet.**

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
| 3 | 0:55–1:35 | In the mission bar click **End-of-life** and **First 480 s**. Open **Current range**; click **75 %**, **80 %**, **85 %**, holding each for 3 s. | "Now aged cells on the same hot day. At full current the hottest cell hits the ceiling at 314 seconds, before 480 seconds and 100 watt-hours. Look at current in the first 480 seconds. At 75 percent it misses the energy floor: 95 watt-hours. At 85 percent it misses the temperature limit. Only about 80 to 83 percent passes, in simulation. That is a revised mission, and the drone team must say whether 112 amps is enough." |
| 4 | 1:35–2:15 | Switch back to **Full run to cutoff** and **New**. Open **Smallest change**, click **Search**. Then open **Which assumption?**. | "Lock the original mission and search for the smallest component change. Nothing in the supported set qualifies; the tool shows the two nearest designs and their shortfall, and does not call them fixes. What would change the verdict? The coolant. The model assumes 5 degrees above ambient; at 3.63 degrees, new R-B would meet the target. For aged cells, no supported coolant temperature works." |
| 5 | 2:15–3:00 | Click **Rule evidence (checker)** in the decision card. The checker opens with the same scenario ID; show the R4 rule detail. Click **← Return to the Studio**, open **Cost boundary**, then **Decision record → Print / Save PDF**. | "The same scenario opens in the quick checker with the same ID. Here is the limiting rule: actual, threshold, margin, and the test that would confirm it. Back in the Studio, the module is 18,216 rupees; with its own cooling loop, 21,541. Then we print the one-page decision. Everything here is simulation. Our next step is to measure the coolant offset; until then, the liquid-cooled module's real temperature error is unknown. Thank you." |

## Timing check

Spoken word counts are computed from the table above (whitespace-separated words inside the quotes).

| Shot | Seconds | Words |
|---|---|---|
| 1 | 25 | 60 |
| 2 | 30 | 39 |
| 3 | 40 | 77 |
| 4 | 40 | 64 |
| 5 | 45 | 73 |
| **Total** | **180** | **313** |

313 words in 180 s is about 104 words per minute, which leaves pauses while the screen is read.

## If time runs short

Keep shot 1 (original verdict), shot 3 (one reproducible counterexample and the revised verdict) and the last sentence of shot 5. Drop shots 2 and 4 first.

## Rules for the narration

- Say "new" or "aged" (end-of-life) every time a number depends on battery condition.
- Say "simulation" at least once in each segment that gives a temperature.
- Don't use "safe", "proved" or "certified". Don't call R-B "recommended" or "approved": it is the "closest design".
- Only Arthav uploads. Call the video "recorded" only after a real recording exists.
