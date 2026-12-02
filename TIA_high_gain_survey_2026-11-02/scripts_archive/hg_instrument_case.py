"""The one case in which the variable-gain commercial amplifier is quieter (Section 6.10): 10 MOhm, B = 50 kHz, on
photodiodes of 220 pF to 1 nF. Analytic only (hg_model); no simulator is run.

For every part of the sweep this prints why it does or does not reach the band there, judged in three steps:
  own     the part's own design (hg_analysis.design_row): its bandwidth, its mid-band noise gain (C_node + C_F)/C_F and
          its DC open-loop gain over that noise gain, the ratio that Section 3.1 asks to be at least 10;
  held    the same part held to B by a larger C_F (hg_commercial_benchmark.held_to), with the same ratio recomputed at
          the held C_F, where the noise gain is lower;
  result  its excess noise over [1 Hz, B] where it qualifies (hg_commercial_benchmark.held_candidate), against the
          commercial amplifier's.
Tables 6.1-6.5 judge the open-loop-gain ratio on each part's OWN design; Tables 6.9, 6.10 and A.10b judge it on the
design that is built, the part held to B or its own design with a filter. The 'own' and 'held' columns show the ratio
both ways.

It then scales the discrete-JFET composites of Section 5.8, whose gain-bandwidth the sweep assumes to be 50 MHz, to
the gain-bandwidths listed in GBWS, and gives each the same three steps.

With the argument 'grid' it instead recomputes every cell of Table 6.10 twice, with the open-loop-gain ratio judged on
the design that is built (hg_recommendation.cell, as published) and, in addition, on the part's own design, and
lists every cell whose candidates, recommendation, secondary option or status differ between the two (about three
minutes). With 'benchmark' it does the same for Tables 6.9 and A.10b, with hg_commercial_benchmark.prefer_fet in
both. With 'datasheet' it works out what the
commercial amplifier's own datasheet numbers imply (Appendix C, item 25): its series input resistance and open-loop
gain from the DC input impedance, the gain-bandwidth that its 1-nF claim needs, and the summing-node capacitance
that its integrated open-input noise would take. Nothing is written in any mode.

Usage: python -B hg_instrument_case.py [grid | benchmark | datasheet]
"""
from __future__ import annotations

import copy
import math

import hg_model as m
from hg_analysis import C_STRAY, design_row
from hg_commercial_benchmark import (AMPS, PREPRODUCTION, commercial_dn, excess, held_candidate, held_to,
                                     setting)

GAIN = 1e7
CAPS_PF = (220.0, 330.0, 470.0, 680.0, 1000.0)
GBWS = (50e6, 100e6, 160e6, 250e6, 500e6, 1e9)
COMPOSITES = ("BF862 composite", "IF3601 composite", "LSK170 composite")


def assess(a: m.Amp, src: m.Source, band: float) -> dict:
    c_node = src.c_d + a.c_in + C_STRAY
    r = design_row(a, GAIN, src)
    out = {"amp": a.name, "own_f3": r["f3_Hz"], "own_cf_pF": r["cf_pF"], "own_ratio": r["a0_over_ng"],
           "own_stable": r["stable_vs_min_gain"]}
    if r["f3_Hz"] < band * 0.999:
        out["status"] = "own bandwidth below B"
        return out
    cf, met, d = held_to(a, GAIN, src, band, r["cf_pF"] * 1e-12)
    out.update(held_cf_pF=cf * 1e12, held_ratio=a.a0 / ((c_node + cf) / cf), held_ng_x=met["ng_at_fx"],
               held_dn=excess(d, met["f3"], src))
    cand = held_candidate(a, GAIN, src, band, r["cf_pF"] * 1e-12)
    out["cand"] = cand
    if cand is None:
        out["status"] = "fails the ratio even when held"
    elif r["a0_over_ng"] < 10 or not r["stable_vs_min_gain"]:
        out["status"] = "left out by its own design, qualifies when held"
    else:
        out["status"] = "qualifies"
    return out


