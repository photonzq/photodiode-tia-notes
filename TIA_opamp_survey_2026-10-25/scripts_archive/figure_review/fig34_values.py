"""Print what Figure 34 draws, from the saved results (one-off check; reads only)."""
import json
import numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
res = json.loads((ROOT / "data" / "results" / "benchmark_commercial.json").read_text(encoding="utf-8"))
nbw = res["noise_bandwidth_factors"]
print("noise-bandwidth factors:", nbw)
for key, r in res["settings"].items():
    c = r["compared"]
    di = np.array(c["density_instrument"]) * 1e12
    line = (f"{key:7s} g50 {r['g50']:>7g}  reached {str(r['reached']):5s} Bc {c['common_band']/1e6:7.2f} MHz  "
            f"compared {c['design']['amp']:7s} {c['density_ours']*1e12:6.3f}  instrument {di[0]:7.2f}-{di[1]:7.2f} bar {di[1]/di[0] > 1.01}")
    print(line)
    if "spot" in r:
        s = r["spot"]
        bw = r["bw_instrument"]
        print(f"         spot {s['i_spot']*1e12:.1f}; integrated {s['i_int']*1e9:.3f} nA -> over B_c as given {s['i_int']/np.sqrt(bw - 1e4)*1e12:.1f}; "
              f"white equivalent with the noise bandwidth: " + ", ".join(f"{k} {v*1e12:.1f}" for k, v in s["white_from_integrated"].items()))
    for tag in ("compared_production", "compared_widest"):
        if tag in r:
            o = r[tag]
            print(f"         {tag}: {o['design']['amp']} over {o['common_band']/1e6:.2f} MHz, {o['density_ours']*1e12:.3f} pA/rtHz, "
                  f"advantage {o['advantage_dB'][0]:.2f} dB")
print()
print("unreached settings: every candidate (f3 >= 2/3 of the widest) at the matched R_F, by density over its own band")
for key in ("f5k", "f20k", "f50k"):
    r = res["settings"][key]
    rows = res["designs_at_matched_rf"][f"{r['matched_rf']:g}"]
    wf3 = max(z["f3"] for z in rows)
    cands = sorted([z for z in rows if z["f3"] >= 2 / 3 * wf3], key=lambda z: z["density_own_band"])
    print(key, ", ".join(f"{z['amp']} {z['f3']/1e6:.1f} MHz {z['density_own_band']*1e12:.3f}" for z in cands))
print()
print("lookup (c, d): parts drawn")
for r in res["lookup"]:
    cells = []
    for b, c in r["bands"].items():
        if c is None:
            cells.append(f"{b}: -")
            continue
        q, m = c["quietest"], c["most_dr"]
        cells.append(f"{b}: q {q['amp']} {q['density']*1e12:.3f}, dr {max(q['dr'], (m or q)['dr']):.1f} ({(m or q)['amp']})")
    print(f"{r['g50']:>7g}  " + " | ".join(cells))
