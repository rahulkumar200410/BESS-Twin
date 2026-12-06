# Annexure 5 — Prototype Boundary, Setup, Security, Licenses, Execution Plan

## Prototype vs. production boundary

| Area | What the prototype does | What production would add |
|---|---|---|
| Physics model | Lumped-node electro-thermal model, closed-form hot-cell estimate, PCM enthalpy method | Full 3D FEA thermal model; validated against more than one physical bench cell |
| Cell variation | Monte Carlo over datasheet-level resistance spread (20,000 samples) | Variation sourced from a batch of physically binned/tested cells, not an assumed distribution |
| Calibration | One published independent capacity test (Battery Mooch); own bench plan written, not yet run; optional `calibration.json` override | A formal calibration campaign across temperature, C-rate and ageing cycles, with traceable instrument calibration certificates |
| BMS | `BQ769x0` family selection logic + protection-threshold checks in software | An actual BMS board bring-up and HIL (hardware-in-the-loop) test against the real IC |
| Safety | Software-level requirement/rule checker (12+12 verdicts) | Independent functional-safety review (e.g. against IEC 62619 / UN 38.3 test regime) before any physical pack is built |
| Dashboard | Static-hosted, client-side-only configurable simulator (GitHub Pages) | User accounts, saved design history, multi-user comparison, export to CAD/BOM systems |
| Search/UQ | 640-design exhaustive search, 300-sample Monte Carlo (plus a literature-conservative UQ variant, round 2) — both run in seconds on a laptop | Larger design space (more cell chemistries, more NS/NP combinations) parallelised across a compute cluster, with convergence diagnostics |

## Known limitations (stated plainly, not buried)

1. The 40 °C hot-day requirement (R4/C1) is MARGINAL for the recommended
   design (R-B), not a clean PASS — 1.8 K of headroom under nominal
   assumptions, 78.7% probability of clearing it once the engine's own
   modelled uncertainty is propagated (Annexure 4). **Round 2 update:**
   under a literature-sourced, more conservative sink-offset range, that
   probability drops to 32.7% — see item 4 and Annexure 4's round-2
   section. Treat 78.7% as the optimistic end of a range, not a settled
   figure.
2. The model's capacity prediction sits ~0.5–2.0% above the one published
   independent capacity test (Annexure 4) — a known, disclosed gap, not
   one hidden by picking a more favourable comparison point.
3. The cell library (Molicel P28A/P42A, Samsung 30Q, and — added in round 2
   — Samsung 40T) is still small relative to the commercial 18650/21700
   market; a production tool would need a wider, continuously-updated
   library. Round 2 added a 4th cell specifically to test this limitation,
   not just to note it — it does not pass any 4S configuration (Annexure 3,
   Table C), so the gap remains disclosed rather than closed.
4. The liquid-cooling sink-offset assumption is the single largest driver of
   the hot-day margin's uncertainty (Annexure 4) and is still ASM-tagged
   (engineering assumption), not yet independently bench-verified. Round 2
   bounded it against outside literature (10–15 °C air-cooled-HX approach
   temperature) rather than leaving it a bare guess, and found the resulting
   confidence swing is large (item 1) — this raises, not lowers, the
   priority of the bench test below as the top item for the next physical
   test.
5. The thermal model is a lumped-node approximation; it does not capture
   within-cell temperature gradients, which a full pack build would need to
   check against before any safety sign-off.

## Setup guide

```bash
git clone https://github.com/rahulkumar200410/BESS-Twin.git
cd BESS-Twin
python3 bess_platform.py                        # run the engine with defaults
python3 bess_platform.py --config configs/recommended.json --tables
python3 bess_platform.py --search               # 640-design exhaustive search
python3 bess_platform.py --uq --config configs/recommended.json
python3 bess_platform.py --evidence             # datasheet/bench comparison
python3 reproduce.py                            # regression + Python/JS parity check
pip install --break-system-packages pytest hypothesis
python3 -m pytest tests/ -q                     # 89-test unit suite (this submission's new addition)
```

