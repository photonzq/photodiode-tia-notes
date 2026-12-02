"""Bounding boxes of the pixels that differ between two PNGs."""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

x = np.asarray(Image.open(sys.argv[1]).convert("RGB"), dtype=int)
y = np.asarray(Image.open(sys.argv[2]).convert("RGB"), dtype=int)
d = np.abs(x - y).max(axis=2) > 0
H, W = d.shape
lab, n = ndimage.label(ndimage.binary_dilation(d, iterations=40))
print(f"{W}x{H}, {int(d.sum())} differing pixels in {n} regions")
for s in ndimage.find_objects(lab):
    y0, y1, x0, x1 = s[0].start, s[0].stop, s[1].start, s[1].stop
    print(f"  x {x0/W:.3f}-{x1/W:.3f}, y {y0/H:.3f}-{y1/H:.3f}")
