"""Recommended designs against the variable-gain commercial amplifier (Section 6.10, Table 6.10, Figure A.3).

For each transimpedance of the sweep, 10 kOhm to 1 GOhm, and each photodiode capacitance from 1 pF to 1 nF in E6
steps, every amplifier of data/amplifiers.json is designed as the sweep designs it (hg_analysis.design_row: the
smallest C_F of at least 0.1 pF within 0.1 dB of maximally flat, with 1 pF of stray capacitance at the summing
node), on a photodiode of that capacitance whose shunt resistance is taken as infinite; Section 6.6 covers
photodiodes whose shunt resistance is not well above R_F. A part whose own design is stable at its minimum stable
gain and whose bandwidth reaches the commercial amplifier's bandwidth B at that transimpedance is held to B as
hg_commercial_benchmark.held_candidate holds it (a larger C_F, or a low-pass filter after its own design where a
larger C_F would take a decompensated part below its minimum stable gain), and its excess noise over [1 Hz, B] is
set against the commercial amplifier's from Eq. (30c). Parts whose built design, held or with a filter, fails the
open-loop-gain condition of Section 3.1, and the preproduction OPA955, are left out; the condition is judged on the
built design because holding to B raises C_F and so lowers the noise gain. A part that cannot reach B even with C_F
at the resistor's own 0.1 pF, by Eq. (19) with a margin of 1.5, is not designed.

Below DC_FROM a bipolar-input part counts as the quietest only where it is more than BIPOLAR_DB quieter than every
FET-input design: a smaller margin lies within the model's error, and its bias current costs volts of output error
at these gains. Designs within EPS_DB of the quietest count as equally quiet. Among them the recommended design is, below DC_FROM,
a monolithic op amp where there is one and otherwise a discrete-JFET composite, and from DC_FROM up the part with
the smallest error from bias current and offset at 85 C (Section 6.5). The secondary option is, below DC_FROM, the
quietest design of the other kind (composite or monolithic op amp; the next op amp where no composite reaches B),
and from DC_FROM up the quietest other design. Along each transimpedance a choice is kept while it stays
admissible. Where the commercial amplifier is quieter than every design by more than INSTRUMENT_DB it is the
recommendation, and the quietest design is the secondary option. Neighbouring capacitances with the same
recommendation form one row of Table 6.10; where the secondary option changes within a row, each is given with its
capacitances.

The SPICE look-up table of Appendix A.11 (hg_spice_lut.py) simulates each recommendation with its manufacturer's
model; where it finds another of the model's near-equal designs more than 0.5 dB quieter, choices() puts that design
in place (spice_overrides), and Table 6.10 says so. Order: this script, then hg_spice_lut.py, then this script again
with --reuse.

Writes data/results/recommendations.json, data/results/note_tables/table_6_10.md and
figures/fig_recommendation_map.{png,pdf}; figure_a3_markdown() serves hg_appendix_tables.py. With --reuse the
results file is read instead of recomputed (the computation takes about a minute and a half).

Usage: python hg_recommendation.py [--reuse]
"""
from __future__ import annotations

import json
import math
import sys

import numpy as np

import hg_model as m
from hg_analysis import C_PAR, C_STRAY, design_row
from hg_commercial_benchmark import (AMPS, BIPOLAR_DB, COLORS, GAINS, PREPRODUCTION, bipolar, commercial_dn,
                                     configure_plot_style, held_candidate, setting)
from hg_tables import eng

RESULTS = m.DATA / "results" / "recommendations.json"
TABLE = m.DATA / "results" / "note_tables" / "table_6_10.md"
FIG = m.DATA.parent / "figures" / "fig_recommendation_map"
E6 = (1.0, 1.5, 2.2, 3.3, 4.7, 6.8)
CAPS_PF = [round(v * 10 ** k, 1) for k in (0, 1, 2) for v in E6] + [1000.0]
EPS_DB = 0.2            # designs within this of the quietest count as equally quiet
DC_FROM = 1e8           # from 100 MOhm up the DC error decides among equally quiet designs (Section 6.5)
INSTRUMENT_DB = 0.5     # the commercial amplifier is recommended where it is quieter than every design by more


