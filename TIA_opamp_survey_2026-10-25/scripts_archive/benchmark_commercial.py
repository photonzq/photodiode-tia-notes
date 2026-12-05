"""Commercial current amplifiers against our single-stage TIAs of the same gain (Sections 2.7 and 6.11 of the note).

The instruments are packaged current amplifiers with a coaxial current input and a 50-ohm output: a fixed-gain
family (5 kV/A at 400 MHz, 20 kV/A at 200 MHz, 50 kV/A at 100 MHz, all into 50 ohm) and a variable-gain amplifier
(10^2-10^8 V/A into 50 ohm, up to 200 MHz, in a low-noise and a high-speed mode). Their datasheet values, with
pages, are in data/commercial_current_amplifiers.json; the note describes each by its class, gain and bandwidth.

Equal gain. The instruments' transimpedances G_50 are specified into a 50-ohm load from a 50-ohm output resistance,
so into a high-impedance load they have 2 G_50. A single-stage TIA whose output drives the same 50-ohm load
through the 50-ohm back-termination of Figure 1 has R_F/2 into it. The same gain therefore needs R_F = 2 G_50, and
the op amp then drives 100 ohm. Compared are the settings whose matched R_F lies between 200 ohm and 100 kohm: the
three fixed-gain members (10, 40 and 100 kohm) and the variable-gain amplifier at 10^2 V/A (200 ohm), 10^3 V/A in
both modes (2 kohm) and 10^4 V/A in both modes (20 kohm).

Our side, single stage. At each matched R_F, every amplifier carried forward (those of Section 6.10) gets the
robust design of Section 6.10 on the 1-pF node with 0.35 pF of board capacitance and 0.1 pF across R_F: the widest
bandwidth with at least 45 deg of phase margin and at most 1 dB of peaking, with no capacitance added at the input;
where no such design exists, capacitance is added at the input as the robust rule of Section 1.5 allows (Table A9.2).
The widest of these designs over a grid of R_F is the bandwidth a single stage reaches at each gain (the envelope).

Compared for each instrument setting:
  - bandwidth: the instrument's against the widest of our designs at the matched R_F;
  - the common band B_c and the design compared. If some of our designs reach the instrument's bandwidth, B_c is
    that bandwidth and the quietest of those designs over it is compared. If none does, every design that reaches
    at least two thirds of the widest design's bandwidth is compared over its own bandwidth, B_c being that
    bandwidth, and two are reported: the widest, and the one whose noise is lowest relative to the instrument's over
    the same band (the largest advantage below). The two-thirds limit keeps the comparison near the edge of what a
    single stage reaches, rather than trading half the bandwidth for a fraction of a decibel. Where the design
    compared is OPA955, a preproduction part, the best production part is reported beside it;
  - band noise over 10 kHz-B_c, input-referred, in the dark. Ours: the note's Eq. (19) (tia_model.noise_components,
    central FET model; the current noise at its white level). The instrument's: the output noise of its datasheet
    divided by its DC transimpedance, with the input open, i.e.
        fixed-gain:    s0 + s2 f^2 through the two markers of the printed spectrum;
        variable-gain: only a density at 1 MHz and an integrated figure, measured over three times the bandwidth
                       through a first-order filter, are given. White noise at the spot density is the lower
                       estimate, the integrated figure the upper one: at 10^3 V/A (low noise) and 10^4 V/A the
                       integrated figures imply 2.6 to 4.6 times the spot density, i.e. a density that rises across
                       the band;
    plus the pair's 1 pF through the instrument's input voltage noise e_n, e_n 2 pi f C_D, added in power (for the
    fixed-gain members also in amplitude, the larger of the two ways it can combine with the measured density);
  - the ceiling, the largest peak input current: the instrument's input range for linear amplification; ours the
    amplitude of Eq. (26) at a tone of 2/3 B_c into 100 ohm (swing into 100 ohm where the datasheet gives it, slew
    rate, output current), divided by |Z_T| at the tone; and the peak output amplitude at the 50-ohm load;
  - the dynamic range over B_c in the dark, Eq. (50): 20 log10(I_pk / sqrt 2 / i_n,B);
  - where no single stage reaches the instrument's bandwidth, the largest R_F at which the envelope still does:
    the rest of the gain can come only from a voltage amplifier after the TIA, which adds its own noise.

The same designs give a lookup table of the single stage to use (Table A6.42): for R_F = 200 ohm to 100 kohm and a
required bandwidth B of 10, 30, 100 or 300 MHz, the quietest production amplifier whose robust single stage reaches
B, with its input noise averaged over 10 kHz-B in the dark and its dark dynamic range over B (Eq. (50), the ceiling
of Eq. (26) into 100 ohm at a tone of 2B/3, as above); where another production part gives more dynamic range,
through its larger swing, it is named with its own; and where the preproduction OPA955 would be quieter, its noise
and dynamic range are given. A cell with no design that reaches B means that only a voltage amplifier after a
smaller R_F gives both the gain and the bandwidth.

No simulation; about five minutes (the design searches). Writes data/results/benchmark_commercial.json; --tables
prints the rows of Tables A6.40, A6.41 and A6.42; --figure draws Figure 34 (figures/fig20b_benchmark_commercial.png
and .pdf) from the saved results, in the style of make_narrative_figures.py, and --fig-dir <dir> writes it to <dir>
instead (an output folder alone also selects --figure, so it can never start the design searches).

Usage: python benchmark_commercial.py [--tables or --figure [--fig-dir <dir>]]
"""
import json
import sys
from pathlib import Path

