"""Run figures of make_numerical_figures.py into another folder.

Figures 46-51 replot from the records; Figure 44 solves the 0402 model once (about 0.23 million
unknowns), about 20-60 s.
"""
import sys
from pathlib import Path

NUM = Path(__file__).resolve().parents[1] / "parasitic_cf" / "numerical"
sys.path.insert(0, str(NUM))
import make_numerical_figures as m  # noqa: E402

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
m.FIGS = out
m.study.lower_priority(2)
m.pl.use_style()
for n in sys.argv[2:]:
    assert int(n) in (44, 46, 47, 48, 49, 50, 51), "Figure 45 (the field) was not requested"
    m.FIGURES[int(n)]()
    print("written", n)
