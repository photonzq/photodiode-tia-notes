"""Separations of OPA955 from its neighbours in Figure 33(a), the small-signal advantage (one-off check)."""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import benchmark_50ohm as bm

i_dc = np.logspace(-5, np.log10(2e-2), 200001)   # the panel's range, 0.01-20 mA, finely
x = i_dc * 1e3
d = bm.designs()
nb = bm.noise(bm.bench_noise0(), i_dc)
adv = {k: 20 * np.log10(nb / bm.noise(v["n0"], i_dc)) for k, v in d.items()}
for other in d:
    if other == "OPA955":
        continue
    diff = adv["OPA955"] - adv[other]
    print(f"(a) OPA955 - {other:26s}: at 0.01 mA {diff[0]:+.3f} dB, at 0.1 mA {diff[np.argmin(abs(x - 0.1))]:+.3f} dB, "
          f"at 1 mA {diff[np.argmin(abs(x - 1))]:+.3f} dB, at 20 mA {diff[-1]:+.3f} dB; max |diff| {np.abs(diff).max():.3f} dB")
# the y-scale of (a): -1 to 20 dB; how many points per dB on the printed panel
print("advantage of OPA955 at 0.01, 0.1, 1, 10 mA:", [round(float(adv["OPA955"][np.argmin(abs(x - v))]), 2) for v in (0.01, 0.1, 1, 10)])
