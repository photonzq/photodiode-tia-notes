"""Construction circuit of Section 7.1: self-biased, AC-coupled CE3512K2 cascode.

Uses the existing constructed NJF card and TI OPA859 model. These checks cover
the explicit lumped circuit, not microwave package stability or measured noise.
Run with the project Python interpreter; outputs stay in spice/runs/discrete_build
and spice/results/discrete_build.json. The original ideal-level-shift decks and
their published results are preserved.
"""
from pathlib import Path
import json
import re

import numpy as np

from ngspice_shared import NgSpice
from spice_composite_checks import FET_CARDS, run_logged
from spice_tia_checks import (VENDOR_MODELS, prepared_model, read_wrdata,
                              loop_metrics_from_T, zt_metrics, band_integral)

HERE = Path(__file__).resolve().parent
SPICE = HERE.parent / "spice"
OUT = SPICE / "runs" / "discrete_build"


def circuit(cd=1e-12, cf=0.55e-12, cn=8.2e-12, vinj=0, iinj=0,
            rs=49.9, rd=1050, rg=10, parasitics=True, imbalance=0):
    model = (SPICE / "runs" / "_models" /
             Path(VENDOR_MODELS["OPA859"]["lib"]).name).resolve().as_posix()
    text = f'''* Section 7.1 construction circuit; nominal 10 mA, 2 V per FET
.include "{model}"
{FET_CARDS['CE3512K2']['model']}
.model DLEAK D (IS=1u TNOM=25 N=1 CJO=0 RS=0)
.temp 25
VDD vdd 0 15
VCC vcc 0 2.5
VEE vee 0 -2.5
VBIAS vbias 0 5
* 10-kohm trimmer at 40 percent, wiper filtered by 1 kohm
RPOTTOP vbias wiper 6k
RPOTBOT wiper 0 4k
RB2 wiper b2 100k
CB2 b2 0 100n
CB2H b2 0 100p
J1 x qg s CE3512K2
J2 d b2 x CE3512K2
RS s 0 {rs:.9g}
RD vdd d {rd:.9g}
RG g qg {rg:.9g}
CN d 0 {cn:.9g}
RBI bi 0 10k
XB {VENDOR_MODELS['OPA859']['inst'].format(p='bi', n='oa', o='oa')}
Vinj fb oa DC 0 AC {vinj}
Iinj 0 fb DC 0 AC {iinj}
RL oa 0 200
RF fb g 2k
CF fb g {cf:.9g}
CX g 0 {cd + 0.35e-12:.9g}
Iph 0 g DC {imbalance:.9g} AC 0
VNEG vneg 0 -5
DG vneg qg DLEAK
'''
    if parasitics:
        text += '''* Stated lumped estimates, not extracted package/board models
RCS s sc1 0.03
LCS sc1 sc2 0.15n
CS sc2 0 100n
RCSH s sh1 0.05
LCSH sh1 sh2 0.15n
CSH sh2 0 1n
RCA d ca1 0.1
LCA ca1 ca2 0.3n
CA ca2 bi 10n
'''
    else:
        text += "CS s 0 100n\nCSH s 0 1n\nCA d bi 10n\n"
    return text


def point(ng, name, build=circuit, root=OUT, op_extra='', **kw):
    folder = root / name
    conv = {}
    ctl = '''.control
set wr_singlescale
set wr_vecnames
op
print v(g) v(qg) v(s) v(x) v(d) v(b2) v(bi) v(oa) i(vdd)
ac dec 160 0.01 10G
wrdata vinj.txt real(v(oa)) imag(v(oa)) real(v(fb)) imag(v(fb))
alter @vinj[acmag] = 0
alter @iinj[acmag] = 1
ac dec 160 0.01 10G
wrdata iinj.txt real(i(vinj)) imag(i(vinj))
alter @iinj[acmag] = 0
alter @iph[acmag] = 1
ac dec 160 0.01 10G
wrdata zt.txt real(v(oa)) imag(v(oa))
.endc
.end
'''
    ctl = ctl.replace('v(oa) i(vdd)\n', 'v(oa) i(vdd) ' + op_extra + '\n')
    lines, flags = run_logged(ng, folder, build(vinj=1, **kw) + ctl, conv)
    failures = [x for x in lines if re.search(r'\berror\b|no convergence|singular|aborted', x, re.I)]
    if failures:
        raise RuntimeError(failures)
    v, c, z = (read_wrdata(folder / n) for n in ("vinj.txt", "iinj.txt", "zt.txt"))
    f = v[:, 0]
    tv = -(v[:, 1] + 1j*v[:, 2]) / (v[:, 3] + 1j*v[:, 4])
    iv = c[:, 1] + 1j*c[:, 2]
    ti = iv / (1-iv)
    t = (tv*ti-1) / (tv+ti+2)
    zt = z[:, 1] + 1j*z[:, 2]
    # Bandpass circuit: normalize upper cutoff to the 1-MHz plateau, not DC.
    keep = f >= 1e6
    lm = loop_metrics_from_T(f, t)
    zm = zt_metrics(f[keep], zt[keep])
    op = {}
    for line in lines:
        m = re.search(r'stdout ([vi]\([^)]+\))\s*=\s*([-+\deE.]+)', line)
        if m:
            op[m[1]] = float(m[2])
    phase = np.degrees(np.unwrap(np.angle(t)))
    downs = np.where((np.abs(t[:-1]) >= 1) & (np.abs(t[1:]) < 1))[0]
    crossings = [dict(f_Hz=float(f[i]), pm_deg=float(180+phase[i])) for i in downs]
    out = dict(loop=lm, upper_response=zm, op=op, descending_crossings=crossings,
               z100_ohm=float(np.interp(8, np.log10(f), np.abs(zt))), flags=flags)
    out['z_dc_ohm'] = float(abs(zt[0]))
    below = np.where((f < 1e6) & (np.abs(zt) < zm["z_lf_ohm"]/np.sqrt(2)))[0]
    out["lower_3dB_Hz"] = float(f[below[-1]]) if len(below) else None
    np.save(folder / "loop_zt.npy", np.array([f, t.real, t.imag, zt.real, zt.imag]))
    return out


