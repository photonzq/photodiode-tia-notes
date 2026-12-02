"""Print the values Figure 26 draws (one-off check)."""
from pathlib import Path
import json, sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_narrative_figures as nf
res = json.loads((nf.ROOT / "data" / "results" / "results.json").read_text(encoding="utf-8"))
names = sorted([n for n in res if nf.penalty(res, n, 2000) is not None], key=lambda n: nf.penalty(res, n, 2000))
for n in names:
    row = []
    for rf in (2000, 1500):
        p, ph = nf.penalty(res, n, rf), nf.penalty(res, n, rf, "high")
        bar = "bar" if (p is not None and ph is not None and ph > p + 0.05) else "   "
        row.append(f"{rf}: {('%.3f' % p) if p is not None else '-':>7s} high {('%.3f' % ph) if ph is not None else '-':>7s} "
                   f"len {('%.3f' % (ph - p)) if (p is not None and ph is not None) else '-':>6s} {bar}")
    print(f"{n:20s} {'FET' if n in nf.FET_PARTS else 'bip'}  " + " | ".join(row))
