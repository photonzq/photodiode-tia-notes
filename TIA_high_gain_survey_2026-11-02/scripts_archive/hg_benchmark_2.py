"""Benchmark 2 (Section 6.11, Appendix A.12): the sweep's designs against a low-noise current preamplifier with a
switched gain of 1 pA/V to 1 mA/V, as its manual gives it (data/benchmark_2.json).

1. The manual's settings. For each sensitivity S = 1/G and each of the two gain modes compared here, low noise and
   high bandwidth, the manual gives the -3 dB bandwidth B and the average input noise density i_spec, typical, for
   a 100-pF source of infinite resistance with the front-panel compensation set for a flat response.
2. The front end behind each setting. The manual does not state it; it follows from four of its statements. The
   DC input impedance column names the resistor group of the low-noise setting, since the series input resistor is
   R_F/1000 of its group. Within a group the two decades are the resistor returned directly (k = 1) and through the
   T-network (k = 1 + 1.82 kOhm/200 Ohm = 10.1). The high-bandwidth mode takes the front end of the next smaller
   gain and makes up a factor of 10 after the filters, which the manual states and which its table bears out: from
   1 uA/V to 1 nA/V each high-bandwidth setting has the bandwidth and the noise of the low-noise setting one decade
   below. The op amp follows the manual's allocation table. Where a choice remains, the bandwidth decides: the
   compensation fraction alpha that gives B on 100 pF must lie between its minimum, 402/(2000 + 402), and 1.
   CONFIG holds the result; check_configs() prints the alternatives it rules out.
3. The front end as a circuit, in the two-port form of Section 2.1: y11 = 1/R_x + j w C_x and y_f = 1/(k R_x) +
   j w alpha C_x, since the capacitor's far end follows alpha V_out and the resistor's far end V_out/k; the source
   reaches the summing node through the series resistor R_s. Its noise is the resistor's 4kT/R_x, the op amp's
   current noise, its voltage noise on the node, the series resistor's Johnson noise on the source and the later
   stages' noise, taken as the manual's 100 nV/rtHz at the front end's output, all referred to the photocurrent.
4. The instrument with another photodiode, Eq. (30d) of the note: the manual's average density, with the
   capacitance-dependent part of the circuit's noise (the voltage noise on the node and the series resistor's
   noise on the source) replaced by its value on that photodiode, and the photodiode's shunt noise added, as
   Eq. (30c) does for benchmark 1. Its bandwidth there is the circuit's, with alpha raised where the response would
   otherwise peak by more than it does on 100 pF (and by more than 0.1 dB), scaled by the ratio of the manual's B
   to the circuit's bandwidth on 100 pF.
5. The sweep's designs: every part in production whose own design reaches B is held to B on the same photodiode
   (hg_commercial_benchmark.held_candidate); the quietest op amp and the quietest discrete-JFET composite are kept
   (prefer_fet), and the quietest design at its own bandwidth.
6. The manual's noise graphs (data/benchmark_2.json, noise_graphs): the flat level of each curve against the table
   and against the circuit's input-referred density at the middle of the flat range, in Table A.12a and Figure A.4;
   with --graphs, the circuit at every point read from the graphs, as the graphs show it (output noise over the
   nominal transimpedance) and referred to the input.

Writes data/results/benchmark_2.json, data/results/note_tables/table_6_11.md and figures/fig_benchmark_2.{png,pdf};
table_a12a(), table_a12b(), table_a12c() and figure_a4_markdown() serve hg_appendix_tables.py.

Analytic only: benchmark 2's circuit and the sweep's designs are calculated with hg_model.py (the two-port model of
Section 2.1 with data-sheet values); no SPICE simulator is run.

Usage: python -B hg_benchmark_2.py [--reuse | --check | --graphs | --verify]
  --reuse   redraws the table and the figure from the saved results
  --check   prints the front ends that the bandwidth rules out (point 2)
  --graphs  prints the circuit against the manual's noise graphs (point 6)
  --verify  recomputes three settings from scratch and compares them with the saved results
"""
from __future__ import annotations

import json
import math
import re
import sys

import matplotlib
import numpy as np

import hg_model as m
from hg_analysis import C_PAR, C_STRAY, SOURCES, design_row
from hg_commercial_benchmark import (AMPS, COLORS, F, PREPRODUCTION, SHORT, band_grid, configure_plot_style,
                                     eligible, floor, held_candidate, load_designs, prefer_fet)
from hg_tables import eng

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import LogFormatterMathtext  # noqa: E402

