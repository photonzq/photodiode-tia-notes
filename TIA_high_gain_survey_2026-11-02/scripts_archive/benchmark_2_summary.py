"""Print a compact summary of data/results/benchmark_2.json, setting by setting: the manual's values, the
reconstructed input stage, the circuit's noise shares and the sweep's designs on each source. Read-only; used to
write Section 6.11.

Usage: python benchmark_2_summary.py <note folder>
"""
import json
import math
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
res = json.loads((root / "data" / "results" / "benchmark_2.json").read_text(encoding="utf-8"))
FOUR_KT = 4 * 1.380649e-23 * 298.15
print("k_T", res["k_T"], "alpha_min", res["alpha_min"], "e_post", res["e_post_V_per_rtHz"])
for e in res["settings"]:
    g, mode, man = e["gain"], e["mode"], e["manual"]
    j_g = math.sqrt(FOUR_KT / g)
    j_rx = math.sqrt(FOUR_KT / e["rx_ohm"])
    print(f"\nG {g:.0e} {mode:9s} B {man['bw_Hz']:g} i_spec {man['i_spec']*1e15:g} fA ({20*math.log10(man['i_spec']/j_g):.1f} dB over J(G) {j_g*1e15:.2f} fA)"
          f" op {man['op_amp']} zin {man['z_in_ohm']:g} | Rx {e['rx_ohm']:.0e} k {e['k']:.2f} later x{e['later_gain']:.2f}"
          f" Cx {e['cx_F']*1e12:g} pF alpha {e['alpha']:.3f} aCx {e['alpha_cx_F']*1e12:.2f} pF Rs {e['rs_ohm']:g}"
          f" peak100 {e['circuit_peak_dB']:.2f} dB; J(Rx) {j_rx*1e15:.1f} fA = {20*math.log10(j_rx/j_g):.1f} dB over J(G)")
    for name, s in e["sources"].items():
        i, o = s["instrument"], s["ours"]
        sh = ", ".join(f"{k} {100*v:.0f}%" for k, v in sorted(i["circuit_share"].items(), key=lambda kv: -kv[1]) if v > 0.01)
        op = o["op_amp"]; co = o["composite"]; q = o.get("quietest_own")
        print(f"   {name[:24]:24s} B {i['band_Hz']:9.4g} alpha {i['alpha']:.3f} pk {i['peak_dB']:.2f} | dN man {i['dN_dB']:5.1f} circ {i['circuit_dN_dB']:5.1f}"
              f" flat {math.sqrt(max(i['flat_A2_per_Hz'],0))*1e15:.3g} fA | {sh}")
        print(f"      op {op['amp'] if op else '-'} {op['dN_dB'] if op else float('nan'):.2f} {op.get('via','') if op else ''}"
              f" | co {co['amp'] if co else '-'} {co['dN_dB'] if co else float('nan'):.2f} {co.get('via','') if co else ''}"
              + (f" | quietest {q['amp']} {q['f3_Hz']:.4g} Hz {q['dN_dB']:.2f}" if q else ""))
