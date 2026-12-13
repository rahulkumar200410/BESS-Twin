# Who needs BESS-Twin, and how do we know? (12 Dec 2026)

Desirability asks whether real people have the problem badly enough to use a tool for it. This page collects the public evidence for each user group on deck slide 11 (sources linked, read on 12 Dec 2026), then our own user-test results. Public evidence shows the pain exists; only our own tests show that BESS-Twin relieves it.

## 1. Student EV and drone teams

| Evidence | Source |
|---|---|
| eBAJA SAEINDIA 2025: of 77 teams at the venue, 51 cleared technical inspection, so 26 (34 %) did not | [Telangana Today](https://telanganatoday.com/ebaja-saeindia-2025-concludes-in-hyderabad-witnesses-record-participation-in-ev-innovations) |
| Formula Bharat 2024: on day 5, none of the electric teams had passed technical inspection for the endurance event; accumulator inspection is a separate gate | [SVPCET team report](https://www.stvincentngp.edu.in/events/view/608) (deck ref 27) |
| BAJA SAEINDIA asks teams to show sound engineering: DFMEA, simulations, documentation | [BAJA SAEINDIA 2025 rules, study notes](https://knowt.com/note/8e6127f0-a7bc-44ac-9edc-28ca63bfd01c/BAJA-SAEINDIA-2025--Technical-Requireme) |
| Wisconsin Racing's FSAE pack hit the 60 °C limit at 80 kW; the car was cut to 20 kW | [UW–Madison](https://seniordesign.me.wisc.edu/2023/03/07/formula-e) (deck ref 33) |

**What BESS-Twin offers:** the checks an inspector applies (temperature limit, current per cell, energy, documented assumptions) run before cells are bought, with a requirement → evidence trace a team can show at inspection.

## 2. Drone operators and drone / EV start-ups

| Evidence | Source |
|---|---|
| Where summers regularly pass 45 °C (Telangana, Gujarat), drone battery life drops significantly and frequent replacements raise operating costs for agri-drone start-ups | [YourStory, Aug 2025](https://yourstory.com/2025/08/ev-batteries-for-drones-unlocking-possibilities-logistics-agriculture) (deck ref 40) |
| Indian drone makers import most cells and packs; imported packs are not designed for Indian heat | [YourStory, Jul 2026](https://yourstory.com/2026/07/dreamfly-innovations-drone-batteries-india) (ref 35) |
| The 2022 e-scooter fire investigation pointed at unsafe cells and faulty pack design | [Down To Earth on the CFEEA findings](https://www.downtoearth.org.in/news/renewable-energy/trial-by-fire-a-wake-up-call-for-india-s-electric-vehicle-strategy-83333) (ref 1: DRDO report) |
| Parliament data: 26 EV fire incidents in three years | [Outlook Business](https://www.outlookbusiness.com/planet/business-of-sustainability/indias-lithium-ion-boom-has-a-fire-problem-heres-how-to-fix-it) |

**What BESS-Twin offers:** a 40 °C (and 17-city) check of a pack design, with ageing, before a batch is built.

## 3. Faculty, labs and training

| Evidence | Source |
|---|---|
| India's EV skill gaps include BMS design and validation, testing, and thermal-management engineering | [ASDC](https://www.asdc.org.in/blogs/ev-revolution-in-india-skill-gaps-and-opportunities-in-battery-manufacturing) (deck ref 41) |
| Mid-level hiring is moving towards BMS engineers; salary premiums of 30–40 % reflect an acute shortage | [Energetica India (Adecco), Sep 2026](https://www.energetica-india.net/news/adecco-india-says-indias-battery-industry-could-generate-up-to-2-million-jobs-by-2030) |

**What BESS-Twin offers:** a free browser lab where a student can change one part and see energy, temperature, cost and safety move together.

## 4. Our own users

### User test, 11 December 2026 (in person, printed form v2, pre-bench site)

Scanned forms: `docs/usertest/BESS-Twin_user_test_forms_11Dec2026.pdf`. Observer: Rahul Kumar Sao (team only watched, no help). Both testers ticked "My name and designation may be mentioned". Raw counts only; two testers are too few for percentages or medians.

| Tester | Role | Tasks done (of 7) | Help needed | Time | Verdict named (task 1) | Ratings Q1–Q5 |
|---|---|---|---|---|---|---|
| Dr. D. Suresh | Assistant Professor, Electrical Engineering (power electronics and drives) | 7 | none | 17.5 min | 1.5 min | 5, 4, 4, 5, 4 |
| Suryansh Nayak | 1st-year Civil, eBAJA Motorsports, NIT Raipur (non-specialist) | 7 | none | 17 min | 2 min | 5, 5, 4, 5, 4 |

Rating questions (1 = strongly disagree, 5 = strongly agree): Q1 understood what the tool does within a minute; Q2 verdict and reasons were clear; Q3 would trust it for an early design check; Q4 shows what is assumed and what is not measured; Q5 would use or recommend it.

Where they got stuck: "headroom" was a new term (student, task 2); the Decide sub-tab took a moment to find (student, task 3); heat colours in the 3D Lab were confusing (professor, task 6).

Their comments, as written:

- Most confusing: ASM / EST tags and words like "headroom" were not clear (professor); only a few terms like headroom were new, the verdict was clear (student).
- Change first: add a simple "start here" flow, product → verdict → fix (professor); AI hover help for terms (student).
- Too strong or missing: "the hottest-cell temperature is a single estimate" (professor); nothing major, a "start here" tip (student).

What we changed (12 Dec 2026, Studio and 3D Lab):

1. A "Start here" strip at the top of the Studio: pick the product, read the verdict, then Decide or Stress tests.
2. Hover help on "headroom", "MARGINAL", "Required headroom" and every DS / CALC / calibrated / ASM / DES tag.
3. The 3D Lab legend now says what the heat colours mean and always shows its note.
4. The professor's point about a single hottest-cell estimate is answered by the per-cell thermal network (deck A5, `cellNetwork` in `web/engine.js`), which gives each of the 20 cells its own temperature.

Version note: form v2 was written before the bench calibration (12 Dec). Tasks 2 and 3 ask why R-B misses the target and what makes it pass; on the pre-bench site both testers used, R-B was MARGINAL, so their answers count as correct for that version. On the calibrated site R-B passes with new cells.

Limits: two testers, neither from a battery or drone team.

**Demand, in one line (deck slides 11 and 20):** User test, 11 Dec (2 external testers): both would use it (4/5); verdict found unaided in 1.5–2 min.

### Informal walkthroughs (December 2026)

Informal walkthroughs, Dec 2026: 13 more eBAJA team members, professors, faculty and batchmates tried the live site and said they would use it (verbal, not recorded). No forms or names were collected, so these are not counted as test results.

### What this means for the business (deck slide 11)

- **Unit economics.** Near-zero cost to serve (one offline HTML file, no server); calibration service ₹25k per cell type, 78.4 % margin before labour and equipment.
- **Go-to-market.** First pilot: NIT Raipur eBAJA team (W7) → 90 eBAJA teams via SAEINDIA → paid Team / Start-up tiers.
- **Tata fit.** Pre-hardware front end: the design record we check can feed a Battery Aadhaar / predictive-BMS system such as Tata Elxsi MOBIUS+ [24]; partner or licensing path.
- Prices and adoption are hypotheses; a Van Westendorp price test comes next.

### Remote test

`docs/usertest.html` (4 tasks in the live Studio, about 10 minutes, no login). Report counts, never percentages.

| Tester | Role | Task 1 (new, 40 °C) | Task 2 (aged, 40 °C) | Task 3 (assumption) | Task 4 (decision) | Help needed | Time | Useful (1–5) | Would use |
|---|---|---|---|---|---|---|---|---|---|
| 1 | | | | | | | | | |
| 2 | | | | | | | | | |
| 3 | | | | | | | | | |

Correct answers: Task 1 "meets every target"; Task 2 "MARGINAL"; Task 3 "coolant offset"; Task 4 "build, test the cooling loop first".
