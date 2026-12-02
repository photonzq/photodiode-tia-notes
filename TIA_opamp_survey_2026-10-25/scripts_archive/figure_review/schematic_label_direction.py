"""One-off: does the element drawn before a label change where schemdraw puts the label?"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import schematic_style as ss
out = Path(sys.argv[1]); ss.configure()

def probe(prev, tag):
    s = ss.Sheet()
    s.wire((-6, 3.0), (6, 3.0))
    prev(s)
    s.text((0, 0), "X", ha="center", va="center")
    s.save(out / f"probe_{tag}")
    im = np.asarray(Image.open(out / f"probe_{tag}.png").convert("L")) < 128
    r = int(np.argmax(im.sum(axis=1))); cols = np.nonzero(im[r])[0]; x0 = cols.min(); ppu = (cols.max() - x0) / 12
    # the X: search the band 2.2..3.8 units below the reference line, x within -1..1
    y_ref = r
    band = im[int(y_ref + 2.2 * ppu):int(y_ref + 3.8 * ppu), int(x0 + 5 * ppu):int(x0 + 7 * ppu)]
    ys, xs = np.nonzero(band)
    cx = (xs.min() + xs.max()) / 2 / ppu - 1.0
    cy = 3.0 - ((ys.min() + ys.max()) / 2 / ppu + 2.2)
    print(f"{tag:28s} X centre at ({cx:+.3f}, {cy:+.3f}) units")

probe(lambda s: s.wire((3, -3), (4, -3)), "after horizontal wire")
probe(lambda s: s.wire((3, -3), (3, -2)), "after upward wire")
probe(lambda s: s.res((3, -3), (3, -1.5)), "after upward resistor")
probe(lambda s: s.res((3, -1.5), (3, -3)), "after downward resistor")
probe(lambda s: s.wire((4, -3), (3, -3)), "after leftward wire")
