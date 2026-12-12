| | 2a 4S4P P28A | 2a 4S5P P28A | 2b 4S5P P28A | 2a 4S3P P42A | 2a 4S4P P42A | 2a 4S5P 30Q |
|---|---|---|---|---|---|---|
| 25 C: run time | 600 s | 748 s | 748 s | 619 s | 900 s | 820 s |
| Stopped by | undervoltage cutoff | capacity exhausted | capacity exhausted | undervoltage cutoff | undervoltage cutoff | capacity exhausted |
| Energy delivered | 147 Wh | 189 Wh | 189 Wh | 154 Wh | 222 Wh | 199 Wh |
| Hot cell, maximum | 46.0 C | 41.3 C | 40.9 C | 53.0 C | 43.8 C | 45.4 C |
| First above derate line | never | never | never | never | never | never |
| 40 C: run time | 600 s | 748 s | 748 s | 310 s | 902 s | 820 s |
| 40 C: energy | 149 Wh | 191 Wh | 191 Wh | 83 Wh | 226 Wh | 202 Wh |
| 40 C: stopped by | undervoltage cutoff | capacity exhausted | capacity exhausted | hot-cell limit | undervoltage cutoff | capacity exhausted |
| End of life, 25 C: run time | 476 s | 600 s | 600 s | 543 s | 726 s | 600 s |
| End of life: energy | 114 Wh | 145 Wh | 145 Wh | 125 Wh | 175 Wh | 141 Wh |
| End of life: hot cell | 52.0 C | 44.9 C | 44.1 C | 58.2 C | 49.1 C | 50.8 C |
| k at 40 C, below limit | 1.00 | 1.00 | 1.00 | 0.86 | 1.00 | 1.00 |
| k at 40 C, 3 K margin | 0.88 | 1.00 | 1.00 | 0.76 | 1.00 | 0.95 |
| Max constant current 25 C | 113 A | 139 A | 140 A | 89 A | 116 A | 117 A |
| Max constant current 40 C | 80 A | 98 A | 101 A | 63 A | 82 A | 83 A |
| P1 140 A: time / energy | 110 s / 57 Wh | 344 s / 173 Wh | 349 s / 175 Wh | 84 s / 42 Wh | 178 s / 94 Wh | 130 s / 67 Wh |
| Current factor (p95) | 1.162 | 1.177 | 1.177 | 1.140 | 1.162 | 1.180 |
| Charge 1C | 1.30 h | 1.30 h | 1.30 h | 1.30 h | 1.30 h | 1.30 h |
| 2C CC rise | 5.9 K | 5.9 K | 5.9 K | 6.9 K | 6.9 K | 6.5 K |
| Hot cell end of 1C CC at 40 C | 45.3 C | 45.3 C | 45.3 C | 45.6 C | 45.6 C | 45.5 C |
| Balance 5 % | 0.55 h | 0.69 h | 0.69 h | 0.63 h | 0.84 h | 0.75 h |
| Module mass | 1201 g | 1439 g | 1593 g | 1251 g | 1585 g | 1479 g |
| Module cost | ₹15,960 | ₹18,691 | ₹20,473 | ₹13,799 | ₹16,720 | ₹19,641 |
| Envelope | 84.4 x 84.4 x 93.2 mm | 104.5 x 84.4 x 93.2 mm | 104.5 x 84.4 x 94.1 mm | 96.8 x 73.6 x 98.2 mm | 96.8 x 96.8 x 98.2 mm | 103.5 x 83.6 x 93.0 mm |
| Volume | 0.66 L | 0.82 L | 0.83 L | 0.70 L | 0.92 L | 0.81 L |
| Wh/kg, Wh/L (nominal) | 132, 240 | 138, 242 | 125, 240 | 145, 259 | 153, 263 | 146, 268 |
| Ageing index | 2.30 | 1.97 | 1.94 | 2.96 | 2.23 | 2.27 |

Verdicts

| Check | 2a 4S4P P28A | 2a 4S5P P28A | 2b 4S5P P28A | 2a 4S3P P42A | 2a 4S4P P42A | 2a 4S5P 30Q |
|---|---|---|---|---|---|---|
| R3 / C1 | PASS | PASS | PASS | PASS | PASS | PASS |
| R4 / C1 | MARGINAL | PASS | PASS | FAIL | MARGINAL | MARGINAL |
| R5 | PASS | PASS | PASS | PASS | PASS | PASS |
| R11 | FAIL | PASS | PASS | PASS | PASS | PASS |
| C2 | WARN | PASS | PASS | FAIL | PASS | FAIL |
| C4 | WARN | WARN | WARN | WARN | WARN | WARN |
| C11 | PASS | PASS | PASS | PASS | PASS | PASS |
| C5 | PASS | PASS | PASS | FAIL | FAIL | PASS |
| C6 | PASS | PASS | PASS | PASS | PASS | PASS |
| C8 | PASS | PASS | PASS | PASS | PASS | PASS |
| R6 | PASS | PASS | FAIL | PASS | FAIL | PASS |
| R7 | PASS | PASS | FAIL | PASS | PASS | FAIL |
| R8 | PASS | PASS | PASS | PASS | PASS | PASS |
| R12 | PASS | PASS | PASS | PASS | PASS | PASS |
| C10 | FAIL | PASS | FAIL | FAIL | FAIL | FAIL |
| C9 | n/a | n/a | PASS | n/a | n/a | n/a |
| C12 | n/a | n/a | WARN | n/a | n/a | n/a |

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
 }
}
```
