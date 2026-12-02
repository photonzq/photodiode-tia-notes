"""Render the figures of make_figures.py into another folder and list possible
collisions (one-off viewing aid).

usage: geom_check.py SCRIPTS_DIR RESULTS_DIR OUT_DIR

For every axes it reports, in display pixels at the figure's screen dpi (100):
  - text boxes that overlap or nearly touch other text boxes,
  - text boxes on scatter markers,
  - leader lines passing through other labels or other markers,
  - plotted curves and shaded bands behind text or behind the legend box,
  - text inside the axes that crosses the frame or sits within tick length of it.
For the dynamic-range figure it also prints where each dashed curve reaches the
bottom of the axes.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import numpy as np  # noqa: E402
from matplotlib.collections import PathCollection  # noqa: E402
from matplotlib.text import Annotation, Text  # noqa: E402

scripts, results, out = (Path(a) for a in sys.argv[1:4])
sys.path.insert(0, str(scripts))
import make_figures as mf  # noqa: E402

orig_export = mf.export
PAD = 1.0          # px; boxes closer than this count as touching
TICK_PX = 3.5 / 72 * 100


def boxes_gap(a, b):
    """Signed gap between two Bbox objects (negative = overlap depth)."""
    dx = max(a.x0 - b.x1, b.x0 - a.x1)
    dy = max(a.y0 - b.y1, b.y0 - a.y1)
    if dx < 0 and dy < 0:
        return max(dx, dy)
    return max(dx, dy) if (dx < 0 or dy < 0) else np.hypot(max(dx, 0), max(dy, 0))


def seg_hits_box(p, q, bb, pad=0.0):
    """Liang-Barsky: does segment p-q intersect the box bb (padded)?"""
    x0, y0, x1, y1 = bb.x0 - pad, bb.y0 - pad, bb.x1 + pad, bb.y1 + pad
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0
    for pi, qi in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
        if pi == 0:
            if qi < 0:
                return False
        else:
            t = qi / pi
            if pi < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


def drawn_ticklabels(axis):
    try:
        ticks = axis._update_ticks()
    except Exception:
        ticks = axis.get_major_ticks()
    return [t.label1 for t in ticks if t.label1.get_visible() and t.label1.get_text()]


def check(fig, stem):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    print(f"\n=== {stem.name} ===")
    for ax in fig.axes:
        axbb = ax.get_window_extent(r)
        inside, outside = [], []
        for t in ax.texts:
            if t.get_visible() and t.get_text().strip():
                # Annotation.get_window_extent includes the leader; take the text alone
                inside.append((t.get_text().replace("\n", " / "), Text.get_window_extent(t, r), t))
        leg = ax.get_legend()
        if leg is not None:
            for t in leg.get_texts():
                inside.append(("legend: " + t.get_text(), t.get_window_extent(r), t))
        for axis in (ax.xaxis, ax.yaxis):
            for lab in drawn_ticklabels(axis):
                outside.append(("tick " + lab.get_text(), lab.get_window_extent(r), lab))
            if axis.label.get_text():
                outside.append(("axis label", axis.label.get_window_extent(r), axis.label))
        texts = inside + outside
        # text on text
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                g = boxes_gap(texts[i][1], texts[j][1])
                if g < PAD:
                    print(f"  TEXT/TEXT gap {g:6.1f} px: '{texts[i][0]}' <> '{texts[j][0]}'")
        # markers
        markers = []
        for c in ax.collections:
            if isinstance(c, PathCollection) and len(c.get_offsets()):
                cen = c.get_offset_transform().transform(c.get_offsets())
                s = np.broadcast_to(c.get_sizes(), (len(cen),))
                for k in range(len(cen)):
                    markers.append((cen[k], np.sqrt(s[k]) / 2 * fig.dpi / 72 * 1.15))
        for name, bb, _ in inside:
            for cen, rad in markers:
                cx = min(max(cen[0], bb.x0), bb.x1)
                cy = min(max(cen[1], bb.y0), bb.y1)
                d = np.hypot(cen[0] - cx, cen[1] - cy) - rad
                if d < PAD:
                    print(f"  TEXT/MARKER gap {d:6.1f} px: '{name}' at marker ({cen[0]:.0f},{cen[1]:.0f})")
        # leaders
        for name, bb, t in inside:
            if not isinstance(t, Annotation) or t.arrow_patch is None:
                continue
            p = np.array([(bb.x0 + bb.x1) / 2, (bb.y0 + bb.y1) / 2])
            q = ax.transData.transform(t.xy)
            for oname, obb, ot in inside:
                if ot is t:
                    continue
                if seg_hits_box(p, q, obb, PAD):
                    print(f"  LEADER of '{name}' crosses text '{oname}'")
            for cen, rad in markers:
                if np.hypot(*(cen - q)) < 1e-6:
                    continue
                v = q - p
                tt = np.clip(np.dot(cen - p, v) / np.dot(v, v), 0, 1)
                d = np.hypot(*(p + tt * v - cen)) - rad
                if d < PAD:
                    print(f"  LEADER of '{name}' passes {d:5.1f} px from marker ({cen[0]:.0f},{cen[1]:.0f})")
        # curves behind text and the legend box
        targets = [(n, b) for n, b, _ in inside]
        if leg is not None:
            targets.append(("LEGEND BOX", leg.get_window_extent(r)))
        for line in ax.lines:
            xy = line.get_xydata()
            if len(xy) < 2 or not line.get_visible():
                continue
            d = line.get_transform().transform(xy)
            ok = np.all(np.isfinite(d), axis=1)
            for n, b in targets:
                hit = False
                for k in range(len(d) - 1):
                    if not (ok[k] and ok[k + 1]):
                        continue
                    p, q = d[k], d[k + 1]
                    # only the part of the segment inside the axes is drawn
                    if max(p[1], q[1]) < axbb.y0 or min(p[1], q[1]) > axbb.y1:
                        continue
                    if seg_hits_box(p, q, b, 0.0):
                        hit = True
                        break
                if hit:
                    print(f"  CURVE '{line.get_label()}' ({line.get_color()}, ls {line.get_linestyle()}) "
                          f"crosses '{n}'")
        # smallest distance from each text to each curve (inside the axes only)
        for line in ax.lines:
            xy = line.get_xydata()
            if len(xy) < 2 or not line.get_visible():
                continue
            d = line.get_transform().transform(xy)
            pts = []
            for k in range(len(d) - 1):
                if not (np.all(np.isfinite(d[k])) and np.all(np.isfinite(d[k + 1]))):
                    continue
                for tt in np.linspace(0, 1, 25):
                    p = d[k] + tt * (d[k + 1] - d[k])
                    if axbb.x0 <= p[0] <= axbb.x1 and axbb.y0 <= p[1] <= axbb.y1:
                        pts.append(p)
            if not pts:
                continue
            pts = np.array(pts)
            for n, b, _ in inside:
                dx = np.maximum(np.maximum(b.x0 - pts[:, 0], pts[:, 0] - b.x1), 0)
                dy = np.maximum(np.maximum(b.y0 - pts[:, 1], pts[:, 1] - b.y1), 0)
                dmin = np.hypot(dx, dy).min()
                if dmin < 4.0:
                    print(f"  NEAR CURVE {dmin:4.1f} px: '{n}' <> curve {line.get_color()} "
                          f"ls {line.get_linestyle()} '{line.get_label()}'")
        for patch in ax.patches:
            pb = patch.get_window_extent(r)
            for n, b in targets:
                if boxes_gap(pb, b) < 0:
                    print(f"  BAND/PATCH behind '{n}' (overlap {-boxes_gap(pb, b):.1f} px)")
        # inside text near the frame
        for name, bb, _ in inside:
            dmin = min(bb.x0 - axbb.x0, axbb.x1 - bb.x1, bb.y0 - axbb.y0, axbb.y1 - bb.y1)
            if dmin < TICK_PX:
                print(f"  NEAR FRAME {dmin:5.1f} px (ticks {TICK_PX:.1f}): '{name}'")
        if "dynamic_range" in stem.name:
            y0 = ax.get_ylim()[0]
            for line in ax.lines:
                xy = line.get_xydata()
                if len(xy) < 2 or line.get_linestyle() != "--":
                    continue
                x, y = xy[:, 0], xy[:, 1]
                k = np.nonzero((y[:-1] >= y0) & (y[1:] < y0))[0]
                for kk in k:
                    lx = np.interp(y0, [y[kk + 1], y[kk]], [np.log10(x[kk + 1]), np.log10(x[kk])])
                    print(f"  dashed {line.get_color()}: last point above axis at {x[kk]:.4f} mA "
                          f"({y[kk]:.1f} dB), next {x[kk + 1]:.4f} mA ({y[kk + 1]:.1f} dB); "
                          f"drawn line meets the bottom axis at {10 ** lx:.4f} mA")


def export_with_check(fig, stem):
    check(fig, stem)
    orig_export(fig, stem)


mf.export = export_with_check
if __name__ == "__main__":
    out.mkdir(parents=True, exist_ok=True)
    mf.main(results, out, ["OPA855", "OPA858", "OPA955", "LMH6629 (COMP HI)", "OPA856", "OPA859", "OPA846",
                           "OPA818"])
