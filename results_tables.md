| | Baseline | Option 1 | Option 2 | Option 2b | Ablation 2a |
|---|---|---|---|---|---|
| 25 C: run time | 255 s | 312 s | 600 s | 600 s | 600 s |
| Stopped by | hot-cell limit | hot-cell limit | undervoltage cutoff | undervoltage cutoff | undervoltage cutoff |
| Energy delivered | 67 Wh | 83 Wh | 147 Wh | 147 Wh | 147 Wh |
| Hot cell, maximum | 60.0 C | 60.1 C | 41.9 C | 45.1 C | 46.0 C |
| First above derate line | 200 s | 295 s | never | never | never |
| 40 C: run time | 123 s | 160 s | 600 s | 600 s | 600 s |
| 40 C: energy | 36 Wh | 46 Wh | 149 Wh | 149 Wh | 149 Wh |
| 40 C: stopped by | hot-cell limit | hot-cell limit | undervoltage cutoff | undervoltage cutoff | undervoltage cutoff |
| End of life, 25 C: run time | 164 s | 248 s | 475 s | 476 s | 476 s |
| End of life: energy | 44 Wh | 63 Wh | 113 Wh | 114 Wh | 114 Wh |
| End of life: hot cell | 60.0 C | 60.0 C | 45.1 C | 50.8 C | 52.0 C |
| k at 40 C, below limit | 0.32 | 0.37 | 1.00 | 1.00 | 1.00 |
| k at 40 C, 3 K margin | 0.28 | 0.32 | 0.90 | 1.00 | 0.88 |
| Max constant current 25 C | 34 A | 55 A | 120 A | 132 A | 113 A |
| Max constant current 40 C | 23 A | 26 A | 80 A | 82 A | 80 A |
| P1 140 A: time / energy | 63 s / 33 Wh | 68 s / 35 Wh | 201 s / 100 Wh | 234 s / 116 Wh | 110 s / 57 Wh |
| Current factor (p95) | 1.150 | 1.150 | 1.162 | 1.162 | 1.162 |
| Charge 1C | 1.30 h | 1.30 h | 1.30 h | 1.30 h | 1.30 h |
| 2C CC rise | 12.5 K | 10.5 K | 5.9 K | 5.9 K | 5.9 K |
| Hot cell end of 1C CC at 40 C | 46.7 C | 45.9 C | 45.3 C | 45.3 C | 45.3 C |
| Balance 5 % | 7.36 h | 7.36 h | 0.55 h | 0.55 h | 0.55 h |
| Module mass | 961 g | 1161 g | 1324 g | 1324 g | 1201 g |
| Module cost | ₹10,545 | ₹11,495 | ₹17,385 | ₹17,385 | ₹15,960 |
| Envelope | 83.4 x 83.4 x 85.2 mm | 116.3 x 83.4 x 85.2 mm | 84.4 x 84.4 x 94.1 mm | 84.4 x 84.4 x 94.1 mm | 84.4 x 84.4 x 93.2 mm |
| Volume | 0.59 L | 0.83 L | 0.67 L | 0.67 L | 0.66 L |
| Wh/kg, Wh/L (nominal) | 165, 268 | 137, 192 | 120, 237 | 120, 237 | 132, 240 |
| Ageing index | 3.23* | 3.04* | 2.05 | 2.25 | 2.30 |

Verdicts

| Check | Baseline | Option 1 | Option 2 | Option 2b | Ablation 2a |
|---|---|---|---|---|---|
| R3 / C1 | FAIL | FAIL | PASS | PASS | PASS |
| R4 / C1 | FAIL | FAIL | MARGINAL | PASS | MARGINAL |
| R5 | FAIL | FAIL | PASS | PASS | PASS |
| R11 | FAIL | FAIL | FAIL | FAIL | FAIL |
| C2 | WARN | WARN | WARN | WARN | WARN |
| C4 | WARN | WARN | WARN | WARN | WARN |
| C11 | PASS | PASS | PASS | PASS | PASS |
| C5 | PASS | PASS | PASS | PASS | PASS |
| C6 | PASS | PASS | PASS | PASS | PASS |
| C8 | PASS | PASS | PASS | PASS | PASS |
| R6 | PASS | PASS | PASS | PASS | PASS |
| R7 | PASS | PASS | PASS | PASS | PASS |
| R8 | PASS | PASS | PASS | PASS | PASS |
| R12 | PASS | PASS | PASS | PASS | PASS |
| C10 | FAIL | FAIL | FAIL | FAIL | FAIL |
| C9 | n/a | FAIL | FAIL | PASS | n/a |
| C12 | n/a | n/a | WARN | WARN | n/a |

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
  "design": "Ablation 2a",
  "sink_offset": [
   {
    "offset_K": 0.0,
    "t40": 600.0,
    "Wh40": 148.55920508509735,
    "reason": "undervoltage cutoff",
    "k3": 1.0
   },
   {
    "offset_K": 2.0,
    "t40": 600.0,
    "Wh40": 148.74513478707553,
    "reason": "undervoltage cutoff",
    "k3": 1.0
   },
   {
    "offset_K": 3.0,
    "t40": 600.0,
    "Wh40": 148.83671672145064,
    "reason": "undervoltage cutoff",
    "k3": 0.99095458984375
   },
   {
    "offset_K": 5.0,
    "t40": 600.0,
    "Wh40": 149.01715631059633,
    "reason": "undervoltage cutoff",
    "k3": 0.8835693359375
   },
   {
    "offset_K": 8.0,
    "t40": 315.0,
    "Wh40": 86.63378180858335,
    "reason": "hot-cell limit",
    "k3": 0.7877807617187498
   }
  ],
  "current_factor": [
   {
    "f": 1.0,
    "Thot25": 41.85858378768696,
    "k3": 1.0
   },
   {
    "f": 1.1,
    "Thot25": 44.348886383101224,
    "k3": 0.9798217773437501
   },
   {
    "f": 1.15,
    "Thot25": 45.682977059216,
    "k3": 0.8909912109375
   },
   {
    "f": 1.2,
    "Thot25": 47.07636065426922,
    "k3": 0.86060791015625
   }
  ]
 }
}
```
