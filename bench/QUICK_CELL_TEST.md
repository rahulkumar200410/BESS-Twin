# Quick cell test: one P28A cell, 5 A, about one hour

The smallest real measurement that checks the model. One cell, 5 A, room temperature. It tests three values the hot-day result depends on: the cell's DC resistance (data sheet), its heat capacity (our assumption) and the polarisation resistance (our assumption).

**Do this only with a faculty member or lab in charge present.** Everything below stays at 5 A on one cell (the P28A is rated for 35 A continuous), far inside its limits.

## 1. Safety (read aloud before starting)

- One undamaged cell (no dents, no torn sleeve), charged on a proper CC-CV Li-ion charger.
- Metal tray with sand under the cell. ABC dry-powder extinguisher within reach. Never leave the test unattended.
- 10 A fuse in series with the cell. Thick wires or welded nickel tabs (a spring holder adds resistance and heats up).
- **Stop at once** if the cell reaches **60 °C**, the voltage falls below **2.5 V**, or you see swelling, hissing or smoke. Disconnect the load first.
- Never short the cell. Never put it in an oven.

## 2. Kit

| Item | Notes |
|---|---|
| 1 × Molicel P28A, fully charged | |
| 5 A load | electronic load in CC mode, **or** a 0.68 Ω, 50 W power resistor (about 5 A at 3.6 V) with a switch |
| Multimeter for voltage (and the load's display, or a clamp meter, for current) | |
| Thermocouple or 10 kΩ NTC, taped to the middle of the cell can with kapton tape | a second sensor 10 cm away for air temperature |
| Phone timer, or the repo's logger (`bench/logger/`) | |

## 3. Procedure

1. Let the charged cell rest 1 hour at room temperature. Write down the cell and air temperature and the open-circuit voltage.
2. Start the timer and switch on 5 A. **Within the first 2 seconds**, read the voltage under load.
3. Keep 5 A for **10 minutes (600 s)**. Write down the cell temperature, air temperature, voltage and current at the times below.
4. Switch the load off at 600 s. Keep logging for another 10 minutes while the cell cools.

## 4. Data sheet (fill in by hand, then type into `T2_heating.csv`)

Room / air temperature at start: ........ °C · Open-circuit voltage at start: ........ V · Date and people present: ................................

| Time (s) | Current (A) | Voltage (V) | Cell temp (°C) | Air temp (°C) |
|---|---|---|---|---|
| 0 (just before load) | 0 | | | |
| 2 | | | | |
| 60 | | | | |
| 120 | | | | |
| 300 | | | | |
| 600 (switch off) | | | | |
| 900 | 0 | | | |
| 1200 | 0 | | | |

## 5. What the model predicts (written before the test, so we can't fit afterwards)

Calculated with the repo's single-cell heating model (`bench/calibrate.py`, `fit_heating`), P28A data-sheet resistance 20 mΩ, polarisation 8 mΩ, heat capacity 850–1050 J/kg·K (ASM range), still-air cooling 5–10 W/m²K (ASM range).

| Check | Model prediction | Pass if the measurement is |
|---|---|---|
| Voltage drop when 5 A starts (first 2 s) | about **0.10 V** (5 A × 20 mΩ) | 0.07–0.13 V |
| Cell temperature **rise** at 300 s | **3.7–4.8 °C** above the start | inside or within ±1 °C of this band |
| Cell temperature **rise** at 600 s | **6.5–8.7 °C** above the start (central value 7.4 °C) | inside or within ±1.5 °C of this band |
| Rise left at 1200 s (cooling) | 3.8–6.2 °C above the start | shows whether still-air cooling is in the assumed range |

Write the result honestly, whatever it is. If the rise is **larger** than predicted, the model is optimistic: say so and use the measured value. That is a real finding.

## 6. After the test

1. Type the table into `bench/data/T2_heating.csv` (columns `t_s,V,I_A,T_C,Tamb_C`).
2. Run `python3 bench/calibrate.py bench/data/`. It fits heat capacity and cooling and prints whether the replay is within ±2 K.
3. Put one slide or appendix table in the deck: **predicted band vs measured points**, plus a photo of the setup. No measured number goes in unless it was really measured.