B2 = json.loads((m.DATA / "benchmark_2.json").read_text(encoding="utf-8"))
RESULTS = m.DATA / "results" / "benchmark_2.json"
TABLE = m.DATA / "results" / "note_tables" / "table_6_11.md"
FIG = m.DATA.parent / "figures" / "fig_benchmark_2"
GAINS = [1e4, 1e5, 1e6, 1e7, 1e8, 1e9]
MODES = ("low_noise", "high_bw")
MODE_NAME = {"low_noise": "low noise", "high_bw": "high bandwidth"}
SRC_100 = m.Source("100 pF, infinite resistance", 100e-12, math.inf)
SRCS = [SRC_100, SOURCES[0], SOURCES[2]]          # the manual's source, the 20-pF and the 380-pF photodiodes
FE = B2["front_end"]
K_T = 1.0 + FE["t_network_series_ohm"] / FE["t_network_shunt_ohm"]
ALPHA_MIN = FE["compensation_bottom_resistor_ohm"] / (FE["compensation_potentiometer_ohm"]
                                                      + FE["compensation_bottom_resistor_ohm"])
E_POST = B2["later_stage_noise_V_per_rtHz"]

# the front end of each setting: (resistor group, k); see point 2 of the docstring and check_configs()
CONFIG = {
    (1e4, "low_noise"): ("1k", 1.0), (1e4, "high_bw"): ("1k", 1.0),
    (1e5, "low_noise"): ("100k", 1.0), (1e5, "high_bw"): ("1k", 1.0),
    (1e6, "low_noise"): ("100k", K_T), (1e6, "high_bw"): ("100k", 1.0),
    (1e7, "low_noise"): ("10M", 1.0), (1e7, "high_bw"): ("100k", K_T),
    (1e8, "low_noise"): ("10M", K_T), (1e8, "high_bw"): ("10M", 1.0),
    (1e9, "low_noise"): ("1G", 1.0), (1e9, "high_bw"): ("10M", K_T),
}


def op_amp(name: str) -> m.Amp:
    d = B2["op_amps"][name]
    return m.Amp(name=name, gbw=d["gbw_Hz"], min_gain=1.0, en_pts=[tuple(p) for p in d["en_pts"]],
                 in_pts=[tuple(p) for p in d["in_pts"]], c_in=d["c_diff_F"] + d["c_cm_F"], ib_typ=d["ib_typ_A"],
                 ib_max25=d["ib_max_A"], input="JFET", a0=d["a0"])


OPS = {n: op_amp(n) for n in B2["op_amps"]}


def manual(g: float, mode: str) -> dict:
    """The manual's values for the transimpedance g in one mode."""
    i = next(j for j, s in enumerate(B2["sensitivity_A_per_V"]) if abs(s * g - 1) < 1e-9)
    alloc = B2["op_amp_allocation"][mode][i]
    return {"bw_Hz": B2[f"bw_{mode}_Hz"][i], "i_spec": B2[f"noise_{mode}_A_per_rtHz"][i],
            "z_in_ohm": B2["dc_input_impedance_ohm"][i], "op_amp": B2["op_amp_allocation"][f"op_amp_{alloc}"]}


def graph(g: float, mode: str) -> dict | None:
    """The manual's noise curve for the transimpedance g in one mode, or None where the manual draws none."""
    for c in B2["noise_graphs"]["curves"]:
        if c["mode"] == mode and abs(c["sensitivity_A_per_V"] * g - 1) < 1e-9:
            return c
    return None


def group(name: str) -> dict:
    j = FE["groups"].index(name)
    return {"name": name, "rx": FE["feedback_resistor_ohm"][j], "cx": FE["compensation_capacitor_F"][j],
            "rs": FE["series_input_resistor_ohm"][j]}


# ------------------------------------------------------------------ the front end as a circuit
class FrontEnd(m.Design):
    """The instrument's input stage: feedback resistor R_x (rf) with the capacitor C_x (cf) across it, whose far end
    follows alpha V_out; the T-network factor k; the series input resistor r_s; the later stages' noise e_post at
    the front end's output."""

    def __init__(self, amp: m.Amp, rx: float, cx: float, src: m.Source, k: float = 1.0, alpha: float = 1.0,
                 r_s: float = 0.0, e_post: float = E_POST):
        super().__init__(amp, rx, cx, src, c_stray=C_STRAY)
        self.k, self.alpha, self.r_s, self.e_post = k, alpha, r_s, e_post

    def y_src(self, w):
        g_sh = 0.0 if not np.isfinite(self.src.r_sh) else 1.0 / self.src.r_sh
        return g_sh + 1j * w * self.src.c_d

    def through(self, w):
        """The fraction of the photocurrent that the series resistor lets reach the summing node."""
        return 1.0 / (1.0 + self.r_s * self.y_src(w))

    def node(self, w):
        y_s = self.y_src(w) * self.through(w) + 1j * w * (self.amp.c_in + self.c_stray)
        y11 = 1.0 / self.rf + 1j * w * self.cf
        y_f = 1.0 / (self.k * self.rf) + 1j * w * self.alpha * self.cf
        return y_s, y11, y_f

    def zt(self, f):
        w = 2.0 * math.pi * np.asarray(f, dtype=float)
        return super().zt(f) * self.through(w)

    def noise(self, f):
        """Input-referred noise power densities, A^2/Hz, referred to the photocurrent."""
        f = np.asarray(f, dtype=float)
        w = 2.0 * math.pi * f
        y_s, y11, _ = self.node(w)
        t2 = np.abs(self.through(w)) ** 2
        g_sh = 0.0 if not np.isfinite(self.src.r_sh) else 1.0 / self.src.r_sh
        out = {
            "R_x": m.FOUR_KT * np.real(y11) / t2,
            "shunt": np.full_like(f, m.FOUR_KT * g_sh),
            "i_n": self.amp.in_(f) ** 2 / t2,
            "e_n": self.amp.en(f) ** 2 * np.abs(y_s + y11) ** 2 / t2,
            "r_s": m.FOUR_KT * self.r_s * np.abs(self.y_src(w)) ** 2,
            "post": self.e_post ** 2 / np.abs(self.zt(f)) ** 2,
        }
        out["total"] = out["R_x"] + out["shunt"] + out["i_n"] + out["e_n"] + out["r_s"] + out["post"]
        return out


