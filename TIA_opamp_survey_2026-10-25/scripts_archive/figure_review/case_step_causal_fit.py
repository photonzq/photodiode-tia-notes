"""The same transform applied to the causal pole-delay fit of the same datasheet
points (run_analysis.open_loop_model's check model) should settle at Z_T(0) x 10 uA; and the two-sided
integral (from the middle of the periodic record, t = -T/2) of the interpolated model should too."""
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tia_model as tm  # noqa: E402
from case_studies import CASES, C_D_NOM, STEP_A, STEP_RISE, Analytic, step_metrics  # noqa: E402
from run_analysis import open_loop_model  # noqa: E402


def record(ol, C_T, R_F, C_F, f_max=40e9, df=1e6):
    n = int(round(f_max / df)) + 1
    f = np.arange(n) * df
    f[0] = 1.0
    Z, _, _ = tm.tia_tf(f, ol, R_F, C_T, C_F)
    Z[0] = Z[0].real
    win = np.sinc(f * STEP_RISE) * np.exp(-1j * np.pi * f * STEP_RISE)
    h = np.fft.irfft(Z * win)
    dt = 1 / (len(h) * df)
    return h, dt, -Z[0].real


for part in ("OPA855", "OPA846"):
    cs = CASES[part]
    an = Analytic(part)
    R_F, C_F, C_T = cs["R_F"], cs["C_F"], an.C_T(C_D_NOM)
    interp, fit, rms_g, rms_p = open_loop_model(an.p)
    print("=====", part, "| pole-delay fit:", fit.note)
    for name, ol in (("interpolated", interp), ("pole-delay fit", fit)):
        h, dt, z0 = record(ol, C_T, R_F, C_F)
        M = len(h)
        v_one = -np.cumsum(h) * STEP_A                           # integral from t = 0, as Analytic.step
        hs = np.roll(h, M // 2)                                   # t from -T/2 to T/2
        v_two = -np.cumsum(hs) * STEP_A                           # integral from t = -T/2
        t_two = (np.arange(M) - M // 2) * dt
        k30 = int(round(30e-9 / dt))
        pre = v_two[M // 2 - 1]                                    # value just before t = 0
        print(f"  {name:15s}: Z_T(0) x 10 uA = {z0 * STEP_A * 1e3:.4f} mV | one-sided at 30 ns "
              f"{v_one[k30] * 1e3:.4f} mV | two-sided at 30 ns {v_two[M // 2 + k30] * 1e3:.4f} mV | "
              f"value at t = 0- {pre * 1e3:+.4f} mV")
        # precursor shape
        for tt in (-10e-9, -5e-9, -2e-9, -1e-9, -0.5e-9, -0.2e-9, -0.05e-9):
            k = M // 2 + int(round(tt / dt))
            print(f"      t = {tt * 1e9:6.2f} ns: {v_two[k] * 1e3:+.4f} mV")
        if name == "interpolated":
            # metrics of the two-sided curve, in the frame of the SPICE pulse (starting at 2 ns), from -30 ns
            sel = (t_two >= -30e-9) & (t_two <= 30e-9)
            tt, vv = t_two[sel] + 2e-9, v_two[sel]
            m_two = step_metrics(tt, vv)
            t1, v1 = an.step(R_F, C_D_NOM, C_F)
            m_one = step_metrics(t1, v1)
            print("   metrics, one-sided (as saved):", {k: round(v, 4) for k, v in m_one.items()})
            print("   metrics, two-sided          :", {k: round(v, 4) for k, v in m_two.items()})
