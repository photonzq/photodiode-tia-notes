"""Bootstrapping the photodiode (Section 3.5, Figure 10): a worked example on the analytic model, no simulator.

A JFET source follower J1 has its gate at the summing node S and its source at the photodiode's far terminal P,
through the level shift R_LS || C_LS, with a current source carrying J1's drain current I_J from P to the negative
supply. The photodiode's cathode is at S and its anode at P, so the photocurrent I_ph leaves S and arrives at P.
At signal frequencies C_LS shorts R_LS, and Kirchhoff's current law at P, with J1's current g_m (v_S - v_P + e_b)
(e_b its channel noise written as a gate voltage), the photocurrent and the current j w C' (v_S - v_P) through
C' = C_D + C_gs, gives

    v_P - v_S = (I_ph + g_m e_b) / (g_m + j w C')                      (ideal current source),
    i_S = I_ph + j w C' (v_S - v_P) = (I_ph - j w C' e_b) / (1 + j w C'/g_m)      (Eq. (29c)),

so the voltage across C_D no longer follows the summing node: the op amp's e_n no longer acts on C_D, the signal
reaches S low-passed at g_m / (2 pi C'), and the follower's own e_b acts on C' instead. A finite load resistance r
(J1's r_ds in parallel with the current source's) makes the follower's gain G = g_m r / (1 + g_m r) < 1, which
leaves (1 - G) C' at S. The gate-drain capacitance C_gd, from S to the drain at AC ground, is not bootstrapped.
The node that the op amp's loop sees is therefore (Eq. (29d))

    C_node = C_gd + (1 - G) C'   (plus the op amp's own input capacitance and 1 pF of board),

and the input-referred noise is the op amp design's own (hg_model.Design on C_node, held to the band B by C_F as
hg_commercial_benchmark.held_to holds it) plus e_b^2 w^2 C'^2 plus the shot noise of the follower's gate current,
2 q I_G, taken at the data sheet's maximum, as Section 5.8 does for the composites.

The follower is BF862 at I_J = 10 mA with the values the note uses for its composite (Table A.1): e_n 0.8 nV/rtHz,
C_iss 10 pF of which C_rss 1.9 pF is C_gd, I_GSS 1 nA maximum (NXP product specification, p. 4, all at V_GS = 0
or -15 V and V_DS = 8 V or 0); g_m = 2 sqrt(beta I_J) and r_ds = 1/(lambda I_J) from the square law of the LSBF862
card of Section 9.5 (beta 26.58 mA/V^2, lambda 0.03 /V, VTO -0.79 V), first-order values without the card's
(1 + lambda V_DS) factor and its 7.5-Ohm source resistance, with an ideal current-source load.

The second part prints the numbers of the bias paragraph and of Figure 10: J1's gate-source voltage and the level
shift R_LS for zero and 1 V of reverse bias (Eq. (29e), V_R = I_J R_LS + V_GS), the spread of V_GS over the data
sheet's limits of I_DSS and V_GSoff, its drift from the card's VTOTC and BETATCE, J1's dissipation with a +8 V drain
and the warming through the data sheet's 200 K/W (p. 3), the Johnson noise of R_LS and the corner of C_LS, the
bound g_m e_b on the current source's noise, the capacitance from P to ground above which the follower's input
conductance at S turns negative, the drain supply's noise through C_gd, and Hobbs's level shift (OPN 2001, Fig. 9).

Usage: python -B hg_bootstrap.py
"""
from __future__ import annotations

import math

import numpy as np

import hg_model as m
from hg_commercial_benchmark import AMPS, band_grid, commercial_dn, held_to, setting

Q_E = 1.602176634e-19
C_STRAY = 1e-12
E_B = 0.8e-9             # V/rtHz, BF862 (Table A.1)
C_ISS, C_GD = 10e-12, 1.9e-12
C_GS = C_ISS - C_GD
I_G = 1e-9               # A, BF862 maximum gate leakage at 25 C and V_GS = -15 V
BETA, LAM, VTO, I_J = 26.58e-3, 0.03, -0.79, 10e-3
G_M = 2 * math.sqrt(BETA * I_J)
R_DS = 1 / (LAM * I_J)
GAIN_B = G_M * R_DS / (1 + G_M * R_DS)
OP_AMPS = ("OPA140", "OPA828", "OPA827", "ADA4625-1", "OPA1656", "OPA2156", "OPA320")
CASES = [(1e7, c) for c in (470e-12, 680e-12, 1000e-12)] + [(1e6, 1000e-12), (1e5, 1000e-12)]