# ------------------------------------------------------------------ computation
def cell(g: float, c_pf: float) -> dict:
    """One transimpedance and one photodiode capacitance: every part held to the commercial amplifier's band."""
    ln = setting("low_noise", g)
    band = ln["bw_Hz"]
    src = m.Source(f"{c_pf:g} pF", c_pf * 1e-12, math.inf)
    cands = []
    for name, a in AMPS.items():
        if name in PREPRODUCTION or (a.max_rf is not None and g > a.max_rf * 1.0001):
            continue
        c_node = src.c_d + a.c_in + C_STRAY
        if 1.5 * math.sqrt(a.gbw / (2 * math.pi * g * (c_node + C_PAR))) < band:
            continue
        r = design_row(a, g, src)
        if not r["stable_vs_min_gain"] or r["f3_Hz"] < band * 0.999:
            continue
        c = held_candidate(a, g, src, band, r["cf_pF"] * 1e-12)   # judges the open-loop gain on the built design
        if c is not None:
            c["i_err_85_A"] = r["i_err_85_A"]       # bias current plus offset over the node, at 85 C (Section 6.5)
            cands.append(c)
    cands.sort(key=lambda c: c["dN_dB"])
    return {"gain": g, "band_Hz": band, "c_pF": c_pf, "instrument_dN_dB": commercial_dn(ln, g, src, band),
            "candidates": cands}


def compute() -> dict:
    cells = []
    for g in GAINS:
        for c_pf in CAPS_PF:
            cells.append(cell(g, c_pf))
            print(f"G = {g:.0e} V/A, {c_pf:6g} pF: {len(cells[-1]['candidates'])} parts reach B", flush=True)
    return {"about": "Section 6.10, Table 6.10 and Figure A.3; hg_recommendation.py. Photodiode shunt resistance "
                     "infinite; every part held to the commercial amplifier's low-noise bandwidth B.",
            "caps_pF": CAPS_PF, "cells": cells}


# ------------------------------------------------------------------ choosing the recommendation
def _comp(x: dict) -> bool:
    return "composite" in x["amp"]


def _dc(x: dict) -> float:
    """Error from bias current and offset at 85 C; a composite's is not known from the data and counts last."""
    return math.inf if x.get("i_err_85_A") is None else x["i_err_85_A"]


def _near(pool: list[dict]) -> list[dict]:
    if not pool:
        return []
    m0 = min(x["dN_dB"] for x in pool)
    return [x for x in pool if x["dN_dB"] <= m0 + EPS_DB]


def adm_recommended(c: dict) -> list[dict]:
    """The designs that may be recommended: within EPS_DB of the quietest; below DC_FROM only the monolithic op
    amps among them where there are any. Below DC_FROM a bipolar-input part counts as the quietest only where it is
    more than BIPOLAR_DB quieter than every FET-input design (hg_commercial_benchmark.prefer_fet)."""
    pool = c["candidates"]                        # sorted by excess noise in cell()
    if c["gain"] < DC_FROM and pool and bipolar(pool[0]["amp"]):
        fet = [x for x in pool if not bipolar(x["amp"])]
        if fet and fet[0]["dN_dB"] <= pool[0]["dN_dB"] + BIPOLAR_DB:
            pool = fet
    near = _near(pool)
    if c["gain"] < DC_FROM:
        return [x for x in near if not _comp(x)] or near
    return near


def adm_secondary(c: dict, rec: str) -> list[dict]:
    """The designs that may be the secondary option: below DC_FROM the other kind than the recommended design
    (composite or monolithic op amp), or the other op amps where no design of that kind reaches B; from DC_FROM up
    any other design. Within EPS_DB of the quietest of them."""
    others = [x for x in c["candidates"] if x["amp"] != rec]
    if c["gain"] < DC_FROM:
        pool = [x for x in others if _comp(x) != ("composite" in rec)] or [x for x in others if not _comp(x)]
    else:
        pool = others
    return _near(pool)