No API keys, cloud accounts, or paid software are required — the entire
engine is pure-Python standard library (no third-party runtime
dependency at all). The live dashboard (`docs/index.html`) is static HTML/JS
and can be opened directly in a browser or served from GitHub Pages, already
live at the repo's Pages URL.

## Security and source-control statement

- No secrets, API keys, tokens, or credentials exist anywhere in this
  repository — the engine needs none to run.
- `calibration.json` (if present) contains only measured physical cell
  parameters (capacity, resistance); it is example/bench data, not
  sensitive information, and its absence is handled gracefully (M1 falls
  back to datasheet values).
- The only network-facing artifact is the static dashboard page, which
  makes no outbound calls and stores no user data (it is a pure client-side
  calculator).
- The ESP32 bench-logger firmware in `bench/logger/` talks only to the
  local bench rig over serial/Wi-Fi configured by the person running it;
  no credentials are committed with it.

## Third-party licenses

| Component | License | Used for |
|---|---|---|
| Python 3 standard library only (runtime engine) | PSF License | Core simulation, no third-party runtime dependency |
| pytest 9.1.1 | MIT | Development-time test runner (this submission's new test suite) |
| Hypothesis 6.170.22 | Mozilla Public License 2.0 | Development-time property-based testing (this submission's new test suite) |
| LibreOffice (used only to render reference decks for this submission's own research, not shipped with the product) | MPL-2.0 | Not part of the delivered platform |

The delivered platform (engine + dashboard) ships with **zero third-party
runtime dependencies** — nothing to license-clear for a production
deployment beyond Python itself.

## Execution timeline (this round)

| Phase | Work | Status |
|---|---|---|
| 1 | Round-1 scoping, requirement definition (R1–R12), baseline engine | Done (round 1 submission) |
| 2 | Exhaustive design search + Monte Carlo uncertainty quantification | Done (engine `--search`/`--uq`, v3) |
| 3 | Formal pytest + Hypothesis regression suite (this round) | Done — 89/89 passing |
| 4 | Line-by-line requirement coverage matrix, challenge log, evidence annexures (this round) | Done — Annexures 1–5 |
| 5 | Round-2 submission deck | In progress |
| 6 | Independent bench re-verification of liquid-cooling sink-offset assumption | Next step, not yet started |

## Cost estimate

| Item | Cost |
|---|---|
| Closest design (R-B) bill of materials | ₹18,216 module only (within the ₹19,000 R7 module budget); ₹21,541 with the vehicle-side cooling loop |
| Vehicle-side loop addition | +₹3,325 |
| Engineering/compute cost to build and run this platform | ₹0 incremental — stdlib Python, no cloud compute, no paid software |

## Risk register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Hot-day thermal margin (R4/C1) erodes further under real-world conditions worse than modelled | Medium-to-High (21.3% of original-range Monte Carlo draws already show it failing; 67.3% under the round-2 literature-conservative sink-offset range — Annexure 4) | High — safety-relevant | Independently bench-verify the liquid-cooling sink-offset assumption first (the top-ranked sensitivity driver, now bounded but not measured), before committing to a physical build |
| Model capacity gap (~0.5–2.0% above independent bench) widens with more bench samples | Low–Medium | Medium — affects margin on R5/R11 | Expand the bench-test sample size beyond the current single independent measurement |
| Cell-to-cell current-sharing factor underestimated for a real manufactured pack (vs. the Monte Carlo's assumed spread) | Low | Medium | Validate `current_share_mc`'s assumed resistance spread against measured resistances from a real cell batch once procured |
| Dashboard/engine numerical drift (JS vs Python) | Low (actively regression-tested) | Low | `reproduce.py`'s parity check already catches this on every run (1,003 comparisons, 0 mismatches) |
