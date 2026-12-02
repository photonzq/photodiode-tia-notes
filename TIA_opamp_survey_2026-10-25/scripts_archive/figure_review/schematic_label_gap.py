"""Measure, in drawing units, where side labels' ink sits relative to the resistor axis
(one-off check of schematic_style's LABEL_GAP and LABEL_ORIGIN correction).

Draws four isolated resistors: two vertical (label left, label right) and two horizontal
(label top, label bottom), plus terminals labelled left and right, then measures the ink.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import schematic_style as ss  # noqa: E402

out = Path(sys.argv[1])
ss.configure()


def measure(build, name):
    s = ss.Sheet()
    build(s)
    s.wire((-6, 3.0), (6, 3.0))          # reference line, 12 units, defines the scale
    s.save(out / name)
    im = np.asarray(Image.open(out / f"{name}.png").convert("L")) < 128
    rows = im.sum(axis=1)
    r = int(np.argmax(rows))
    cols = np.nonzero(im[r])[0]
    x0, x1 = cols.min(), cols.max()
    ppu = (x1 - x0) / 12.0
    return im, r, x0, ppu


def report_x(im, r, x0, ppu, label):
    band = im[r + 20:, :]
    cols = np.nonzero(band.any(axis=0))[0]
    cl = np.split(cols, np.nonzero(np.diff(cols) > 3)[0] + 1)
    print(label, ", ".join(f"{(c.min() - x0) / ppu - 6:+.3f}..{(c.max() - x0) / ppu - 6:+.3f}"
                           for c in cl))


def report_y(im, r, ppu, label):
    band = im[r + 20:, :]
    rws = np.nonzero(band.any(axis=1))[0]
    cl = np.split(rws, np.nonzero(np.diff(rws) > 3)[0] + 1)
    # y measured downward from the reference line at y = 3.0
    print(label, ", ".join(f"{3.0 - (c.min() + r + 20) / ppu * 1 + r / ppu:+.3f}"
                           f"..{3.0 - (c.max() + r + 20) / ppu + r / ppu:+.3f}" for c in cl))


# vertical resistor at x = 0 with its label on the left; another at x = 0 labelled right
im, r, x0, ppu = measure(lambda s: s.res((0, 0), (0, -1.6), "$R_{S1}$  49.9 Ω", side="left"),
                         "gap_left")
report_x(im, r, x0, ppu, "left label  (zig-zag about 0):")
im, r, x0, ppu = measure(lambda s: s.res((0, 0), (0, -1.6), "$R_{S1}$  49.9 Ω", side="right"),
                         "gap_right")
report_x(im, r, x0, ppu, "right label (zig-zag about 0):")
# horizontal resistor on y = 0 with its label on top, then on the bottom
im, r, x0, ppu = measure(lambda s: s.res((-0.8, 0), (0.8, 0), "$R_F$  2 kΩ", side="top"), "gap_top")
report_y(im, r, ppu, "top label rows (y, units; zig-zag about 0):")
im, r, x0, ppu = measure(lambda s: s.res((-0.8, 0), (0.8, 0), "$R_F$  2 kΩ", side="bottom"),
                         "gap_bottom")
report_y(im, r, ppu, "bottom label rows (y, units; zig-zag about 0):")
# terminals labelled left and right at x = 0
im, r, x0, ppu = measure(lambda s: s.terminal((0, 0), "$V_{\\mathrm{REF}}$", side="left"), "term_left")
report_x(im, r, x0, ppu, "terminal, left label (circle about 0, r = 0.09):")
im, r, x0, ppu = measure(lambda s: s.terminal((0, 0), "$V_{\\mathrm{REF}}$", side="right"), "term_right")
report_x(im, r, x0, ppu, "terminal, right label (circle about 0, r = 0.09):")