def noise(ng, build=circuit, root=OUT):
    folder = root / "noise"
    conv = {}
    run_logged(ng, folder, build() + '''.control
set wr_singlescale
set wr_vecnames
noise v(oa) Iph dec 100 10k 1G
setplot noise1
wrdata noise.txt inoise_spectrum
.endc
.end
''', conv)
    a = read_wrdata(folder / "noise.txt")
    f, inn = a[:, 0], a[:, 1]
    return dict(input_nA_10_150=float(np.sqrt(band_integral(f, inn**2, 10e6, 150e6))*1e9),
                input_pA_100=float(np.interp(8, np.log10(f), inn)*1e12))


def tone(ng, frequency, target_v=0.8, build=circuit, root=OUT,
         nominal_name='CD1.00_CF0.55_CN8.200'):
    """Nominal sine check with the model's DC operating point as initial state."""
    saved = np.load(root / nominal_name / 'loop_zt.npy')
    z = np.interp(np.log10(frequency), np.log10(saved[0]), np.hypot(saved[3], saved[4]))
    amplitude = target_v/z
    period = 1/frequency
    text = build().replace('Iph 0 g DC 0 AC 0',
                            f'Iph 0 g SIN(0 {amplitude:.10g} {frequency:.10g})')
    text += f'''.control
set wr_singlescale
set wr_vecnames
tran {period/128:.10g} {48*period:.10g} 0 {period/128:.10g}
wrdata tone.txt v(oa) v(bi) v(d) v(x) v(s)
.endc
.end
'''
    folder = root / f'tone_{frequency/1e6:g}MHz_{target_v:g}V'
    lines, flags = run_logged(ng, folder, text, {})
    if any(re.search(r'\berror\b|aborted|timestep too small', x, re.I) for x in lines):
        raise RuntimeError(lines[-15:])
    a = read_wrdata(folder/'tone.txt')
    a = a[a[:, 0] >= 32*period]
    time, vo = a[:, 0], a[:, 1]
    cols = [np.ones(len(time))]
    for k in range(1, 4):
        cols.extend([np.sin(2*np.pi*k*frequency*time), np.cos(2*np.pi*k*frequency*time)])
    fit = np.linalg.lstsq(np.column_stack(cols), vo, rcond=None)[0]
    harmonics = np.hypot(fit[1::2], fit[2::2])
    return dict(input_peak_uA=amplitude*1e6, output_peak_V=float(harmonics[0]),
                hd2_dBc=float(20*np.log10(harmonics[1]/harmonics[0])),
                hd3_dBc=float(20*np.log10(harmonics[2]/harmonics[0])),
                input_range_V=[float(a[:, 2].min()), float(a[:, 2].max())],
                Q1_vds_range_V=[float((a[:, 4]-a[:, 5]).min()), float((a[:, 4]-a[:, 5]).max())],
                Q2_vds_range_V=[float((a[:, 3]-a[:, 4]).min()), float((a[:, 3]-a[:, 4]).max())],
                flags=flags)


def main():
    prepared_model("OPA859", SPICE)
    ng = NgSpice()
    out = {"model_scope": "Constructed CE3512K2 NJF card, TI OPA859, 1 uA assumed gate leakage; "
            "explicit source bypass and AC coupling; stated lumped ESR and ESL. No measured validation."}
    for cd in (0.8e-12, 1e-12, 1.2e-12):
        for cf in (0.45e-12, 0.55e-12, 0.65e-12):
            for cn in (8.2e-12*0.98, 8.2e-12, 8.2e-12*1.02):
                name = f"CD{cd/1e-12:.2f}_CF{cf/1e-12:.2f}_CN{cn/1e-12:.3f}"
                out[name] = point(ng, name, cd=cd, cf=cf, cn=cn)
    vals = [v for k, v in out.items() if k.startswith("CD")]
    out["worst_capacitance_corners"] = dict(
        pm_deg=min(v['loop']['pm_deg'] for v in vals),
        gm_dB=min(v['loop']['gm_dB'] for v in vals),
        upper_3dB_MHz=min(v['upper_response']['f3_MHz'] for v in vals),
        peak_dB=max(v['upper_response']['peak_dB'] for v in vals))
    out["noise"] = noise(ng)
    for imbalance in (-10e-6, 10e-6):
        name = f"imbalance_{imbalance*1e6:+g}uA"
        out[name] = point(ng, name, imbalance=imbalance)
    out["tones"] = {f'{f/1e6:g}MHz_{v:g}V': tone(ng, f, v)
                    for f in (100e6, 150e6) for v in (0.02, 0.1, 0.8)}
    print("NOMINAL", out["CD1.00_CF0.55_CN8.200"], flush=True)
    print("WORST", out["worst_capacitance_corners"], flush=True)
    (SPICE / "results" / "discrete_build.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("NOISE", out["noise"], flush=True)
    print("TONES", out["tones"], flush=True)


if __name__ == "__main__":
    main()
