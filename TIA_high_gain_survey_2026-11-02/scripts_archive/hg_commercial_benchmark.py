"""The sweep's designs against benchmark 1, a variable-gain commercial amplifier (Section 6.10, Appendix A.10).

Benchmark 1 is known only through its manufacturer's datasheet [D36], transcribed into
data/commercial_amplifier.json. In its low-noise setting the transimpedance G is the feedback resistor itself; in
its high-speed setting a resistor G/100 is followed by a gain of 100 (block diagram). Its bandwidth does not
depend on the photodiode's capacitance up to 1 nF (features), and its noise is given as one spot density per
gain, measured with the input open, plus the equivalent input noise voltage e_n = 4 nV/rtHz.

1. Benchmark 1 with a photodiode, Eq. (30c) of the note. The part of its measured spot density that
   its voltage noise on the open input does not explain, i_spot^2 - e_n^2 |Y_o(f_spot)|^2, is the resistor's and
   the later stages' noise and is held flat; the voltage noise then acts on the whole node with the photodiode:
       S_c(f) = i_spot^2 - e_n^2 |Y_o(f_spot)|^2 + e_n^2 |Y_n(f)|^2 + 4kT/R_sh,
       Y_o = 1/R_f + j w (C_in + C_Fc),   Y_n = 1/R_sh + 1/R_f + j w (C_D + C_in + C_Fc),
   with R_f = G (low noise) or G/100 (high speed), C_in = 5 pF and C_Fc = 1/(2 pi R_f B), the feedback capacitance
   that would set the bandwidth B. The excess noise is Eq. (16) over [1 Hz, B] against the floor of the
   transimpedance G and the photodiode, 4kT (1/G + 1/R_sh), for both settings.
2. The sweep's designs (data/results/designs.json): the quietest and the fastest at their own bandwidths, leaving
   out those whose DC open-loop gain is less than ten times their mid-band noise gain (Section 3.1), as Tables
   6.1-6.5 do.
3. Equal bandwidth. Every part whose own bandwidth reaches benchmark 1's B is held to B by a larger
   C_F, by bisection as in hg_medium_gain.py, and the quietest is kept (held_candidate). The open-loop-gain
   condition is judged on this held design, whose larger C_F lowers the noise gain, not on the part's own design;
   below 100 MOhm a bipolar-input part is kept only where it is more than 0.5 dB quieter than every FET-input one
   (prefer_fet). Where that larger C_F would
   take the loop of a decompensated part below its minimum stable gain at the crossover, the part keeps its own
   design and a low-pass filter at B follows it; its noise is then integrated over [1 Hz, B], and the tables mark
   it 'filter'. Should no part reach B, the common band
   would be the widest bandwidth of the sweep's designs, with benchmark 1's noise integrated over that
   band, as a low-pass filter after it would do. With the present data this never applies: in all 24 comparisons
   (six gains, four photodiodes) the sweep's fastest design reaches 2.0-189 times B.
4. The maker's own measurement repeated on the sweep's quietest design for the 20-pF photodiode, with the
   photodiode removed and the feedback capacitance kept: the input-referred density at the maker's spot frequency,
   and the output noise integrated over all frequencies and divided by the DC transimpedance.

Writes data/results/commercial_benchmark.json, data/results/note_tables/table_6_9.md and
figures/fig_commercial_benchmark.{png,pdf}; table_a10a(), table_a10b() and figure_a2_markdown() serve
hg_appendix_tables.py, which reads the results file, so this script runs first.

Usage: python hg_commercial_benchmark.py [--reuse]   (--reuse rewrites Table 6.9 and Figure A.2 from the saved results)
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np

import hg_model as m
from hg_analysis import C_STRAY, SOURCES
from hg_tables import eng

CA = json.loads((m.DATA / "commercial_amplifier.json").read_text(encoding="utf-8"))
RESULTS = m.DATA / "results" / "commercial_benchmark.json"
F = np.logspace(-2, 9.5, 2600)
GAINS = [1e4, 1e5, 1e6, 1e7, 1e8, 1e9]
# the photodiodes compared: every one of the sweep but the 14-kOhm extended-InGaAs diode, on which benchmark 1's DC
# input impedance (up to 10 kOhm) would divide the photocurrent (Section 6.10)
SRCS = [s for s in SOURCES if s.r_sh > 1e6]
AMPS = m.load_amps()


# ------------------------------------------------------------------ benchmark 1
def setting(name: str, gain: float) -> dict | None:
    """One gain of one setting ('low_noise' or 'high_speed'), with its feedback resistor."""
    tab = CA[name]
    for i, g in enumerate(tab["gain_V_per_A"]):
        if abs(g / gain - 1) < 1e-9:
            row = {k: v[i] for k, v in tab.items() if isinstance(v, list)}
            row["rf"] = gain * tab["rf_over_gain"]
            row["setting"] = name
            return row
    return None


def commercial_noise(f: np.ndarray, s: dict, src: m.Source) -> np.ndarray:
    """Input-referred noise power density with the photodiode src attached (Eq. (30c)), A^2/Hz."""
    e_n, c_in = CA["e_n_V_per_rtHz"], CA["c_in_F"]
    c_fc = 1.0 / (2 * math.pi * s["rf"] * s["bw_Hz"])
    w_spot = 2 * math.pi * s["f_spot_Hz"]
    y_o2 = (1.0 / s["rf"]) ** 2 + (w_spot * (c_in + c_fc)) ** 2
    flat = s["i_spot_A_per_rtHz"] ** 2 - e_n ** 2 * y_o2
    g_sh = 0.0 if not np.isfinite(src.r_sh) else 1.0 / src.r_sh
    w = 2 * math.pi * np.asarray(f, dtype=float)
    y_n2 = (g_sh + 1.0 / s["rf"]) ** 2 + (w * (src.c_d + c_in + c_fc)) ** 2
    return flat + e_n ** 2 * y_n2 + m.FOUR_KT * g_sh


def floor(gain: float, src: m.Source, band: float) -> float:
    """The floor of Eq. (16) over [1 Hz, band] for the transimpedance gain, A^2."""
    g_sh = 0.0 if not np.isfinite(src.r_sh) else 1.0 / src.r_sh
    return m.FOUR_KT * (1.0 / gain + g_sh) * (band - 1.0)


def band_grid(band: float, n: int = 400) -> np.ndarray:
    """A logarithmic grid from 1 Hz to band with exact end points. np.logspace can return a last point one rounding
    step above band, and m.integrate, which keeps only the points within [1 Hz, band], would then drop the top
    interval, the last 3 % of the band: 0.13 dB of a flat spectrum and 0.39 dB of one rising as f^2."""
    fn = np.logspace(0, math.log10(band), n)
    fn[0], fn[-1] = 1.0, band
    return fn


def commercial_dn(s: dict, gain: float, src: m.Source, band: float) -> float:
    fn = band_grid(band)
    return 10 * math.log10(m.integrate(fn, commercial_noise(fn, s, src), 1.0, band) / floor(gain, src, band))


# ------------------------------------------------------------------ the sweep's designs
def load_designs() -> list[dict]:
    return json.loads((m.DATA / "results" / "designs.json").read_text(encoding="utf-8"))


def eligible(rows: list[dict], rf: float, src: m.Source, own: bool = True) -> list[dict]:
    """The sweep's designs at this transimpedance and photodiode that are stable at their minimum stable gain and,
    with own=True, meet the open-loop-gain condition of Section 3.1 as they stand: the designs compared at their own
    bandwidths. For designs held to the band (best_at, own=False) the condition is judged by held_candidate on the
    design that is built instead, held to the band by a larger C_F, which lowers the noise gain, or the own design
    with a filter."""
    return [r for r in rows if abs(r["rf"] / rf - 1) < 1e-9 and r["source"] == src.name
            and r.get("stable_vs_min_gain", True) and (not own or r["a0_over_ng"] >= 10)]


BIPOLAR_DB = 0.5        # below BIPOLAR_BELOW a bipolar-input part displaces a FET-input one only if quieter by more
BIPOLAR_BELOW = 1e8     # from 100 MOhm up the DC error decides among equally quiet designs anyway (Section 6.5)


def bipolar(name: str) -> bool:
    return "bipolar" in AMPS[name].input


def prefer_fet(pool: list[dict], rf: float) -> dict | None:
    """The quietest design of the pool, except that below BIPOLAR_BELOW a bipolar-input part gives way to the quietest
    FET-input one unless it is more than BIPOLAR_DB quieter: such a margin lies within the model's error (Appendix
    A.11), and the bipolar part's bias current costs volts of output error at these gains (Section 6.10)."""
    if not pool:
        return None
    best = min(pool, key=lambda c: c["dN_dB"])
    if rf < BIPOLAR_BELOW and bipolar(best["amp"]):
        fet = [c for c in pool if not bipolar(c["amp"])]
        if fet:
            f = min(fet, key=lambda c: c["dN_dB"])
            if f["dN_dB"] <= best["dN_dB"] + BIPOLAR_DB:
                return f
    return best


