"""where do two renders of the same figure differ?  Prints the bounding boxes (fractions of the image) of the
connected regions of differing pixels, found on a 20-px grid.

usage: diff_png.py A.png B.png
"""
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

a = np.asarray(Image.open(sys.argv[1]).convert("L"), dtype=np.int16)
b = np.asarray(Image.open(sys.argv[2]).convert("L"), dtype=np.int16)
if a.shape != b.shape:
    print("sizes differ:", a.shape, b.shape)
    sys.exit()
H, W = a.shape
d = np.abs(a - b) > 40
print(f"{d.sum()} differing pixels of {d.size}")
n = 20
g = d[: H // n * n, : W // n * n].reshape(H // n, n, W // n, n).any(axis=(1, 3))
lab, k = ndimage.label(ndimage.binary_dilation(g, iterations=2))
for i, sl in enumerate(ndimage.find_objects(lab), 1):
    y0, y1 = sl[0].start * n / H, sl[0].stop * n / H
    x0, x1 = sl[1].start * n / W, sl[1].stop * n / W
    print(f"region {i}: x {x0:.3f}-{x1:.3f}, y {y0:.3f}-{y1:.3f}")
