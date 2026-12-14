# BESS-Twin user research kit: 5 interviews, 5 timed sessions, one afternoon each

Use this to replace the hypotheses in section 10 of the design document with evidence. **Record only what people actually say and do.** If you have run fewer sessions than planned, report the real number.

## Who to talk to

| Group | Where to find them | Target |
|---|---|---|
| Student EV, drone or eBAJA team members who designed or chose a battery pack | your college SAE or drone club, eBAJA or Formula Bharat teams | 5–8 |
| Early-stage battery, drone or EV start-up engineers | LinkedIn, incubators, start-up battery meetups | 3–5 |
| Faculty teaching EV or battery courses | your department | 2 |

## Part 1: problem interview, 20 minutes (do not show the tool yet)

1. Tell me about the last time you chose a cell, a cooling method or a pack layout. What did you have to decide?
2. Which tools did you use? (spreadsheet, MATLAB, datasheets, vendor calculator, nothing) How many separate files?
3. What went wrong, or what did you find out too late? (overheating, sag, weight, cost, BMS trips)
4. How long did the decision take, from first idea to a design you trusted?
5. Did you ever build something that you later had to change? What did that cost in money and days?
6. How do you show a reviewer or a judge why you chose your design?
7. If a tool could do one thing for you here, what should it be?

Write down exact quotes. Count how many people describe the "separate spreadsheets, found out too late" problem without being prompted. **Decision rule: continue if at least 6 of 10 describe it.**

## Part 2: usability, 15 minutes, timed

Open the Studio (`rahulkumar200410.github.io/BESS-Twin/`, or `bess_studio.html` offline) on a laptop. Say only: "This checks a battery module design. Please think aloud." Hand over these tasks one at a time and time each. Do not help.

| # | Task | Success when | Time |
|---|---|---|---|
| 0 | Look at the first screen for 30 seconds. In one sentence, what does this tool tell you? | they say how many designs meet the 40 °C target (zero) and that R-B is closest | |
| 1 | Rotate the 3D module and find the part whose assumption decides the hot-day result. | they select the cold plate and read the coolant assumption | |
| 2 | What happens to R-B when its cells are old, on a 40 °C day? | they open Compare battery age and read the cutoff at about 315 s | |
| 3 | With end-of-life cells, which mission currents work in the first 480 s, and why does too little current fail? | they open Decide → Current range and read about 79.5–83.3 %, naming the energy floor (low side) and the thermal limit (high side) | |
| 4 | Would you pay ₹1,068 more to go from R-C to R-B? | they use Break my design and say the verdict does not change | |
| 5 | Show the limiting rule for this scenario in the quick checker, then come back. | they open Rule evidence (checker), read the R4 detail and return with the same scenario ID | |
| 6 | Give a teammate a record of the decision. | they print the decision sheet or download the review JSON | |

**Decision rule: continue if the median user finishes task 2 in under 5 minutes without help.**

Afterwards, ask: "What confused you? What would make you use this on your next project?"

## Part 2b: the approval decision, 10 minutes (Round 2 usability exercise, three participants)

**Status: planned for the next sessions (the 11 Dec user test with 2 testers is reported in `DESIRABILITY.md`). The table below stays blank until then.** Do not fill it from memory or estimates.

Participants: three people who did not build the tool, for example one eBAJA member, one drone-team member and one lab reviewer. Open `bess_studio.html` offline. Say only this, then start the timer and do not help:

> "You have ₹19,000, a 40 °C day and a required 3 °C margin. Would you approve the original mission? Show the result that supports your decision."

Correct decision without help (bench-calibrated engine): **approve R-B for building against the cooling spec (IR-1 / IR-2, acceptance tests AT-1 / AT-2), not for flight.** Seven of 640 designs meet every target; R-B keeps 5.19 °C (54.81 °C simulated, new cells), but with end-of-life cells at 40 °C it is MARGINAL (57.83 °C, provisional) and needs about 97 % current to keep 3 °C, and the cooling loop is unmeasured. Accept "yes, R-B, pending the loop test" or "yes for new cells, with an aged-cell derate", if they point to the finder result and the aged case.

| Participant (role) | Correct decision without help? (yes / no) | Time to decision (min:s) | Misunderstanding observed | Improvement suggested |
|---|---|---|---|---|
| P1 () | | | | |
| P2 () | | | | |
| P3 () | | | | |

Follow-up question, asked after the task: **"What engineering decision would you still need help making?"**

| Participant | Answer to the follow-up (their words) |
|---|---|
| P1 | |
| P2 | |
| P3 | |

After the sessions, list what changed in the interface because of them. Until then, every slide and document calls this activity *planned*.

## Part 2c: unassisted verdict with evidence and one uncertainty, 8 minutes (final release)

**Status: planned for the next sessions (the 11 Dec user test is reported in `DESIRABILITY.md`). The table stays blank until then.**

Open `bess_studio.html` offline. Say only: *"Give me your verdict on R-B for the drone mission on a 40 °C day, the evidence on screen that supports it, and one uncertainty that could change it."* Do not help. Score each item yes/no.

| Participant (role) | Verdict correct? (not approved as specified) | Evidence cited (screen) | Uncertainty named (e.g. coolant offset, aircraft current need) | Cost-boundary confusion? (module vs installed) | Time (min:s) |
|---|---|---|---|---|---|
| P1 () | | | | | |
| P2 () | | | | | |
| P3 () | | | | | |

Keep task order logged; if a participant also did Part 2b, record which came first. Report counts only (three people); no percentages.

## Part 3: willingness to pay, 5 minutes (Van Westendorp)

Describe a paid tier: cell and part library backed by datasheets, PDF design-review export, saved team projects, and calibration from your own bench data. Then ask, for a student team's licence per year and for a start-up seat per year:

1. At what price would it be so cheap that you would doubt the quality?
2. At what price would it be a bargain?
3. At what price would it start to feel expensive, but you would still consider it?
4. At what price would it be too expensive to consider?

Plot the four cumulative curves. The acceptable range lies between the crossing points. **Decision rule: proceed with a paid tier only if the range overlaps the hypothesis in section 10.4.**

## Results log (fill in, do not estimate)

| # | Date | Group | Problem described unprompted? | Task 0 / 1 / 2 / 3 / 4 / 5 time (min) | Help needed | Too cheap / bargain / expensive / too expensive (₹) | Best quote |
|---|---|---|---|---|---|---|---|
| 1 | | | | | | | |
| 2 | | | | | | | |
| 3 | | | | | | | |
| 4 | | | | | | | |
| 5 | | | | | | | |

Summarise the results in two lines: "N of M described the problem unprompted. The median time to a passing design was X minutes."
