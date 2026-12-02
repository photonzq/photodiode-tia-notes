"""Try viewing angles for the 3-D panel of Figure 60 (draws only, no field solve)."""
import sys
from pathlib import Path

NUM = Path(__file__).resolve().parents[1] / "parasitic_cf" / "numerical"
sys.path.insert(0, str(NUM.parents[3] / "pcbcap"))
sys.path.insert(0, str(NUM))

import matplotlib.pyplot as plt  # noqa: E402

import g_resistor_3d as g3  # noqa: E402
from pcbcap import plotting as pl  # noqa: E402

out = Path(sys.argv[1])
views = [(24, -58), (40, -58), (55, -58), (35, -90), (50, -75), (40, -40)]
pl.use_style()
lay = g3.opa855_layout()
fig = plt.figure(figsize=(9, 6))
for k, (el, az) in enumerate(views):
    ax = fig.add_subplot(2, 3, k + 1, projection="3d")
    pl.draw_iso(ax, lay, ((-1.4, 0.95), (-0.45, 2.0), (-0.2, 0.9)), elev=el, azim=az)
    ax.set_title(f"elev {el}, azim {az}", loc="left")
fig.savefig(out, dpi=200)
print(out)
