"""Separation of the OPA955 curves from their neighbours in Figure 33 (one-off check)."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import benchmark_50ohm as bm
i_dc = np.logspace(-5, np.log10(2e-2), 600)
n50 = bm.bench_noise0()
d = bm.designs()
u = {k: bm.usable(v["i_max"], bm.noise(v["n0"], i_dc), i_dc) for k, v in d.items()}
a = {k: 20 * np.log10(bm.noise(n50, i_dc) / bm.noise(v["n0"], i_dc)) for k, v in d.items()}
for k, v in d.items():
    print(f"{k:26s} n0 {v['n0']*1e9:6.1f} nA  i_max {v['i_max']*1e3:.4f} mA rms  full modulation to {np.sqrt(2)*v['i_max']*1e3:.3f} mA")
x = i_dc * 1e3
def rng(mask, arr):
    return f"{arr[mask].min():+.2f} to {arr[mask].max():+.2f} dB" if mask.any() else "-"
dp = u["OPA955"] - u["CE3512K2 composite"]
d8 = u["OPA955"] - u["OPA855"]
for lo, hi in ((0.01, 0.1), (0.1, 0.6), (0.6, 0.77), (0.77, 1.0), (1.0, 20)):
    m = (x >= lo) & (x <= hi)
    print(f"(b) {lo:5g}-{hi:5g} mA: OPA955 - pHEMT {rng(m, dp)};  OPA955 - OPA855 {rng(m, d8)}")
for lo, hi in ((0.01, 0.1), (0.1, 1.0), (1.0, 20)):
    m = (x >= lo) & (x <= hi)
    print(f"(a) {lo:5g}-{hi:5g} mA: OPA955 - pHEMT {rng(m, a['OPA955'] - a['CE3512K2 composite'])};  OPA955 - OPA855 {rng(m, a['OPA955'] - a['OPA855'])}")
# where the curve of OPA955 separates from the pHEMT composite by more than 0.5 dB (b)
k = np.nonzero(np.abs(dp) > 0.5)[0]
print("(b) |OPA955 - pHEMT| > 0.5 dB from", x[k[0]] if len(k) else None, "mA")
k = np.nonzero((x > 0.5) & (np.abs(d8) > 0.6))[0]
print("(b) |OPA955 - OPA855| > 0.6 dB above 0.5 mA at", x[k] if len(k) else None)
