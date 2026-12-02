"""Check for Figure 10a: are the unconstrained and the stable best residuals comparable?

1. Replays the script's two-stage search (coarse 0.25 x 0.02 pF, then 0.025 x 0.002 pF around the coarse point) and
   prints where each coarse stage landed.
2. Evaluates eps of Eq. (36j) on one common lattice, C_T 3-10 pF in 0.025 pF and C_F 0.002-0.800 pF in 0.002 pF (the
   lattice of the script's own refinement), splits it at the zero-margin line and reports the lowest eps on each side,
   each verified with the script's stability test.
"""
import sys
import time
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
models = {"datasheet": an.ol, "macromodel": cb.macro_open_loop(str(SA.parent / "spice" / "runs" / "aol" / "OPA846_inverting" / "aol.txt"))}

CT = np.round(np.arange(3.0, 10.0001, 0.025), 3) * 1e-12
CF = np.round(np.arange(0.002, 0.8001, 0.002), 3) * 1e-12


def eps_grid(ol, h):
    """eps and K of Eq. (36j)/(36k) for every (C_T, C_F) of the lattice; the same algebra as cb.residual."""
    s = 2j * np.pi * f
    a = ol.A(f)
    out_e = np.empty((len(CT), len(CF)))
    out_k = np.empty_like(out_e)
    for i, ct in enumerate(CT):
        zf = cb.R_F / (1 + s[None, :] * cb.R_F * CF[:, None])
        ng = 1 + s[None, :] * ct * zf
        t = a[None, :] / ng
        z = np.abs(-zf * t / (1 + t)) * h[None, :]
        u = z / g[None, :]
        k = u.sum(1) / (u * u).sum(1)
        out_e[i] = np.sqrt(np.mean((1 - k[:, None] * u) ** 2, axis=1))
        out_k[i] = k
    return out_e, out_k


for name, ol in models.items():
    bnd = np.array([cb.stability_boundary(ol, ct) for ct in CT])      # zero margin; stable above
    for kind in ("rc", "rc2", "rc1", "none"):
        h = cb.chain(f, kind)
        t0 = time.perf_counter()
        # 1. the script's two stages, as fit() runs them
        coarse_ct = np.arange(2e-12, 16.01e-12, 0.25e-12)
        coarse_cf = np.arange(0.02e-12, 1.201e-12, 0.02e-12)
        cand = sorted((*cb.residual(f, g, ol, h, ct, cf), ct, cf) for ct in coarse_ct for cf in coarse_cf)
        c_free = cand[0]
        c_stab = next(c for c in cand if cb.is_stable(ol, c[2], c[3])[0])
        r_free = cb.fit(f, g, ol, h, False)
        r_stab = cb.fit(f, g, ol, h, True)
        # 2. the common lattice
        e, k = eps_grid(ol, h)
        unstable_side = CF[None, :] < bnd[:, None]
        res = {}
        for side, mask in (("unstable side", unstable_side), ("stable side", ~unstable_side)):
            ee = np.where(mask, e, np.inf)
            i, j = np.unravel_index(int(np.argmin(ee)), ee.shape)
            ok, m = cb.is_stable(ol, CT[i], CF[j])
            chk = cb.residual(f, g, ol, h, CT[i], CF[j])[0]
            res[side] = (e[i, j], CT[i], CF[j], ok, m["pm_deg"], chk, k[i, j])
        gi, gj = np.unravel_index(int(np.argmin(e)), e.shape)
        dt = time.perf_counter() - t0
        print(f"\n{name} {kind}  ({dt:.1f} s)")
        print(f"  coarse stage: global best {100 * c_free[0]:.3f} % at C_T {c_free[2] * 1e12:.2f}, C_F {c_free[3] * 1e12:.3f} pF "
              f"(stable {cb.is_stable(ol, c_free[2], c_free[3])[0]}); first stable {100 * c_stab[0]:.3f} % at "
              f"C_T {c_stab[2] * 1e12:.2f}, C_F {c_stab[3] * 1e12:.3f} pF")
        print(f"  script's fit(): free {100 * r_free['eps']:.3f} % at {r_free['ct'] * 1e12:.3f}, {r_free['cf'] * 1e12:.3f} pF "
              f"(stable {r_free['stable']}, PM {r_free['m']['pm_deg']:.1f}); stable {100 * r_stab['eps']:.3f} % at "
              f"{r_stab['ct'] * 1e12:.3f}, {r_stab['cf'] * 1e12:.3f} pF (PM {r_stab['m']['pm_deg']:.1f})")
        for side, (ev, ct, cf, ok, pm, chk, kk) in res.items():
            print(f"  common lattice, lowest on the {side}: {100 * ev:.3f} % at C_T {ct * 1e12:.3f}, C_F {cf * 1e12:.3f} pF, "
                  f"K {kk:.3f}, stable {ok}, PM {pm:.1f} deg (cb.residual {100 * chk:.4f} %)")
        print(f"  common lattice, lowest of all: {100 * e[gi, gj]:.3f} % at C_T {CT[gi] * 1e12:.3f}, C_F {CF[gj] * 1e12:.3f} pF")
