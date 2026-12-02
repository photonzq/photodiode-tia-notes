"""Where does the model step lose or gain area?  Reproduces case_studies.Analytic.step
and looks at the whole periodic record, plus variations of df and f_max."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tia_model as tm  # noqa: E402
from case_studies import CASES, C_D_NOM, STEP_A, STEP_RISE, Analytic  # noqa: E402


def full_record(an, R_F, C_D, C_F, f_max=40e9, df=1e6):
    n = int(round(f_max / df)) + 1
    f = np.arange(n) * df
    f[0] = 1.0
    Z, _, _ = tm.tia_tf(f, an.ol, R_F, an.C_T(C_D), C_F)
    Z[0] = Z[0].real
    win = np.sinc(f * STEP_RISE) * np.exp(-1j * np.pi * f * STEP_RISE)
    h = np.fft.irfft(Z * win)
    dt = 1 / (len(h) * df)
    v = -np.cumsum(h) * STEP_A
    t = np.arange(len(h)) * dt
    return t, v, h, Z, f


for part in ("OPA855", "OPA846"):
    cs = CASES[part]
    an = Analytic(part)
    R_F, C_F = cs["R_F"], cs["C_F"]
    print("=====", part, "first digitized point f =", an.ol.f[0], "Hz, gain", an.ol.g_db[0], "dB, phase",
          an.ol.ph_deg[0], "deg; last mag point", an.ol.f[-1], "last phase point",
          an.ol.f[~np.isnan(an.ol.ph_deg)][-1])
    for df, fmax in ((1e6, 40e9), (0.25e6, 40e9), (4e6, 40e9), (1e6, 80e9), (1e6, 20e9)):
        t, v, h, Z, f = full_record(an, R_F, C_D_NOM, C_F, fmax, df)
        T = t[-1] + t[1]
        out = []
        for tt in (10e-9, 30e-9, 100e-9, 0.5 * T, T - 100e-9, T - 30e-9, T - 10e-9, T - 2e-9, T - t[1]):
            k = int(np.argmin(np.abs(t - tt)))
            out.append(f"{tt * 1e9:7.1f}ns:{v[k] * 1e3:8.4f}")
        print(f" df {df / 1e6:5.2f} MHz fmax {fmax / 1e9:4.0f} GHz, record {T * 1e9:.0f} ns | " + "  ".join(out))
    # the DC value of Z and the low-frequency behaviour
    t, v, h, Z, f = full_record(an, R_F, C_D_NOM, C_F)
    print("  Z[0] =", Z[0], " -> final", -Z[0] * STEP_A * 1e3, "mV")
    fl = np.array([1.0, 1e3, 1e5, 1e6, 3e6, 1e7, 3e7, 1e8])
    Zl, NGl, Tl = tm.tia_tf(fl, an.ol, R_F, an.C_T(C_D_NOM), C_F)
    for ff, zz, TT in zip(fl, Zl, Tl):
        print(f"   f {ff:9.3g} Hz: Z_T {zz.real:10.3f} {zz.imag:+10.3f}j  |T| {20 * np.log10(abs(TT)):6.1f} dB, angle T "
              f"{np.degrees(np.angle(TT)):7.2f} deg")
    # area of h in the last part of the record (negative times, a non-causal pre-response)
    dt = t[1]
    for span in (2e-9, 10e-9, 50e-9, 200e-9):
        sel = t > t[-1] - span
        print(f"   area of h in the last {span * 1e9:5.0f} ns of the record: {-np.sum(h[sel]) * STEP_A * 1e3:+.4f} mV")
