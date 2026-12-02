"""Distance from each landscape leader line to every marker it does not belong to,
in points, and the PNG pixel position of chosen markers (one-off viewing aid).

usage: leader_gap.py SCRIPTS_DIR PNG_DPI [NAME ...]
Builds the landscape figure in memory only (nothing is saved).
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import numpy as np  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

scripts = Path(sys.argv[1])
png_dpi = float(sys.argv[2])
names = sys.argv[3:]
sys.path.insert(0, str(scripts))
import make_figures as mf  # noqa: E402

captured = {}


def keep(fig, stem):
    captured["fig"] = fig


mf.export = keep
mf.configure_plot_style()
mf.fig_landscape(Path("unused"))
fig = captured["fig"]
ax = fig.axes[0]
fig.canvas.draw()
r = fig.canvas.get_renderer()
px_per_pt = fig.dpi / 72

# markers: name -> (centre in display px, half size in px, marker kind)
markers = {}
for name, p in mf.PARTS.items():
    c_amp = (p["c_cm"] + p["c_diff"]) * 1e12
    s = 12 * min(max(c_amp, 0.3), 8.0)
    kind = "s" if p["g_min"] <= 1.5 else "o"
    cen = ax.transData.transform((p["gbw"], p["en"] * 1e9))
    markers[name] = (cen, np.sqrt(s) / 2 * px_per_pt, kind)


def dist_to_marker(pt, m):
    cen, h, kind = m
    if kind == "o":
        return np.hypot(*(pt - cen)) - h
    dx = max(abs(pt[0] - cen[0]) - h, 0.0)
    dy = max(abs(pt[1] - cen[1]) - h, 0.0)
    inside = abs(pt[0] - cen[0]) <= h and abs(pt[1] - cen[1]) <= h
    return -1.0 if inside else np.hypot(dx, dy)


label_of = {}
for name in mf.PARTS:
    label_of[name.replace(" (COMP HI)", " HI").replace(" (COMP LO)", " LO")] = name
for t in ax.texts:
    if t.arrow_patch is None:
        continue
    owner = label_of[t.get_text()]
    path = t.arrow_patch.get_path()          # display coordinates
    v = path.vertices
    pts = np.concatenate([np.linspace(v[k], v[k + 1], 400) for k in range(len(v) - 1)])
    half_lw = t.arrow_patch.get_linewidth() / 2 * px_per_pt
    for name, m in markers.items():
        if name == owner:
            continue
        d = min(dist_to_marker(pt, m) for pt in pts) - half_lw
        if d < 3 * px_per_pt:
            print(f"leader of {owner:20s} to marker {name:20s}: edge gap {d / px_per_pt:5.2f} pt")

# PNG position of chosen markers (savefig.bbox = tight)
bb = fig.get_tightbbox(r).padded(plt.rcParams["savefig.pad_inches"])
W = bb.width * png_dpi
H = bb.height * png_dpi
print(f"PNG size about {W:.0f} x {H:.0f} px at {png_dpi:g} dpi")
for name in names:
    cen = markers[name][0]
    x = (cen[0] / fig.dpi - bb.x0) * png_dpi
    y = (bb.y1 - cen[1] / fig.dpi) * png_dpi
    print(f"{name}: PNG ({x:.0f}, {y:.0f}) = fractions ({x / W:.4f}, {y / H:.4f})")