import numpy as np

import run_analysis as ra
import tia_model as tm
from parts_db import PARTS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data" / "commercial_current_amplifiers.json"
OUT = ROOT / "data" / "results" / "benchmark_commercial.json"
K_B, T = tm.K_B, tm.T_ROOM
C_D = 1e-12            # the pair at the summing node (Table 1.1)
C_FPAR = 0.1e-12       # across R_F, close to the parasitic alone (Table 1.1), as in Table A6.39
R_LOAD = 100.0         # the op amp's load behind a 50-ohm back-termination into 50 ohm
F_LO = 1e4             # lower edge of every band integral (the model's grid starts there)
SHORTFALL_KEEP = 2 / 3 # where no design reaches the instrument's bandwidth, candidates keep 2/3 of the widest's
NAMES = ["OPA855", "OPA955", "LMH6629", "OPA856", "OPA858", "OPA859", "THS4304", "OPA818", "OPA846", "OPA843"]
LABEL = {"LMH6629": "LMH6629 (COMP HI)"}
LOOKUP_RF = (200.0, 500.0, 1e3, 2e3, 5e3, 1e4, 2e4, 5e4, 1e5)   # the rows of Table A6.42
LOOKUP_BW = (10e6, 30e6, 100e6, 300e6)                           # its columns: the bandwidth required
PREPRODUCTION = {"OPA955"}
SHOW_MORE_DR_DB = 1.0      # Table A6.42 names a part with more swing when it adds at least this much dynamic range,
SHOW_PREPRODUCTION_DB = 0.5  # and OPA955 when it is at least this much quieter than the production part
RF_GRID = np.unique(np.round(np.concatenate([np.logspace(2, np.log10(2e5), 22), [200, 2e3, 1e4, 2e4, 4e4, 1e5]]), 6))

# the settings compared, in order of gain, with the names the note uses
SETTINGS = [  # (key, family, member or setting, name in the note)
    ("v1e2LN", "variable", "1e2_low_noise", "variable gain, $10^2$ V/A, low noise, 200 MHz"),
    ("v1e3HS", "variable", "1e3_high_speed", "variable gain, $10^3$ V/A, high speed, 175 MHz"),
    ("v1e3LN", "variable", "1e3_low_noise", "variable gain, $10^3$ V/A, low noise, 80 MHz"),
    ("f5k", "fixed", "5k", "fixed gain, 5 kV/A, 400 MHz"),
    ("v1e4HS", "variable", "1e4_high_speed", "variable gain, $10^4$ V/A, high speed, 80 MHz"),
    ("v1e4LN", "variable", "1e4_low_noise", "variable gain, $10^4$ V/A, low noise, 14 MHz"),
    ("f20k", "fixed", "20k", "fixed gain, 20 kV/A, 200 MHz"),
    ("f50k", "fixed", "50k", "fixed gain, 50 kV/A, 100 MHz"),
]


# ------------------------------------------------------------------------------------------------ the instruments
def noise_bandwidth_factors():
    """Noise bandwidths, in units of the bandwidth f_c, of the variable-gain datasheet's integrated-noise measurement:
    the amplifier's response (a single pole, or second-order Butterworth) times a first-order filter at 3 f_c."""
    x = np.linspace(0, 400, 4000001)
    out = {}
    for name, h2 in (("single pole", 1 / (1 + x ** 2)), ("second-order Butterworth", 1 / (1 + x ** 4))):
        w = h2 / (1 + x ** 2 / 9)
        out[name] = float(np.trapezoid(w, x))
    return out


def instruments():
    """Each compared setting with its datasheet values and its noise model as a function of frequency."""
    d = json.loads(DATA.read_text(encoding="utf-8"))
    nbw = noise_bandwidth_factors()
    out = {}
    for key, fam, sub, name in SETTINGS:
        if fam == "fixed":
            m = d["fixed_gain"]["members"][sub]
            (f1, v1), (f2, v2) = m["noise_markers_output_V"]
            i1, i2 = v1 / m["z_t_ohm"], v2 / m["z_t_ohm"]   # referred by the DC transimpedance, as the datasheet does
            s2 = (i2 ** 2 - i1 ** 2) / (f2 ** 2 - f1 ** 2)
            s0 = i1 ** 2 - s2 * f1 ** 2
            x = dict(g50=m["z_t_ohm"], bw=m["bw_MHz"] * 1e6, e_n=m["e_n_V"], i_pk=m["i_pk_lin_A"],
                     v_out50=m["i_pk_lin_A"] * m["z_t_ohm"], model="markers",
                     s0=s0, s2=s2, i1=i1, i2=i2, f1=f1, f2=f2)
        else:
            s = d["variable_gain"]["settings"][sub]
            c = d["variable_gain"]["common"]
            x = dict(g50=s["z_t_ohm"], bw=s["bw_MHz"] * 1e6, e_n=c["e_n_V"], i_pk=s["i_pk_lin_A"],
                     v_out50=s["i_pk_lin_A"] * s["z_t_ohm"], model="spot and integrated",
                     i_spot=s["i_n_spot_A"], f_spot=s["f_spot_Hz"], i_int=s["integrated_noise_A_rms"],
                     white_from_integrated={k: s["integrated_noise_A_rms"] / np.sqrt(v * s["bw_MHz"] * 1e6)
                                            for k, v in nbw.items()})
        x.update(key=key, name=name, rf=2.0 * x["g50"])
        out[key] = x
    return out, nbw