def along(n: int, adm, prefer) -> list[dict | None]:
    """Choices along one transimpedance: the previous part is kept while it stays admissible; otherwise the
    admissible part that prefer() ranks first, then the one that stays admissible over the most following
    capacitances, then the quietest."""
    out, cur = [], None
    names = [{x["amp"]: x for x in adm(i)} for i in range(n)]
    for i in range(n):
        if cur in names[i]:
            out.append(names[i][cur])
            continue
        if not names[i]:
            cur = None
            out.append(None)
            continue

        def run(name: str) -> int:
            k = 0
            for j in range(i, n):
                if name not in names[j]:
                    break
                k += 1
            return k
        best = min(names[i].values(), key=lambda x: (*prefer(x), -run(x["amp"]), x["dN_dB"]))
        cur = best["amp"]
        out.append(best)
    return out


SPICE_LUT = m.DATA / "results" / "spice_lut.json"


def spice_overrides() -> dict:
    """(transimpedance, capacitance) -> the part that the SPICE look-up table (hg_spice_lut.py) puts in place of the
    model's recommendation, where the manufacturers' models find another of the model's near-equal designs more
    than 0.5 dB quieter."""
    if not SPICE_LUT.exists():
        return {}
    lut = json.loads(SPICE_LUT.read_text(encoding="utf-8"))
    return {(k["gain"], k["c_pF"]): k["corrected"]["part"] for k in lut["cases"] if k.get("corrected")}


def choices(res: dict, use_spice: bool = True) -> list[dict]:
    """Every cell with its recommended design, secondary option and status: 'ours', or 'instrument' where the
    commercial amplifier is quieter than every design by more than INSTRUMENT_DB, or 'none'. With use_spice, the
    replacements of the SPICE look-up table are applied, and the secondary options follow from them."""
    over = spice_overrides() if use_spice else {}
    out = []
    for g in GAINS:
        cells = [c for c in res["cells"] if c["gain"] == g]
        n = len(cells)
        dc_first = g >= DC_FROM
        rec = along(n, lambda i: adm_recommended(cells[i]), lambda x: (_dc(x),) if dc_first else ())
        for i, c in enumerate(cells):
            p = over.get((g, c["c_pF"]))
            if p:
                rec[i] = next(x for x in c["candidates"] if x["amp"] == p)
        sec = along(n, lambda i: adm_secondary(cells[i], rec[i]["amp"]) if rec[i] else [], lambda x: ())
        for c, r, s in zip(cells, rec, sec):
            q = c["candidates"][0] if c["candidates"] else None
            if q is None:
                status = "none"
            elif c["instrument_dN_dB"] < q["dN_dB"] - INSTRUMENT_DB:
                status, r, s = "instrument", None, q
            else:
                status = "ours"
            out.append({**c, "status": status, "recommended": r, "secondary": s,
                        "spice_corrected": (g, c["c_pF"]) in over})
    return out


def groups(res: dict) -> list[list[dict]]:
    """Neighbouring capacitances of one transimpedance with the same recommendation (one row of Table 6.10)."""
    def key(c):
        r = c["recommended"]
        return c["status"], r["amp"] if r else None
    out, cur = [], []
    for c in choices(res):
        if cur and (c["gain"] != cur[-1]["gain"] or key(c) != key(cur[-1])):
            out.append(cur)
            cur = []
        cur.append(c)
    out.append(cur)
    return out


# ------------------------------------------------------------------ Table 6.10
def _cap(c_pf: float) -> str:
    return eng(c_pf * 1e-12, "F")


def _span(vals: list[float]) -> str:
    lo, hi = f"{min(vals):.1f}", f"{max(vals):.1f}"
    return lo if lo == hi else f"{lo}–{hi}"


def _caps(grp: list[dict]) -> str:
    lo, hi = grp[0]["c_pF"], grp[-1]["c_pF"]
    return _cap(lo) if lo == hi else f"{_cap(lo)}–{_cap(hi)}"


def _one(sub: list[dict], key: str) -> str:
    """One part over consecutive capacitances: its excess noise and, where it needs one, the filter."""
    items = [c[key] for c in sub]
    text = f"{items[0]['amp']}, {_span([i['dN_dB'] for i in items])} dB"
    filt = [c["c_pF"] for c, i in zip(sub, items) if i.get("via") == "filter"]
    if filt and len(filt) == len(sub):
        text += ", with a filter"
    elif len(filt) == 1:
        text += f", with a filter at {_cap(filt[0])}"
    elif filt:
        text += f", with a filter up to {_cap(max(filt))}"
    return text


