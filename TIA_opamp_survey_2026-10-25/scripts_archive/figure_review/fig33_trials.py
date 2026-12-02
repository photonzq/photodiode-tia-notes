"""Trial renders of Figure 33 with different OPA955 styles and legend placements (one-off)."""
import sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import LogFormatterMathtext, NullFormatter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_narrative_figures as nf
import benchmark_50ohm as bm

OUT = Path(__file__).resolve().parent / "trials"
OUT.mkdir(exist_ok=True)
C, DASH, LW = nf.COLORS, nf.DASH, nf.LW


def draw(tag, ls955, legend_mode):
    i_dc = np.logspace(-5, np.log10(2e-2), 600)
    n50 = bm.bench_noise0()
    designs = bm.designs()
    style = {"OPA955": (C["teal_accent"], ls955), "OPA855": (C["primary"], "-"),
             "OPA818": (C["warm_accent"], "-"), "CE3512K2 composite": (C["purple_accent"], DASH),
             "HV composite (G2 = 5.5)": (C["cool_accent"], "-")}
    labels = {"CE3512K2 composite": "pHEMT composite", "HV composite (G2 = 5.5)": "high-voltage composite"}
    if legend_mode == "below":
        fig = plt.figure(figsize=(6.4, 3.24 + 0.42), constrained_layout=True)
        gs = fig.add_gridspec(2, 2, height_ratios=[3.24, 0.42])
        a1, a2 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
        leg = fig.add_subplot(gs[1, :])
        leg.axis("off")
    else:
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.4, 3.24), constrained_layout=True)
    for name, d in designs.items():
        col, ls = style[name]
        z = 3 if name == "OPA955" else 2
        nt = bm.noise(d["n0"], i_dc)
        nb = bm.noise(n50, i_dc)
        a1.plot(i_dc * 1e3, 20 * np.log10(nb / nt), color=col, lw=LW, ls=ls, label=labels.get(name, name), zorder=z)
        a2.plot(i_dc * 1e3, bm.usable(d["i_max"], nt, i_dc), color=col, lw=LW, ls=ls, zorder=z)
    for p, col in ((-20.0, C["grey_accent"]), (-10.0, C["neutral"]), (0.0, C["brown_accent"])):
        a2.plot(i_dc * 1e3, bm.usable(bm.bench_imax(p), bm.noise(n50, i_dc), i_dc), color=col, lw=LW, ls=":",
                label=rf"50 $\Omega$, {p:g} dBm".replace("-", "\u2212"))
    for ax in (a1, a2):
        ax.set_xscale("log")
        ax.xaxis.set_major_formatter(LogFormatterMathtext())
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_xlim(1e-2, 20)
        ax.axvspan(0.1, 10, color=C["highlight"], alpha=0.24, lw=0, zorder=0)
        ax.set_xlabel(r"DC photocurrent of the pair, $I_1 + I_2$ (mA)")
    a1.axhline(0, color=C["annotation"], lw=0.8)
    a1.set_ylim(-1, 20)
    a1.set_ylabel("Advantage over the 50-$\\Omega$ benchmark,\nsame small signal (dB)")
    a2.set_ylim(30, 85)
    a2.set_ylabel("Usable dynamic range in 150 MHz (dB)")
    if legend_mode == "below":
        h1, l1 = a1.get_legend_handles_labels()
        h2, l2 = a2.get_legend_handles_labels()
        leg.legend(h1 + h2, l1 + l2, loc="upper left", bbox_to_anchor=(0.0, 1.0), ncol=4, borderaxespad=0.0,
                   borderpad=0.0, columnspacing=1.2, handletextpad=0.5)
    else:
        kw = dict(frameon=True, facecolor="white", edgecolor="none", framealpha=1.0) if legend_mode == "opaque" else {}
        a1.legend(loc="upper right", **kw)
        a2.legend(loc="lower right", **kw)
    a1.text(0.03, 0.93, "(a)", transform=a1.transAxes)
    a2.text(0.03, 0.93, "(b)", transform=a2.transAxes)
    fig.savefig(OUT / f"fig33_{tag}.png", dpi=600)
    plt.close(fig)
    print("wrote", tag)


nf.configure_plot_style()
draw("dashdot_opaque", (0, (6, 1.5, 1.5, 1.5)), "opaque")
draw("dashdot_below", (0, (6, 1.5, 1.5, 1.5)), "below")
draw("dash33_below", (0, (3, 3)), "below")
draw("dashdot2_below", (0, (5, 2.5, 1.5, 2.5)), "below")