V_DRAIN = 8.0                        # V, drain supply of Figure 10
RTH_JS = 200.0                       # K/W, junction to the gate lead's soldering point (data sheet p. 3)
VTOTC, BETATCE = -2.5e-3, -0.5       # LSBF862 card: V/K, and %/K in beta(T) = beta * 1.01**(BETATCE dT)
IDSS = (10e-3, 25e-3)                # A, data sheet limits (p. 4)
VGSOFF = (-0.3, -1.2)                # V, data sheet limits (p. 4)
C_LS = 100e-6
E_SUPPLY = 10e-9                     # V/rtHz, an example drain-supply noise


def bootstrapped(amp: m.Amp, rf: float, c_d: float, band: float) -> dict:
    c_res = C_GD + (1 - GAIN_B) * (c_d + C_GS)
    src = m.Source(f"bootstrapped {c_d * 1e12:g} pF", c_res, math.inf)
    own = m.choose_cf(amp, rf, src, 0.1e-12, c_stray=C_STRAY)[1]
    if own["f3"] < band * 0.999:
        return {"amp": amp.name, "own_f3": own["f3"], "reaches": False}
    cf, met, d = held_to(amp, rf, src, band, own["cf"])
    fn = band_grid(band)
    tot = d.noise(fn)["total"] + E_B ** 2 * (2 * math.pi * fn * (c_d + C_GS)) ** 2 + 2 * Q_E * I_G
    floor = m.FOUR_KT / rf * (band - 1.0)
    dn = 10 * math.log10(m.integrate(fn, tot, 1.0, band) / floor)
    c_node = c_res + amp.c_in + C_STRAY
    return {"amp": amp.name, "reaches": True, "own_f3": own["f3"], "cf_pF": cf * 1e12, "f3": met["f3"],
            "dN_dB": dn, "c_node_pF": c_node * 1e12, "ratio": amp.a0 / ((c_node + cf) / cf),
            "gbw_needed_MHz": 2 * math.pi * rf * (c_node + cf) * band ** 2 / 1e6}