def _part(grp: list[dict], key: str) -> str:
    """The part named under key over a row; where it changes along the row, each part with its capacitances."""
    runs, cur = [], []
    for c in grp:
        if c[key] is None:
            continue
        if cur and c[key]["amp"] != cur[-1][key]["amp"]:
            runs.append(cur)
            cur = []
        cur.append(c)
    if cur:
        runs.append(cur)
    if not runs:
        return "–"
    if len(runs) == 1:
        return _one(runs[0], key)
    return "; ".join(f"{_one(r, key)} ({_caps(r)})" for r in runs)


def _against(grp: list[dict]) -> str:
    """How much quieter (or noisier) the recommended design is than the commercial amplifier, over the row."""
    d = [round(c["instrument_dN_dB"] - c["recommended"]["dN_dB"], 1) for c in grp]
    lo, hi = min(d), max(d)
    if lo > 0:
        return f"{_span(d)} dB quieter"
    if hi < 0:
        return f"{_span([-x for x in d])} dB noisier"
    if lo == 0 and hi == 0:
        return "equal"
    if lo == 0:
        return f"0.0–{hi:.1f} dB quieter"
    if hi == 0:
        return f"0.0–{-lo:.1f} dB noisier"
    return f"from {-lo:.1f} dB noisier to {hi:.1f} dB quieter"


def table_6_10(res: dict | None = None) -> str:
    res = res or json.loads(RESULTS.read_text(encoding="utf-8"))
    out = ["| Transimpedance $G$ (commercial amplifier's $B$) | Photodiode capacitance | Recommended: part, "
           "$\\Delta N$ | Secondary option: part, $\\Delta N$ | Commercial amplifier, low-noise setting: "
           "$\\Delta N$ | Recommended design against the commercial amplifier |",
           "|---|---|---|---|---|---|"]
    last_g = None
    for grp in groups(res):
        c0 = grp[0]
        g_cell = f"{eng(c0['gain'], 'Ω')} ({eng(c0['band_Hz'], 'Hz')})" if c0["gain"] != last_g else ""
        last_g = c0["gain"]
        inst = _span([c["instrument_dN_dB"] for c in grp])
        if c0["status"] == "instrument":
            rec = f"The commercial amplifier, {inst} dB"
            sec = _part(grp, "secondary")
            gap = _span([c["secondary"]["dN_dB"] - c["instrument_dN_dB"] for c in grp])
            remark = f"the commercial amplifier is {gap} dB quieter than any design of the sweep"
        elif c0["status"] == "none":
            rec, sec, remark = "–", "–", "no design reaches $B$"
        else:
            rec, sec, remark = _part(grp, "recommended"), _part(grp, "secondary"), _against(grp)
            by_spice = [c for c in grp if c.get("spice_corrected")]
            if by_spice:
                remark += f"; chosen by SPICE at {_caps(by_spice)} (Appendix A.11)"
            bip = [c for c in grp if c["secondary"] and bipolar(c["secondary"]["amp"])
                   and c["secondary"]["dN_dB"] < c["recommended"]["dN_dB"]]
            if bip:
                d = _span([c["recommended"]["dN_dB"] - c["secondary"]["dN_dB"] for c in bip])
                remark += (f"; the bipolar {bip[0]['secondary']['amp']} is {d} dB quieter at {_caps(bip)}, "
                           "within the model's error (Section 6.10)")
        out.append(f"| {g_cell} | {_caps(grp)} | {rec} | {sec} | {inst} dB | {remark} |")
    return "\n".join(out)


# ------------------------------------------------------------------ Figure A.3
SHORT = {"BF862 composite": "BF862", "IF3601 composite": "IF3601", "LSK170 composite": "LSK170"}


