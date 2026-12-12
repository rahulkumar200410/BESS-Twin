| | 2a 4S4P (v2 pick) | R-A 4S5P | R-B 4S5P low-loss | R-C 4S5P Ni low-loss |
|---|---|---|---|---|
| 25 C: run time | 600 s | 748 s | 748 s | 748 s |
| Stopped by | undervoltage cutoff | capacity exhausted | capacity exhausted | capacity exhausted |
| Energy delivered | 147 Wh | 189 Wh | 189 Wh | 187 Wh |
| Hot cell, maximum | 46.0 C | 41.3 C | 41.3 C | 42.4 C |
| First above derate line | never | never | never | never |
| 40 C: run time | 600 s | 748 s | 748 s | 748 s |
| 40 C: energy | 149 Wh | 191 Wh | 191 Wh | 189 Wh |
| 40 C: stopped by | undervoltage cutoff | capacity exhausted | capacity exhausted | capacity exhausted |
| End of life, 25 C: run time | 476 s | 600 s | 600 s | 600 s |
| End of life: energy | 114 Wh | 145 Wh | 145 Wh | 144 Wh |
| End of life: hot cell | 52.0 C | 44.9 C | 44.9 C | 45.9 C |
| k at 40 C, below limit | 1.00 | 1.00 | 1.00 | 1.00 |
| k at 40 C, 3 K margin | 0.88 | 1.00 | 1.00 | 1.00 |
| Max constant current 25 C | 113 A | 139 A | 139 A | 133 A |
| Max constant current 40 C | 80 A | 98 A | 98 A | 93 A |
| P1 140 A: time / energy | 110 s / 57 Wh | 344 s / 173 Wh | 344 s / 173 Wh | 236 s / 121 Wh |
| Current factor (p95) | 1.162 | 1.177 | 1.177 | 1.162 |
| Charge 1C | 1.30 h | 1.30 h | 1.30 h | 1.30 h |
| 2C CC rise | 5.9 K | 5.9 K | 5.9 K | 6.0 K |
| Hot cell end of 1C CC at 40 C | 45.3 C | 45.3 C | 45.3 C | 45.3 C |
| Balance 5 % | 0.55 h | 0.69 h | 9.20 h | 9.20 h |
| Module mass | 1201 g | 1439 g | 1434 g | 1403 g |
| Module cost | ₹15,960 | ₹18,691 | ₹18,216 | ₹17,148 |
| Envelope | 84.4 x 84.4 x 93.2 mm | 104.5 x 84.4 x 93.2 mm | 104.5 x 84.4 x 93.2 mm | 104.5 x 84.4 x 93.2 mm |
| Volume | 0.66 L | 0.82 L | 0.82 L | 0.82 L |
| Wh/kg, Wh/L (nominal) | 132, 240 | 138, 242 | 139, 242 | 142, 242 |
| Ageing index | 2.30 | 1.97 | 1.97 | 2.06 |

Verdicts

| Check | 2a 4S4P (v2 pick) | R-A 4S5P | R-B 4S5P low-loss | R-C 4S5P Ni low-loss |
|---|---|---|---|---|
| R3 / C1 | PASS | PASS | PASS | PASS |
| R4 / C1 | MARGINAL | PASS | PASS | PASS |
| R5 | PASS | PASS | PASS | PASS |
| R11 | FAIL | PASS | PASS | PASS |
| C2 | WARN | PASS | PASS | PASS |
| C4 | WARN | WARN | PASS | PASS |
| C11 | PASS | PASS | PASS | PASS |
| C5 | PASS | PASS | PASS | PASS |
| C6 | PASS | PASS | PASS | PASS |
| C8 | PASS | PASS | PASS | PASS |
| R6 | PASS | PASS | PASS | PASS |
| R7 | PASS | PASS | PASS | PASS |
| R8 | PASS | PASS | PASS | PASS |
| R12 | PASS | PASS | PASS | PASS |
| C10 | FAIL | PASS | PASS | PASS |

```
{
 "sensor_fault_detect_s": 109.0,
 "verify": {
  "thermal_vs_closed_form": {
   "model": 37.84068203322537,
   "exact": 37.84018402133723,
   "err_K": 0.0004980118881405815
  },
  "dt_convergence_2a": {
   "Wh_025": 147.12971613988398,
   "Wh_005": 147.12073403321588,
   "Thot_025": 46.01186296200359,
   "Thot_005": 46.004032046653904
  },
  "energy_balance_2a": {
   "Eoc_minus_delivered_Wh": 14.94703749029307,
   "heat_Wh": 14.917260735873471,
   "residual_Wh": 0.029776754419598817
  },
  "repeatable": true,
  "scaling_4s8p_vs_4s4p": {
   "Wh_4s4p": 147.12971613988398,
   "Wh_4s8p": 311.6752205676141,
   "Thot_4s4p": 46.01186296200359,
   "Thot_4s8p": 34.767285552013774,
   "ok": true
  }
 },
 "sensitivity": {
  "design": "R-B 4S5P low-loss",
  "sink_offset": [
   {
    "offset_K": 0.0,
    "t40": 748.25,
    "Wh40": 190.4979220256352,
    "reason": "capacity exhausted",
    "k3": 1.0
   },
   {
    "offset_K": 2.0,
    "t40": 748.25,
    "Wh40": 190.71485504549386,
    "reason": "capacity exhausted",
    "k3": 1.0
   },
   {
    "offset_K": 3.0,
    "t40": 748.25,
    "Wh40": 190.82161184810764,
    "reason": "capacity exhausted",
    "k3": 1.0
   },
   {
    "offset_K": 5.0,
    "t40": 748.25,
    "Wh40": 191.03176179284816,
    "reason": "capacity exhausted",
    "k3": 1.0
   },
   {
    "offset_K": 8.0,
    "t40": 748.25,
    "Wh40": 191.33874221433763,
    "reason": "capacity exhausted",
    "k3": 0.9726318359375
   }
  ],
  "current_factor": [
   {
    "f": 1.0,
    "Thot25": 38.17070621088722,
    "k3": 1.0
   },
   {
    "f": 1.1,
    "Thot25": 39.886554515173536,
    "k3": 1.0
   },
   {
    "f": 1.15,
    "Thot25": 40.80575896389834,
    "k3": 1.0
   },
   {
    "f": 1.2,
    "Thot25": 41.76581694367759,
    "k3": 1.0
   }
  ]
 }
}
```
