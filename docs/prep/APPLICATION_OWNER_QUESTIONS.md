# Questions for the application owner (drone / hybrid team)

**Status: not yet asked. Until a reply is recorded below, the mission stays tagged *team-defined* (DES) everywhere.**

Send these to whoever owns the aircraft's power requirement (team lead, propulsion lead or faculty adviser). Record the answer, the person's role, the date and the conditions it applies to. Keep "don't know" as an answer.

| # | Question | Why it matters | Answer | Role of person | Date | Conditions |
|---|---|---|---|---|---|---|
| 1 | What is the minimum burst current the aircraft needs, and for how long? | At 80 % current the module supplies 112 A burst. Whether 112 A can lift or manoeuvre the aircraft is not known to the battery model. | | | | |
| 2 | Does 480 s and 100 Wh represent a real sortie (take-off, cruise, landing, reserve)? | The 480 s / 100 Wh task window is a team-defined floor. | | | | |
| 3 | What duty cycle do you actually fly (burst length, period, base current)? | The model uses 140 A for 20 s every 300 s on 60 A. | | | | |
| 4 | Who owns the cooling loop: the battery module, or the vehicle (host)? | Decides whether the ₹3,325 pump and radiator count against the battery budget, and whether the host loop's cost and parasitic power are known. | | | | |
| 5 | Which budget boundary do you use: module only, or installed with cooling? | R7 checks the module only (₹19,000). An installed budget is a separate scenario. | | | | |
| 6 | What hottest-cell limit and margin do you accept? | The model uses a 60 °C ceiling with a 3 °C preferred margin (team-selected). | | | | |

**How to use an answer.** Enter the minimum burst current in Studio → Decide → Current range → "Minimum burst current the application needs". It is printed on the decision record and saved in the review JSON, with whether the candidate meets it. A battery that meets the owner's minimum still does not show that the aircraft can fly the mission: lift and control are outside this model.
