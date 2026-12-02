"""time the cheap pieces of compare_opa846_1k5_board before running a common-grid check."""
import sys
import time
from pathlib import Path

SA = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SA))

import numpy as np

import case_studies as cs
import compare_opa846_1k5_board as cb
import tia_model as tm

b = cb.read_bins(str(SA.parent / "data" / "measurements" / "opa846_1k5_board_per_MHz.csv"))
use = (~b["bad"]) & np.isfinite(b["G"]) & (b["f"] >= 10e6)
f, g = b["f"][use], b["G"][use]
print("bins", len(f))
an = cs.Analytic(cb.PART)
ol = an.ol
h = cb.chain(f, "rc")
t0 = time.perf_counter()
for k in range(200):
    cb.residual(f, g, ol, h, 6.075e-12, 0.398e-12)
t1 = time.perf_counter()
print(f"residual: {(t1 - t0) / 200 * 1e6:.1f} us per call")
t0 = time.perf_counter()
for k in range(20):
    tm.loop_metrics(ol, cb.R_F, 6.075e-12, 0.398e-12)
t1 = time.perf_counter()
print(f"loop_metrics: {(t1 - t0) / 20 * 1e3:.2f} ms per call")
print("residual at the two printed points:", cb.residual(f, g, ol, h, 6.075e-12, 0.398e-12),
      cb.residual(f, g, ol, h, 5.025e-12, 0.040e-12))
