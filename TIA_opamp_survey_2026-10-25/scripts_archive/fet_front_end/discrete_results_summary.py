"""Summarise spice/results/discrete_build.json and discrete_dc.json for comparison with the text of Section 7.1."""
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
sys.stdout.reconfigure(encoding="utf-8")


def cases(d):
    return {k: v for k, v in d.items() if isinstance(v, dict) and "loop" in v}


def describe(d, label):
    print(f"===== {label}")
    print("top-level keys:", [k for k in d if not (isinstance(d[k], dict) and "loop" in d[k])])
    cs = cases(d)
    print("capacitance cases:", len(cs))
    if not cs:
        return
    f3 = {k: v["upper_response"]["f3_MHz"] for k, v in cs.items()}
    pm = {k: v["loop"]["pm_deg"] for k, v in cs.items()}
    gm = {k: v["loop"]["gm_dB"] for k, v in cs.items()}
    pk = {k: v["upper_response"]["peak_dB"] for k, v in cs.items()}
    sc = {k: v["loop"].get("second_crossing_MHz") for k, v in cs.items()}
    nd = {k: len(v.get("descending_crossings", [])) for k, v in cs.items()}
    lo = {k: v.get("lower_3dB_Hz") for k, v in cs.items()}
    for name, dd, fn in (("f3 MHz", f3, min), ("PM deg", pm, min), ("GM dB", gm, min), ("peak dB", pk, max)):
        k = fn(dd, key=dd.get)
        print(f"  {name}: {'min' if fn is min else 'max'} {dd[k]:.4g} at {k}; range {min(dd.values()):.4g} to {max(dd.values()):.4g}")
    print("  second crossings:", set(sc.values()), " descending-crossing counts:", set(nd.values()))
    print("  lower -3 dB Hz:", set(lo.values()))
    flags = set()
    for v in cs.values():
        flags.update(v.get("flags", []))
    print("  flags:", flags)


for fname in ("discrete_build.json", "discrete_dc.json"):
    d = json.loads((root / fname).read_text(encoding="utf-8"))
    describe(d, fname)
    for k, v in d.items():
        if isinstance(v, dict) and "loop" in v:
            continue
        s = json.dumps(v, ensure_ascii=False)
        print(f"--- {k}: {s[:1500]}{' ...' if len(s) > 1500 else ''}")
