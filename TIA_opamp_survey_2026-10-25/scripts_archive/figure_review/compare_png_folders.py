"""Compare two folders of PNGs pixel by pixel."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

a, b = Path(sys.argv[1]), Path(sys.argv[2])
for p in sorted(a.glob("*.png")):
    q = b / p.name
    if not q.exists():
        print(p.name, "missing in", b)
        continue
    x = np.asarray(Image.open(p).convert("RGB"), dtype=int)
    y = np.asarray(Image.open(q).convert("RGB"), dtype=int)
    if x.shape != y.shape:
        print(f"{p.name}: size {x.shape[1]}x{x.shape[0]} vs {y.shape[1]}x{y.shape[0]}")
        continue
    d = np.abs(x - y).max(axis=2)
    print(f"{p.name}: {x.shape[1]}x{x.shape[0]}, differing pixels {int((d > 0).sum())}, max diff {int(d.max())}")