def excess(d: m.Design, band: float, src: m.Source) -> float:
    fn = band_grid(band)
    return 10 * math.log10(m.integrate(fn, d.noise(fn)["total"], 1.0, band) / floor(d.rf, src, band))


def held_to(amp: m.Amp, rf: float, src: m.Source, target: float, cf_min: float) -> tuple[float, dict, m.Design]:
    """The C_F >= cf_min that gives the part the bandwidth target, by bisection (as hg_medium_gain.held_to)."""
    lo, hi = cf_min, 500e-12
    for _ in range(60):
        cf = math.sqrt(lo * hi)
        f3 = m.response_metrics(m.Design(amp, rf, cf, src, c_stray=C_STRAY), F)["f3"]
        lo, hi = (cf, hi) if f3 > target else (lo, cf)
    d = m.Design(amp, rf, cf, src, c_stray=C_STRAY)
    return cf, m.response_metrics(d, F), d


PREPRODUCTION = {"OPA955"}      # Advance Information only (Section 6.9, Appendix C item 23)


def held_candidate(a: m.Amp, rf: float, src: m.Source, band: float, cf_own: float) -> dict | None:
    """A part held to the band, starting from its own design (feedback capacitance cf_own, bandwidth at least the
    band). The band is set by a larger C_F where the loop then keeps at least the part's minimum stable gain at its
    crossover. Where that larger C_F would take a decompensated part below its minimum stable gain, the part keeps
    its own design and a low-pass filter at the band follows it, so that its noise is integrated over [1 Hz, band]
    ('via': 'filter'). None where the open-loop-gain condition of Section 3.1 fails."""
    c_node = src.c_d + a.c_in + C_STRAY
    cf, met, d = held_to(a, rf, src, band, cf_own)
    if met["ng_at_fx"] >= a.min_gain:
        if a.a0 / ((c_node + cf) / cf) < 10:
            return None
        return {"amp": a.name, "cf_pF": cf * 1e12, "f3_Hz": met["f3"], "dN_dB": excess(d, met["f3"], src),
                "peak_dB": met["peak_db"], "via": "C_F"}
    if a.a0 / ((c_node + cf_own) / cf_own) < 10:
        return None
    d0 = m.Design(a, rf, cf_own, src, c_stray=C_STRAY)
    met0 = m.response_metrics(d0, F)
    return {"amp": a.name, "cf_pF": cf_own * 1e12, "f3_Hz": band, "dN_dB": excess(d0, band, src),
            "peak_dB": met0["peak_db"], "via": "filter", "own_f3_Hz": met0["f3"]}