def instrument_noise(x, b_hi):
    """Band noise (A rms) over F_LO-b_hi, lower and upper estimate, with the pair's 1 pF added in power."""
    f = np.linspace(F_LO, b_hi, 40001)
    cap2 = (x["e_n"] * 2 * np.pi * f * C_D) ** 2
    if x["model"] == "markers":
        n = float(np.sqrt(np.trapezoid(x["s0"] + x["s2"] * f ** 2 + cap2, f)))
        return n, n
    lo = float(np.sqrt(np.trapezoid(x["i_spot"] ** 2 + cap2, f)))
    # the integrated figure covers the whole response; it is used as given when the band is the instrument's own,
    # and scaled as sqrt(band) below it (a narrower band than the instrument's does not occur in this comparison)
    hi = float(np.sqrt(x["i_int"] ** 2 * min(1.0, (b_hi - F_LO) / (x["bw"] - F_LO)) + np.trapezoid(cap2, f)))
    return lo, max(lo, hi)


def instrument_noise_amplitude(x, b_hi):
    """For a fixed-gain member: band noise with the pair's 1 pF added to the measured density in amplitude."""
    if x["model"] != "markers":
        return None
    f = np.linspace(F_LO, b_hi, 40001)
    s = (np.sqrt(x["s0"] + x["s2"] * f ** 2) + x["e_n"] * 2 * np.pi * f * C_D) ** 2
    return float(np.sqrt(np.trapezoid(s, f)))


# ------------------------------------------------------------------------------------------------ our single stage
def design(name, rf):
    """The robust single-stage design of Section 6.10 at R_F, with input capacitance added only if needed."""
    p = PARTS[LABEL.get(name, name)]
    ol = ra.open_loop_model(p)[0]
    c_t0 = ra.C_D + ra.C_PCB_NOM + p["c_cm"] + p["c_diff"]
    full = ra.C_ADD_SCAN
    try:
        ra.C_ADD_SCAN = (0.0,)
        d = ra.robust_design(ol, rf, c_t0, C_FPAR)
        added = False
        if d is None:
            ra.C_ADD_SCAN = full
            d = ra.robust_design(ol, rf, c_t0, C_FPAR)
            added = d is not None
    finally:
        ra.C_ADD_SCAN = full
    if d is None:
        return None
    return dict(amp=name, rf=rf, added_capacitance=added, f3=d["f3_MHz"] * 1e6, pm=d["pm_deg"],
                peak=d["peaking_dB"], c_t=d["C_T_pF"] * 1e-12, c_f=d["C_F_real_pF"] * 1e-12, c_add=d["C_add_pF"] * 1e-12,
                _p=p, _ol=ol)


def our_noise(dz, b_hi):
    """Input-referred band noise (A rms) of one design over F_LO-b_hi, in the dark (Eq. (19))."""
    f = np.linspace(F_LO, b_hi, 40001)
    comp = tm.noise_components(f, dz["rf"], dz["c_t"], dz["c_f"], ra.noise_inputs(dz["_p"]), fet_model="central")
    return float(np.sqrt(np.trapezoid(comp["total"], f)))


def our_ceiling(dz, f0):
    """Eq. (26) into 100 ohm at the tone f0: peak output amplitude, its limit, and the peak input current."""
    s = dz["_p"]["dr"]
    vol, voh = s.get("swing_100") or s["swing_light"]
    v_sw = (voh - vol) / 2
    v_sl = s["sr"] * 1e6 / (2 * np.pi * f0)
    g = 1 / R_LOAD + 1 / dz["rf"] + 2 * np.pi * f0 * dz["c_f"]
    v_cu = (s.get("iout_ma") or np.inf) * 1e-3 / g
    vals = (v_sw, v_sl, v_cu)
    z = tm.tia_tf(np.array([f0]), dz["_ol"], dz["rf"], dz["c_t"], dz["c_f"])[0][0]
    v_pk = float(min(vals))
    return dict(v_pk=v_pk, limit=("swing", "slew rate", "output current")[int(np.argmin(vals))],
                swing_into="100 ohm" if s.get("swing_100") else "light load", i_pk=v_pk / abs(z), z_t=abs(z))


def public(dz):
    return {k: v for k, v in dz.items() if not k.startswith("_")}