def figure_a3(res: dict | None = None) -> None:
    """Table 6.10 as two maps side by side, per transimpedance and photodiode capacitance: (a) the excess noise of
    the recommended design, the commercial amplifier's own where it is the recommendation; (b) the commercial
    amplifier's excess noise minus that of the recommended design, or minus that of the quietest design where the
    commercial amplifier is recommended. The recommended part is written over each run of capacitances. A name that
    does not fit across its run is written vertically, and 'commercial' is shortened to 'comm.' where neither
    direction fits; the fit is measured on the laid-out figure."""
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, PowerNorm, TwoSlopeNorm
    from matplotlib.ticker import LogFormatterMathtext

    res = res or json.loads(RESULTS.read_text(encoding="utf-8"))
    configure_plot_style()
    caps = list(res["caps_pF"])
    ca = np.array(caps)
    edges = np.concatenate([[ca[0] / math.sqrt(ca[1] / ca[0])], np.sqrt(ca[1:] * ca[:-1]),
                            [ca[-1] * math.sqrt(ca[-1] / ca[-2])]])
    absolute = np.full((len(GAINS), len(caps)), np.nan)
    margin = np.full((len(GAINS), len(caps)), np.nan)
    for c in choices(res):
        gi, ci = GAINS.index(c["gain"]), caps.index(c["c_pF"])
        best = c["recommended"] if c["status"] == "ours" else c["secondary"]
        if best is not None:
            margin[gi, ci] = c["instrument_dN_dB"] - best["dN_dB"]
        if c["status"] == "instrument":
            absolute[gi, ci] = c["instrument_dN_dB"]
        elif c["status"] == "ours" and c["recommended"] is not None:
            absolute[gi, ci] = c["recommended"]["dN_dB"]
    # (a) is sequential (Delta N >= 0, no meaningful centre): off-white to the palette's muted purple, on a
    # square-root scale, because most recommended designs lie within 0-5 dB and a linear scale to 25 dB would
    # draw them all alike; (b) is signed: the muted blue-white-red map centred at 0 dB
    seq = LinearSegmentedColormap.from_list("muted_purple", ["#F7F7F4", "#6B5B95"], N=256)
    div = LinearSegmentedColormap.from_list("muted_classic", ["#385C9E", "#7891B8", "#C4CEDD", "#F7F7F4",
                                                              "#E2C2BC", "#BE7773", "#9E403D"], N=256)
    n_abs = PowerNorm(gamma=0.5, vmin=0.0, vmax=float(math.ceil(np.nanmax(absolute))))
    lim = max(1.0, float(np.nanmax(np.abs(margin))))       # symmetric, so that a near-tie stays near white
    n_div = TwoSlopeNorm(vmin=-lim, vcenter=0.0, vmax=lim)

    fig = plt.figure(figsize=(7.2, 4.1), constrained_layout=True)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.05])
    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1], sharey=ax_a)
    panels = ((ax_a, absolute, seq, n_abs, fig.add_subplot(gs[1, 0]), "(a) Excess noise of the recommended design",
               "Recommended design's $\\Delta N$ (dB)"),
              (ax_b, margin, div, n_div, fig.add_subplot(gs[1, 1]), "(b) Margin over the commercial amplifier",
               "Commercial amplifier's $\\Delta N$ minus\nthe recommended design's (dB)"))
    runs = []
    for grp in groups(res):
        gi = GAINS.index(grp[0]["gain"])
        cols = [caps.index(c["c_pF"]) for c in grp]
        if grp[0]["status"] == "instrument":
            names = ("commercial", "comm.")
        elif grp[0]["status"] == "ours":
            names = (SHORT.get(grp[0]["recommended"]["amp"], grp[0]["recommended"]["amp"]),)
        else:
            names = ("",)
        runs.append((gi, edges[cols[0]], edges[cols[-1] + 1], names))
    for ax, values, cmap, norm, cax, title, label in panels:
        mesh = ax.pcolormesh(edges, np.arange(len(GAINS) + 1) - 0.5, values, cmap=cmap, norm=norm, shading="flat",
                             edgecolors="white", linewidth=0.4)
        for gi, lo, hi, _ in runs:
            if lo > edges[0] * 1.0001:
                ax.plot([lo, lo], [gi - 0.5, gi + 0.5], color=COLORS["text"], linewidth=1.0)
        ax.set_xscale("log")
        ax.set_xlim(edges[0], edges[-1])
        ax.xaxis.set_major_formatter(LogFormatterMathtext())
        ax.set_ylim(-0.5, len(GAINS) - 0.5)
        ax.tick_params(axis="y", which="both", right=False, length=0)
        ax.set_xlabel("Photodiode capacitance, $C_D$ (pF)")
        ax.set_title(title, loc="left")
        bar = fig.colorbar(mesh, cax=cax, orientation="horizontal")
        bar.set_label(label)
        if norm is n_abs:
            bar.set_ticks([t for t in (0, 1, 2, 5, 10, 15, 20, 25) if t <= norm.vmax])
    ax_a.set_yticks(range(len(GAINS)))
    ax_a.set_yticklabels([eng(g, "Ω") for g in GAINS])
    ax_a.set_ylabel("Transimpedance, $G$")
    plt.setp(ax_b.get_yticklabels(), visible=False)

    fig.canvas.draw()                            # lay the figure out before measuring the labels
    renderer = fig.canvas.get_renderer()
    for ax, values, cmap, norm, *_ in panels:
        for gi, lo, hi, names in runs:
            if not names[0]:
                continue
            xc = math.sqrt(lo * hi)
            ci = min(max(int(np.searchsorted(edges, xc)) - 1, 0), len(caps) - 1)
            rgba = cmap(norm(values[gi, ci]))    # the colour under the label
            lum = 0.2126 * rgba[0] + 0.7152 * rgba[1] + 0.0722 * rgba[2]
            (x0, y0), (x1, y1) = ax.transData.transform([(lo, gi - 0.5), (hi, gi + 0.5)])
            room_w, room_h = 0.9 * abs(x1 - x0), 0.9 * abs(y1 - y0)
            t = ax.text(xc, gi, names[0], ha="center", va="center",
                        color="white" if lum < 0.45 else COLORS["text"])
            for name in names:
                for rotation in (0, 90):
                    t.set_text(name)
                    t.set_rotation(rotation)
                    box = t.get_window_extent(renderer)
                    if box.width <= room_w and box.height <= room_h:
                        break
                else:
                    continue
                break
    FIG.parent.mkdir(exist_ok=True)
    fig.savefig(FIG.with_suffix(".png"), dpi=600)
    fig.savefig(FIG.with_suffix(".pdf"))
    plt.close(fig)


