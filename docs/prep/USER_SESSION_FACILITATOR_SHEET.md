# User sessions: facilitator sheet and observation table

**Status: materials ready. No session has been run. Every result cell below stays blank until a real session happens.**

Reuses Parts 2b and 2c of `docs/prep/FINAL_WEEK_TEST_KIT.md` and `INTERVIEW_KIT.md`. The team runs the sessions; the tool's authors do not answer questions during a task.

## Who (3 people who did not build the tool)

| ID | Role (aim for one of each) | Recruited by | Date | Consent to anonymised notes |
|---|---|---|---|---|
| P1 | drone / EV student-team member | | | |
| P2 | student designer (any branch) | | | |
| P3 | lab staff or faculty reviewer | | | |

Record the role only. No names in the table, the notes or the slides.

## Setup (5 min, before the participant arrives)

1. Laptop offline. Open `bess_studio.html` and `docs/prep/NOMINAL_SIZING_SHEET.md` (printed or in a second window, hidden until needed).
2. Load `docs/prep/sessions/session_task1_nominal.json` (Decide → Decision record → Load a scenario or review). Check that the card shows **S2-f0ccd769**.
3. Start a stopwatch per task. Screen recording only with consent.

## Script (say exactly this; do not hint)

**Task 1, decision (max 8 min).** "You have ₹19,000, a 40 °C day and want 3 °C preferred headroom. Would you buy this module for the original mission? Show me what supports your decision and tell me what you still need to know."

**Task 2, transfer (max 6 min).** Alternate between participants:
- P1, P3: load `session_task2_transfer_aged.json`. "Same question, but the cells are at end of life."
- P2: load `session_task2_transfer_installed.json`. "Same question, but you must also pay for a dedicated cooling loop."

**Comparison (optional, max 5 min each, alternate order).** Same Task 1 question with only `NOMINAL_SIZING_SHEET.md`. P1 and P3 do the sizing sheet first, P2 does it second. Keep the time limit identical.

**Close (2 min).** "Who should pay for the cooling loop in your setting?" · "What one piece of information would change your purchase decision?" · "Where did the screen mislead you or slow you down?"

## What counts as a correct Task 1 answer

Not as specified: the closest design misses the 3 °C preferred headroom (simulation), and no searched design meets every target. Credit the answer only if the participant also names supporting evidence on screen. "Buy it" is recorded as given, not corrected during the session.

## Observation table (one row per participant per task)

| Participant | Role | Task | Tool (Studio / sizing sheet) | Order | Unaided decision | Time (s) | Evidence clicked or named | Misunderstanding observed | One improvement suggested | Who pays for cooling (answer) | What would change the purchase |
|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | | 1 | | | | | | | | | |
| P1 | | 2 | | | | | | | | | |
| P2 | | 1 | | | | | | | | | |
| P2 | | 2 | | | | | | | | | |
| P3 | | 1 | | | | | | | | | |
| P3 | | 2 | | | | | | | | | |

## Reporting rules

- Report raw counts with the denominator ("2 of 3 participants …"). With three people, no percentages and no population claims.
- Quote at most one short anonymised remark per participant.
- Make **one** interface change that answers an observed confusion, write down which observation caused it, and retest it with the next participant or a fourth person. Record the retest result here.

| Observed confusion (participant, task) | Change made (file, commit) | Retest (who, result) |
|---|---|---|
| | | |

Until the table is filled from real sessions, slides and the report say "user sessions: pending".
