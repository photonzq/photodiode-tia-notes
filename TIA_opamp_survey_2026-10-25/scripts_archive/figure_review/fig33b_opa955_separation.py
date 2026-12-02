"""Largest separations of OPA955 from its neighbours in Figure 33(b), for the caption clause (one-off)."""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import benchmark_50ohm as bm

i_dc = np.logspace(-5, np.log10(2e-2), 200001)   # the panel's range, 0.01-20 mA, finely
x = i_dc * 1e3
d = bm.designs()
u = {k: bm.usable(v["i_max"], bm.noise(v["n0"], i_dc), i_dc) for k, v in d.items()}
dp = u["OPA955"] - u["CE3512K2 composite"]
d8 = u["OPA955"] - u["OPA855"]
for lo, hi in ((0.01, 0.6), (0.01, 0.61), (0.6, 20.0), (0.77, 20.0), (0.769, 20.0)):
    m = (x >= lo) & (x <= hi)
    print(f"{lo:6g}-{hi:5g} mA: |OPA955 - pHEMT| max {np.abs(dp[m]).max():.4f} dB; |OPA955 - OPA855| max {np.abs(d8[m]).max():.4f} dB")
k = np.argmax(np.abs(d8) * (x >= 0.6))
print(f"largest |OPA955 - OPA855| above 0.6 mA: {abs(d8[k]):.4f} dB at {x[k]:.3f} mA")
# where OPA955 leaves the pHEMT composite by more than 0.4 dB, and where it comes within 0.15 dB of OPA855
print("pHEMT composite clips at", round(np.sqrt(2) * d["CE3512K2 composite"]["i_max"] * 1e3, 3), "mA;",
      "OPA955 at", round(np.sqrt(2) * d["OPA955"]["i_max"] * 1e3, 3), "mA")
j = np.nonzero((x > 0.3) & (np.abs(d8) <= 0.15))[0][0]
print(f"OPA955 within 0.15 dB of OPA855 from {x[j]:.3f} mA up")
