"""Comparison charts of the narrative version of the survey (27 Oct 2026): every analysed part's
bandwidth and phase margin, its noise, and its dynamic range, each with the 50-ohm benchmark where it
applies, and the benchmark chart itself.  They draw, as charts, what the appendix tables list.

  fig17_bandwidth_phase_margin_all_parts   robust bandwidth and flat-design phase margin, both R_F
  fig18_noise_penalty_all_parts            band noise over the R_F Johnson floor, both R_F, with the
                                           50-ohm benchmark
  fig19_dynamic_range_all_parts            electronic dynamic range in the dark and at 0.1, 1 and 10 mA
                                           (2 kOhm) of the ten amplifiers of the dynamic-range table,
                                           with the 50-ohm benchmark at P_max = -10 dBm
  fig20_benchmark_50ohm                    the designs against the 50-ohm benchmark: small-signal
                                           advantage and usable dynamic range against photocurrent

Reads data/results/results.json (run_analysis.py) and data/results/benchmark_50ohm.json
(benchmark_50ohm.py); no simulation.  Follows the project plotting guide (Arial 8 pt, 1.5-pt lines,
the muted palette, 600-dpi PNG and PDF).

Usage: python make_narrative_figures.py [--fig-dir <dir>]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, LogFormatterMathtext, NullFormatter, NullLocator

import benchmark_50ohm as bm
from make_figures import part_color          # each amplifier's colour, the same in every figure

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FONT_SIZE = 8.0
COLORS = {"primary": "#385C9E", "neutral": "#4D4D4D", "warm_accent": "#9E403D",
          "cool_accent": "#477A57", "purple_accent": "#6B5B95", "teal_accent": "#3F7F82",
          "brown_accent": "#7D5C46", "grey_accent": "#6F6F6F", "highlight": "#EED671",
          "annotation": "#767676", "text": "#272727", "axes": "#000000", "background": "#FFFFFF"}
DASH = (0, (5, 2))
LW = 1.5
FET_PARTS = {"OPA818", "OPA858", "OPA859", "OPA657", "LTC6268-10", "ADA4817-1"}


def configure_plot_style() -> None:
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
        "savefig.facecolor": "white", "savefig.bbox": "tight"})


def export(fig, stem: Path) -> None:
    fig.savefig(stem.with_suffix(".png"), dpi=600)
    fig.savefig(stem.with_suffix(".pdf"))
    plt.close(fig)


def short(name: str) -> str:
    return name.replace(" (COMP HI)", " HI").replace(" (COMP LO)", " LO")


def get(d, *keys):
    for k in keys:
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def robust(res, name, rf):
    d = get(res, name, f"RF_{rf}", "designs", "robust45")
    if not d or d.get("f3_MHz") is None or not d.get("stable", True):
        return None, None
    return d["f3_MHz"], d.get("C_add_pF", 0.0)


def flat_pm(res, name, rf):
    d = get(res, name, f"RF_{rf}", "designs", "flat")
    if not d or d.get("pm_deg") is None or not d.get("stable", True):
        return None
    return d["pm_deg"]


def penalty(res, name, rf, est="central"):
    return get(res, name, f"RF_{rf}", "noise", "flat", est, "band_penalty_dB", "10-150 MHz")


def dr_cancelled(res, name, i_ma):
    return get(res, name, "RF_2000", "dr", "flat", "ac", "high-Z", "100 MHz", "dr_with_dc_cancelled",
               f"{i_ma:g} mA", "DR_150MHz_dB")


def part_axis(ax, names, top=-0.6):
    ax.set_ylim(len(names) - 0.4, top)
    ax.yaxis.set_major_locator(FixedLocator(range(len(names))))
    ax.set_yticklabels([short(n) for n in names])
    ax.tick_params(axis="y", which="both", right=False)


def fig_bandwidth(res, stem):
    names = sorted(res, key=lambda n: -(robust(res, n, 2000)[0] or 0.0))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.4, 4.6), sharey=True, constrained_layout=True)
    # 2 kOhm a little above the row line and 1.5 kOhm a little below, as in fig_noise and the same distance on paper:
    # where the two values coincide (THS4304's flat designs have 68.5 deg at both) the open marker would otherwise
    # hide the filled one
    rows = ((2000, True, -0.15), (1500, False, 0.15))
    # In every dot chart of the note dark red marks a FET or CMOS input and blue a bipolar one; a design that needs
    # input capacitance added is drawn as a diamond
    for i, n in enumerate(names):
        col = COLORS["warm_accent"] if n in FET_PARTS else COLORS["primary"]
        for rf, filled, dy in rows:
            f3, add = robust(res, n, rf)
            if f3 is None:
                continue
            added = bool(add and add > 0.01)
            a1.plot(f3 * 1e6, i + dy, marker="D" if added else "o", ms=4.0 if added else 4.5, color=col,
                    mfc=col if filled else "white", mew=1.0, ls="none")
        if robust(res, n, 2000)[0] is None and robust(res, n, 1500)[0] is None:
            a1.text(3.3e7, i, "no robust design", va="center", color=COLORS["annotation"])
        for rf, filled, dy in rows:
            pm = flat_pm(res, n, rf)
            if pm is None:
                continue
            a2.plot(pm, i + dy, marker="o", ms=4.5, color=col, mfc=col if filled else "white", mew=1.0, ls="none")
        if flat_pm(res, n, 2000) is None and flat_pm(res, n, 1500) is None:
            a2.text(2, i, "no stable flat design", va="center", color=COLORS["annotation"])
    a1.set_xscale("log")
    a1.xaxis.set_major_formatter(LogFormatterMathtext())
    a1.xaxis.set_minor_formatter(NullFormatter())
    a1.set_xlim(3e7, 1.5e9)
    a1.axvspan(150e6, 200e6, color=COLORS["highlight"], alpha=0.24, lw=0, zorder=0)
    a1.set_xlabel(r"Bandwidth with $\geq 45^\circ$ and $\leq 1$ dB peaking (Hz)")
    a2.axvline(45, color=COLORS["annotation"], lw=LW, ls=DASH)
    a2.set_xlim(0, 90)
    a2.set_xlabel(r"Phase margin of the flat design ($^\circ$)")
    part_axis(a1, names, top=-0.75)   # room above the first row's 2-kOhm markers, which sit above the row line,
                                      # so that they keep clear of the ticks along the top
    a2.tick_params(axis="y", which="both", left=False)
    handles = [Line2D([], [], marker="o", ms=4.5, color=COLORS["primary"], ls="none", label=r"bipolar, 2 k$\Omega$"),
               Line2D([], [], marker="o", ms=4.5, color=COLORS["primary"], mfc="white", ls="none",
                      label=r"bipolar, 1.5 k$\Omega$"),
               Line2D([], [], marker="o", ms=4.5, color=COLORS["warm_accent"], ls="none", label="FET or CMOS"),
               Line2D([], [], marker="D", ms=4.0, color=COLORS["neutral"], ls="none", label="input C added")]
    a1.legend(handles=handles, loc="lower right")
    # the letters are set in from the corner by a fixed distance in points, which keeps them clear of the first row's
    # tick on the left axis of (a) and of the minor ticks along the top whatever the size of the axes
    for ax, lab in ((a1, "(a)"), (a2, "(b)")):
        ax.annotate(lab, xy=(0, 1), xycoords="axes fraction", xytext=(6, -4), textcoords="offset points", va="top")
    export(fig, stem)


def fig_noise(res, bench, stem):
    names = sorted([n for n in res if penalty(res, n, 2000) is not None], key=lambda n: penalty(res, n, 2000))
    fig, ax = plt.subplots(figsize=(4.2, 4.6), constrained_layout=True)
    for i, n in enumerate(names):
        for rf, filled, dy in ((2000, True, -0.12), (1500, False, 0.12)):
            p = penalty(res, n, rf)
            if p is None:
                continue
            ph = penalty(res, n, rf, "high")
            col = COLORS["warm_accent"] if n in FET_PARTS else COLORS["primary"]
            if ph is not None and ph > p + 0.05:
                # butt ends, so that the bar stops at the high estimate rather than half a line width beyond it;
                # OPA955's bars, 0.2-0.3 dB long, end inside its markers
                ax.plot([p, ph], [i + dy] * 2, color=col, lw=1.0, solid_capstyle="butt")
            ax.plot(p, i + dy, marker="o", ms=4.5, color=col, mfc=col if filled else "white", mew=1.0, ls="none")
    for rf, ls in (("2000", DASH), ("1500", ":")):
        ax.axvline(bench["penalty_vs_RF_dB"][rf], color=COLORS["neutral"], lw=LW, ls=ls)
    ax.set_xlim(0, 32)
    ax.set_xlabel(r"Noise above the $R_F$ Johnson floor, 10–150 MHz (dB)")
    part_axis(ax, names)
    handles = [Line2D([], [], marker="o", ms=4.5, color=COLORS["primary"], ls="none", label=r"bipolar, 2 k$\Omega$"),
               Line2D([], [], marker="o", ms=4.5, color=COLORS["primary"], mfc="white", ls="none",
                      label=r"bipolar, 1.5 k$\Omega$"),
               Line2D([], [], marker="o", ms=4.5, color=COLORS["warm_accent"], ls="none", label="FET or CMOS"),
               Line2D([], [], color=COLORS["neutral"], lw=LW, ls=DASH, label="50-$\\Omega$ benchmark,\n"
                      r"NF 2 dB, vs 2 k$\Omega$"),
               Line2D([], [], color=COLORS["neutral"], lw=LW, ls=":", label=r"the same, vs 1.5 k$\Omega$")]
    ax.legend(handles=handles, loc="upper right")
    export(fig, stem)


DR_PARTS = ("OPA818", "OPA955", "LMH6629 (COMP HI)", "OPA855", "OPA858", "OPA843", "OPA859", "THS4304",
            "OPA846", "OPA856")   # the ten amplifiers of the report's dynamic-range table at 2 kOhm


def fig_dr(res, bench, stem):
    names = sorted([n for n in DR_PARTS if dr_cancelled(res, n, 1) is not None], key=lambda n: -dr_cancelled(res, n, 1))
    currents = (0, 0.1, 1, 10)
    # greys from dark to light as the photocurrent rises: in the note's dot charts colour marks the input type (dark red
    # for FET, blue for bipolar), so the four currents are told apart by shade and by marker instead
    cols = {0: COLORS["text"], 0.1: COLORS["neutral"], 1: COLORS["annotation"], 10: "#A6A6A6"}
    marks = {0: "D", 0.1: "o", 1: "s", 10: "^"}
    fig, ax = plt.subplots(figsize=(5.6, 3.2), constrained_layout=True)
    for i, n in enumerate(names):
        for i_ma in currents:
            v = dr_cancelled(res, n, i_ma)
            if v is not None:
                ax.plot(v, i, marker=marks[i_ma], ms=4.5, color=cols[i_ma], ls="none")
    ref = bench["per_pmax"]["-10 dBm"]["dr_electronic_dB"]
    for i_ma in currents:
        ax.axvline(ref[f"{i_ma:g} mA"], color=cols[i_ma], lw=LW, ls=DASH)
    ax.set_xlim(40, 90)
    ax.set_xlabel("Electronic dynamic range in 150 MHz, 100-MHz tone (dB)")
    part_axis(ax, names)
    handles = [Line2D([], [], marker=marks[k], ms=4.5, color=cols[k], ls="none",
                      label="dark" if k == 0 else f"{k:g} mA") for k in currents]
    handles.append(Line2D([], [], color=COLORS["neutral"], lw=LW, ls=DASH, label="50-$\\Omega$ benchmark,\n$-10$ dBm, NF 2 dB,\nat each current"))
    ax.legend(handles=handles, loc="center left", bbox_to_anchor=(1.02, 0.5))
    export(fig, stem)


def fig_benchmark(stem):
    """Small-signal advantage over the benchmark, and usable dynamic range, against photocurrent."""
    i_dc = np.logspace(-5, np.log10(2e-2), 600)
    n50 = bm.bench_noise0()
    designs = bm.designs()
    # OPA955 lies within 0.4 dB of the pHEMT composite throughout (a) and below 0.6 mA in (b), and within 0.2 dB of
    # OPA855 in (b) from 0.6 mA up, so it is drawn on top of the other curves, dash-dotted: the curve beneath shows
    # through its gaps
    # The amplifiers in their own colours; the two composites, which no other figure draws, in the neutral dark
    # grey, told apart by their line; the benchmark in the light grey of reference lines, dotted
    style = {"OPA955": (part_color("OPA955"), (0, (5, 2.5, 1.5, 2.5))), "OPA855": (part_color("OPA855"), "-"),
             "OPA818": (part_color("OPA818"), "-"), "CE3512K2 composite": (COLORS["neutral"], DASH),
             "HV composite (G2 = 5.5)": (COLORS["neutral"], "-")}
    on_top = {"OPA955": 2.5}
    # the names the report uses: the composites of Sections 7.1 and 7.2
    labels = {"CE3512K2 composite": "pHEMT composite", "HV composite (G2 = 5.5)": "high-voltage composite"}
    # one legend below both panels: inside the panels the shaded band would run behind the legends' text
    fig = plt.figure(figsize=(6.4, 3.24 + 0.3), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, height_ratios=[3.24, 0.3])
    a1, a2 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
    leg = fig.add_subplot(gs[1, :])
    leg.axis("off")
    for name, d in designs.items():
        col, ls = style[name]
        z = on_top.get(name, 2)
        nt = bm.noise(d["n0"], i_dc)
        nb = bm.noise(n50, i_dc)
        a1.plot(i_dc * 1e3, 20 * np.log10(nb / nt), color=col, lw=LW, ls=ls, label=labels.get(name, name), zorder=z)
        a2.plot(i_dc * 1e3, bm.usable(d["i_max"], nt, i_dc), color=col, lw=LW, ls=ls, zorder=z)
    # The three benchmark curves coincide below 1.26 mA and above 4 mA lie in the order of their compression level,
    # the lowest at -20 dBm, so one dotted style and one legend entry serve all three (the caption gives the order)
    for k, p in enumerate((-20.0, -10.0, 0.0)):
        a2.plot(i_dc * 1e3, bm.usable(bm.bench_imax(p), bm.noise(n50, i_dc), i_dc), color=COLORS["annotation"],
                lw=LW, ls=":", label="50 $\\Omega$, −20, −10 and 0 dBm" if k == 0 else "_nolegend_")
    for ax in (a1, a2):
        ax.set_xscale("log")
        ax.xaxis.set_major_formatter(LogFormatterMathtext())
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_xlim(1e-2, 20)
        ax.axvspan(0.1, 10, color=COLORS["highlight"], alpha=0.24, lw=0, zorder=0)
        ax.set_xlabel(r"DC photocurrent of the pair, $I_1 + I_2$ (mA)")
    a1.axhline(0, color=COLORS["annotation"], lw=0.8)
    a1.set_ylim(-1, 20)
    a1.set_ylabel("Advantage over the 50-$\\Omega$ benchmark,\nsame small signal (dB)")
    a2.set_ylim(30, 85)
    a2.set_ylabel("Usable dynamic range in 150 MHz (dB)")
    h1, l1 = a1.get_legend_handles_labels()
    h2, l2 = a2.get_legend_handles_labels()
    leg.legend(h1 + h2, l1 + l2, loc="upper left", bbox_to_anchor=(0.0, 1.0), ncol=3, borderaxespad=0.0,
               borderpad=0.0, columnspacing=1.2, handletextpad=0.5)
    a1.text(0.03, 0.93, "(a)", transform=a1.transAxes)
    a2.text(0.03, 0.93, "(b)", transform=a2.transAxes)
    export(fig, stem)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fig-dir", type=Path, default=ROOT / "figures")
    ap.add_argument("--only", nargs="*", default=None,
                    help="draw only these figures, by file stem (e.g. fig20_benchmark_50ohm)")
    a = ap.parse_args()
    configure_plot_style()
    res = json.loads((ROOT / "data" / "results" / "results.json").read_text(encoding="utf-8"))
    bench = json.loads((ROOT / "data" / "results" / "benchmark_50ohm.json").read_text(encoding="utf-8"))["benchmark"]
    a.fig_dir.mkdir(parents=True, exist_ok=True)
    jobs = {"fig17_bandwidth_phase_margin_all_parts": lambda s: fig_bandwidth(res, s),
            "fig18_noise_penalty_all_parts": lambda s: fig_noise(res, bench, s),
            "fig19_dynamic_range_all_parts": lambda s: fig_dr(res, bench, s),
            "fig20_benchmark_50ohm": fig_benchmark}
    for stem, draw in jobs.items():
        if a.only is None or stem in a.only:
            draw(a.fig_dir / stem)
            print("wrote", stem, "to", a.fig_dir)


if __name__ == "__main__":
    main()