def best_at(rows: list[dict], rf: float, src: m.Source, band: float) -> dict:
    """The quietest part held to the band (held_candidate), among those whose own bandwidth reaches it: among the
    op amps ('op_amp'), among the op amps in production ('op_amp_production'), among the discrete-JFET composites
    of Section 5.8 ('composite'), and overall ('any'); below 100 MOhm a bipolar-input part only where prefer_fet
    lets it."""
    pools = {"any": [], "op_amp": [], "op_amp_production": [], "composite": []}
    for r in eligible(rows, rf, src, own=False):
        if r["f3_Hz"] < band * 0.999:
            continue
        cand = held_candidate(AMPS[r["amp"]], rf, src, band, r["cf_pF"] * 1e-12)
        if cand is None:
            continue
        kind = "composite" if "composite" in r["amp"] else "op_amp"
        keys = ["any", kind] + (["op_amp_production"] if kind == "op_amp" and r["amp"] not in PREPRODUCTION else [])
        for key in keys:
            pools[key].append(cand)
    return {key: prefer_fet(pool, rf) for key, pool in pools.items()}


def open_input(r: dict, s: dict) -> dict:
    """The maker's measurement on a sweep design: photodiode removed, C_F kept (point 4 of the docstring)."""
    a = AMPS[r["amp"]]
    d = m.Design(a, r["rf"], r["cf_pF"] * 1e-12, m.Source("open input", 0.0, math.inf), c_stray=C_STRAY)
    spot = float(np.sqrt(d.noise(np.array([s["f_spot_Hz"]]))["total"][0]))
    f = np.logspace(0, 9.5, 6000)
    zt = np.abs(d.zt(f))
    out = d.noise(f)["total"] * zt ** 2
    i_full = math.sqrt(float(np.trapezoid(out, f))) / zt[0]
    f3 = m.response_metrics(d, F)["f3"]
    return {"amp": r["amp"], "f3_Hz": f3, "spot_A_per_rtHz": spot, "i_full_band_A": i_full,
            "i_in_band_flat_A": spot * math.sqrt(f3)}


