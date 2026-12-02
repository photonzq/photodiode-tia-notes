"""SPICE look-up table of the recommended designs of Table 6.10 (Appendix A.11).

Every case of hg_recommendation.py, six transimpedances times nineteen photodiode capacitances, is simulated with
the manufacturer's model of its recommended design, exactly as the model of the note designs it (the same C_F, the
same band B). Where the commercial amplifier is the recommendation, the quietest design, on which that verdict
rests, is simulated instead. For each case the netlists are written to spice/lut/<case>/ and run:

  zt      the transimpedance V(oa)/I_ph from 1 Hz to 10 GHz: -3 dB bandwidth and peaking;
  loop    the loop gain at the amplifier's output by Middlebrook's double injection, a voltage source Vinj in series
          between the output oa and the feedback node fb and a current source Iinj into fb, combined as in
          hg_spice_medium.py: T = (T_v T_i - 1)/(T_v + T_i + 2), T_v = -V(oa)/V(fb), T_i = I(Vinj)/(1 - I(Vinj)),
          evaluated in the equivalent form that stays finite where an ideal output stage takes the whole injected
          current (the composites); crossover frequency and phase margin;
  noise   the input-referred noise density (.noise at oa, referred to the photocurrent source I_ph), integrated
          over exactly [1 Hz, B] into the excess noise Delta N of Eq. (16) against 4kT/R_F (no shunt resistance).

The circuit: the amplifier's non-inverting input at ground, R_F and C_F from fb to the summing node inm, the
photodiode as C_D plus 1 pF of stray capacitance from inm to ground and no shunt resistance, I_ph from ground into
inm, a 10-kOhm load at oa. A design held to B by a low-pass filter after it ('filter' in Table 6.10) is simulated at
its own C_F; its noise is integrated over [1 Hz, B] as the filter would leave it, and its own bandwidth must reach B.

Texas Instruments' models run in ngspice (the shared library of KiCad 10, ngspice_shared.py), translated for ngspice
as hg_spice.translate_model translates them and written to spice/lut/_models/; the model files are not published
(spice/models/README.md names each source). LTC6268-10 and the discrete-JFET composites run in LTspice
(hg_ltspice.run_lt): the JFET cards use PSpice's noise parameters Nlev and Gdsnoi, which LTspice evaluates and
ngspice ignores. The composite is that of Section 9.5 (hg_spice.composite_text): J1 in common source, cascoded by J2
with its gate at 2.5 V; R_D from 15 V; an ideal integrator, 1 mS from the drain (against 5 V) into C_C with 1 GOhm
across it, buffered to the output; the loop holds the drain at 5 V, so I_D = 10 V / R_D. I_D is the current at which
the JFET's data sheet gives its noise (10 mA for BF862, 2 mA for LSK170, 5 mA for IF3601), and
C_C = g_m R_D x 1 mS / (2 pi x 50 MHz) gives the 50 MHz of gain-bandwidth that the sweep assumes for the composites.
The JFET cards are Linear Systems' LSBF862 and LSK170A cards and InterFET's IF3601-M card (CTC-023, with InterFET's
suggested G_min of 1.32 pS), each typed in unchanged apart from the hyphen of the IF3601 name.

A case is flagged where the simulated Delta N differs from the model's by more than 1 dB, the phase margin is below
45 degrees, the peaking exceeds 1 dB, the bandwidth falls short of B (10 % for a design held by C_F), or the verdict
against the commercial amplifier reverses (one side more than 0.5 dB quieter in the model, the other in SPICE).
Where SPICE puts a recommended design more than ALT_TRIGGER_DB above the model, the designs that the model ranks
within ALT_TRIGGER_DB of it are simulated as well, and the quietest of them replaces the recommendation where SPICE
finds it more than CORRECT_DB quieter. Where SPICE finds a recommended design unstable (phase margin below 45
degrees or peaking above 1 dB), the next N_NEXT designs of the model's ranking are simulated, and the quietest of
them that SPICE finds stable replaces it. hg_recommendation.choices() reads these replacements back into Table 6.10.

Writes the netlists and the simulators' outputs to spice/lut/ (only the netlists, *.cir for ngspice and *.net for
LTspice, are published) and the results to data/results/spice_lut.json; table_a11() serves hg_appendix_tables.py.

Usage: python -B hg_spice_lut.py [--reuse] [CASE ...]      (--reuse rebuilds the table from the results file)
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

import hg_ltspice as hl
import hg_model as m
import hg_spice as hs
from hg_recommendation import RESULTS as REC_RESULTS, choices
from hg_tables import eng

ROOT = Path(__file__).resolve().parent.parent
LUT = ROOT / "spice" / "lut"
MODELS_DIR = LUT / "_models"
OUT = m.DATA / "results" / "spice_lut.json"
RL = 10e3
C_STRAY = 1e-12
F_TOP = 10e9            # top of the transimpedance sweep
F_LOOP = 30e9           # top of the loop-gain sweep
PPD = 40                # points per decade

NG_MODELS = dict(hs.MODELS)
NG_MODELS.update({
    "OPA211": dict(lib="OPA211/extracted/OPAx211.LIB", inst="{p} {n} vcc vee {o} OPAx211", vs=15.0,
                   source="TI SBOMBW8, OPAx211 PSpice Model (Final 1.4, 15 June 2022)"),
    "OPA145": dict(lib="OPA145/extracted/OPAx145.LIB", inst="{p} {n} vcc vee {o} OPAx145", vs=15.0,
                   source="TI SBOMAD8, OPAx145 PSpice Model (Final 1.2, 21 April 2022)"),
    "OPA827": dict(lib="OPA827/extracted/OPA827.LIB", inst="{p} {n} vcc vee {o} OPA827", vs=15.0,
                   source="TI SBOMAX7, OPA827 PSpice Model (Final 1.3, 21 February 2022)"),
})

# Linear Systems' LSK170A card (LSK170A SPICE model sheet dated 16 March 2026); it remains Linear Systems' model.
LSK170A = (".model LSK170A NJF (Beta=34.97m Betatce=-0.5 Vto=-0.351 Vtotc=-2.5m Lambda=0.03 Is=1E-14 N=1 Rd=7.5 "
           "Rs=7.5 Cgd=19p Cgs=27p Fc=0.5 M=320m Pb=0.6 Kf=0.004f Af=1 Gdsnoi=8 XTI=0 Nlev=3 Mfg=Linear_Systems)")
# InterFET's IF3601-M card (CTC-023 "SPICE Modeling", document IF39004.R00 of September 2023, Table 1, N3600SL
# geometry, p. 23), presented by InterFET as a reference and a starting point for designs, with its suggested
# G_min of 1.32 pS; the name is written without its hyphen, the parameters unchanged. Of the two IF3601 cards, -M
# gives the data sheet's typical 0.35 nV/rtHz at 5 mA (g_m = 2 sqrt(0.479 x 5 mA) = 98 mS); -H (VTO -1.15 V,
# BETA 186 m) gives 61 mS and about 0.42 nV/rtHz.
IF3601M = (".model IF3601M NJF (VTO=-526m BETA=479m LAMBDA=3.20m CGD=216p CGS=216p PB=3.77 IS=2.44p "
           "MFG=InterFET)")
JFETS = {
    "BF862 composite": dict(name="LSBF862", card=hs.LSBF862, beta=2.658e-2, vto=-0.79, lam=0.03, i_d=10e-3,
                            source="Linear Systems LSBF862 card, as in Section 9.5"),
    "LSK170 composite": dict(name="LSK170A", card=LSK170A, beta=34.97e-3, vto=-0.351, lam=0.03, i_d=2e-3,
                             source="Linear Systems LSK170A SPICE model, 16 March 2026"),
    "IF3601 composite": dict(name="IF3601M", card=IF3601M, beta=0.479, vto=-0.526, lam=3.20e-3, i_d=5e-3,
                             options=".options gmin=1.32p",
                             source="InterFET CTC-023 (IF39004.R00), model IF3601-M, N3600SL geometry"),
}
TAG = {1e4: "10k", 1e5: "100k", 1e6: "1M", 1e7: "10M", 1e8: "100M", 1e9: "1G"}


ALT_TRIGGER_DB = 0.5    # SPICE above the model by more: the other designs within this of it in the model are run
CORRECT_DB = 0.5        # one of them replaces the recommendation where SPICE finds it quieter by more than this
N_NEXT = 4              # designs run after a recommendation that SPICE finds unstable


# ------------------------------------------------------------------ the cases
def case_of(c: dict, d: dict, status: str) -> dict:
    """The simulation case of design d (a candidate of hg_recommendation) in cell c."""
    part = d["amp"]
    name = f"{TAG[c['gain']]}_{c['c_pF']:g}pF_{part.replace(' composite', '-composite')}".replace(".", "p")
    return {"case": name, "gain": c["gain"], "c_pF": c["c_pF"], "band_Hz": c["band_Hz"], "status": status,
            "part": part, "cf_pF": d["cf_pF"], "via": d.get("via", "C_F"), "model_dN_dB": d["dN_dB"],
            "model_f3_Hz": d.get("own_f3_Hz", d["f3_Hz"]), "instrument_dN_dB": c["instrument_dN_dB"],
            "engine": ("ngspice" if part in NG_MODELS else "ltspice" if part in hl.LT_MODELS or part in JFETS
                       else "none")}


def cases() -> list[dict]:
    """The design to simulate in every cell of Table 6.10, as the model of the note recommends it."""
    res = json.loads(REC_RESULTS.read_text(encoding="utf-8"))
    out = []
    for c in choices(res, use_spice=False):
        d = c["recommended"] if c["status"] == "ours" else c["secondary"]
        if d is not None:
            out.append(case_of(c, d, c["status"]) | {"candidates": c["candidates"]})
    return out


# ------------------------------------------------------------------ netlists
def prepare_models(parts: set) -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    for p in parts:
        src = ROOT / "spice" / "models" / NG_MODELS[p]["lib"]
        dst = MODELS_DIR / Path(NG_MODELS[p]["lib"]).name
        dst.write_text(hs.translate_model(src.read_text(encoding="latin-1")), encoding="latin-1")


def ng_deck(k: dict, vinj: int, iinj: int, iph: int, control: str) -> str:
    mm = NG_MODELS[k["part"]]
    return (f"* {k['case']}: {k['part']}, R_F = {k['gain']:g}, C_F = {k['cf_pF']:.4g} pF, C_D = {k['c_pF']:g} pF\n"
            f"* model: {mm['source']}\n"
            f".include ../_models/{Path(mm['lib']).name}\n.temp 25\n"
            f"VCC vcc 0 DC {mm['vs']:g}\nVEE vee 0 DC {-mm['vs']:g}\n{mm.get('extra', '')}"
            + "XU1 " + mm["inst"].format(p="0", n="inm", o="oa") + "\n"
            + f"Vinj fb oa DC 0 AC {vinj}\nIinj 0 fb DC 0 AC {iinj}\n"
              f"RF fb inm {k['gain']:g}\nCF fb inm {k['cf_pF'] * 1e-12:.6g}\n"
              f"CX inm 0 {k['c_pF'] * 1e-12 + C_STRAY:.6g}\nRL oa 0 {RL:g}\nIph 0 inm DC 0 AC {iph}\n"
            + ".control\nset wr_singlescale\nset wr_vecnames\n" + control + ".endc\n.end\n")


def composite_bias(part: str) -> dict:
    j = JFETS[part]
    rd = 10.0 / j["i_d"]
    vgs = j["vto"] + math.sqrt(j["i_d"] / j["beta"])        # square law, the channel-length term neglected
    vx = 2.5 - vgs                                           # J2's source, J1's drain
    gm = 2 * math.sqrt(j["beta"] * j["i_d"] * (1 + j["lam"] * vx))
    return dict(rd=rd, vgs=vgs, vx=vx, gm=gm, cc=gm * rd * 1e-3 / (2 * math.pi * 50e6))


def lt_net(k: dict, vinj: int, iinj: int, iph: int, analysis: str) -> str:
    head = f"* {k['case']}: {k['part']}, R_F = {k['gain']:g}, C_F = {k['cf_pF']:.4g} pF, C_D = {k['c_pF']:g} pF\n"
    tail = (f"Vinj fb oa 0 AC {vinj}\nIinj 0 fb 0 AC {iinj}\n"
            f"RF fb inm {k['gain']:g}\nCF fb inm {k['cf_pF'] * 1e-12:.6g}\n"
            f"CX inm 0 {k['c_pF'] * 1e-12 + C_STRAY:.6g}\nRL oa 0 {RL:g}\nIph 0 inm 0 AC {iph}\n"
            f"{analysis}\n.end\n")
    if k["part"] in JFETS:
        j, b = JFETS[k["part"]], composite_bias(k["part"])
        return (head + f"* JFET: {j['source']}; I_D = {j['i_d'] * 1e3:g} mA, g_m R_D = {b['gm'] * b['rd']:.1f}, "
                f"C_C for 50 MHz\n{j['card']}\n.temp 25\n.options plotwinsize=0 numdgt=15\n"
                + (j["options"] + "\n" if j.get("options") else "") +
                "VDD vdd 0 15\nVB2 b2 0 2.5\nVREF ref 0 5\n"
                f"J1 x inm 0 {j['name']}\nJ2 d b2 x {j['name']}\nRD vdd d {b['rd']:.6g}\n"
                f"G2 0 n2 d ref 1m\nCC n2 0 {b['cc']:.6g}\nRCC n2 0 1G\nE3 oa 0 n2 0 1\n"
                f".nodeset V(oa)={b['vgs']:.4f} V(fb)={b['vgs']:.4f} V(inm)={b['vgs']:.4f} V(d)=5 "
                f"V(x)={b['vx']:.4f}\n" + tail)
    mm = hl.LT_MODELS[k["part"]]
    return (head + f"* model: {mm['source']}\n{mm['lib']}\n.temp 25\n.options plotwinsize=0 numdgt=15\n"
            f"VCC vcc 0 {mm['vs']:g}\nVEE vee 0 {-mm['vs']:g}\n{mm.get('extra', '')}"
            + "XU1 " + mm["inst"].format(p="0", n="inm", o="oa") + "\n" + tail)


# ------------------------------------------------------------------ metrics
def loop_metrics_from_t(f: np.ndarray, t: np.ndarray) -> dict:
    """Crossover, phase margin and gain margin of a loop gain T(f). Unlike hg_spice_medium.loop_metrics_from_t, the
    phase is read at the crossover itself, as the principal value of T there, and the gain margin where T is next
    real and negative: ngspice's small-signal form of the OPA818 model has its open-loop pole near 25 kHz on the
    right half-plane, which turns T by 180 degrees far below the crossover (the closed loop stays stable, as a
    transient step confirms) and would offset a phase unwrapped from 1 Hz by 360 degrees."""
    mag = np.abs(t)
    above = mag >= 1
    idx = np.where(above[:-1] & ~above[1:])[0]
    res = dict(f_c_Hz=None, pm_deg=None, gm_dB=None)
    if len(idx):
        i = idx[0]
        x = np.log(mag[i]) / (np.log(mag[i]) - np.log(mag[i + 1]))
        res["f_c_Hz"] = float(f[i] * (f[i + 1] / f[i]) ** x)
        tc = t[i] + (t[i + 1] - t[i]) * x
        res["pm_deg"] = float((180 + np.degrees(np.angle(tc)) + 180) % 360 - 180)
        for kk in range(i, len(t) - 1):
            if t[kk].real < 0 and t[kk + 1].real < 0 and np.sign(t[kk].imag) != np.sign(t[kk + 1].imag):
                y = t[kk].imag / (t[kk].imag - t[kk + 1].imag)
                res["gm_dB"] = float(-20 * np.log10(abs(t[kk] + (t[kk + 1] - t[kk]) * y)))
                break
    return res


def evaluate(k: dict, f: np.ndarray, z: np.ndarray, fl: np.ndarray, v_oa: np.ndarray, v_fb: np.ndarray,
             i_vinj: np.ndarray, fn: np.ndarray, inoise: np.ndarray) -> dict:
    f3, pk = hs.f3_peak(f, z)
    tv = -v_oa / v_fb
    # (T_v T_i - 1)/(T_v + T_i + 2) with T_i = I/(1 - I), multiplied through by (1 - I): finite also where an
    # ideal output stage takes the whole injected current (I = 1), and then equal to T_v
    t = (tv * i_vinj - 1 + i_vinj) / (tv - tv * i_vinj + 2 - i_vinj)
    lp = loop_metrics_from_t(fl, t)
    b = k["band_Hz"]
    dn = 10 * math.log10(hs.band(fn, inoise ** 2, 1.0, b) / (m.FOUR_KT / k["gain"] * (b - 1.0)))
    return dict(f3_Hz=f3, peak_dB=pk, f_c_Hz=lp["f_c_Hz"], pm_deg=lp["pm_deg"], gm_dB=lp["gm_dB"], dN_dB=dn)


def run_ngspice(ng, k: dict) -> dict:
    folder = LUT / k["case"]
    hi = max(10 * k["band_Hz"], 1e3)
    errs = hs.run(ng, hs.write_deck(folder, ng_deck(k, 0, 0, 1, f"ac dec {PPD} 1 {F_TOP:g}\n"
                                                     "wrdata zt.txt real(v(oa)) imag(v(oa))\n"), "zt.cir"))
    errs += hs.run(ng, hs.write_deck(folder, ng_deck(k, 1, 0, 0, f"ac dec {PPD} 1 {F_LOOP:g}\n"
                                                      "wrdata vinj.txt real(v(oa)) imag(v(oa)) real(v(fb)) "
                                                      "imag(v(fb))\nalter @vinj[acmag] = 0\n"
                                                      "alter @iinj[acmag] = 1\n"
                                                      f"ac dec {PPD} 1 {F_LOOP:g}\n"
                                                      "wrdata iinj.txt real(i(vinj)) imag(i(vinj))\n"), "loop.cir"))
    errs += hs.run(ng, hs.write_deck(folder, ng_deck(k, 0, 0, 1, f"noise v(oa) Iph dec 50 1 {hi:g}\n"
                                                      "setplot noise1\nwrdata noise.txt inoise_spectrum "
                                                      "onoise_spectrum\n"), "noise.cir"))
    zt, v, c, nz = (hs.read_cols(folder / n) for n in ("zt.txt", "vinj.txt", "iinj.txt", "noise.txt"))
    out = evaluate(k, zt[:, 0], zt[:, 1] + 1j * zt[:, 2], v[:, 0], v[:, 1] + 1j * v[:, 2], v[:, 3] + 1j * v[:, 4],
                   c[:, 1] + 1j * c[:, 2], nz[:, 0], nz[:, 1])
    return out | {"errors": errs[:3]}


def run_lt(folder: Path, name: str, text: str) -> dict:
    """hl.run_lt, retried: in a folder synchronised by Google Drive, LTspice now and then cannot open a netlist
    that was written a moment before ("Could not open input circuit for reading") and writes no raw file."""
    for attempt in range(4):
        try:
            return hl.run_lt(folder, name, text)
        except RuntimeError as exc:
            if "wrote no raw file" not in str(exc) or attempt == 3:
                raise
            time.sleep(2.0)


def run_ltspice(k: dict) -> dict:
    folder = LUT / k["case"]
    hi = max(10 * k["band_Hz"], 1e3)
    zt = run_lt(folder, "zt", lt_net(k, 0, 0, 1, f".ac dec {PPD} 1 {F_TOP:g}"))
    lv = run_lt(folder, "loop_v", lt_net(k, 1, 0, 0, f".ac dec {PPD} 1 {F_LOOP:g}"))
    li = run_lt(folder, "loop_i", lt_net(k, 0, 1, 0, f".ac dec {PPD} 1 {F_LOOP:g}"))
    nz = run_lt(folder, "noise", lt_net(k, 0, 0, 1, f".noise V(oa) Iph dec 50 1 {hi:g}"))
    f = zt["data"][:, 0].real
    out = evaluate(k, f, hl.col(zt, "V(oa)"), lv["data"][:, 0].real, hl.col(lv, "V(oa)"), hl.col(lv, "V(fb)"),
                   hl.col(li, "I(Vinj)"), nz["data"][:, 0].real, np.abs(hl.col(nz, "V(inoise)")))
    errs = [ln for r in (zt, lv, li, nz) for ln in r["log"].splitlines() if "error" in ln.lower()]
    return out | {"errors": errs[:3]}


def flags(k: dict) -> list[str]:
    s, out = k["spice"], []
    if s is None:
        return out
    if abs(s["dN_dB"] - k["model_dN_dB"]) > 1.0:
        out.append("dN")
    if s["pm_deg"] is not None and s["pm_deg"] < 45:
        out.append("pm")
    if s["peak_dB"] > 1.0:
        out.append("peak")
    need = k["band_Hz"] * (0.9 if k["via"] == "C_F" else 1.0)
    if not (s["f3_Hz"] >= need):
        out.append("band")
    vm = k["instrument_dN_dB"] - k["model_dN_dB"]
    vs = k["instrument_dN_dB"] - s["dN_dB"]
    if (vm > 0.5 and vs < -0.5) or (vm < -0.5 and vs > 0.5):      # a reversal, not a step across a threshold
        out.append("verdict")
    return out


# ------------------------------------------------------------------ run
def simulate(k: dict, holder: list) -> None:
    """Run one case in its simulator; the ngspice library is opened once, on first use."""
    if k["engine"] == "none":
        k["spice"] = None
        k["note"] = "no model of this part yet"
    else:
        if k["engine"] == "ngspice" and holder[0] is None:
            from ngspice_shared import NgSpice
            holder[0] = NgSpice()
        try:
            k["spice"] = run_ngspice(holder[0], k) if k["engine"] == "ngspice" else run_ltspice(k)
        except Exception as exc:            # recorded, so that one failing case does not stop the table
            k["spice"] = None
            k["note"] = f"simulation failed: {str(exc).splitlines()[0][:160]}"
    k["flags"] = flags(k)
    s = k["spice"]
    print(f"{k['case']:30s} " + (f"f3 {s['f3_Hz']:10.4g} Hz (B {k['band_Hz']:g}), pk {s['peak_dB']:5.2f} dB, "
                                 f"PM {s['pm_deg'] if s['pm_deg'] is None else round(s['pm_deg'], 1)}, "
                                 f"dN {s['dN_dB']:6.2f} dB (model {k['model_dN_dB']:6.2f}) {k['flags']}"
                                 if s else k.get("note", "")), flush=True)


def compute(selected: set | None = None) -> dict:
    ks = cases()
    if selected:
        ks = [k for k in ks if k["case"] in selected]
    prepare_models({x["amp"] for k in ks for x in k["candidates"] if x["amp"] in NG_MODELS})
    holder = [None]
    for k in ks:
        simulate(k, holder)
    # Two reasons to look further. Where SPICE puts a recommended design clearly above the model, the designs that
    # the model ranks within ALT_TRIGGER_DB of it are simulated, and the quietest of them replaces the
    # recommendation where SPICE finds it quieter by more than CORRECT_DB. Where SPICE finds the recommended design
    # unstable (phase margin below 45 degrees or peaking above 1 dB), the next N_NEXT designs of the model's ranking
    # that have models are simulated, and the quietest of them that is stable in SPICE replaces it.
    for k in ks:
        s = k["spice"]
        if not s:
            continue
        unstable = bool({"pm", "peak"} & set(k["flags"]))
        noisier = s["dN_dB"] - k["model_dN_dB"] > ALT_TRIGGER_DB
        if not (unstable or noisier):
            continue
        others = [x for x in k["candidates"] if x["amp"] != k["part"]]
        if unstable:
            pool = [x for x in sorted(others, key=lambda x: x["dN_dB"])
                    if case_of(k, x, "")["engine"] != "none"][:N_NEXT]
        else:
            pool = [x for x in others if x["dN_dB"] <= k["model_dN_dB"] + ALT_TRIGGER_DB]
        alts = []
        for x in pool:
            a = case_of(k, x, "alternative")
            if a["engine"] != "none":
                simulate(a, holder)
                alts.append(a)
        k["alternatives"] = alts
        good = [a for a in alts if a["spice"] and not ({"pm", "peak", "band"} & set(a["flags"]))]
        if good:
            best = min(good, key=lambda a: a["spice"]["dN_dB"])
            if unstable or best["spice"]["dN_dB"] < s["dN_dB"] - CORRECT_DB:
                k["corrected"] = {"part": best["part"], "case": best["case"],
                                  "reason": "unstable" if unstable else "noisier"}
    for k in ks:
        k.pop("candidates", None)
    return {"about": "Appendix A.11; hg_spice_lut.py. The recommended design of every case of Table 6.10 "
                     "simulated with its manufacturer's model, with the alternatives run where SPICE puts it "
                     f"more than {ALT_TRIGGER_DB} dB above the model.", "cases": ks}


# ------------------------------------------------------------------ Table A.11
NB = " "           # a non-breaking space between a number and its unit keeps them on one line in the table


def _q(x: float, unit: str) -> str:
    return eng(x, unit).replace(" ", NB)


def _f(x: float | None) -> str:
    return "–" if x is None or not np.isfinite(x) else _q(x, "Hz")


WHY_DN = {"IF3601 composite": "the card's gate current and input capacitance, Section 6.10",
          "BF862 composite": "the LSBF862 card, Section 9.5",
          "LSK170 composite": "the LSK170A card, Appendix C, item 26"}


def dn_word(k: dict) -> str:
    """The remark for a Delta N more than 1 dB from the model's: its size, its sign and, for a JFET card, the cause."""
    d = k["spice"]["dN_dB"] - k["model_dN_dB"]
    why = f" ({WHY_DN[k['part']]})" if k["part"] in WHY_DN else ""
    return f"SPICE {abs(d):.1f} dB {'quieter' if d < 0 else 'noisier'} than the model{why}"