def compare(dz, x, b_c):
    """One of our designs against one instrument over the band 10 kHz-b_c, in the dark."""
    n_ours = our_noise(dz, b_c)
    n_lo, n_hi = instrument_noise(x, b_c)
    n_amp = instrument_noise_amplitude(x, b_c)
    f0 = 2 * b_c / 3
    ceil = our_ceiling(dz, f0)
    dr = lambda i_pk, n: float(20 * np.log10(i_pk / np.sqrt(2) / n))
    w = np.sqrt(b_c - F_LO)
    return dict(design=public(dz), common_band=b_c, tone=f0, noise_ours=n_ours, noise_instrument=[n_lo, n_hi],
                density_ours=n_ours / w, density_instrument=[n_lo / w, n_hi / w],
                advantage_dB=[float(20 * np.log10(n_lo / n_ours)), float(20 * np.log10(n_hi / n_ours))],
                noise_instrument_amplitude=n_amp,
                amplitude_raises_dB=None if n_amp is None else float(20 * np.log10(n_amp / n_lo)),
                ceiling_ours=ceil, v_out50_ours=ceil["v_pk"] / 2,
                dr_instrument=[dr(x["i_pk"], n_hi), dr(x["i_pk"], n_lo)], dr_ours=dr(ceil["i_pk"], n_ours))


# ------------------------------------------------------------------------------------------------ the comparison
def main():
    inst, nbw = instruments()
    print("designs at", len(RF_GRID), "feedback resistors for", len(NAMES), "amplifiers ...")
    grid = {}
    for rf in RF_GRID:
        grid[float(rf)] = [dz for dz in (design(n, float(rf)) for n in NAMES) if dz is not None]
    envelope = []
    for rf, ds in grid.items():
        best = max(ds, key=lambda z: z["f3"]) if ds else None
        envelope.append(dict(rf=rf, g50=rf / 2, f3=best["f3"] if best else None, amp=best["amp"] if best else None,
                             added_capacitance=best["added_capacitance"] if best else None,
                             f_pole=1 / (2 * np.pi * rf * C_FPAR)))
    env_rf = np.array([e["rf"] for e in envelope if e["f3"]])
    env_f3 = np.array([e["f3"] for e in envelope if e["f3"]])

    res = dict(assumptions=dict(C_D_F=C_D, C_Fpar_F=C_FPAR, load="50-ohm back-termination into 50 ohm, op amp into "
               "100 ohm", band_lower_edge_Hz=F_LO, tone="2/3 of the common band", amplifiers=NAMES,
               design_rule="Section 6.10 robust design, input capacitance added only where needed"),
               noise_bandwidth_factors=nbw, envelope=envelope, settings={}, designs_at_matched_rf={})
    for key, x in inst.items():
        rf = x["rf"]
        ds = grid[float(rf)]
        widest = max(ds, key=lambda z: z["f3"])
        reach = [z for z in ds if z["f3"] >= x["bw"]]
        # every candidate with the band over which it is compared: the instrument's, or else its own
        cands = ([compare(z, x, x["bw"]) for z in reach] if reach else
                 [compare(z, x, z["f3"]) for z in ds if z["f3"] >= SHORTFALL_KEEP * widest["f3"]])
        best = max(cands, key=lambda c: c["advantage_dB"][0])
        prod = [c for c in cands if c["design"]["amp"] != "OPA955"]
        row = dict(name=x["name"], g50=x["g50"], matched_rf=rf, bw_instrument=x["bw"], widest=public(widest),
                   reached=bool(reach), compared=best, model=x["model"], johnson_rf=np.sqrt(4 * K_B * T / rf),
                   i_pk_instrument=x["i_pk"], v_out50_instrument=x["v_out50"])
        if best["design"]["amp"] == "OPA955" and prod:
            row["compared_production"] = max(prod, key=lambda c: c["advantage_dB"][0])
        if not reach:
            row["compared_widest"] = compare(widest, x, widest["f3"])
        if x["model"] == "markers":
            row["fit"] = dict(s0=x["s0"], s2=x["s2"], i1=x["i1"], i2=x["i2"], f1=x["f1"], f2=x["f2"],
                              at_band_edge=float(np.sqrt(x["s0"] + x["s2"] * best["common_band"] ** 2)))
        else:
            row["spot"] = dict(i_spot=x["i_spot"], f_spot=x["f_spot"], i_int=x["i_int"],
                               white_from_integrated=x["white_from_integrated"])
        if not reach:
            # the largest R_F at which some single stage still reaches the instrument's bandwidth (log interpolation)
            ok = env_f3 >= x["bw"]
            if ok.any():
                k = int(np.nonzero(ok)[0][-1])
                if k + 1 < len(env_rf):
                    t = (np.log(env_f3[k]) - np.log(x["bw"])) / (np.log(env_f3[k]) - np.log(env_f3[k + 1]))
                    rf_max = float(np.exp(np.log(env_rf[k]) + t * (np.log(env_rf[k + 1]) - np.log(env_rf[k]))))
                else:
                    rf_max = float(env_rf[k])
                row["single_stage_reaches_bw_up_to_rf"] = rf_max
                row["voltage_gain_needed"] = rf / rf_max
        res["settings"][key] = row
    for rf in sorted({x["rf"] for x in inst.values()}):
        rows = []
        for dz in grid[float(rf)]:
            n_own = our_noise(dz, dz["f3"])
            rows.append({**public(dz), "noise_own_band": n_own, "density_own_band": n_own / np.sqrt(dz["f3"] - F_LO)})
        res["designs_at_matched_rf"][f"{rf:g}"] = rows
    for rf in LOOKUP_RF:
        if float(rf) not in grid:
            grid[float(rf)] = [dz for dz in (design(n, float(rf)) for n in NAMES) if dz is not None]
    res["lookup"] = [lookup_row(rf, grid[float(rf)]) for rf in LOOKUP_RF]
    OUT.write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
    report(res)
    print("wrote", OUT.relative_to(ROOT).as_posix())


