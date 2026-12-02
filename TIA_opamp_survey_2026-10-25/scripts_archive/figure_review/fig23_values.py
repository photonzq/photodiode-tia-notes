"""Print the values Figure 23 draws (one-off check)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_narrative_figures as nf
res = json.loads((nf.ROOT / "data" / "results" / "results.json").read_text(encoding="utf-8"))
names = sorted(res, key=lambda n: -(nf.robust(res, n, 2000)[0] or 0.0))
print(f"{'part':20s} {'f3 2k':>8s} {'add 2k':>7s} {'f3 1k5':>8s} {'add 1k5':>7s} | {'pm 2k':>7s} {'pm 1k5':>7s} {'diff':>6s}")
for n in names:
    f2, a2 = nf.robust(res, n, 2000)
    f1, a1 = nf.robust(res, n, 1500)
    p2, p1 = nf.flat_pm(res, n, 2000), nf.flat_pm(res, n, 1500)
    s = lambda v, fmt: (fmt % v) if v is not None else "-"
    d = s(p2 - p1, "%.2f") if (p2 is not None and p1 is not None) else "-"
    print(f"{n:20s} {s(f2, '%.1f'):>8s} {s(a2, '%.2f'):>7s} {s(f1, '%.1f'):>8s} {s(a1, '%.2f'):>7s} | {s(p2, '%.2f'):>7s} {s(p1, '%.2f'):>7s} {d:>6s}")