def compute() -> dict:
    rows = load_designs()
    out = {"gains": [], "about": "Section 6.10 and Appendix A.10; hg_commercial_benchmark.py"}
    for g in GAINS:
        ln, hs = setting("low_noise", g), setting("high_speed", g)
        entry = {"gain": g, "low_noise": ln, "high_speed": hs, "sources": {}}
        for src in SRCS:
            el = eligible(rows, g, src)
            quiet = min(el, key=lambda r: r["dN_vs_detector_dB"])
            quiet_op = min((r for r in el if "composite" not in r["amp"]), key=lambda r: r["dN_vs_detector_dB"])
            fast = max(el, key=lambda r: r["f3_Hz"])
            band = min(ln["bw_Hz"], fast["f3_Hz"])
            keys = ("amp", "f3_Hz", "dN_vs_detector_dB", "cf_pF")
            e = {
                "c_d_pF": src.c_d * 1e12, "r_sh_Ohm": src.r_sh,
                "quietest": {k: quiet[k] for k in keys},
                "quietest_op_amp": {k: quiet_op[k] for k in keys},
                "fastest": {k: fast[k] for k in keys},
                "band_Hz": band,
                "band_is_commercial": band >= ln["bw_Hz"] * 0.999,
                "commercial_low_noise_dN_dB": commercial_dn(ln, g, src, band),
                "ours_at_band": best_at(rows, g, src, band),
            }
            if hs is not None:
                e["commercial_high_speed_dN_dB"] = commercial_dn(hs, g, src, hs["bw_Hz"])
            entry["sources"][src.name] = e
            if src is SOURCES[0]:
                entry["open_input"] = open_input(quiet, ln)
        out["gains"].append(entry)
    return out


# ------------------------------------------------------------------ tables
SHORT = {"S1336-18BK (Si 1.1 mm)": "S1336-18BK, 20 pF", "G12180-010A (InGaAs 1 mm)": "G12180-010A, 55 pF",
         "S1336-8BK (Si 5.8 mm)": "S1336-8BK, 380 pF", "G12180-050A (InGaAs 5 mm)": "G12180-050A, 1 nF"}
TABLE_6_9_SOURCES = ("S1336-18BK (Si 1.1 mm)", "S1336-8BK (Si 5.8 mm)")
TABLE_A10B_SOURCES = ("G12180-010A (InGaAs 1 mm)", "G12180-050A (InGaAs 5 mm)")


def load_results() -> dict:
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def _part(name: str) -> str:
    return name.replace(" composite", "")


def comparison_table(res: dict, sources: tuple) -> str:
    """Rows of Table 6.9 and Table A.10b: one per photodiode and transimpedance."""
    out = ["| Photodiode | Transimpedance $G$ | Benchmark 1, low-noise setting (resistor $G$): $B$; $\\Delta N$ | "
           "Benchmark 1, high-speed setting (resistor $G/100$, then ×100): $B$; $\\Delta N$ | Best op amp held to $B$ | "
           "Best composite held to $B$ | Quietest design of the sweep: "
           "$f_{-3\\,\\mathrm{dB}}$; $\\Delta N$ | Fastest design of the sweep: $f_{-3\\,\\mathrm{dB}}$; $\\Delta N$ |",
           "|---|---|---|---|---|---|---|---|"]
    for name in sources:
        for e in res["gains"]:
            s = e["sources"][name]
            ln, hs = e["low_noise"], e["high_speed"]
            band = "" if s["band_is_commercial"] else f" over {eng(s['band_Hz'], 'Hz')}"
            c_ln = f"{eng(ln['bw_Hz'], 'Hz')}; {s['commercial_low_noise_dN_dB']:.1f} dB{band}"
            c_hs = (f"{eng(hs['bw_Hz'], 'Hz')}; {s['commercial_high_speed_dN_dB']:.1f} dB" if hs else "–")
            op, co = s["ours_at_band"]["op_amp"], s["ours_at_band"]["composite"]
            prod = s["ours_at_band"]["op_amp_production"]
            via = lambda c: ", with a filter" if c.get("via") == "filter" else ""
            c_op = f"{op['amp']}, {op['dN_dB']:.1f} dB{via(op)}" if op else "–"
            if op and prod and prod["amp"] != op["amp"]:
                c_op += f" (in production: {prod['amp']}, {prod['dN_dB']:.1f} dB{via(prod)})"
            c_co = f"{_part(co['amp'])}, {co['dN_dB']:.1f} dB{via(co)}" if co else "–"
            q, f = s["quietest"], s["fastest"]
            c_q = f"{q['amp']}: {eng(q['f3_Hz'], 'Hz')}; {q['dN_vs_detector_dB']:.1f} dB"
            c_f = f"{f['amp']}: {eng(f['f3_Hz'], 'Hz')}; {f['dN_vs_detector_dB']:.1f} dB"
            out.append(f"| {SHORT[name]} | {eng(e['gain'], 'Ω')} | {c_ln} | {c_hs} | {c_op} | {c_co} | {c_q} | {c_f} |")
    return "\n".join(out)


