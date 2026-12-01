"""Crop label regions of the two discrete-composite schematics at full resolution for a visual collision check."""
import sys
from pathlib import Path
from PIL import Image

fig_dir = Path(sys.argv[1])
out = Path(sys.argv[2])
S = 1.95  # display-to-original scale of the earlier view

regions = {
    "fig21_discrete_composite.png": {
        "RD": (420, 330, 720, 420),
        "Rg_vs": (430, 800, 740, 885),
        "RS1": (570, 905, 730, 990),
        "CN": (910, 505, 1050, 585),
        "CS1": (960, 905, 1220, 990),
        "RB": (970, 470, 1200, 730),
    },
    "fig21b_discrete_dc.png": {
        "RBp": (600, 400, 730, 490),
        "CBp": (910, 400, 1070, 490),
        "vd": (90, 290, 340, 370),
        "RG2": (1150, 760, 1290, 840),
    },
}
for name, regs in regions.items():
    im = Image.open(fig_dir / name)
    for key, (x0, y0, x1, y1) in regs.items():
        box = tuple(int(round(v * S)) for v in (x0, y0, x1, y1))
        im.crop(box).save(out / f"crop_{name[:-4]}_{key}.png")
print("done")