def lookup_cell(dz, b):
    """One design held to the band b: noise over 10 kHz-b, the ceiling at 2b/3 into 100 ohm, the dark dynamic range."""
    n = our_noise(dz, b)
    c = our_ceiling(dz, 2 * b / 3)
    return dict(amp=dz["amp"], f3=dz["f3"], pm=dz["pm"], added_capacitance=dz["added_capacitance"], c_add=dz["c_add"],
                c_f=dz["c_f"], noise=n, density=n / np.sqrt(b - F_LO), i_pk=c["i_pk"], v_pk=c["v_pk"], limit=c["limit"],
                dr=float(20 * np.log10(c["i_pk"] / np.sqrt(2) / n)))


def lookup_row(rf, ds):
    """Table A6.42: at R_F, for each required bandwidth, the quietest production single stage that reaches it."""
    widest = max(ds, key=lambda z: z["f3"])
    widest_prod = max((z for z in ds if z["amp"] not in PREPRODUCTION), key=lambda z: z["f3"])
    row = dict(rf=rf, g50=rf / 2, johnson=np.sqrt(4 * K_B * T / rf), widest=dict(amp=widest["amp"], f3=widest["f3"]),
               widest_production=dict(amp=widest_prod["amp"], f3=widest_prod["f3"]), bands={})
    for b in LOOKUP_BW:
        cells = [lookup_cell(z, b) for z in ds if z["f3"] >= b]
        prod = [c for c in cells if c["amp"] not in PREPRODUCTION]
        if not prod:
            row["bands"][f"{b / 1e6:g}"] = None
            continue
        q = min(prod, key=lambda c: c["noise"])
        best_dr = max(prod, key=lambda c: c["dr"])
        pre = [c for c in cells if c["amp"] in PREPRODUCTION and c["noise"] < q["noise"]]
        row["bands"][f"{b / 1e6:g}"] = dict(quietest=q, most_dr=None if best_dr["amp"] == q["amp"] else best_dr,
                                            preproduction=min(pre, key=lambda c: c["noise"]) if pre else None)
    return row