def table_6_9(res: dict | None = None) -> str:
    return comparison_table(res or load_results(), TABLE_6_9_SOURCES)


def table_a10a(res: dict | None = None) -> str:
    """Table A.10a: the maker's data per switch position, and the sweep's quietest 20-pF design measured the
    maker's way (input open)."""
    res = res or load_results()
    ln, hs = CA["low_noise"], CA["high_speed"]
    by_gain = {e["gain"]: e for e in res["gains"]}
    out = ["*Table A.10a. Benchmark 1, the variable-gain commercial amplifier of Section 6.10, as its datasheet gives it [D36], one "
           "row per position of its gain switch, that is per feedback resistor: bandwidth and rise time, the "
           "input noise current density with the frequency at which it was measured, the integrated input noise "
           "measured with the input open over the full bandwidth (a footnote of the datasheet), the offset current drift and the "
           "largest input current for linear operation. Values for the low-noise setting, whose transimpedance "
           "is the resistor itself, and for the high-speed setting, which follows the same resistor with a gain of "
           "100. Within a row the two settings share the resistor and, from 1 MΩ up, the same input noise "
           "density: the second stage of the high-speed setting raises the transimpedance a hundredfold without "
           "lowering the resistor's noise current. 'Ratio' is the integrated noise over $i_{spot}\\sqrt{\\pi B/2}$, the integral a flat density "
           "would give through a single pole. The last column repeats the maker's measurement on the sweep's quietest "
           "design for the 20-pF photodiode whose feedback resistor is that of the row, and so at the low-noise "
           "setting's transimpedance, with the photodiode removed: its density at the maker's frequency, its output noise integrated over all frequencies and divided by its DC "
           "transimpedance, and the same ratio with its own bandwidth (`hg_commercial_benchmark.py`).*", "",
           "| Feedback resistor | Transimpedance, low noise / high speed | $B$; rise time | Input noise density, "
           "low noise / high speed (measured at) | Johnson noise of the resistor | Integrated input noise, low noise / "
           "high speed | Ratio, low noise | Offset current drift | Largest input current, low noise / high speed | "
           "This note's quietest 20-pF design, input open: density; integrated; ratio |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for i, g in enumerate(ln["gain_V_per_A"]):
        rf = g
        b, i_spot, i_int = ln["bw_Hz"][i], ln["i_spot_A_per_rtHz"][i], ln["i_int_A"][i]
        ratio = i_int / (i_spot * math.sqrt(math.pi * b / 2))
        ghs = hs["gain_V_per_A"][i]
        e = by_gain.get(g)
        if e is not None:
            oi = e["open_input"]
            r_ours = oi["i_full_band_A"] / (oi["spot_A_per_rtHz"] * math.sqrt(math.pi * oi["f3_Hz"] / 2))
            ours = (f"{oi['amp']}: {eng(oi['spot_A_per_rtHz'], 'A/√Hz')}; {eng(oi['i_full_band_A'], 'A')}; "
                    f"{r_ours:.1f}")
        else:
            ours = "–"
        out.append(f"| {eng(rf, 'Ω')} | {eng(g, 'V/A')} / {eng(ghs, 'V/A')} | {eng(b, 'Hz')}; "
                   f"{eng(ln['rise_s'][i], 's')} | {eng(i_spot, 'A/√Hz')} / {eng(hs['i_spot_A_per_rtHz'][i], 'A/√Hz')} "
                   f"({eng(ln['f_spot_Hz'][i], 'Hz')}) | {eng(math.sqrt(m.FOUR_KT / rf), 'A/√Hz')} | "
                   f"{eng(i_int, 'A')} / {eng(hs['i_int_A'][i], 'A')} | {ratio:.1f} | "
                   f"{eng(ln['offset_drift_A_per_C'][i], 'A')}/°C | {eng(ln['max_input_A'][i], 'A')} / "
                   f"{eng(hs['max_input_A'][i], 'A')} | {ours} |")
    return "\n".join(out)


def table_a10b(res: dict | None = None) -> str:
    return ("*Table A.10b. As Table 6.9, on the 55-pF and 1-nF photodiodes (Section 6.10, "
            "`hg_commercial_benchmark.py`).*\n\n" + comparison_table(res or load_results(), TABLE_A10B_SOURCES))


# ------------------------------------------------------------------ figure
FIG = m.DATA.parent / "figures" / "fig_commercial_benchmark"
FONT_SIZE = 8.0
COLORS = {"primary": "#385C9E", "neutral": "#4D4D4D", "warm_accent": "#9E403D", "cool_accent": "#477A57",
          "purple_accent": "#6B5B95", "brown_accent": "#7D5C46", "text": "#272727", "axes": "#000000",
          "background": "#FFFFFF"}
DASHED = (0, (5, 2))


def configure_plot_style() -> None:
    """The project's Matplotlib style (python_plotting_guide_to_AI.md)."""
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "figure.facecolor": COLORS["background"], "axes.facecolor": COLORS["background"],
        "axes.edgecolor": COLORS["axes"], "axes.labelcolor": COLORS["text"], "text.color": COLORS["text"],
        "xtick.color": COLORS["axes"], "ytick.color": COLORS["axes"],
        "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans", "sans-serif"],
        "font.size": FONT_SIZE, "axes.labelsize": FONT_SIZE, "axes.titlesize": FONT_SIZE,
        "xtick.labelsize": FONT_SIZE, "ytick.labelsize": FONT_SIZE, "legend.fontsize": FONT_SIZE,
        "axes.linewidth": 0.8, "axes.spines.top": True, "axes.spines.right": True,
        "xtick.top": True, "ytick.right": True, "xtick.direction": "in", "ytick.direction": "in",
        "legend.frameon": False, "axes.grid": False, "text.usetex": False, "mathtext.fontset": "cm",
        "axes.formatter.use_mathtext": True, "pdf.fonttype": 42, "ps.fonttype": 42,
        "savefig.facecolor": "white", "savefig.bbox": "tight",
    })