def front_end(g: float, mode: str, src: m.Source, alpha: float, cfg: tuple | None = None) -> FrontEnd:
    gname, k = cfg or CONFIG[(g, mode)]
    gr = group(gname)
    return FrontEnd(OPS[manual(g, mode)["op_amp"]], gr["rx"], gr["cx"], src, k=k, alpha=alpha, r_s=gr["rs"])


def f3_peak(d: FrontEnd) -> tuple[float, float]:
    met = m.response_metrics(d, F)
    return met["f3"], met["peak_db"]


def alpha_for(g: float, mode: str, band: float, cfg: tuple | None = None) -> dict:
    """The compensation fraction that gives the bandwidth band on 100 pF, by bisection; None outside its range."""
    lo, hi = ALPHA_MIN, 1.0
    f_lo, _ = f3_peak(front_end(g, mode, SRC_100, lo, cfg))
    f_hi, _ = f3_peak(front_end(g, mode, SRC_100, hi, cfg))
    if not (f_hi <= band <= f_lo):
        return {"alpha": None, "f3_alpha_min_Hz": f_lo, "f3_alpha_1_Hz": f_hi}
    for _ in range(50):
        mid = math.sqrt(lo * hi)
        f3, _ = f3_peak(front_end(g, mode, SRC_100, mid, cfg))
        lo, hi = (mid, hi) if f3 > band else (lo, mid)
    a = math.sqrt(lo * hi)
    f3, pk = f3_peak(front_end(g, mode, SRC_100, a, cfg))
    return {"alpha": a, "f3_Hz": f3, "peak_dB": pk, "f3_alpha_min_Hz": f_lo, "f3_alpha_1_Hz": f_hi}


def check_configs() -> None:
    """The alternatives that the bandwidth rules out: for each setting, every front end of the resistor group of
    the DC input impedance column, or one group lower, and both k, with the alpha that would give the manual's B."""
    for g in GAINS:
        for mode in MODES:
            band = manual(g, mode)["bw_Hz"]
            print(f"G = {g:.0e} V/A, {MODE_NAME[mode]}, B = {eng(band, 'Hz')}:")
            for gname in FE["groups"]:
                for k in (1.0, K_T):
                    gain_fe = group(gname)["rx"] * k
                    if not 0.98 <= g / gain_fe <= 101.0:
                        continue
                    a = alpha_for(g, mode, band, (gname, k))
                    mark = "  <- CONFIG" if (gname, k) == CONFIG[(g, mode)] else ""
                    txt = (f"alpha {a['alpha']:.3f}" if a["alpha"] else
                           f"out of range (alpha_min: {eng(a['f3_alpha_min_Hz'], 'Hz')}, "
                           f"alpha 1: {eng(a['f3_alpha_1_Hz'], 'Hz')})")
                    print(f"   {gname:5s} k = {k:5.2f}, then x{g / gain_fe:6.1f}: {txt}{mark}")


# ------------------------------------------------------------------ the instrument's noise and bandwidth
def cap_part(d: FrontEnd, f: np.ndarray) -> np.ndarray:
    n = d.noise(f)
    return n["e_n"] + n["r_s"]