def figure_a3_markdown(res: dict | None = None) -> str:
    """The image line and caption of Figure A.3 for Appendix A; the sentences on cells where the commercial amplifier
    is recommended appear only where there are such cells."""
    res = res or json.loads(RESULTS.read_text(encoding="utf-8"))
    inst = any(c["status"] == "instrument" for c in choices(res))
    return ("![Figure A.3](figures/fig_recommendation_map.png)\n\n"
            "*Figure A.3. Table 6.10 as two maps, for each transimpedance $G$ and photodiode capacitance $C_D$ (E6 "
            "steps from 1 pF to 1 nF, shunt resistance well above $R_F$), with every excess noise $\\Delta N$ taken "
            "over the commercial amplifier's bandwidth $B$. (a) The excess noise of the recommended design"
            + (", or of the commercial amplifier where it is the recommendation," if inst else "")
            + " on a square-root colour scale, so that the many designs within 0–5 dB stay apart. (b) The commercial "
            "amplifier's $\\Delta N$ in its low-noise setting minus that of the recommended design: red where the "
            "recommended design is quieter, blue where the commercial amplifier is, near white where they are equal"
            + ("; where the commercial amplifier is recommended, it is set against the quietest design" if inst else "")
            + ". Each run of capacitances with the same recommendation carries its name, a composite under the name "
            "of its JFET, written vertically where the run is too narrow, and black lines separate the runs"
            + ("; 'comm.' marks the commercial amplifier" if inst else "") + ". `hg_recommendation.py`.*")


def main() -> None:
    res = json.loads(RESULTS.read_text(encoding="utf-8")) if "--reuse" in sys.argv else compute()
    if "--reuse" not in sys.argv:
        RESULTS.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    TABLE.write_text(table_6_10(res) + "\n", encoding="utf-8", newline="\n")
    figure_a3(res)
    print(table_6_10(res))


if __name__ == "__main__":
    main()
