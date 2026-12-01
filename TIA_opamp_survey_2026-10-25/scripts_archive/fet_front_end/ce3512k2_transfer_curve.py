"""Section 7.1: digitize CE3512K2's I_DS-V_GS curve at V_DS = 2 V (CDS-0018-05 Issue B, p4, lower left) and compare
its slope and curvature near 10 mA with the NJF card of Table A7.10 (VTO = -0.79 V, BETA = 59.5 mA/V^2,
LAMBDA = 0.5 /V).  The page is rendered at 400 dpi and the curve traced column by column; the trace is checked by eye
against the printed curve in the overlay written to CHECK_DIR (a rendering of the datasheet, not for publication).

Usage: python ce3512k2_transfer_curve.py DATASHEET.pdf CSV_OUT [CHECK_DIR]
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageDraw

pdf, csv_out = Path(sys.argv[1]), Path(sys.argv[2])
out = Path(sys.argv[3]) if len(sys.argv) > 3 else None
sys.stdout.reconfigure(encoding="utf-8")
DPI = 400
page = pymupdf.open(pdf)[3]
pix = page.get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width)
s = DPI / 160.0  # the 160-dpi view put the plot frame at about x 165-618, y 1078-1462
x0g, x1g, y0g, y1g = int(150 * s), int(640 * s), int(1060 * s), int(1480 * s)
sub = img[y0g:y1g, x0g:x1g]

dark = sub < 100
cols = dark.sum(axis=0)
rows = dark.sum(axis=1)
# frame: the longest dark vertical lines at the left and right, horizontal at the top and bottom
vx = np.where(cols > 0.8 * cols.max())[0]
hy = np.where(rows > 0.8 * rows.max())[0]
left, right = vx.min(), vx.max()
top, bottom = hy.min(), hy.max()
print(f"frame px: left {left}, right {right}, top {top}, bottom {bottom}")


def vgs(px):
    return -0.8 + 0.8 * (px - left) / (right - left)


def ids(py):
    return 80.0 * (bottom - py) / (bottom - top)


# the curve: in each column inside the frame, dark pixels that are not part of a full-width grid line
pts = []
for c in range(left + 6, right - 6):
    col = dark[top + 6: bottom - 3, c]
    ys = np.where(col)[0] + top + 6
    ys = [y for y in ys if rows[y] < 0.5 * rows.max()]  # drop horizontal grid/frame rows
    if not ys:
        continue
    # group contiguous runs; take the run nearest the previous point
    runs, cur = [], [ys[0]]
    for y in ys[1:]:
        if y - cur[-1] <= 2:
            cur.append(y)
        else:
            runs.append(cur)
            cur = [y]
    runs.append(cur)
    centres = [np.mean(r) for r in runs]
    if pts:
        prev = pts[-1][1]
        cy = min(centres, key=lambda v: abs(v - prev))
        if abs(cy - prev) > 25:
            continue
    else:
        cy = max(centres)
    pts.append((c, cy))

pts = np.array(pts)
v = vgs(pts[:, 0])
i = ids(pts[:, 1])
# drop the legend box region (upper right) and points outside the curve's range
keep = ~((v > -0.15) & (i > 60))
v, i = v[keep], i[keep]
sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
header = (f"CE3512K2 I_DS against V_GS at V_DS = 2 V, digitized from CEL CDS-0018-05 Issue B, p4, at {DPI} dpi "
          f"(source SHA-256 {sha})\nVGS_V,IDS_mA")
np.savetxt(csv_out, np.c_[v, i], delimiter=",", header=header, fmt="%.4f")
if out:
    # the check by eye: the digitized points (red) and the card (blue) drawn on the rendered plot
    ov = Image.fromarray(sub).convert("RGB")
    dr = ImageDraw.Draw(ov)
    for vv, ii in zip(v[::6], i[::6]):
        x = left + (vv + 0.8) / 0.8 * (right - left)
        y = bottom - ii / 80 * (bottom - top)
        dr.ellipse([x - 4, y - 4, x + 4, y + 4], outline=(220, 0, 0), width=2)
    for vv in np.linspace(-0.79, 0, 60):
        ii = 59.5e-3 * 2 * (vv + 0.79) ** 2 * 1e3
        if ii <= 80:
            x = left + (vv + 0.8) / 0.8 * (right - left)
            y = bottom - ii / 80 * (bottom - top)
            dr.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(0, 80, 220))
    ov.save(out / "ce3512k2_idvgs_overlay.png")
for vv in (-0.7, -0.6, -0.55, -0.5, -0.45, -0.4, -0.3, -0.2, -0.1, 0.0):
    k = np.argmin(abs(v - vv))
    print(f"V_GS {vv:+.2f} V: I_DS {i[k]:6.2f} mA (digitized at {v[k]:+.3f} V)")

# local quadratic fits around the 10-mA point, several windows
k10 = np.argmin(abs(i - 10.0))
v10 = v[k10]
print(f"\n10 mA at V_GS = {v10:+.3f} V (digitized)")
for half in (0.06, 0.08, 0.10, 0.12, 0.15):
    m = abs(v - v10) <= half
    a2, a1, a0 = np.polyfit(v[m] - v10, i[m], 2)  # mA, mA/V, mA/V^2
    gm, gmp = a1, 2 * a2
    print(f"window +/-{half:.2f} V: I {a0:5.2f} mA, g_m {gm:5.1f} mS, g_m' {gmp:6.1f} mS/V, g_m'/g_m {gmp / gm:5.2f} /V")
# cubic over a wider window for a smoother estimate
m = abs(v - v10) <= 0.2
c3 = np.polyfit(v[m] - v10, i[m], 3)
print(f"cubic +/-0.20 V: g_m {c3[2]:5.1f} mS, g_m' {2 * c3[1]:6.1f} mS/V, g_m'/g_m {2 * c3[1] / c3[2]:5.2f} /V")

# the NJF card at V_DS = 2 V
beta, vto, lam = 59.5e-3, -0.79, 0.5
k = beta * (1 + lam * 2.0)
vov = np.sqrt(10e-3 / k)
print(f"\ncard: V_GS at 10 mA {vto + vov:+.3f} V, g_m {2 * k * vov * 1e3:.1f} mS, g_m' {2 * k * 1e3:.1f} mS/V, "
      f"g_m'/g_m {1 / vov:.2f} /V")
for vv in (-0.6, -0.4, -0.2, 0.0):
    print(f"card I_DS at {vv:+.1f} V: {k * max(vv - vto, 0) ** 2 * 1e3:.1f} mA")
