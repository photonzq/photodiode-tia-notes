"""Three checks behind the IF3601 composite's rows of the SPICE look-up table (Section 6.10, Appendix A.11 and
Appendix C, item 26).

  gate     Does LTspice's JFET model include the shot noise of the gate current?  One JFET with InterFET's IF3601-M
           card and its suggested G_min of 1.32 pS is biased at the input JFET's operating point in the composite
           (V_GS and V_DS as hg_spice_lut.composite_bias computes them) and at 25 C as the look-up table's decks,
           its drain on a voltage source and its gate
           fed through a noiseless 10-MOhm resistor. The channel noise then flows from the supply to ground and
           cannot reach the gate node, so the noise at the gate node below the corner of the resistor with the
           gate capacitance is sqrt(2 q I_G) x 10 MOhm if the model includes the gate current's shot noise, and
           zero if it does not. I_G is read from the resistor's voltage drop.
  split    The IF3601 composite's excess noise Delta N at 100 MOhm and 1 GOhm in the note's analytic model
           (hg_model.Design, integrated over [1 Hz, B] against 4kT/R_F), first with the sweep's parameters of the
           composite and then with the IF3601-M card's values at the operating point put in one at a time: (1) the
           current noise sqrt(2 q I_G), I_G = 2 IS(T) + G_min (|V_GS| + |V_GD|), with IS scaled from SPICE's nominal
           27 C (the card sets no TNOM) to the decks' 25 C by SPICE's law for the gate junctions,
           IS(T) = IS exp((T/T_nom - 1) EG / V_t(T)) (T/T_nom)^XTI with the defaults EG = 1.11 eV, XTI = 3 and
           N = 1, which the gate check confirms; (2) the input capacitance C_GS + C_GD
           of J1 at its junction voltages, C = C_0 / sqrt(1 - V/PB); (3) the voltage noise sqrt(8 k T / (3 g_m)),
           flat, since the card has no flicker-noise parameters. Each is compared with the look-up table's SPICE
           result. Analytic only; no simulator is run.
  cascode  The two 10-kOhm cases that SPICE finds unstable (680 pF and 1 nF), run again with the cascode J2 given a
           copy of the card whose CGD is 1 pF, the input JFET J1 and everything else unchanged. If the pole of R_D
           with J2's gate-drain capacitance is the cause, the phase margin recovers and the peaking goes.

Decks and raw files go to spice/runs/if3601_checks/ (not published), the results to
spice/results/if3601_checks.json. Run after hg_spice_lut.py, whose results file the split and cascode checks read.

Usage: python -B hg_if3601_checks.py [gate] [split] [cascode]      (no argument: all three)
"""
from __future__ import annotations

import copy
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