def bias_numbers() -> None:
    """The numbers of the bias paragraph of Section 3.5 and of Figure 10's caption."""
    root = math.sqrt(I_J / BETA)
    v_gs = VTO + root
    print(f"\nBias: V_GS = VTO + sqrt(I_J/beta) = {VTO:.2f} + {root:.4f} = {v_gs * 1e3:.1f} mV; "
          f"J1's source sits {-v_gs * 1e3:.0f} mV above S")
    print(f"  R_LS for zero bias {-v_gs / I_J:.2f} Ohm, for 1 V {(1 - v_gs) / I_J:.2f} Ohm "
          f"(V_R = I_J R_LS + V_GS, cathode at S)")
    corners = []
    for idss in IDSS:
        for voff in VGSOFF:
            corners.append(voff * (1 - math.sqrt(I_J / idss)))
    print(f"  data-sheet corners of V_GS at 10 mA (square law in I_DSS, V_GSoff): "
          + ", ".join(f"{c * 1e3:.0f} mV" for c in corners))
    dlnb = BETATCE * math.log(1.01)
    dvgs = VTOTC - 0.5 * root * dlnb
    print(f"  dV_GS/dT = VTOTC - (1/2) sqrt(I_J/beta) dln(beta)/dT = {VTOTC * 1e3:.2f} mV/K + "
          f"{-0.5 * root * dlnb * 1e3:.3f} mV/K = {dvgs * 1e3:.2f} mV/K")
    v_ds = V_DRAIN + v_gs
    p = v_ds * I_J
    print(f"  drain at +{V_DRAIN:g} V: V_DS = {v_ds:.3f} V, P = {p * 1e3:.1f} mW, junction "
          f"{RTH_JS * p:.1f} K above the gate lead's pad; at +15 V: P = {(15 + v_gs) * I_J * 1e3:.1f} mW, "
          f"{RTH_JS * (15 + v_gs) * I_J:.1f} K")
    r_ls = (1 - v_gs) / I_J
    e_r = math.sqrt(m.FOUR_KT * r_ls)
    f_c = 1 / (2 * math.pi * r_ls * C_LS)
    at1k = e_r / math.sqrt(1 + (1e3 / f_c) ** 2)
    print(f"  R_LS = {r_ls:.1f} Ohm: Johnson noise {e_r * 1e9:.3f} nV/rtHz; with C_LS = 100 uF the corner is "
          f"{f_c:.2f} Hz and the noise at 1 kHz {at1k * 1e9:.4f} nV/rtHz")
    print(f"  bound on the current source's noise: g_m e_b = {G_M * 1e3:.2f} mS x 0.8 nV = "
          f"{G_M * E_B * 1e12:.1f} pA/rtHz")
    c_p = (1000e-12 + C_GS) / (G_M * R_DS)
    print(f"  1 nF: C' = {(1000e-12 + C_GS) * 1e12:.1f} pF; the follower's input conductance at S turns "
          f"negative for C_P > C'/(g_m r) = {c_p * 1e12:.2f} pF")
    i_sup = 2 * math.pi * 50e3 * C_GD * E_SUPPLY
    print(f"  drain supply noise of {E_SUPPLY * 1e9:g} nV/rtHz through C_gd at 50 kHz: {i_sup * 1e15:.2f} fA/rtHz "
          f"against the 10-MOhm resistor's {math.sqrt(m.FOUR_KT / 1e7) * 1e15:.1f} fA/rtHz")
    print(f"  Hobbs, Fig. 9: 290 uA x 30 kOhm = {290e-6 * 30e3:.2f} V of level shift")


def main() -> None:
    print(f"BF862 follower at 10 mA: g_m = {G_M * 1e3:.1f} mS, r_ds = {R_DS / 1e3:.2f} kOhm, "
          f"g_m r_ds = {G_M * R_DS:.2f}, gain G = {GAIN_B:.4f}")
    for rf, c_d in CASES:
        ln = setting("low_noise", rf)
        band = ln["bw_Hz"]
        src_plain = m.Source(f"{c_d * 1e12:g} pF", c_d, math.inf)
        inst = commercial_dn(ln, rf, src_plain, band)
        pole = G_M / (2 * math.pi * (c_d + C_GS))
        c_res = C_GD + (1 - GAIN_B) * (c_d + C_GS)
        print(f"\nR_F = {rf:.0e} Ohm, C_D = {c_d * 1e12:g} pF, B = {band / 1e3:g} kHz: instrument {inst:.2f} dB; "
              f"capacitance left at the node {c_res * 1e12:.1f} pF plus the op amp's; signal pole "
              f"{pole / 1e6:.2f} MHz; GBW needed without bootstrap "
              f"{2 * math.pi * rf * (c_d + C_STRAY) * band ** 2 / 1e6:.0f} MHz")
        for name in OP_AMPS:
            r = bootstrapped(AMPS[name], rf, c_d, band)
            if not r["reaches"]:
                print(f"  {name:10s} own bandwidth {r['own_f3'] / 1e3:8.1f} kHz: below B")
                continue
            print(f"  {name:10s} node {r['c_node_pF']:5.1f} pF, GBW needed {r['gbw_needed_MHz']:5.2f} MHz "
                  f"(has {AMPS[name].gbw / 1e6:5.1f}), own f3 {r['own_f3'] / 1e3:8.1f} kHz, held C_F "
                  f"{r['cf_pF']:.3f} pF, A0/NG {r['ratio']:9.0f}, dN {r['dN_dB']:5.2f} dB "
                  f"({inst - r['dN_dB']:+.1f} dB against the instrument)")
    bias_numbers()


if __name__ == "__main__":
    main()
