"""Bracketing sweep points and interpolated second crossing of the voltage-injection loop gain
for the two Table A5.1 rows that report one (one-off; reads saved arrays only)."""
import sys
from pathlib import Path

import numpy as np

ARCH = Path(sys.argv[1])            # scripts_archive folder
sys.path.insert(0, str(ARCH))
from spice_tia_checks import loop_metrics_from_T, tag   # noqa: E402

spice = ARCH.parent / "spice"
for part in ("OPA856", "LMH6629"):
    l = np.load(spice / "runs" / "loop" / tag(part, 2000.0, 1e-12, 0.55e-12) / "loop.npy")
    f, Tv = l[0], l[3] + 1j * l[4]
    m = loop_metrics_from_T(f, Tv)
    g = 20 * np.log10(np.abs(Tv))
    i0 = int(np.searchsorted(f, m["f_c_MHz"] * 1e6)) + 1
    k = i0 + int(np.where((g[i0:-1] < 0) & (g[i0 + 1:] >= 0))[0][0])
    fx = 10 ** np.interp(0.0, [g[k], g[k + 1]], [np.log10(f[k]), np.log10(f[k + 1])])
    print(f"{part}: f_c {m['f_c_MHz']:.0f} MHz, PM {m['pm_deg']:.1f}, GM {m['gm_dB']:.1f} dB; "
          f"reported second crossing {m['second_crossing_MHz']} MHz")
    print(f"   sweep points {f[k]/1e9:.3f} GHz at {g[k]:+.3f} dB and {f[k+1]/1e9:.3f} GHz at {g[k+1]:+.3f} dB; "
          f"interpolated 0-dB crossing {fx/1e9:.3f} GHz; step ratio {f[k+1]/f[k]:.4f}")