def figure_a2(res: dict | None = None) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.ticker import LogFormatterMathtext
    res = res or load_results()
    configure_plot_style()
    fig = plt.figure(figsize=(6.5, 3.75), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, height_ratios=[2.6, 0.95])
    ax_a, ax_b = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
    notes = fig.add_subplot(gs[1, :])
    notes.axis("off")
    g = np.array([e["gain"] for e in res["gains"]])
    small, large = TABLE_6_9_SOURCES
    kw = dict(linewidth=1.5, markersize=4)
    # (a) bandwidth
    ax_a.plot(g, [e["low_noise"]["bw_Hz"] for e in res["gains"]], "-o", color=COLORS["primary"], **kw,
              label="Benchmark 1, low-noise setting (resistor $G$)")
    hs = [(e["gain"], e["high_speed"]["bw_Hz"]) for e in res["gains"] if e["high_speed"]]
    ax_a.plot([x for x, _ in hs], [y for _, y in hs], "-s", color=COLORS["neutral"], **kw,
              label="Benchmark 1, high-speed setting (resistor $G/100$, then ×100)")
    for name, ls in ((small, "-"), (large, DASHED)):
        ax_a.plot(g, [e["sources"][name]["quietest"]["f3_Hz"] for e in res["gains"]], marker="^", linestyle=ls,
                  color=COLORS["warm_accent"], **kw, label="Quietest design of the sweep" if ls == "-" else "_nolegend_")
        ax_a.plot(g, [e["sources"][name]["fastest"]["f3_Hz"] for e in res["gains"]], marker="D", linestyle=ls,
                  color=COLORS["cool_accent"], **kw, label="Fastest design of the sweep" if ls == "-" else "_nolegend_")
    ax_a.set_xscale("log")
    ax_a.set_yscale("log")
    ax_a.set_xlabel("Transimpedance, $G$ (V/A)")
    ax_a.set_ylabel(r"$-3$ dB bandwidth (Hz)")
    ax_a.set_title("(a) Bandwidth", loc="left")
    # (b) excess noise over benchmark 1's low-noise bandwidth B; a gain at which no part of a kind
    # reaches B is left as a gap (NaN), so that no line runs across it
    def held(rows, kind):
        return [s["ours_at_band"][kind]["dN_dB"] if s["ours_at_band"][kind] else np.nan for s in rows]

    for name, ls in ((small, "-"), (large, DASHED)):
        rows = [e["sources"][name] for e in res["gains"]]
        ax_b.plot(g, [s["commercial_low_noise_dN_dB"] for s in rows], marker="o", linestyle=ls,
                  color=COLORS["primary"], **kw, label="_nolegend_")
        ax_b.plot(g, held(rows, "op_amp"), marker="v", linestyle=ls, color=COLORS["purple_accent"], **kw,
                  label="Best op amp held to $B$" if ls == "-" else "_nolegend_")
        ax_b.plot(g, held(rows, "composite"), marker="P", linestyle=ls, color=COLORS["brown_accent"], **kw,
                  label="Best composite held to $B$" if ls == "-" else "_nolegend_")
    ax_b.set_xscale("log")
    ax_b.set_xlabel("Transimpedance, $G$ (V/A)")
    ax_b.set_ylabel(r"Excess noise, $\Delta N$ (dB)")
    ax_b.set_title("(b) Excess noise over benchmark 1's bandwidth $B$", loc="left")
    ax_b.set_ylim(bottom=0)
    for ax in (ax_a, ax_b):
        ax.xaxis.set_major_formatter(LogFormatterMathtext())
        ax.set_xlim(5e3, 2e9)
    ax_a.yaxis.set_major_formatter(LogFormatterMathtext())
    handles, labels = [], []
    for ax in (ax_a, ax_b):
        for h, lab in zip(*ax.get_legend_handles_labels()):
            if lab not in labels:
                handles.append(h)
                labels.append(lab)
    leg = notes.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.0, 1.0), borderaxespad=0.0,
                       borderpad=0.0, ncol=2)
    notes.annotate("Solid lines: 20-pF photodiode (S1336-18BK); dashed lines: 380-pF photodiode (S1336-8BK).\n"
                   "$B$: benchmark 1's bandwidth in its low-noise setting, the same on both photodiodes.",
                   xy=(0.0, 0.0), xycoords=leg, xytext=(0, -6), textcoords="offset points", ha="left", va="top",
                   linespacing=1.5)
    FIG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG.with_suffix(".png"), dpi=600)
    fig.savefig(FIG.with_suffix(".pdf"))
    plt.close(fig)