def main() -> None:
    ln = setting("low_noise", GAIN)
    band = ln["bw_Hz"]
    print(f"G = 10 MOhm, B = {band:g} Hz (commercial amplifier, low-noise setting)")
    for c_pf in CAPS_PF:
        src = m.Source(f"{c_pf:g} pF", c_pf * 1e-12, math.inf)
        inst = commercial_dn(ln, GAIN, src, band)
        print(f"\nC_D = {c_pf:g} pF: commercial amplifier Delta N = {inst:.2f} dB")
        rows = []
        for name, a in AMPS.items():
            if name in PREPRODUCTION or (a.max_rf is not None and GAIN > a.max_rf * 1.0001):
                continue
            rows.append(assess(a, src, band))
        rows.sort(key=lambda r: (r.get("cand") is None, (r.get("cand") or {}).get("dN_dB", 99), -r["own_f3"]))
        for r in rows:
            held = ""
            if "held_cf_pF" in r:
                held = (f"held: C_F {r['held_cf_pF']:.3f} pF, A0/NG {r['held_ratio']:6.1f}, "
                        f"NG at crossover {r['held_ng_x']:7.1f}, dN {r['held_dn']:5.2f} dB")
            print(f"  {r['amp']:18s} own f3 {r['own_f3'] / 1e3:8.1f} kHz, C_F {r['own_cf_pF']:.3f} pF, "
                  f"A0/NG {r['own_ratio']:7.1f} | {held:70s} | {r['status']}")
        print(f"  composites at higher gain-bandwidth (the sweep assumes 50 MHz):")
        for name in COMPOSITES:
            for gbw in GBWS:
                a = copy.deepcopy(AMPS[name])
                a.gbw = gbw
                r = assess(a, src, band)
                dn = (r.get("cand") or {}).get("dN_dB")
                print(f"    {name:18s} GBW {gbw / 1e6:6.0f} MHz: own f3 {r['own_f3'] / 1e3:7.1f} kHz; "
                      + (f"held dN {dn:5.2f} dB ({inst - dn:+5.1f} dB against the instrument), "
                         f"A0/NG {r['held_ratio']:.0f}" if dn is not None else r["status"]))


def cell_own_rule(g: float, c_pf: float) -> dict:
    """hg_recommendation.cell with the open-loop-gain ratio also required of the part's own design."""
    import hg_recommendation as hr
    ln = setting("low_noise", g)
    band = ln["bw_Hz"]
    src = m.Source(f"{c_pf:g} pF", c_pf * 1e-12, math.inf)
    cands = []
    for name, a in AMPS.items():
        if name in PREPRODUCTION or (a.max_rf is not None and g > a.max_rf * 1.0001):
            continue
        c_node = src.c_d + a.c_in + C_STRAY
        if 1.5 * math.sqrt(a.gbw / (2 * math.pi * g * (c_node + hr.C_PAR))) < band:
            continue
        r = design_row(a, g, src)
        if r["a0_over_ng"] < 10 or not r["stable_vs_min_gain"] or r["f3_Hz"] < band * 0.999:
            continue
        c = held_candidate(a, g, src, band, r["cf_pF"] * 1e-12)
        if c is not None:
            c["i_err_85_A"] = r["i_err_85_A"]
            cands.append(c)
    cands.sort(key=lambda c: c["dN_dB"])
    return {"gain": g, "band_Hz": band, "c_pF": c_pf, "instrument_dN_dB": commercial_dn(ln, g, src, band),
            "candidates": cands}


