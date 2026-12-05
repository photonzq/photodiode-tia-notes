"""Benchmark 2: the reconstructed circuit's input noise density at the frequencies read from the manual's graphs,
as 'output noise over the nominal gain' (the graphs' quantity) and as input-referred density (read-only check).
The first version of this comparison; hg_benchmark_2.py --graphs replaces it and reads the points from
data/benchmark_2.json. (The high-bandwidth rows here divide by the full transimpedance, not by the input stage's.)

Usage: python benchmark_2_graph_compare.py <scripts_archive folder>
"""
import json
import math
import sys

import numpy as np

sys.path.insert(0, sys.argv[1])
import hg_benchmark_2 as b2  # noqa: E402

res = b2.load_results()
alpha = {(e["gain"], e["mode"]): e["alpha"] for e in res["settings"]}
GRAPH = {  # (G, mode): [(f, read value A/rtHz)]
    (1e5, "low_noise"): [(100, 1.39e-12), (300, 1.25e-12), (2000, 1.14e-12), (10000, 1.15e-12), (20000, 1.25e-12),
                         (50000, 1.44e-12), (90000, 1.70e-12)],
    (1e7, "low_noise"): [(5, 6.07e-14), (15, 4.77e-14), (100, 4.35e-14), (300, 4.31e-14), (700, 4.31e-14)],
    (1e9, "low_noise"): [(1.3, 5.9e-15), (2, 5.78e-15), (5, 5.36e-15), (7, 4.46e-15), (15, 3.13e-15)],
    (1e5, "high_bw"): [(50, 4.69e-11), (300, 4.33e-11), (5000, 4.33e-11), (20000, 3.91e-11), (60000, 3.6e-11)],
    (1e7, "high_bw"): [(20, 6.66e-13), (100, 6.15e-13), (1000, 6.15e-13), (5000, 5.67e-13), (10000, 5.62e-13),
                       (20000, 4.69e-13)],
    (1e9, "high_bw"): [(5, 4.3e-14), (50, 4.3e-14), (150, 3.58e-14), (200, 3.3e-14), (300, 2.95e-14)],
}
for (g, mode), pts in GRAPH.items():
    d = b2.front_end(g, mode, b2.SRC_100, alpha[(g, mode)])
    f = np.array([p[0] for p in pts], dtype=float)
    n = d.noise(f)
    zt = np.abs(d.zt(f))
    z0 = abs(d.zt(np.array([0.1]))[0])
    out_over_nominal = np.sqrt(n["total"]) * zt / g          # what a graph of output noise / nominal gain shows
    j = math.sqrt(b2.m.FOUR_KT / g)
    print(f"G {g:.0e} {mode}: alpha {alpha[(g, mode)]:.3f}, |Zt(0.1 Hz)|/G {z0 / g:.4f}, J(G) {j * 1e15:.2f} fA")
    for (ff, gv), oi, tot, post, en in zip(pts, out_over_nominal, np.sqrt(n["total"]), n["post"], n["e_n"]):
        print(f"   {ff:8g} Hz: graph {gv * 1e15:9.4g} fA | circuit out/nominal {oi * 1e15:9.4g} fA "
              f"({20 * math.log10(gv / oi):+5.1f} dB graph over circuit) | input-referred {tot * 1e15:9.4g} fA, "
              f"post share {post / tot ** 2:.2f}, e_n share {en / tot ** 2:.2f}")