def instrument(g: float, mode: str, src: m.Source, cal: dict) -> dict:
    """Benchmark 2 on the photodiode src (point 4 of the docstring)."""
    man = manual(g, mode)
    a100 = cal["alpha"]
    d100 = front_end(g, mode, SRC_100, a100)
    f3_100, pk_100 = cal["f3_Hz"], cal["peak_dB"]
    alpha, d = a100, front_end(g, mode, src, a100)
    f3, pk = f3_peak(d)
    limit = max(pk_100, 0.1)
    if pk > limit + 1e-3:
        lo, hi = a100, 1.0
        if f3_peak(front_end(g, mode, src, hi))[1] > limit:
            alpha = 1.0
        else:
            for _ in range(40):
                mid = 0.5 * (lo + hi)
                lo, hi = (lo, mid) if f3_peak(front_end(g, mode, src, mid))[1] <= limit else (mid, hi)
            alpha = hi
        d = front_end(g, mode, src, alpha)
        f3, pk = f3_peak(d)
    band = man["bw_Hz"] * f3 / f3_100
    fn = band_grid(man["bw_Hz"])
    avg_cap_100 = m.integrate(fn, cap_part(d100, fn), 1.0, man["bw_Hz"]) / (man["bw_Hz"] - 1.0)
    flat = man["i_spec"] ** 2 - avg_cap_100
    fb = band_grid(band)
    g_sh = 0.0 if not np.isfinite(src.r_sh) else 1.0 / src.r_sh
    s_c = flat + cap_part(d, fb) + m.FOUR_KT * g_sh
    dn = 10 * math.log10(m.integrate(fb, s_c, 1.0, band) / floor(g, src, band))
    out = {"band_Hz": band, "alpha": alpha, "peak_dB": pk, "dN_dB": dn, "flat_A2_per_Hz": flat}
    # the circuit alone: its own noise over the same band, the later stages included
    nc = d.noise(fb)
    tot = m.integrate(fb, nc["total"], 1.0, band)
    out["circuit_dN_dB"] = 10 * math.log10(tot / floor(g, src, band))
    out["circuit_share"] = {kk: m.integrate(fb, nc[kk], 1.0, band) / tot
                            for kk in ("R_x", "shunt", "i_n", "e_n", "r_s", "post")}
    return out


# ------------------------------------------------------------------ the sweep's designs
def rows_for(g: float, src: m.Source, sweep: list[dict], cache: dict) -> list[dict]:
    """The designs of every part at this transimpedance and photodiode: the sweep's own on its photodiodes, and the
    same rules (hg_analysis.design_row) on the 100-pF source."""
    if src.name != SRC_100.name:
        return eligible(sweep, g, src, own=False)
    if g not in cache:
        rows = []
        for name, a in AMPS.items():
            if name in PREPRODUCTION or (a.max_rf is not None and g > a.max_rf * 1.0001):
                continue
            rows.append(design_row(a, g, src))
        cache[g] = rows
    return [r for r in cache[g] if r["stable_vs_min_gain"]]


def ours(g: float, src: m.Source, band: float, rows: list[dict]) -> dict:
    pools = {"op_amp": [], "composite": []}
    for r in rows:
        if r["amp"] in PREPRODUCTION or r["f3_Hz"] < band * 0.999:
            continue
        cand = held_candidate(AMPS[r["amp"]], g, src, band, r["cf_pF"] * 1e-12)
        if cand is None:
            continue
        pools["composite" if "composite" in r["amp"] else "op_amp"].append(cand)
    out = {k: prefer_fet(p, g) for k, p in pools.items()}
    own = [r for r in rows if r["amp"] not in PREPRODUCTION and r["a0_over_ng"] >= 10]
    if own:
        q = min(own, key=lambda r: r["dN_vs_detector_dB"])
        out["quietest_own"] = {"amp": q["amp"], "f3_Hz": q["f3_Hz"], "dN_dB": q["dN_vs_detector_dB"]}
    return out


def compute() -> dict:
    sweep = load_designs()
    cache: dict = {}
    res = {"about": "Section 6.11 and Appendix A.12; hg_benchmark_2.py. Benchmark 2 as its manual gives it, its front "
                    "end reconstructed from the manual's schematic, and the sweep's designs held to its bandwidths.",
           "k_T": K_T, "alpha_min": ALPHA_MIN, "e_post_V_per_rtHz": E_POST, "settings": []}
    for g in GAINS:
        for mode in MODES:
            man = manual(g, mode)
            gname, k = CONFIG[(g, mode)]
            gr = group(gname)
            cal = alpha_for(g, mode, man["bw_Hz"])
            if cal["alpha"] is None:
                raise SystemExit(f"no alpha gives B at G = {g:.0e}, {mode}")
            e = {"gain": g, "mode": mode, "manual": man, "group": gname, "rx_ohm": gr["rx"], "k": k,
                 "cx_F": gr["cx"], "rs_ohm": gr["rs"], "front_end_gain": gr["rx"] * k,
                 "later_gain": g / (gr["rx"] * k), "alpha": cal["alpha"], "alpha_cx_F": cal["alpha"] * gr["cx"],
                 "circuit_peak_dB": cal["peak_dB"], "sources": {}}
            for src in SRCS:
                inst = instrument(g, mode, src, cal)
                rows = rows_for(g, src, sweep, cache)
                e["sources"][src.name] = {"instrument": inst, "ours": ours(g, src, inst["band_Hz"], rows)}
                o = e["sources"][src.name]["ours"]
                print(f"G = {g:.0e}, {MODE_NAME[mode]:14s} {src.name[:22]:22s} B {eng(inst['band_Hz'], 'Hz'):>9s} "
                      f"alpha {inst['alpha']:.3f}: manual dN {inst['dN_dB']:5.1f} dB, circuit {inst['circuit_dN_dB']:5.1f} dB"
                      f" | op amp {o['op_amp']['amp'] if o['op_amp'] else '-'} "
                      f"{o['op_amp']['dN_dB'] if o['op_amp'] else float('nan'):.2f} dB | composite "
                      f"{o['composite']['amp'] if o['composite'] else '-'} "
                      f"{o['composite']['dN_dB'] if o['composite'] else float('nan'):.2f} dB", flush=True)
            res["settings"].append(e)
    return res