def grid() -> None:
    import hg_recommendation as hr
    own = {"caps_pF": hr.CAPS_PF, "cells": [cell_own_rule(g, c) for g in hr.GAINS for c in hr.CAPS_PF]}
    built = {"caps_pF": hr.CAPS_PF, "cells": [hr.cell(g, c) for g in hr.GAINS for c in hr.CAPS_PF]}
    a, b = hr.choices(own), hr.choices(built)

    def tag(x: dict | None) -> str:
        return "–" if x is None else f"{x['amp']} {x['dN_dB']:.2f} dB" + (" (filter)" if x.get("via") == "filter" else "")

    n = 0
    for co, cn in zip(a, b):
        so = (co["status"], tag(co["recommended"]), tag(co["secondary"]))
        sn = (cn["status"], tag(cn["recommended"]), tag(cn["secondary"]))
        added = sorted({x["amp"] for x in cn["candidates"]} - {x["amp"] for x in co["candidates"]})
        if so != sn or added:
            n += 1
            print(f"G = {co['gain']:.0e} V/A, {co['c_pF']:6g} pF (instrument {co['instrument_dN_dB']:.2f} dB): "
                  f"newly admitted {added}")
            if so != sn:
                print(f"    own-design ratio:   {so[0]}, recommended {so[1]}, secondary {so[2]}")
                print(f"    built-design ratio: {sn[0]}, recommended {sn[1]}, secondary {sn[2]}")
    print(f"{n} of {len(a)} cells differ")


def benchmark() -> None:
    """Tables 6.9 and A.10b (hg_commercial_benchmark.best_at) with and without the open-loop-gain ratio of the
    part's own design as an admission condition; held_candidate checks the ratio at the built design in both."""
    from hg_commercial_benchmark import GAINS, SRCS, load_designs, prefer_fet

    rows = load_designs()

    def best(rf: float, src: m.Source, band: float, own_rule: bool) -> tuple[dict | None, dict | None]:
        pools = {"op_amp_production": [], "composite": []}
        for r in rows:
            if abs(r["rf"] / rf - 1) > 1e-9 or r["source"] != src.name or not r.get("stable_vs_min_gain", True):
                continue
            if own_rule and r["a0_over_ng"] < 10:
                continue
            if r["f3_Hz"] < band * 0.999:
                continue
            c = held_candidate(AMPS[r["amp"]], rf, src, band, r["cf_pF"] * 1e-12)
            if c is None:
                continue
            kinds = ["composite"] if "composite" in r["amp"] else (["op_amp_production"] if r["amp"] not in
                                                                    PREPRODUCTION else [])
            for k in kinds:
                pools[k].append(c)
        return prefer_fet(pools["op_amp_production"], rf), prefer_fet(pools["composite"], rf)

    def tag(x: dict | None) -> str:
        return "–" if x is None else f"{x['amp']} {x['dN_dB']:.2f} dB"

    for src in SRCS:
        for g in GAINS:
            ln = setting("low_noise", g)
            band = ln["bw_Hz"]
            old, new = best(g, src, band, True), best(g, src, band, False)
            if [tag(x) for x in old] != [tag(x) for x in new]:
                print(f"{src.name}, G = {g:.0e} V/A (instrument {commercial_dn(ln, g, src, band):.2f} dB): best op amp "
                      f"{tag(old[0])} -> {tag(new[0])}; best composite {tag(old[1])} -> {tag(new[1])}")


