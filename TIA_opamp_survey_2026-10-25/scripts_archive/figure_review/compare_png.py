"""Pixel comparison of two PNG renders (one-off): size, number of differing pixels, bounding box."""
import sys
import numpy as np
from PIL import Image

a = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
b = np.asarray(Image.open(sys.argv[2]).convert("RGB")).astype(int)
print("sizes", a.shape, b.shape)
if a.shape != b.shape:
    sys.exit()
d = np.abs(a - b).sum(axis=2) > 30
n = int(d.sum())
print("differing pixels:", n, "of", d.size)
if n:
    ys, xs = np.nonzero(d)
    H, W = d.shape
    print("bbox (fractions): x %.3f-%.3f, y %.3f-%.3f" % (xs.min() / W, xs.max() / W, ys.min() / H, ys.max() / H))
