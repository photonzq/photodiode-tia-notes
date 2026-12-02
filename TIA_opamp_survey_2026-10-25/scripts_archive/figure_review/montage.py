"""Tile full-resolution crops of several PNGs into one image (one-off viewing aid).

usage: montage.py OUT.png SCALE SPEC...   with SPEC = path:x0,y0,x1,y1 (fractions of the image)
Crops are scaled by SCALE and stacked in a column, each with a thin separator line.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

out = Path(sys.argv[1])
sc = float(sys.argv[2])
tiles = []
for spec in sys.argv[3:]:
    path, box = spec.rsplit(":", 1)
    x0, y0, x1, y1 = (float(v) for v in box.split(","))
    im = Image.open(path).convert("RGB")
    W, H = im.size
    c = im.crop((round(x0 * W), round(y0 * H), round(x1 * W), round(y1 * H)))
    c = c.resize((max(1, round(c.width * sc)), max(1, round(c.height * sc))), Image.LANCZOS)
    tiles.append(c)
w = max(t.width for t in tiles)
h = sum(t.height for t in tiles) + 6 * (len(tiles) - 1)
m = Image.new("RGB", (w, h), "white")
y = 0
d = ImageDraw.Draw(m)
for t in tiles:
    m.paste(t, (0, y))
    y += t.height
    if y < h:
        d.rectangle([0, y + 2, w, y + 3], fill=(255, 0, 255))
    y += 6
m.save(out)
print(out, m.size)