def datasheet() -> None:
    """What the commercial amplifier's own datasheet numbers imply (low-noise setting, data/commercial_amplifier.json).

    (1) The DC input impedance Z_in = R_s + R_F/(1 + A0): the lowest gains give the series resistance R_s, the
        highest the open-loop gain A0 of the current-to-voltage stage.
    (2) 'Bandwidth independent of detector capacitance up to 1 nF': the gain-bandwidth of that stage for which its
        natural frequency sqrt(GBW / (2 pi R_F C_T)) on 1 nF is k times the band, GBW = 2 pi R_F C_T (k B)^2, with
        C_T = 1 nF + 5 pF + C_F and C_F = 1/(2 pi R_F B); and the open-loop-gain ratio A0/NG there.
    (3) The integrated input noise, measured with the input open: if the density were the spot value plus a flat
        e_n = 4 nV/rtHz acting on an effective summing-node capacitance C_eff, a Butterworth response of order n
        would give i_int^2 = (i_spot^2 - (e_n w_spot C_eff)^2) c0 B + e_n^2 (2 pi C_eff)^2 c2 B^3, with
        c0 = (pi/2n)/sin(pi/2n) and c2 = (pi/2n)/sin(3 pi/2n). Solved for C_eff, against the 5 pF the datasheet
        lists beside the input impedance.
    """
    import json
    ca = json.loads((m.DATA / "commercial_amplifier.json").read_text(encoding="utf-8"))
    ln = ca["low_noise"]
    e_n, c_in = ca["e_n_V_per_rtHz"], ca["c_in_F"]
    gains, z = ln["gain_V_per_A"], ln["z_in_dc_Ohm"]
    r_s = z[0]
    print(f"(1) series resistance from the lowest gains: {r_s:g} Ohm")
    for g, zi in zip(gains, z):
        if zi - r_s > 1.0:
            a0 = g / (zi - r_s) - 1
            print(f"    G = {g:.0e}: Z_in = {zi:g} Ohm -> A0 = {a0:.3g} ({20 * math.log10(a0):.1f} dB)")
    print("(2) gain-bandwidth for a natural frequency of k B on 1 nF, and A0/NG with A0 = 1e5:")
    for g, b in zip(gains, ln["bw_Hz"]):
        cf = 1 / (2 * math.pi * g * b)
        ct = 1e-9 + c_in + cf
        need = [2 * math.pi * g * ct * (k * b) ** 2 for k in (1, 2, 3)]
        print(f"    G = {g:.0e}, B = {b / 1e3:g} kHz: C_F {cf * 1e12:.3f} pF, GBW for k = 1, 2, 3: "
              + ", ".join(f"{x / 1e6:.0f} MHz" for x in need) + f"; A0/NG = {1e5 / ((ct + cf) / cf):.1f}")
    print("(3) effective summing-node capacitance implied by the integrated open-input noise (e_n = 4 nV/rtHz):")
    for g, b, i_s, f_s, i_i in zip(gains, ln["bw_Hz"], ln["i_spot_A_per_rtHz"], ln["f_spot_Hz"], ln["i_int_A"]):
        out = []
        for n in (2, 4):
            c0 = (math.pi / (2 * n)) / math.sin(math.pi / (2 * n))
            c2 = (math.pi / (2 * n)) / math.sin(3 * math.pi / (2 * n))
            num = i_i ** 2 - i_s ** 2 * c0 * b
            den = e_n ** 2 * (2 * math.pi) ** 2 * (c2 * b ** 3 - f_s ** 2 * c0 * b)
            out.append(f"n = {n}: " + (f"{math.sqrt(num / den) * 1e12:7.0f} pF" if num > 0 else "  none"))
            if n == 2:
                cf = 1 / (2 * math.pi * g * b)
                pred = math.sqrt(i_s ** 2 * c0 * b + e_n ** 2 * (2 * math.pi * (c_in + cf)) ** 2 * c2 * b ** 3)
        print(f"    G = {g:.0e}: integrated {i_i * 1e12:9.3g} pA, spot x sqrt(noise bandwidth, n = 2) "
              f"{i_s * math.sqrt((math.pi / 4) / math.sin(math.pi / 4) * b) * 1e12:9.3g} pA, with 5 pF "
              f"{pred * 1e12:9.3g} pA; C_eff " + "; ".join(out))


if __name__ == "__main__":
    import sys
    if "grid" in sys.argv[1:]:
        grid()
    elif "benchmark" in sys.argv[1:]:
        benchmark()
    elif "datasheet" in sys.argv[1:]:
        datasheet()
    else:
        main()