def figure_a2_markdown(res: dict | None = None) -> str:
    """The image line and caption of Figure A.2 for Appendix A. Where the best op amp of panel (b) is a
    preproduction part, the caption names it and gives the best part in production, from the results file."""
    res = res or load_results()
    notes = []
    for name in TABLE_6_9_SOURCES:
        hits = []                       # (gain, preproduction part, part in production) on this photodiode
        for e in res["gains"]:
            o = e["sources"][name]["ours_at_band"]
            op, prod = o["op_amp"], o["op_amp_production"]
            if op and prod and op["amp"] != prod["amp"]:
                hits.append((e["gain"], op, prod))
        if not hits:
            continue
        diode = SHORT[name].split(", ")[1].replace(" ", "-")
        gains = " and ".join(eng(g, "Ω") for g, _, _ in hits)
        pre = sorted({op["amp"] for _, op, _ in hits})
        prods = sorted({prod["amp"] for _, _, prod in hits})
        dns = " and ".join(f"{prod['dN_dB']:.1f}" for _, _, prod in hits)
        notes.append(f"At {gains} on the {diode} photodiode the best op amp is the preproduction {', '.join(pre)}; "
                     f"the best in production, {', '.join(prods)}, has {dns} dB (Table 6.9). ")
    small = TABLE_6_9_SOURCES[0]
    hs_dn = [e["sources"][small]["commercial_high_speed_dN_dB"] for e in res["gains"]
             if "commercial_high_speed_dN_dB" in e["sources"][small]]
    return ("![Figure A.2](figures/fig_commercial_benchmark.png)\n\n"
            "*Figure A.2. The sweep's designs against benchmark 1, the variable-gain commercial amplifier of Section 6.10, on the "
            "20-pF and 380-pF photodiodes (Table 6.9). At each transimpedance $G$ this note's designs and the "
            "low-noise setting use a feedback resistor $G$; the high-speed setting uses $G/100$ followed by a second "
            "stage with a gain of 100, which is faster but carries that resistor's ten times larger noise current, "
            f"{min(hs_dn):.1f}–{max(hs_dn):.1f} dB above the floor on the 20-pF photodiode (Table 6.9), and panel (b) "
            "does not draw it. (a) The −3 dB bandwidth against the transimpedance: "
            "benchmark 1's in its two settings, from its datasheet [D36], and the sweep's quietest and fastest "
            "designs at their own bandwidths. (b) The excess noise $\\Delta N$ of Eq. (16) at "
            "benchmark 1's low-noise bandwidth: its own, from Eq. (30c), and that of the sweep's best op amp and best "
            "discrete-JFET composite held to the same bandwidth by a larger $C_F$. " + "".join(notes) +
            "`hg_commercial_benchmark.py`.*")


