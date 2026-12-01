"""Section 7.1: the numbers behind Eqs. (63a)-(63c) and the paragraphs on the construction circuits' second
harmonic, low-frequency loop and DC gain step.

Inputs: spice/results/discrete_build.json and discrete_dc.json (discrete_build_check.py, discrete_dc_check.py), the
digitized CE3512K2 transfer curve (ce3512k2_transfer_curve.py, data/digitization_checks/), datasheet values typed in
with their pages, and OPA855's SPICE design of Table A6.33.

Usage: python discrete_distortion_numbers.py RESULTS_DIR DIGITIZED_CSV
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

res_dir, csv = Path(sys.argv[1]), Path(sys.argv[2])
sys.stdout.reconfigure(encoding="utf-8")
build = json.loads((res_dir / "discrete_build.json").read_text(encoding="utf-8"))
dc = json.loads((res_dir / "discrete_dc.json").read_text(encoding="utf-8"))
db = lambda x: 20 * math.log10(x)
q = 1.602176634e-19

print("== 1. Transfer characteristic at V_DS = 2 V, 10 mA: card against the datasheet curve (CDS-0018-05 p4)")
beta, vto, lam, vds, i_d = 59.5e-3, -0.79, 0.5, 2.0, 10e-3       # NJF card of Table A7.10
k = beta * (1 + lam * vds)
vov = math.sqrt(i_d / k)
gm_c, gmp_c = 2 * k * vov, 2 * k
print(f"card: V_GS {vto + vov:+.3f} V, g_m {gm_c * 1e3:.1f} mS, g_m' {gmp_c * 1e3:.0f} mS/V, g_m'/g_m {gmp_c / gm_c:.2f} /V, "
      f"g_m'/g_m^2 {gmp_c / gm_c ** 2:.1f} Ohm/V")
d = np.loadtxt(csv, delimiter=",")
v, i = d[:, 0], d[:, 1] * 1e-3
v10 = v[np.argmin(abs(i - i_d))]
m = abs(v - v10) <= 0.2
c3, c2, c1, c0 = np.polyfit(v[m] - v10, i[m], 3)
gm_d, gmp_d, a3_a1 = c1, 2 * c2, c3 / c1
print(f"curve: 10 mA at {v10:+.3f} V, g_m {gm_d * 1e3:.1f} mS, g_m' {gmp_d * 1e3:.0f} mS/V, g_m'/g_m {gmp_d / gm_d:.2f} /V, "
      f"a3/a1 {a3_a1:.2f} /V^2, g_m'/g_m^2 {gmp_d / gm_d ** 2:.1f} Ohm/V")
r_static = (gmp_c / gm_c ** 2) / (gmp_d / gm_d ** 2)
print(f"card/curve in g_m'/g_m^2: {r_static:.3f} = {db(r_static):.2f} dB")
# loop factor 1/|1 + T(2f)| at 200 MHz, single-pole |T| = f_c/f from the nominal loop crossover, T scaled with g_m
nom = build["CD1.00_CF0.55_CN8.200"]
f_c = nom["loop"]["f_c_MHz"]
t_c = f_c / 200.0
t_d = t_c * gm_d / gm_c
loop_real = (1 + t_c) / (1 + t_d)
loop_quad = math.hypot(1, t_c) / math.hypot(1, t_d)
print(f"nominal crossover {f_c:.1f} MHz: |T(200 MHz)| card {t_c:.2f}, curve {t_d:.2f}; loop factor "
      f"{db(loop_real):.2f} dB (in phase) to {db(loop_quad):.2f} dB (90 deg)")
corr = db(r_static) + 0.5 * (db(loop_real) + db(loop_quad))
print(f"card overstates HD2 by about {corr:.1f} dB")
a = build["tones"]["100MHz_0.8V"]
gain_100 = gm_c / (2 * math.pi * 100e6 * (8.2e-12 + 0.62e-12 + 0.028e-12))
vgs = a["output_peak_V"] / gain_100
hd3_direct = db(abs(a3_a1) * vgs ** 2 / 4)
print(f"gate swing at 0.8 V, 100 MHz: A = g_m/2 pi f (C_N + C_d) = {gain_100:.1f}, v_gs = {vgs * 1e3:.0f} mV; "
      f"direct HD3 of the curve before the loop {hd3_direct:.1f} dBc (table {a['hd3_dBc']:.1f} dBc)")

print("\n== 2. Second harmonic against amplitude and frequency (Table 7.2)")
t = build["tones"]
for key in sorted(t):
    print(f"  {key}: HD2 {t[key]['hd2_dBc']:.2f}, HD3 {t[key]['hd3_dBc']:.2f} dBc, output {t[key]['output_peak_V']:.4f} V")
h100, h150 = t["100MHz_0.02V"]["hd2_dBc"], t["150MHz_0.02V"]["hd2_dBc"]
print(f"linearity: 20 mV -> 100 mV at 100 MHz: {t['100MHz_0.1V']['hd2_dBc'] - h100:.2f} dB (20 log 5 = {db(5):.2f})")
n = (h150 - h100) / db(1.5)
print(f"frequency exponent from 100 to 150 MHz: {n:.2f}")
v60 = {f: 0.02 * 10 ** ((-60 - h) / 20) for f, h in (("100", h100), ("150", h150))}
v60c = {f: x * 10 ** (corr / 20) for f, x in v60.items()}
print(f"amplitude at -60 dBc HD2 (Eq. 63c): card {v60['100'] * 1e3:.1f} / {v60['150'] * 1e3:.1f} mV, "
      f"curve {v60c['100'] * 1e3:.1f} / {v60c['150'] * 1e3:.1f} mV at 100 / 150 MHz")
opa859 = -60.0                                     # OPA859 p6: HD2 at 100 MHz, 2 Vpp, 200 Ohm, G = 1
print(f"OPA859's own HD2 below the table at 100 MHz: {(h100 - db(0.02)) - opa859:.1f} dB")
for vx in (1.52, 1.1, 0.9):   # OPA855's swing; the follower's typical and guaranteed input limits
    for lbl, v0 in (("card", v60["100"]), ("curve", v60c["100"])):
        fx = 100 * (v0 / vx) ** (1 / n)
        fx2 = 100 * (v0 / vx) ** 0.5
        print(f"tone where the -60-dBc amplitude reaches {vx} V ({lbl}): {fx:.1f} MHz (exponent {n:.2f}), {fx2:.1f} MHz (2)")
dt = dc["tones"]
for f in ("100", "150"):
    h = dt[f"{f}MHz_0.02V"]["hd2_dBc"]
    print(f"DC variant at {f} MHz: HD2 {h:.2f} dBc at 20 mV, {h - t[f'{f}MHz_0.02V']['hd2_dBc']:+.1f} dB on Figure 35; "
          f"-60 dBc at {0.02 * 10 ** ((-60 - h) / 20) * 1e3:.1f} mV (card)")

print("\n== 3. Against OPA855 (Table A6.33: 1.52 V swing, 1994 Ohm at 100 MHz, 49.6 nA, DR 80.8/76.0/67.6/57.8 dB)")
hd2_855 = -65 + db(1.52)                           # Table A8.11: -65 dBc at 1 V peak, 100 MHz, 200 Ohm, G = 7
print(f"OPA855 HD2 at its 1.52-V swing, scaled from -65 dBc at 1 V: {hd2_855:.1f} dBc")
z_c = build["CD1.00_CF0.55_CN8.200"]["z100_ohm"]
B = 150e6
dr855 = (80.8, 76.0, 67.6, 57.8)
for lbl, vpk in (("card", v60["100"]), ("curve", v60c["100"])):
    out = []
    for idc, ref in zip((0, 0.1e-3, 1e-3, 10e-3), dr855):
        n_tot = math.sqrt(36.5e-9 ** 2 + 2 * q * idc * B)
        dr = db(vpk / (math.sqrt(2) * z_c) / n_tot)
        out.append(f"{dr:.1f} ({dr - ref:+.1f})")
    print(f"  composite at -60 dBc, {lbl}: V_pk {vpk * 1e3:.1f} mV, |Z_T| {z_c:.0f} Ohm, DR at 0/0.1/1/10 mA: " + ", ".join(out))
print(f"ceiling ratio: {db(1.52 / v60['100']):.1f} dB (card), {db(1.52 / v60c['100']):.1f} dB (curve); "
      f"noise in the dark {db(49.6 / 36.5):.2f} dB; |Z_T| credit {db(1994 / z_c):.2f} dB")

print("\n== 4. Low-frequency loop of Figure 35 and the DC gain step of the DC variant")
r_d, r_b, c_a, r_s, c_s = 1050.0, 10e3, 10e-9, 49.9, 101e-9
f_cpl = 1 / (2 * math.pi * c_a * (r_d + r_b))
f_low = build["CD1.00_CF0.55_CN8.200"]["lower_3dB_Hz"]
f_z = 1 / (2 * math.pi * r_s * c_s)
lead = math.degrees(math.atan(f_cpl / f_low))
extra = math.degrees(math.atan(f_low / f_z) - math.atan(f_low / (f_z * (1 + gm_c * r_s))))
print(f"coupling pole {f_cpl:.0f} Hz; closed-loop lower -3 dB {f_low:.1f} Hz; lead there {lead:.1f} deg, "
      f"phase margin {180 - lead:.1f} deg; source bypass adds {extra:.2f} deg")
print(f"source-bypass zero {f_z / 1e3:.1f} kHz, pole {f_z * (1 + gm_c * r_s) / 1e3:.0f} kHz (1 + g_m R_S1 = {1 + gm_c * r_s:.2f})")
r_dd = 750 * 4000 / (750 + 4000)
t_mid = gm_c * r_dd
p = dc["trim_fraction"]
r_w = 100 * p * (1 - p)
g_dc = (1 + 100 / (300 + r_w)) * 0.75
t_dc = t_mid / (1 + gm_c * r_s) * g_dc
zt = lambda tt: 2000 * tt / (1 + tt)
nomdc = dc["corners"].get("CD1.0_CF0.55_CN12.0") or next(iter(dc["corners"].values()))
print(f"DC variant: R_D || 4 kOhm = {r_dd:.1f} Ohm; T_mid {t_mid:.1f} -> {zt(t_mid):.0f} Ohm; wiper {r_w:.1f} Ohm, local DC gain "
      f"x divider {g_dc:.3f}; T_DC {t_dc:.2f} -> {zt(t_dc):.0f} Ohm; SPICE {nomdc['z_dc_ohm']:.0f} / "
      f"{nomdc['upper_response']['z_lf_ohm']:.0f} Ohm")
