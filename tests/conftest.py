"""The unit tests pin the engine's pre-bench reference: data-sheet and ASM values, no bench calibration.
bess_platform.py applies calib.json on import; BESS_CALIB=none switches that off for the test session, so these
regression numbers (58.19 C, 0 of 640, ...) keep testing the model code exactly as before the bench day.
The calibrated, published results are checked by reproduce.py (every committed result file regenerated from
calib.json) and by the test cases that read those committed files (test_round5_claims.py and others)."""
import os
os.environ["BESS_CALIB"] = "none"
