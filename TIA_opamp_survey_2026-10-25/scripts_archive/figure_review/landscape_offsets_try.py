"""Try label offsets for the landscape figure without editing make_figures.py.

usage: landscape_try.py SCRIPTS_DIR RESULTS_DIR OUT_DIR TAG 'JSON offsets' ['JSON ha']
  JSON offsets: {"OPA856": [-40, -32, true], ...}  (true = draw a leader)
  JSON ha:      {"LMH6629 (COMP LO)": "center", ...}
Renders OUT_DIR/fig04_TAG.png with the collision report, and a crop of the cluster.
"""
import json
import subprocess
import sys
from pathlib import Path

import geom_check as gc  # reads argv[1:4] and patches export

mf = gc.mf
tag = sys.argv[4]
for k, v in (json.loads(sys.argv[5]) if len(sys.argv) > 5 else {}).items():
    mf.LANDSCAPE_OFFSETS[k] = tuple(v)
for k, v in (json.loads(sys.argv[6]) if len(sys.argv) > 6 else {}).items():
    mf.LANDSCAPE_HA[k] = v
mf.configure_plot_style()
out = Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
mf.fig_landscape(out / f"fig04_{tag}")
here = Path(__file__).resolve().parent.parent
subprocess.run([sys.executable, str(here / "view_png.py"), str(out), str(out / f"fig04_{tag}.png"),
                "0.10", "0.53", "0.95", "0.97", "0.5"], check=True)