def main() -> None:
    reuse = "--reuse" in sys.argv[1:]
    res = load_results() if reuse else compute()
    if not reuse:
        RESULTS.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    tab = m.DATA / "results" / "note_tables" / "table_6_9.md"
    tab.write_text(table_6_9(res) + "\n", encoding="utf-8", newline="\n")
    figure_a2(res)
    for e in res["gains"]:
        g, ln, hs = e["gain"], e["low_noise"], e["high_speed"]
        print(f"G = {g:.0e} V/A: commercial low noise {ln['bw_Hz'] / 1e3:g} kHz, {ln['i_spot_A_per_rtHz'] * 1e15:g} fA "
              f"at {ln['f_spot_Hz']:g} Hz, floor {math.sqrt(m.FOUR_KT / g) * 1e15:.2f} fA"
              + (f"; high speed {hs['bw_Hz'] / 1e3:g} kHz, {hs['i_spot_A_per_rtHz'] * 1e15:g} fA" if hs else ""))
        for name, s in e["sources"].items():
            o, oo = s["ours_at_band"]["any"], s["ours_at_band"]["op_amp"]
            qo = s["quietest_op_amp"]
            print(f"   {name[:26]:26s} band {s['band_Hz'] / 1e3:8.2f} kHz{'' if s['band_is_commercial'] else ' (ours)'} | "
                  f"commercial LN {s['commercial_low_noise_dN_dB']:5.2f} dB"
                  + (f", HS {s['commercial_high_speed_dN_dB']:5.2f} dB" if 'commercial_high_speed_dN_dB' in s else "")
                  + f" | held {o['amp'] if o else '-':17s} {o['dN_dB'] if o else float('nan'):5.2f} dB,"
                  f" op amp {oo['amp'] if oo else '-':11s} {oo['dN_dB'] if oo else float('nan'):5.2f} dB"
                  f" | quietest {s['quietest']['amp']:16s} {s['quietest']['dN_vs_detector_dB']:5.2f} dB "
                  f"{s['quietest']['f3_Hz'] / 1e3:8.1f} kHz, op amp {qo['amp']:10s} {qo['dN_vs_detector_dB']:5.2f} dB "
                  f"{qo['f3_Hz'] / 1e3:8.1f} kHz | fastest {s['fastest']['amp']:11s} "
                  f"{s['fastest']['f3_Hz'] / 1e3:9.1f} kHz {s['fastest']['dN_vs_detector_dB']:5.1f} dB")
        oi = e["open_input"]
        print(f"   open input, {oi['amp']}: spot {oi['spot_A_per_rtHz'] * 1e15:.2f} fA (maker "
              f"{ln['i_spot_A_per_rtHz'] * 1e15:g}); full band {oi['i_full_band_A'] * 1e12:.3f} pA vs in-band flat "
              f"{oi['i_in_band_flat_A'] * 1e12:.3f} pA, f3 {oi['f3_Hz'] / 1e3:.1f} kHz (maker {ln['i_int_A'] * 1e12:g} pA)")


if __name__ == "__main__":
    main()