def table_a11(res: dict | None = None) -> str:
    res = res or json.loads(OUT.read_text(encoding="utf-8"))
    out = ["| Transimpedance $G$ ($B$) | $C_D$ | Simulated design (band set by) | $C_F$ | $f_{-3\\,\\mathrm{dB}}$: "
           "model; SPICE | Peaking; phase margin (SPICE) | $\\Delta N$: model; SPICE | Commercial amplifier, "
           "$\\Delta N$ | Remark |",
           "|---|---|---|---|---|---|---|---|---|"]
    words = {"dN": "SPICE differs from the model by more than 1 dB", "pm": "phase margin below 45°",
             "peak": "peaking above 1 dB", "band": "bandwidth short of $B$",
             "verdict": "verdict against the commercial amplifier changes"}
    last = None
    for k0 in res["cases"]:
        k, note = k0, ""
        if k0.get("corrected"):                 # the row shows the design that SPICE puts in place
            k = next(a for a in k0["alternatives"] if a["case"] == k0["corrected"]["case"])
            s0 = k0["spice"]
            if k0["corrected"].get("reason") == "unstable":
                note = (f"replaces the {k0['part']}, which SPICE finds unstable: phase margin "
                        f"{s0['pm_deg']:.0f}°, {s0['peak_dB']:.0f} dB of peaking")
            else:
                note = (f"replaces the {k0['part']}, whose $\\Delta N$ is {s0['dN_dB']:.1f} dB in SPICE "
                        f"against {k0['model_dN_dB']:.1f} dB in the model")
        g_cell = f"{_q(k['gain'], 'Ω')} ({_q(k['band_Hz'], 'Hz')})" if k["gain"] != last else ""
        last = k["gain"]
        part = k["part"] + (" (filter)" if k["via"] == "filter" else "")
        if k0["status"] == "instrument":
            part = f"{part}; the commercial amplifier is recommended"
        s = k["spice"]
        if s:
            f3 = f"{_f(k['model_f3_Hz'])}; {_f(s['f3_Hz'])}"
            pm = f"{s['peak_dB']:.1f}{NB}dB; " + ("–" if s["pm_deg"] is None else f"{s['pm_deg']:.0f}°")
            dn = f"{k['model_dN_dB']:.1f}; {s['dN_dB']:.1f}{NB}dB"
            remark = "; ".join([note] * bool(note) + [dn_word(k) if x == "dN" else words[x]
                                                      for x in k["flags"]]) or "–"
        else:
            f3, pm, dn = f"{_f(k['model_f3_Hz'])}; –", "–", f"{k['model_dN_dB']:.1f}; –{NB}dB"
            remark = k.get("note", "not simulated")
        out.append(f"| {g_cell} | {_q(k['c_pF'] * 1e-12, 'F')} | {part} | {k['cf_pF']:.3g}{NB}pF | {f3} | {pm} "
                   f"| {dn} | {k['instrument_dN_dB']:.1f}{NB}dB | {remark} |")
    return "\n".join(out)