# ------------------------------------------------------------------ tables
def _part(c: dict | None) -> str:
    if not c:
        return "–"
    via = " with a filter" if c.get("via") == "filter" else ""
    return f"{c['amp']}{via}, {c['dN_dB']:.1f} dB"


def _fe(e: dict) -> str:
    rx = eng(e["rx_ohm"], "Ω")
    t = f"{rx} × {e['k']:.1f}" if e["k"] > 1 else rx
    later = f", then ×{e['later_gain']:.0f}" if e["later_gain"] > 1.5 else ""
    return f"{t}{later}; {e['manual']['op_amp']}"


def table_6_11(res: dict) -> str:
    out = ["| Transimpedance $G$ | Mode | Input stage (reconstructed) | $B$ | Benchmark 2, $\\Delta N$: manual's table; "
           "circuit | "
           "Best op amp held to $B$ | Best composite held to $B$ | Quietest design at its own bandwidth |",
           "|---|---|---|---|---|---|---|---|"]
    for e in res["settings"]:
        s = e["sources"][SRC_100.name]
        i, o = s["instrument"], s["ours"]
        q = o.get("quietest_own")
        qs = f"{q['amp']}, {eng(q['f3_Hz'], 'Hz')}, {q['dN_dB']:.1f} dB" if q else "–"
        out.append(f"| {eng(e['gain'], 'Ω')} | {MODE_NAME[e['mode']]} | {_fe(e)} | {eng(i['band_Hz'], 'Hz')} | "
                   f"{i['dN_dB']:.1f}; {i['circuit_dN_dB']:.1f} dB | {_part(o['op_amp'])} | {_part(o['composite'])} | "
                   f"{qs} |")
    return "\n".join(out) + "\n"


TERM = {"R_x": "$R_x$", "i_n": "current noise", "e_n": "voltage noise", "r_s": "$R_s$", "post": "later stages",
        "shunt": "shunt"}


def graph_vs_circuit(e: dict) -> dict | None:
    """The manual's curve for one setting: its flat level and the excess over the floor of the 100-pF source that
    this level means, and the circuit's input-referred density at the middle (in log f) of the flat range."""
    c = graph(e["gain"], e["mode"])
    if c is None:
        return None
    out = {"curve": c, "flat_A_per_rtHz": c["flat_A_per_rtHz"]}
    if c["flat_A_per_rtHz"] is not None:
        f_mid = math.sqrt(c["flat_range_Hz"][0] * c["flat_range_Hz"][1])
        d = front_end(e["gain"], e["mode"], SRC_100, e["alpha"])
        out.update({"f_mid_Hz": f_mid,
                    "dN_dB": 20 * math.log10(c["flat_A_per_rtHz"] / math.sqrt(m.FOUR_KT / e["gain"])),
                    "circuit_A_per_rtHz": float(np.sqrt(d.noise(np.array([f_mid]))["total"][0]))})
    return out


def table_a12a(res: dict | None = None) -> str:
    res = res or load_results()
    cap = ("*Table A.12a. Benchmark 2 of Section 6.11 setting by setting, at the transimpedances $G$ of this note: "
           "the bandwidth $B$ and the average input noise density $i_{spec}$ that its manual's table gives for a "
           "100-pF source with the response set flat, the op amp of its allocation table and its DC input impedance, "
           "and the input stage reconstructed from its schematic and parts list (Section 6.11). The input stage has "
           "a feedback resistor $R_x$, returned directly ($k$ = 1) or through the T-network ($k$ = 10.1); a capacitor "
           "$C_x$ across $R_x$, driven by the fraction $\\alpha$ of the output that the front-panel compensation sets, "
           "here fitted so that the circuit gives $B$ on 100 pF, which makes $\\alpha C_x$ the effective feedback "
           "capacitance; and the series input resistor $R_s = R_x/1000$. 'Later gain' is the gain of the stages that "
           "follow the input stage. Manual (revision of August 2015) [D38]; AD743 [D39] and AD546 [D40] data sheets; "
           "`hg_benchmark_2.py`.*")
    out = [cap, "",
           "| $G$ | Mode | $B$ | $i_{spec}$ | Op amp | DC input impedance | Input stage: $R_x$, $k$; later gain | "
           "$C_x$; $\\alpha$; $\\alpha C_x$ | $R_s$ |",
           "|---|---|---|---|---|---|---|---|---|"]
    for e in res["settings"]:
        man = e["manual"]
        out.append(f"| {eng(e['gain'], 'Ω')} | {MODE_NAME[e['mode']]} | {eng(man['bw_Hz'], 'Hz')} | "
                   f"{eng(man['i_spec'], 'A/√Hz')} | {man['op_amp']} | {eng(man['z_in_ohm'], 'Ω')} | "
                   f"{eng(e['rx_ohm'], 'Ω')}, {e['k']:.1f}; ×{e['later_gain']:.0f} | {eng(e['cx_F'], 'F')}; "
                   f"{e['alpha']:.2f}; {eng(e['alpha_cx_F'], 'F')} | {eng(e['rs_ohm'], 'Ω')} |")
    return "\n".join(out) + "\n"


