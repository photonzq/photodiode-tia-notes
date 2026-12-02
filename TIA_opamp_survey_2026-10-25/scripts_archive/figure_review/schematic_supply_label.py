"""One-off: measure where supply() labels land relative to the bar."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import schematic_style as ss
out = Path(sys.argv[1]); ss.configure()
for lab in ("+15 V", "+5 V"):
    s = ss.Sheet()
    s.wire((-6, 3.0), (6, 3.0))
    s.wire((0, 0), (0, 1.0))
    s.supply((0, 1.0), lab, side="right")
    stem = out / ("sup_" + lab.replace("+", "p").replace(" ", ""))
    s.save(stem)
    im = np.asarray(Image.open(stem.with_suffix(".png")).convert("L")) < 128
    r = int(np.argmax(im.sum(axis=1))); cols = np.nonzero(im[r])[0]; x0 = cols.min(); ppu = (cols.max() - x0) / 12
    band = im[r + 20:, :]
    c = np.nonzero(band.any(axis=0))[0]
    cl = np.split(c, np.nonzero(np.diff(c) > 3)[0] + 1)
    print(lab, ", ".join(f"{(k.min()-x0)/ppu-6:+.3f}..{(k.max()-x0)/ppu-6:+.3f}" for k in cl))
