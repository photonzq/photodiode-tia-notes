"""the macromodel fit with the input pole alone, lowest eps among unstable loops down to C_F = 0."""
import sys
from pathlib import Path

SA = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SA))

import numpy as np

import compare_opa846_1k5_board as cb

b = cb.read_bins(str(SA.parent / "data" / "measurements" / "opa846_1k5_board_per_MHz.csv"))
use = (~b["bad"]) & np.isfinite(b["G"]) & (b["f"] >= 10e6)
f, g = b["f"][use], b["G"][use]
ol = cb.macro_open_loop(str(SA.parent / "spice" / "runs" / "aol" / "OPA846_inverting" / "aol.txt"))
h = cb.chain(f, "rc")
best = None
for cf in (0.0, 0.0005e-12, 0.001e-12, 0.0015e-12, 0.002e-12, 0.004e-12, 0.01e-12, 0.02e-12, 0.05e-12, 0.1e-12):
    row = []
    for ct in np.arange(3e-12, 10.0001e-12, 0.01e-12):
        e = cb.residual(f, g, ol, h, ct, cf)[0]
        row.append((e, ct))
    e, ct = min(row)
    ok = cb.is_stable(ol, ct, cf)[0]
    print(f"C_F {cf * 1e12:.4f} pF: lowest eps {100 * e:.3f} % at C_T {ct * 1e12:.2f} pF, stable {ok}")