def table_a12b(res: dict | None = None) -> str:
    res = res or load_results()
    cap = ("*Table A.12b. Benchmark 2's noise on the 100-pF source three ways: the average density $i_{spec}$ of its "
           "manual's table; the flat level of its manual's graph of current noise against frequency, which shows four "
           "sensitivities in each mode, read from a render, with the frequencies over which the curve is flat; and its "
           "reconstructed input stage, whose input-referred density is given at the middle of the graph's flat range "
           "and whose excess noise $\\Delta N$ is taken over [1 Hz, $B$]. Each $\\Delta N$ is against the floor "
           "$4k_BT/G$ of the transimpedance; for a flat density it is $20\\log_{10}$ of the density over "
           "$\\sqrt{4k_BT/G}$. The last column names the circuit's largest noise term and its share of the noise over "
           "the band. The later stages are taken at the manual's 100 nV/√Hz at the input stage's output in every "
           "setting (Section 6.11). `hg_benchmark_2.py`.*")
    out = [cap, "",
           "| $G$ | Mode | Manual's table: $i_{spec}$; $\\Delta N$ | Manual's graph, flat part: level (range); "
           "$\\Delta N$ | Circuit: density in the graph's range; $\\Delta N$ over $B$ | Circuit's largest term |",
           "|---|---|---|---|---|---|"]
    for e in res["settings"]:
        man, i = e["manual"], e["sources"][SRC_100.name]["instrument"]
        top = max(i["circuit_share"], key=i["circuit_share"].get)
        gv = graph_vs_circuit(e)
        if gv is None:
            g_cell, c_dens = "not drawn", "–"
        elif gv["flat_A_per_rtHz"] is None:
            pts = gv["curve"]["points"]
            g_cell = (f"no flat part: {eng(pts[0][1], 'A/√Hz')} at {eng(pts[0][0], 'Hz')} falling to "
                      f"{eng(pts[3][1], 'A/√Hz')} at {eng(pts[3][0], 'Hz')}")
            c_dens = "–"
        else:
            lo, hi = gv["curve"]["flat_range_Hz"]
            g_cell = (f"{eng(gv['flat_A_per_rtHz'], 'A/√Hz')} ({eng(lo, 'Hz')}–{eng(hi, 'Hz')}); "
                      f"{gv['dN_dB']:.1f} dB")
            c_dens = eng(gv["circuit_A_per_rtHz"], "A/√Hz")
        out.append(keep_units(f"| {eng(e['gain'], 'Ω')} | {MODE_NAME[e['mode']]} | {eng(man['i_spec'], 'A/√Hz')}; "
                              f"{i['dN_dB']:.1f} dB | {g_cell} | {c_dens}; {i['circuit_dN_dB']:.1f} dB | "
                              f"{TERM[top]}, {100 * i['circuit_share'][top]:.0f} % |"))
    return "\n".join(out) + "\n"


def keep_units(row: str) -> str:
    """A non-breaking space between each number and its unit, so that narrow columns do not split them (as in
    Table A.11)."""
    return re.sub(r"(?<=\d) (?=[A-Za-zµΩ%])", " ", row)


def table_a12c(res: dict | None = None) -> str:
    res = res or load_results()
    cap = ("*Table A.12c. The sweep's designs against benchmark 2 on the 20-pF and 380-pF silicon photodiodes, in "
           "both of its modes. Benchmark 2's bandwidth $B$ is that of its reconstructed circuit on the photodiode, "
           "with the compensation raised where the response would otherwise peak, scaled to its manual's bandwidth "
           "on 100 pF. Its excess noise $\\Delta N$ over [1 Hz, $B$], against the floor of the transimpedance and "
           "the photodiode, is given two ways: from the manual's table carried over to the photodiode by Eq. (30d), "
           "and from the reconstructed circuit alone. The designs are held to $B$ as in Table 6.11; \"with a "
           "filter\" as in Table 6.9. `hg_benchmark_2.py`.*")
    out = [cap, "",
           "| Photodiode | $G$ | Mode | $B$ | Benchmark 2, $\\Delta N$: Eq. (30d); circuit | Best op amp held to $B$ | "
           "Best composite held to $B$ |", "|---|---|---|---|---|---|---|"]
    for src in SRCS[1:]:
        for e in res["settings"]:
            s = e["sources"][src.name]
            i, o = s["instrument"], s["ours"]
            out.append(f"| {SHORT[src.name]} | {eng(e['gain'], 'Ω')} | {MODE_NAME[e['mode']]} | "
                       f"{eng(i['band_Hz'], 'Hz')} | {i['dN_dB']:.1f}; {i['circuit_dN_dB']:.1f} dB | "
                       f"{_part(o['op_amp'])} | {_part(o['composite'])} |")
    return "\n".join(out) + "\n"