import hg_ltspice as hl
import hg_model as m
import hg_spice_lut as lut

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "spice" / "runs" / "if3601_checks"
OUT = ROOT / "spice" / "results" / "if3601_checks.json"
PART = "IF3601 composite"
K_B, Q_E, T_K = 1.380649e-23, 1.602176634e-19, 298.15     # the decks run at .temp 25
T_NOM = 300.15                                           # SPICE's default nominal temperature, 27 C
EG, XTI = 1.11, 3.0                                      # SPICE's JFET defaults; the card sets neither
R_GATE = 10e6
SI = {"": 1.0, "f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "meg": 1e6}


def card_params(card: str) -> dict:
    """Numeric parameters of a .model line, with SPICE's scale suffixes."""
    out = {}
    for key, num, suf in re.findall(r"(\w+)=([-+]?[\d.]+(?:[eE][-+]?\d+)?)([a-zA-Z]*)", card):
        out[key.upper()] = float(num) * SI[suf.lower()]
    return out


JF = lut.JFETS[PART]
P = card_params(JF["card"])
GMIN = card_params(JF["options"].replace("gmin", "GMIN"))["GMIN"]


def operating_point() -> dict:
    """J1's operating point in the composite of the look-up table, and the card's small-signal values there."""
    b = lut.composite_bias(PART)
    vgs, vx = b["vgs"], b["vx"]
    vgd = vgs - vx
    r = T_K / T_NOM
    is_t = P["IS"] * math.exp((r - 1) * EG / (K_B * T_K / Q_E)) * r ** XTI
    i_g = 2 * is_t + GMIN * (abs(vgs) + abs(vgd))
    cgs = P["CGS"] / math.sqrt(1 - vgs / P["PB"])
    cgd = P["CGD"] / math.sqrt(1 - vgd / P["PB"])
    return dict(vgs=vgs, vds=vx, vgd=vgd, gm=b["gm"], is_t=is_t, i_g=i_g, i_n=math.sqrt(2 * Q_E * i_g),
                cgs=cgs, cgd=cgd, e_n=math.sqrt(8 * K_B * T_K / (3 * b["gm"])))


def lut_cases() -> list[dict]:
    d = json.loads(lut.OUT.read_text(encoding="utf-8"))
    cs = d["cases"]
    return list(cs.values()) if isinstance(cs, dict) else list(cs)


# ------------------------------------------------------------------ gate
def check_gate() -> dict:
    op = operating_point()

    def deck(analysis: str) -> str:
        return "\n".join(["* IF3601-M gate shot-noise check", JF["card"], ".temp 25", JF["options"],
                          f"VDD d 0 {op['vds']:.6g}", f"VG gb 0 {op['vgs']:.6g}",
                          f"R1 g gb {R_GATE:g} noiseless", "J1 d g 0 IF3601M", analysis, ".end", ""])

    res = hl.run_lt(RUNS / "gate", "op", deck(".op"))
    v = dict(zip([n.lower() for n in res["names"]], res["data"][0]))
    i_g = (v["v(g)"] - op["vgs"]) / R_GATE                     # out of the gate, through R1
    nz = hl.run_lt(RUNS / "gate", "noise", deck(".noise V(g) VG dec 10 0.01 1"))
    f = nz["data"][:, 0].real
    on = np.abs(hl.col(nz, "V(onoise)"))
    expected = math.sqrt(2 * Q_E * abs(i_g)) * R_GATE
    from_noise = (on[0] / R_GATE) ** 2 / (2 * Q_E)              # the current whose shot noise LTspice applies
    out = dict(v_gs_V=op["vgs"], v_ds_V=op["vds"], i_g_from_drop_A=i_g, i_g_formula_A=op["i_g"],
               is_25C_A=op["is_t"], i_g_from_noise_A=from_noise, f_Hz=float(f[0]), onoise_V=float(on[0]),
               shot_times_R_V=expected, ratio=float(on[0] / expected))
    print(f"gate: V_GS = {op['vgs']:.4f} V, V_DS = {op['vds']:.4f} V, 25 C; IS(25 C) = {op['is_t'] * 1e12:.4f} pA; "
          f"I_G = {i_g * 1e12:.3f} pA from the drop, {op['i_g'] * 1e12:.3f} pA = 2 IS(25 C) + G_min (|V_GS| + "
          f"|V_GD|), {from_noise * 1e12:.3f} pA from the gate node's noise; at {f[0]:g} Hz the gate node shows "
          f"{on[0] * 1e9:.4f} nV/rtHz against sqrt(2 q I_G) x R = {expected * 1e9:.4f} nV/rtHz "
          f"(ratio {on[0] / expected:.4f})")
    return out


# ------------------------------------------------------------------ split
def delta_n(amp: m.Amp, k: dict) -> float:
    b = k["band_Hz"]
    f = np.logspace(0.0, math.log10(b), 4000)
    f[0], f[-1] = 1.0, b
    des = m.Design(amp, k["gain"], k["cf_pF"] * 1e-12, m.Source("pd", k["c_pF"] * 1e-12, np.inf),
                   c_stray=lut.C_STRAY)
    tot = des.noise(f)["total"]
    return 10 * math.log10(np.trapezoid(tot, f) / (m.FOUR_KT / k["gain"] * (b - 1.0)))


def check_split() -> list[dict]:
    op = operating_point()
    base = m.load_amps()[PART]
    a1 = copy.deepcopy(base)
    a1.in_pts = [(1.0, op["i_n"])]
    a2 = copy.deepcopy(a1)
    a2.c_in = op["cgs"] + op["cgd"]
    a3 = copy.deepcopy(a2)
    a3.en_pts = [(1.0, op["e_n"])]
    print(f"split: I_G(25 C) = {op['i_g'] * 1e12:.2f} pA, i_n = {op['i_n'] * 1e15:.3f} fA/rtHz (sweep "
          f"{base.in_(np.array([1.0]))[0] * 1e15:.2f}); C_GS + C_GD = {op['cgs'] * 1e12:.1f} + "
          f"{op['cgd'] * 1e12:.1f} = {(op['cgs'] + op['cgd']) * 1e12:.1f} pF (sweep {base.c_in * 1e12:.0f}); "
          f"e_n = {op['e_n'] * 1e9:.4f} nV/rtHz (sweep {base.en(np.array([100.0]))[0] * 1e9:.2f} at 100 Hz)")
    print(f"{'case':30s} {'stored':>7s} {'model':>7s} {'+i_n':>7s} {'+C_in':>7s} {'+e_n':>7s} {'SPICE':>7s}")
    rows = []
    for k in lut_cases():
        if k["part"] != PART or k["gain"] < 1e8:
            continue
        vals = [delta_n(a, k) for a in (base, a1, a2, a3)]
        rows.append(dict(case=k["case"], stored_model_dN_dB=k["model_dN_dB"], model_dN_dB=vals[0],
                         with_card_i_n_dB=vals[1], with_card_i_n_c_in_dB=vals[2], with_card_all_dB=vals[3],
                         spice_dN_dB=k["spice"]["dN_dB"]))
        print(f"{k['case']:30s} {k['model_dN_dB']:7.3f} " + " ".join(f"{x:7.3f}" for x in vals)
              + f" {k['spice']['dN_dB']:7.3f}")
    return rows


# ------------------------------------------------------------------ cascode
def check_cascode() -> list[dict]:
    want = ("10k_680pF_IF3601-composite", "10k_1000pF_IF3601-composite")
    rows = []
    for k in lut_cases():
        if k["case"] not in want:
            continue
        for small, tag in ((False, "card"), (True, "J2_CGD_1p")):
            def net(vi: int, ii: int, ip: int, an: str) -> str:
                t = lut.lt_net(k, vi, ii, ip, an)
                if small:
                    t = t.replace(JF["card"], JF["card"] + "\n"
                                  + JF["card"].replace("IF3601M NJF", "IF3601C NJF").replace("CGD=216p", "CGD=1p"))
                    t = t.replace("J2 d b2 x IF3601M", "J2 d b2 x IF3601C")
                return t

            folder = RUNS / "cascode" / f"{k['case']}_{tag}"
            zt = hl.run_lt(folder, "zt", net(0, 0, 1, f".ac dec {lut.PPD} 1 {lut.F_TOP:g}"))
            lv = hl.run_lt(folder, "loop_v", net(1, 0, 0, f".ac dec {lut.PPD} 1 {lut.F_LOOP:g}"))
            li = hl.run_lt(folder, "loop_i", net(0, 1, 0, f".ac dec {lut.PPD} 1 {lut.F_LOOP:g}"))
            tv = -hl.col(lv, "V(oa)") / hl.col(lv, "V(fb)")
            iv = hl.col(li, "I(Vinj)")
            t = (tv * iv - 1 + iv) / (tv - tv * iv + 2 - iv)
            lp = lut.loop_metrics_from_t(lv["data"][:, 0].real, t)
            f3, pk = lut.hs.f3_peak(zt["data"][:, 0].real, hl.col(zt, "V(oa)"))
            rows.append(dict(case=k["case"], cascode=tag, f3_Hz=f3, f3_over_B=f3 / k["band_Hz"], peak_dB=pk,
                             f_c_Hz=lp["f_c_Hz"], pm_deg=lp["pm_deg"]))
            print(f"cascode: {k['case']:28s} {tag:10s} f3 = {f3 / 1e3:8.1f} kHz ({f3 / k['band_Hz']:.3f} B), "
                  f"peak {pk:6.2f} dB, crossover {lp['f_c_Hz'] / 1e3:8.1f} kHz, PM {lp['pm_deg']:6.1f} deg")
    return rows


def main(argv: list[str]) -> None:
    todo = argv or ["gate", "split", "cascode"]
    res = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    res["about"] = ("Checks behind the IF3601 composite's rows of the SPICE look-up table: LTspice's gate shot "
                    "noise (gate), the analytic split of SPICE minus model (split), the cascode's C_GD at "
                    "10 kOhm (cascode); written by scripts_archive/hg_if3601_checks.py")
    for name in todo:
        res[name] = {"gate": check_gate, "split": check_split, "cascode": check_cascode}[name]()
    OUT.write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