def table_a11_markdown(res: dict | None = None) -> str:
    """Caption and body of Table A.11 for Appendix A."""
    return ("*Table A.11. The look-up table of Table 6.10 in SPICE: for each transimpedance $G$ and photodiode "
            "capacitance $C_D$, the recommended design simulated with its manufacturer's model, at the note's $C_F$, "
            "with 1 pF of stray capacitance and no shunt resistance; where the commercial amplifier is recommended, "
            "the quietest design, on which that verdict rests. \"(filter)\": the design keeps its own $C_F$ and a "
            "low-pass filter at $B$ follows it. $f_{-3\\,\\mathrm{dB}}$ is that of the transimpedance, the phase "
            "margin that of the loop gain at the amplifier's output (Middlebrook's double injection), and $\\Delta N$ "
            "the excess noise of Eq. (16) over [1 Hz, $B$] against $4k_BT/R_F$. Texas Instruments' models run in "
            "ngspice; LTC6268-10 and the discrete-JFET composites (Linear Systems' LSBF862 for BF862 and LSK170A for "
            "LSK170, InterFET's IF3601-M for IF3601 [D37], with the 50 MHz of gain–bandwidth the sweep "
            "assumes) run in LTspice. Where SPICE finds the recommended design unstable or a near-equal design "
            "clearly quieter, the row shows the design that replaces it (Section 6.10). Every netlist is in `spice/lut/`, one "
            "folder per case. A remark flags a $\\Delta N$ more than 1 dB from the model's, a phase margin below "
            "45°, peaking above 1 dB, a bandwidth short of $B$ or a changed verdict against the commercial "
            "amplifier. `hg_spice_lut.py`.*\n\n" + table_a11(res))


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--reuse" in sys.argv:
        res = json.loads(OUT.read_text(encoding="utf-8"))
    else:
        res = compute(set(args) or None)
        if args and OUT.exists():           # a partial run replaces only its own cases, in the order of cases()
            old = {k["case"]: k for k in json.loads(OUT.read_text(encoding="utf-8"))["cases"]}
            new = {k["case"]: k for k in res["cases"]}
            order = [k["case"] for k in cases()]
            missing = [c for c in order if c not in new and c not in old]
            if missing:                     # a cell whose recommendation changed has no result yet
                sys.exit(f"not simulated yet; give these cases as arguments: {' '.join(missing)}")
            res["cases"] = [new.get(c) or old[c] for c in order]
        OUT.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    n = len(res["cases"])
    sim = [k for k in res["cases"] if k["spice"]]
    fl = [k for k in sim if k["flags"]]
    print(f"{n} cases, {len(sim)} simulated, {len(fl)} flagged")


if __name__ == "__main__":
    main()