def graph_check() -> None:
    """The circuit at every point read from the manual's graphs: as the graphs show it (the output noise over the
    nominal transimpedance, which falls with the response) and referred to the input."""
    res = load_results()
    for e in res["settings"]:
        c = graph(e["gain"], e["mode"])
        if c is None:
            continue
        d = front_end(e["gain"], e["mode"], SRC_100, e["alpha"])
        f = np.array([p[0] for p in c["points"]], dtype=float)
        n = d.noise(f)
        tot = np.sqrt(n["total"])
        shown = tot * np.abs(d.zt(f)) / (e["rx_ohm"] * e["k"])      # the response of the front end, normalised
        print(f"G = {e['gain']:.0e} V/A, {MODE_NAME[e['mode']]}: floor {math.sqrt(m.FOUR_KT / e['gain']) * 1e15:.2f} fA/rtHz")
        for (ff, gv), sh, ti in zip(c["points"], shown, tot):
            print(f"   {ff:8g} Hz: graph {gv * 1e15:9.4g} fA | circuit as drawn {sh * 1e15:9.4g} fA "
                  f"({20 * math.log10(gv / sh):+5.1f} dB) | circuit at the input {ti * 1e15:9.4g} fA "
                  f"({20 * math.log10(gv / ti):+5.1f} dB)")


# ------------------------------------------------------------------ figure
def figure(res: dict) -> None:
    """Three panels: (a) the bandwidths, (b) and (c) the excess noise in the low-noise and the high-bandwidth mode.
    Colour marks the mode, the marker the source of benchmark 2's number; the legend says each once."""
    from matplotlib.lines import Line2D
    configure_plot_style()
    fig = plt.figure(figsize=(7.2, 3.7), constrained_layout=True)
    gs = fig.add_gridspec(2, 3, height_ratios=[3.0, 0.85])
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[0, 2], sharey=ax_b)
    notes = fig.add_subplot(gs[1, :])
    notes.axis("off")
    g = np.array(GAINS)
    col = {"low_noise": COLORS["primary"], "high_bw": COLORS["warm_accent"]}
    ours, quiet, grey = COLORS["cool_accent"], COLORS["brown_accent"], COLORS["neutral"]
    dashed = (0, (5, 2))
    for mode in MODES:
        s = [e["sources"][SRC_100.name] for e in res["settings"] if e["mode"] == mode]
        ax_a.plot(g, [x["instrument"]["band_Hz"] for x in s], marker="o", markersize=3.5, color=col[mode],
                  linewidth=1.5)
    q = [e["sources"][SRC_100.name]["ours"].get("quietest_own") for e in res["settings"] if e["mode"] == "low_noise"]
    ax_a.plot(g, [x["f3_Hz"] if x else np.nan for x in q], marker="^", markersize=4.0, color=quiet, linewidth=1.5)
    for ax, mode in ((ax_b, "low_noise"), (ax_c, "high_bw")):
        rows = [e for e in res["settings"] if e["mode"] == mode]
        s = [e["sources"][SRC_100.name] for e in rows]
        ax.plot(g, [x["ours"]["op_amp"]["dN_dB"] if x["ours"]["op_amp"] else np.nan for x in s], marker="s",
                markersize=3.5, color=ours, linewidth=1.5, zorder=3)
        ax.plot(g, [x["instrument"]["dN_dB"] for x in s], marker="o", markersize=3.5, color=col[mode],
                linewidth=1.5, zorder=4)
        ax.plot(g, [x["instrument"]["circuit_dN_dB"] for x in s], marker="o", markersize=3.5,
                markerfacecolor="white", color=col[mode], linestyle=dashed, linewidth=1.5, zorder=4)
        pts = [(e["gain"], gv["dN_dB"]) for e in rows if (gv := graph_vs_circuit(e)) and "dN_dB" in gv]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], linestyle="none", marker="*", markersize=8.0,
                color=col[mode], markeredgecolor="white", markeredgewidth=0.4, zorder=5)
    for ax in (ax_a, ax_b, ax_c):
        ax.set_xscale("log")
        ax.set_xlim(5e3, 2e9)
        ax.set_xticks(GAINS)
        ax.xaxis.set_major_formatter(LogFormatterMathtext())
        ax.set_xlabel(r"Transimpedance, $G$ (V/A)")
    ax_a.set_yscale("log")
    ax_a.yaxis.set_major_formatter(LogFormatterMathtext())
    ax_a.set_ylabel(r"Bandwidth, $B$ or $f_{-3\,\mathrm{dB}}$ (Hz)")
    ax_b.set_ylabel(r"Excess noise over $B$, $\Delta N$ (dB)")
    ax_b.set_ylim(bottom=0)
    plt.setp(ax_c.get_yticklabels(), visible=False)
    ax_a.set_title("(a) Bandwidth, 100-pF source", loc="left")
    ax_b.set_title("(b) Low-noise mode", loc="left")
    ax_c.set_title("(c) High-bandwidth mode", loc="left")
    handles = [
        Line2D([], [], color=col["low_noise"], linewidth=1.5, label="Benchmark 2, low-noise mode"),
        Line2D([], [], color=col["high_bw"], linewidth=1.5, label="Benchmark 2, high-bandwidth mode"),
        Line2D([], [], color=ours, marker="s", markersize=3.5, linewidth=1.5,
               label="Best op amp of the sweep held to $B$"),
        Line2D([], [], color=quiet, marker="^", markersize=4.0, linewidth=1.5,
               label="Quietest design of the sweep, at its own bandwidth"),
        Line2D([], [], color=grey, marker="o", markersize=3.5, linewidth=1.5,
               label="Benchmark 2 from its manual's table"),
        Line2D([], [], color=grey, marker="o", markersize=3.5, markerfacecolor="white", linestyle=dashed,
               linewidth=1.5, label="Benchmark 2 from its reconstructed circuit"),
        Line2D([], [], color=grey, marker="*", markersize=8.0, linestyle="none",
               label="Benchmark 2 from its manual's graph (flat part)"),
    ]
    notes.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0, ncol=2)
    fig.savefig(FIG.with_suffix(".png"), dpi=600)
    fig.savefig(FIG.with_suffix(".pdf"))
    plt.close(fig)