def report(res):
    for r in res.get("lookup", []):
        print(f"lookup R_F {r['rf']:g} ohm (G50 {r['g50']:g}, Johnson {r['johnson'] * 1e12:.3f} pA/rtHz): widest "
              f"{r['widest']['amp']} {r['widest']['f3'] / 1e6:.1f} MHz")
        for b, c in r["bands"].items():
            if c is None:
                print(f"   {b:>4s} MHz: no single stage")
                continue
            q = c["quietest"]
            s = (f"   {b:>4s} MHz: {q['amp']} ({q['f3'] / 1e6:.0f} MHz{', input C' if q['added_capacitance'] else ''}) "
                 f"{q['density'] * 1e12:.3f} pA/rtHz, {q['noise'] * 1e9:.2f} nA, peak {q['i_pk'] * 1e6:.1f} uA ({q['limit']}), DR {q['dr']:.1f} dB")
            if c["most_dr"]:
                m = c["most_dr"]
                s += f" | most DR {m['amp']} {m['density'] * 1e12:.3f} pA/rtHz, {m['i_pk'] * 1e6:.1f} uA, DR {m['dr']:.1f} dB"
            if c["preproduction"]:
                o = c["preproduction"]
                s += f" | OPA955 {o['density'] * 1e12:.3f} pA/rtHz, DR {o['dr']:.1f} dB"
            print(s)
    for e in res["envelope"]:
        print(f"  R_F {e['rf']:9.0f} ohm (G50 {e['g50']:8.0f}): widest {('%.1f MHz' % (e['f3'] / 1e6)) if e['f3'] else '-':>11s}"
              f" {e['amp'] or ''}{' (added C)' if e['added_capacitance'] else ''}; pole of R_F with 0.1 pF {e['f_pole'] / 1e6:.1f} MHz")
    for key, r in res["settings"].items():
        w = r["widest"]
        print(f"{key}: {r['name']}  G50 {r['g50']:g}, R_F {r['matched_rf']:g} ohm (Johnson {r['johnson_rf'] * 1e12:.3f} pA/rtHz)")
        print(f"   bandwidth: instrument {r['bw_instrument'] / 1e6:.0f} MHz; ours widest {w['f3'] / 1e6:.1f} MHz ({w['amp']}"
              f"{', added C' if w['added_capacitance'] else ''}); reached: {r['reached']}")
        if "single_stage_reaches_bw_up_to_rf" in r:
            print(f"   a single stage reaches {r['bw_instrument'] / 1e6:.0f} MHz up to R_F = {r['single_stage_reaches_bw_up_to_rf'] / 1e3:.2f} kohm;"
                  f" voltage gain needed after it: {r['voltage_gain_needed']:.2f}")
        for tag in ("compared", "compared_production", "compared_widest"):
            if tag not in r:
                continue
            c = r[tag]
            o, ni, ce = c["design"], c["noise_instrument"], c["ceiling_ours"]
            print(f"   [{tag}] {o['amp']} ({o['f3'] / 1e6:.1f} MHz, {o['pm']:.1f} deg, C_F {o['c_f'] * 1e12:.3f} pF"
                  f"{', C_add %.2f pF' % (o['c_add'] * 1e12) if o['added_capacitance'] else ''}) over {c['common_band'] / 1e6:.2f} MHz:"
                  f" noise instrument {ni[0] * 1e9:.2f}-{ni[1] * 1e9:.2f} nA ({c['density_instrument'][0] * 1e12:.2f}-"
                  f"{c['density_instrument'][1] * 1e12:.2f} pA/rtHz), ours {c['noise_ours'] * 1e9:.3f} nA ({c['density_ours'] * 1e12:.3f} pA/rtHz);"
                  f" advantage {c['advantage_dB'][0]:.1f}-{c['advantage_dB'][1]:.1f} dB")
            print(f"        ceiling: instrument {r['i_pk_instrument'] * 1e6:.1f} uA ({r['v_out50_instrument']:.2f} V at 50 ohm); ours "
                  f"{ce['i_pk'] * 1e6:.1f} uA at {c['tone'] / 1e6:.2f} MHz ({ce['v_pk']:.3f} V into 100 ohm by {ce['limit']}, swing "
                  f"{ce['swing_into']}, |Z_T| {ce['z_t']:.0f} ohm; {c['v_out50_ours']:.3f} V at 50 ohm); dark DR instrument "
                  f"{c['dr_instrument'][0]:.1f}-{c['dr_instrument'][1]:.1f} dB, ours {c['dr_ours']:.1f} dB")
        if "fit" in r:
            print(f"   fit: white {np.sqrt(r['fit']['s0']) * 1e12:.3f} pA/rtHz, {r['fit']['at_band_edge'] * 1e12:.2f} at the edge of the compared band")
        else:
            s = r["spot"]
            print(f"   spot {s['i_spot'] * 1e12:.3g} pA/rtHz at {s['f_spot'] / 1e6:g} MHz; the integrated {s['i_int'] * 1e9:.3g} nA implies "
                  + ", ".join(f"{k} {v * 1e12:.2f}" for k, v in s["white_from_integrated"].items()) + " pA/rtHz if white")


# ------------------------------------------------------------------------------------------------ tables and figure
def fm(x, nd=1):
    return f"{x:.{nd}f}".replace("-", "−")


def g3(x):
    """Three significant figures without exponent: 2546, 153, 55.0, 3.59."""
    if x >= 100:
        return f"{x:.0f}"
    if x >= 10:
        return f"{x:.1f}"
    if x >= 1:
        return f"{x:.2f}"
    return f"{x:.3f}"


