"""Draw Figure 10 with the (edited) script's own draw(), computing only the fits it uses.

usage: fig10_harness.py OUT_STEM [--geometry]
  --geometry  prints the extent of every contour ring of panel (a) instead of drawing
"""
import math
import sys
from pathlib import Path

SA = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SA))

import numpy as np

import case_studies as cs
import compare_opa846_1k5_board as cb

b = cb.read_bins(str(SA.parent / "data" / "measurements" / "opa846_1k5_board_per_MHz.csv"))
use = (~b["bad"]) & np.isfinite(b["G"]) & (b["f"] >= 10e6)
f, g = b["f"][use], b["G"][use]
an = cs.Analytic(cb.PART)
models = {"datasheet": (an.ol, an.c_in),
          "macromodel": (cb.macro_open_loop(str(SA.parent / "spice" / "runs" / "aol" / "OPA846_inverting" / "aol.txt")), cb.C_IN_MACRO)}

if "--geometry" in sys.argv:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ol = models["datasheet"][0]
    h = cb.chain(f, "rc")
    cts = np.arange(4.0e-12, 9.001e-12, 0.05e-12)
    cfs = np.arange(0.0, 0.8001e-12, 0.005e-12)
    eps = np.array([[cb.residual(f, g, ol, h, ct, cf)[0] for ct in cts] for cf in cfs])
    cs_ = plt.contour(cts * 1e12, cfs * 1e12, 100 * eps, levels=(2.5, 3, 4, 6, 10))
    for lev, segs in zip(cs_.levels, cs_.allsegs):
        for s in segs:
            print(f"level {lev:4.1f}: C_T {s[:, 0].min():.2f}-{s[:, 0].max():.2f}, C_F {s[:, 1].min():.3f}-{s[:, 1].max():.3f}, "
                  f"{len(s)} vertices, closed {np.allclose(s[0], s[-1])}")
    sys.exit()

fits = {}
for name, kind, stable in (("datasheet", "rc", True), ("datasheet", "rc", False), ("macromodel", "rc", True),
                           ("datasheet", "none", True)):
    ol, c_in = models[name]
    r = cb.fit(f, g, ol, cb.chain(f, kind), stable)
    r.update(ol=ol, c_in=c_in, kind=kind)
    fits[(name, kind, stable)] = r
usen = (~b["bad"]) & np.isfinite(b["i"]) & (b["f"] >= 25e6)
a0 = 4 * cb.K_B * cb.T_K / cb.R_F + cb.I_N ** 2 + cb.E_N ** 2 / cb.R_F ** 2
cb.draw(f, g, fits, models, b, usen, a0, sys.argv[1])
