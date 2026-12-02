"""Downscale or crop 600-dpi schematic PNGs for viewing (one-off).

usage: view_png.py OUTDIR SRC.png [x0 y0 x1 y1 [scale]]
  without a box: writes OUTDIR/<stem>_view.png scaled to 1500 px wide
  with a box (fractions 0-1 of width/height): writes OUTDIR/<stem>_crop_<n>.png at scale
"""
import sys
from pathlib import Path

from PIL import Image

out = Path(sys.argv[1])
src = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
im = Image.open(src).convert("RGB")
W, H = im.size
if len(sys.argv) <= 3:
    w = 1500
    im.resize((w, round(H * w / W)), Image.LANCZOS).save(out / f"{src.stem}_view.png")
    print(src.stem, W, H)
else:
    x0, y0, x1, y1 = (float(v) for v in sys.argv[3:7])
    sc = float(sys.argv[7]) if len(sys.argv) > 7 else 0.5
    box = (round(x0 * W), round(y0 * H), round(x1 * W), round(y1 * H))
    c = im.crop(box)
    c = c.resize((round(c.width * sc), round(c.height * sc)), Image.LANCZOS)
    k = 0
    while (out / f"{src.stem}_crop_{k}.png").exists():
        k += 1
    c.save(out / f"{src.stem}_crop_{k}.png")
    print(out / f"{src.stem}_crop_{k}.png", c.size)