def tables():
    res = json.loads(OUT.read_text(encoding="utf-8"))
    print("Table A6.40:")
    for key, r in res["settings"].items():
        w = r["widest"]
        rf = r["matched_rf"]
        rf_s = f"{rf:g} Ω" if rf < 1e3 else f"{rf / 1e3:g} kΩ"
        for tag, label in (("compared", r["name"]), ("compared_production", "the same, best production part"),
                           ("compared_widest", "the same, widest design")):
            if tag not in r:
                continue
            if tag == "compared_widest" and r[tag]["design"]["amp"] == r["compared"]["design"]["amp"]:
                continue
            c = r[tag]
            o, ni, ad, dri = c["design"], c["noise_instrument"], c["advantage_dB"], c["dr_instrument"]
            noise_i = g3(ni[0] * 1e9) if abs(ni[1] / ni[0] - 1) < 0.005 else f"{g3(ni[0] * 1e9)}–{g3(ni[1] * 1e9)}"
            adv = fm(ad[0]) if abs(ad[1] - ad[0]) < 0.05 else f"{fm(ad[0])}–{fm(ad[1])}"
            dri_s = fm(dri[0]) if abs(dri[1] - dri[0]) < 0.05 else f"{fm(dri[0])}–{fm(dri[1])}"
            first = tag == "compared"
            bw_cell = f"{g3(r['bw_instrument'] / 1e6)}; {g3(w['f3'] / 1e6)} ({w['amp']})" if first else ""
            print(f"| {label} | {rf_s if first else ''} | {bw_cell} | {o['amp']}{' (input C added)' if o['added_capacitance'] else ''}; "
                  f"{g3(c['common_band'] / 1e6)} | {noise_i}; {g3(c['noise_ours'] * 1e9)} | {adv} | "
                  f"{g3(r['i_pk_instrument'] * 1e6)}; {g3(c['ceiling_ours']['i_pk'] * 1e6)} | {dri_s}; {fm(c['dr_ours'])} |")
            if c.get("amplitude_raises_dB") is not None:
                print(f"      (1 pF added in amplitude: instrument noise +{c['amplitude_raises_dB']:.2f} dB)")
        if "single_stage_reaches_bw_up_to_rf" in r:
            print(f"      (single stage reaches {r['bw_instrument'] / 1e6:.0f} MHz up to {r['single_stage_reaches_bw_up_to_rf'] / 1e3:.3g} kΩ;"
                  f" voltage gain needed {r['voltage_gain_needed']:.3g})")
    print("Table A6.41 (rows: amplifiers; cells: f_3dB MHz, PM deg; density over own band pA/rtHz):")
    by = res["designs_at_matched_rf"]
    cols = list(by.keys())
    for name in NAMES:
        cells = []
        for col in cols:
            z = next((z for z in by[col] if z["amp"] == name), None)
            if z is None:
                cells.append("no robust design")
            else:
                dens = z["density_own_band"] * 1e12
                cells.append(f"{g3(z['f3'] / 1e6)} MHz, {z['pm']:.0f}°; {g3(dens)}" + ("; input C added" if z["added_capacitance"] else ""))
        print(f"| {LABEL.get(name, name)} | " + " | ".join(cells) + " |")
    print("columns:", cols)
    print("Table A6.42 (cells: part; pA/rtHz; dB):")
    for r in res["lookup"]:
        rf = r["rf"]
        rf_s = f"{rf:g} Ω" if rf < 1e3 else f"{rf / 1e3:g} kΩ"
        g_s = f"{r['g50']:g} V/A" if r["g50"] < 1e3 else f"{r['g50'] / 1e3:g} kV/A"
        cells = []
        for b, c in r["bands"].items():
            if c is None:
                cells.append("–")
                continue
            q = c["quietest"]
            s = f"{q['amp']}{' (input C added)' if q['added_capacitance'] else ''}: {g3(q['density'] * 1e12)}; {fm(q['dr'])}"
            m, o = c["most_dr"], c["preproduction"]
            if m and m["dr"] - q["dr"] >= SHOW_MORE_DR_DB:
                s += f"; {m['amp']}{' (input C added)' if m['added_capacitance'] else ''}: {g3(m['density'] * 1e12)}; {fm(m['dr'])}"
            if o and 20 * np.log10(q["density"] / o["density"]) >= SHOW_PREPRODUCTION_DB:
                s += f" (OPA955: {g3(o['density'] * 1e12)}; {fm(o['dr'])})"
            cells.append(s)
        w, wp = r["widest"], r["widest_production"]
        wide = f"{w['amp']}, {g3(w['f3'] / 1e6)}" + (f" ({wp['amp']}, {g3(wp['f3'] / 1e6)})" if wp["amp"] != w["amp"] else "")
        print(f"| {rf_s} ({g_s}) | {g3(r['johnson'] * 1e12)} | {wide} | " + " | ".join(cells) + " |")


