"""model step metrics at every C_D of Table A4.2, three ways:
  one   the saved method (Analytic.step: running integral from t = 0), checked against the JSON;
  two   the running integral over the whole period, t = -T/2..T/2 (same 12.5-ps grid);
  two8  the same with the spectrum zero-padded 8x (1.5625-ps grid, band-limited interpolation)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tia_model as tm  # noqa: E402
from case_studies import CASES, CD_GRID_pF, STEP_A, STEP_RISE, Analytic, load_results, step_metrics  # noqa: E402


def two_sided(an, R_F, C_D, C_F, f_max=40e9, df=1e6, pad=1):
    n = int(round(f_max / df)) + 1
    f = np.arange(n) * df
    f[0] = 1.0
    Z, _, _ = tm.tia_tf(f, an.ol, R_F, an.C_T(C_D), C_F)
    Z[0] = Z[0].real
    win = np.sinc(f * STEP_RISE) * np.exp(-1j * np.pi * f * STEP_RISE)
    M = 2 * (n - 1) * pad
    h = np.fft.irfft(Z * win, n=M)
    dt = 1 / (M * df)
    h = np.roll(h, M // 2)
    v = -np.cumsum(h) * STEP_A
    t = (np.arange(M) - M // 2) * dt + 2e-9
    keep = (t >= -28e-9) & (t <= 32e-9)
    return t[keep], v[keep]


res = load_results(Path(__file__).resolve().parents[2] / "spice")
for part in ("OPA855", "OPA846"):
    cs = CASES[part]
    an = Analytic(part)
    R_F, C_F = cs["R_F"], cs["C_F"]
    print("=====", part)
    print("  C_D  | saved: ov, rise, settle | one: ov, rise, settle, final | two: ov, rise, settle, final | two8: ov, rise, settle, final")
    for row, c in zip(res[part]["cd_sweep"], CD_GRID_pF):
        sv = row["analytical"]
        t1, v1 = an.step(R_F, c * 1e-12, C_F)
        m1 = step_metrics(t1, v1)
        t2, v2 = two_sided(an, R_F, c * 1e-12, C_F)
        m2 = step_metrics(t2, v2)
        t8, v8 = two_sided(an, R_F, c * 1e-12, C_F, pad=8)
        m8 = step_metrics(t8, v8)
        fmt = lambda m: f"{m['overshoot_pct']:6.3f} {m['rise_10_90_ps']:7.2f} {m['settle_1pct_ns']:7.4f} {m['step_mV']:8.4f}"
        print(f"  {c:4.2f} | {sv['overshoot_pct']:6.3f} {sv['rise_10_90_ps']:7.2f} {sv['settle_1pct_ns']:7.4f} | "
              f"{fmt(m1)} | {fmt(m2)} | {fmt(m8)}")