def figure_a4_markdown(res: dict | None = None) -> str:
    return ("![Figure A.4](figures/fig_benchmark_2.png)\n\n"
            "*Figure A.4. The sweep's designs against benchmark 2 of Section 6.11 on a 100-pF source of infinite "
            "resistance, the source for which its manual gives its specifications. Blue marks benchmark 2's "
            "low-noise mode and red its high-bandwidth mode. (a) Benchmark 2's bandwidth in its two modes, and the "
            "bandwidth of the sweep's quietest design at that transimpedance. (b), (c) The excess noise $\\Delta N$ of "
            "Eq. (16) over benchmark 2's bandwidth in its low-noise mode and in its high-bandwidth mode: benchmark 2's "
            "from its manual's table (filled circles), from the flat part of its manual's noise graphs where they show "
            "that transimpedance (stars), and from its reconstructed input stage (open circles, dashed), and that of the "
            "best op amp of the sweep held to the same bandwidth (green squares; Tables 6.11 and A.12b). "
            "`hg_benchmark_2.py`.*")


# ------------------------------------------------------------------ main
def load_results() -> dict:
    return json.loads(RESULTS.read_text(encoding="utf-8"))


VERIFY = [(1e7, "low_noise", 0), (1e5, "high_bw", 0), (1e6, "low_noise", 2)]   # (G, mode, index into SRCS)


def verify() -> None:
    """Recompute a few settings from scratch and compare each value with the saved results."""
    res, sweep, cache = load_results(), load_designs(), {}
    print("check: recomputed value against data/results/benchmark_2.json (relative tolerance 1e-9, same part)")
    for g, mode, si in VERIFY:
        src = SRCS[si]
        e = next(x for x in res["settings"] if x["gain"] == g and x["mode"] == mode)
        s = e["sources"][src.name]
        cal = alpha_for(g, mode, manual(g, mode)["bw_Hz"])
        inst = instrument(g, mode, src, cal)
        o = ours(g, src, inst["band_Hz"], rows_for(g, src, sweep, cache))
        pairs = [("alpha", cal["alpha"], e["alpha"]), ("B (Hz)", inst["band_Hz"], s["instrument"]["band_Hz"]),
                 ("dN, manual (dB)", inst["dN_dB"], s["instrument"]["dN_dB"]),
                 ("dN, circuit (dB)", inst["circuit_dN_dB"], s["instrument"]["circuit_dN_dB"])]
        for kind in ("op_amp", "composite"):
            new, old = o[kind], s["ours"][kind]
            if new and old:
                same = new["amp"] == old["amp"]
                pairs.append((f"best {kind.replace('_', ' ')}, {new['amp']}{'' if same else ' vs ' + old['amp']} (dB)",
                              new["dN_dB"] if same else float("nan"), old["dN_dB"]))
        for label, v, ref in pairs:
            err = abs(v - ref) / max(abs(ref), 1e-30)
            print(f"  G {g:.0e} V/A, {MODE_NAME[mode]}, {src.name}: {label}: {v:.9g} against {ref:.9g}, "
                  f"relative error {err:.1e} -> {'ok' if err <= 1e-9 else 'MISMATCH'}")


def main(argv: list[str]) -> None:
    if "--check" in argv:
        check_configs()
        return
    if "--graphs" in argv:
        graph_check()
        return
    if "--verify" in argv:
        verify()
        return
    res = load_results() if "--reuse" in argv else compute()
    if "--reuse" not in argv:
        RESULTS.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    TABLE.write_text(table_6_11(res), encoding="utf-8", newline="\n")
    figure(res)
    print(f"wrote {RESULTS.name}, {TABLE.name} and {FIG.name}.png/.pdf")


if __name__ == "__main__":
    main(sys.argv)