def figure(fig_dir=ROOT / "figures"):
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import LogFormatterMathtext, NullFormatter

    import make_narrative_figures as nf
    nf.configure_plot_style()
    C, DASH, LW = nf.COLORS, nf.DASH, nf.LW
    res = json.loads(OUT.read_text(encoding="utf-8"))
    env = [e for e in res["envelope"] if e["f3"] and e["rf"] >= 200]   # from the lowest matched R_F up
    g = np.array([e["g50"] for e in env])
    f3 = np.array([e["f3"] for e in env])
    gp = np.logspace(1.5, 5.3, 200)
    marker = {"fixed": "s", "LN": "o", "HS": "^"}
    nudge = {"fixed": 1.0, "LN": 0.88, "HS": 1.14}   # the two modes at one gain drawn slightly apart
    def kind(key):
        return "fixed" if key.startswith("f") else key[-2:]
    # only where both modes share a gain: 10^2 V/A is compared in the low-noise mode alone and stays at its gain
    shared = ({r["g50"] for key, r in res["settings"].items() if kind(key) == "LN"}
              & {r["g50"] for key, r in res["settings"].items() if kind(key) == "HS"})
    fig = plt.figure(figsize=(6.4, 2 * 2.75 + 0.62), constrained_layout=True)
    gs = fig.add_gridspec(3, 2, height_ratios=[2.75, 2.75, 0.62])
    a1, a2 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
    a3, a4 = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
    leg = fig.add_subplot(gs[2, :])
    leg.axis("off")
    a1.plot(g, f3 / 1e6, color=C["primary"], lw=LW)
    a1.plot(gp, 1 / (2 * np.pi * 2 * gp * C_FPAR) / 1e6, color=C["annotation"], lw=LW, ls=DASH)
    # In every dot chart of the note dark red marks a FET or CMOS input and blue a bipolar one, so the design compared
    # takes the colour of its amplifier's input, and the instruments are drawn in the neutral dark grey
    inst = C["neutral"]
    for key, r in res["settings"].items():
        k = kind(key)
        xg = r["g50"] * (nudge[k] if r["g50"] in shared else 1.0)
        a1.plot(xg, r["bw_instrument"] / 1e6, marker=marker[k], ls="none", ms=5.5, mfc="white", mec=inst, mew=1.2)
        di = np.array(r["compared"]["density_instrument"]) * 1e12
        do = r["compared"]["density_ours"] * 1e12
        a2.plot([xg] * 2, di, color=inst, lw=1.2)
        a2.plot(xg, di[0], marker=marker[k], ls="none", ms=5.5, mfc="white", mec=inst, mew=1.2)
        if di[1] / di[0] > 1.01:
            a2.plot(xg, di[1], marker=marker[k], ls="none", ms=5.5, mfc="white", mec=inst, mew=1.2)
        fet = PARTS[r["compared"]["design"]["amp"]].get("fet")
        a2.plot(xg, do, marker=marker[k], ls="none", ms=5.5, color=C["warm_accent"] if fet else C["primary"])
    a2.plot(gp, np.sqrt(4 * K_B * T / (2 * gp)) * 1e12, color=C["annotation"], lw=LW, ls=":")
    # (c) and (d): the lookup table, the quietest production single stage for each bandwidth required
    band_col = {"10": C["cool_accent"], "30": C["teal_accent"], "100": C["purple_accent"], "300": C["brown_accent"]}
    for b, col in band_col.items():
        pts = [(r["g50"], r["bands"][b]["quietest"]) for r in res["lookup"] if r["bands"][b]]
        xs = np.array([x for x, _ in pts])
        a3.plot(xs, [q["density"] * 1e12 for _, q in pts], color=col, lw=LW, marker="o", ms=3.5)
        # the largest dynamic range any production single stage gives there: the quietest part's, or that of the
        # part with more swing that the table names beside it
        best = [max(c["quietest"]["dr"], (c["most_dr"] or c["quietest"])["dr"])
                for c in (r["bands"][b] for r in res["lookup"]) if c]
        a4.plot(xs, best, color=col, lw=LW, marker="o", ms=3.5)
    a3.plot(gp, np.sqrt(4 * K_B * T / (2 * gp)) * 1e12, color=C["annotation"], lw=LW, ls=":")
    for ax in (a1, a2, a3, a4):
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.xaxis.set_major_formatter(LogFormatterMathtext())
        ax.yaxis.set_major_formatter(LogFormatterMathtext())
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_xlim(60, 2e5)
        ax.set_xlabel("Transimpedance into a 50-$\\Omega$ load (V/A)")
    a1.set_ylim(5, 5000)
    a1.set_ylabel("$-3$ dB bandwidth (MHz)")
    a2.set_ylim(0.1, 400)
    a2.set_ylabel("Input noise averaged over the\ncommon band (pA/$\\sqrt{\\mathrm{Hz}}$)")
    a3.set_ylim(0.2, 50)
    # (c) and (d) draw the lookup table's production parts only; OPA955 is preproduction (Table A6.42 gives it apart)
    a3.set_ylabel("Lowest input noise of a\nproduction single stage (pA/$\\sqrt{\\mathrm{Hz}}$)")
    a4.set_yscale("linear")
    a4.yaxis.set_major_formatter(plt.ScalarFormatter())
    a4.set_ylabel("Largest dark dynamic range of a\nproduction single stage (dB)")
    for ax, lab in ((a1, "(a)"), (a2, "(b)"), (a3, "(c)"), (a4, "(d)")):
        ax.text(0.97, 0.93, lab, transform=ax.transAxes, ha="right")
    handles = [Line2D([], [], color=C["primary"], lw=LW, label="widest single stage"),
               Line2D([], [], color=C["annotation"], lw=LW, ls=DASH, label="pole of $R_F$, 0.1 pF"),
               Line2D([], [], color=C["annotation"], lw=LW, ls=":", label="Johnson noise of $R_F$"),
               Line2D([], [], marker="o", ls="none", ms=5.5, color=C["primary"], label="design compared, bipolar"),
               Line2D([], [], marker="o", ls="none", ms=5.5, color=C["warm_accent"], label="design compared, FET"),
               Line2D([], [], marker="s", ls="none", ms=5.5, mfc="white", mec=inst, mew=1.2, label="fixed gain"),
               Line2D([], [], marker="o", ls="none", ms=5.5, mfc="white", mec=inst, mew=1.2, label="variable gain, low noise"),
               Line2D([], [], marker="^", ls="none", ms=5.5, mfc="white", mec=inst, mew=1.2, label="variable gain, high speed")]
    handles += [Line2D([], [], color=col, lw=LW, marker="o", ms=3.5, label=f"band {b} MHz") for b, col in band_col.items()]
    leg.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, 1.0), ncol=4, borderaxespad=0.0, borderpad=0.0,
               columnspacing=1.2, handletextpad=0.5)
    fig_dir.mkdir(parents=True, exist_ok=True)
    stem = fig_dir / "fig20b_benchmark_commercial"
    nf.export(fig, stem)
    print("wrote", stem.name + ".png and .pdf to", fig_dir)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--tables" in sys.argv:
        tables()
    elif "--figure" in sys.argv or "--fig-dir" in sys.argv:
        k = sys.argv.index("--fig-dir") + 1 if "--fig-dir" in sys.argv else None
        if k is not None and (k >= len(sys.argv) or sys.argv[k].startswith("--")):
            sys.exit("--fig-dir needs a folder")
        figure(Path(sys.argv[k]) if k is not None else ROOT / "figures")
    else:
        main()
