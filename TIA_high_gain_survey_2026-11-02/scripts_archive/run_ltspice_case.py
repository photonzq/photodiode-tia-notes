"""Run one case of the SPICE look-up table (Appendix A.11) in LTspice without its window, and post-process it.

A self-contained example that needs only Python 3 and NumPy. It runs the four LTspice netlists of one case folder of
spice/lut/ in LTspice's batch mode, reads LTspice's ASCII raw files, and computes what Table A.11 reports: the
-3 dB bandwidth and the peaking of the transimpedance, the crossover, phase margin and gain margin of the loop gain,
and the excess noise Delta N of Eq. (16). The arithmetic is that of hg_spice_lut.py, hg_spice.py and hg_ltspice.py,
copied here so that the example stands alone. Where data/results/spice_lut.json holds the case, the stored values
are printed beside the new ones. spice/lut/README.md explains every step.

The four netlists of a case are one circuit; they differ only in which AC source is on and in the analysis:
  zt.net      .ac, the photocurrent source Iph at 1 A: V(oa) is the transimpedance Z_T in ohms;
  loop_v.net  .ac, the injection voltage source Vinj at 1 V, in series between the output oa and the feedback node fb;
  loop_i.net  .ac, the injection current source Iinj at 1 A into fb;
  noise.net   .noise V(oa) Iph: I(inoise) is the input-referred noise density in A/rtHz.

Usage:
  python run_ltspice_case.py <case folder> [--band B] [--ltspice PATH] [--no-run]

  <case folder>   a folder of spice/lut/ that holds the four .net files, e.g. spice/lut/100M_1000pF_IF3601-composite
  --band B        the band in Hz over which Delta N is integrated; by default the case's band in spice_lut.json
  --ltspice PATH  LTspice.exe; by default the LTSPICE environment variable, else
                  %LOCALAPPDATA%\\Programs\\ADI\\LTspice\\LTspice.exe, the per-user install location on Windows
  --no-run        post-process the raw files already in the folder instead of running LTspice
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

K_B = 1.380649e-23          # J/K
T_REF = 298.15              # K: the netlists run at .temp 25
FOUR_KT = 4.0 * K_B * T_REF
NETLISTS = ("zt", "loop_v", "loop_i", "noise")
TRAPZ = getattr(np, "trapezoid", None) or np.trapz   # NumPy 2 renamed trapz


# ------------------------------------------------------------------ running LTspice
def ltspice_exe(arg: str | None) -> Path:
    if arg:
        return Path(arg)
    if os.environ.get("LTSPICE"):
        return Path(os.environ["LTSPICE"])
    local = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    return local / "Programs" / "ADI" / "LTspice" / "LTspice.exe"


def read_text(path: Path) -> str:
    """LTspice's text output: 8-bit in LTspice 26, UTF-16 (little-endian) in some earlier versions."""
    b = path.read_bytes()
    return b.decode("utf-16-le", errors="replace") if b[1:2] == b"\x00" else b.decode("latin-1")


def run_netlist(exe: Path, net: Path, attempts: int = 4, timeout: float = 600.0) -> tuple[str, float]:
    """LTspice.exe -b -ascii <name>.net, in the netlist's folder. -b runs the netlist in batch mode, without a window,
    and returns when the run has finished; -ascii writes the results, <name>.raw, as text. The log goes to
    <name>.log. In a folder that a cloud client synchronizes, LTspice now and then cannot open a netlist written a
    moment before and writes no raw file; the run is then repeated after 2 s."""
    raw = net.with_suffix(".raw")
    log = net.with_suffix(".log")
    t0 = time.perf_counter()
    for attempt in range(attempts):
        if raw.exists():
            raw.unlink()
        subprocess.run([str(exe), "-b", "-ascii", net.name], cwd=net.parent, timeout=timeout,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if raw.exists():
            break
        time.sleep(2.0)
    else:
        tail = read_text(log)[-600:] if log.exists() else "(no log)"
        raise RuntimeError(f"LTspice wrote no raw file for {net} after {attempts} attempts:\n{tail}")
    return (read_text(log) if log.exists() else ""), time.perf_counter() - t0


# ------------------------------------------------------------------ reading the raw file
def read_raw(path: Path) -> dict:
    """An ASCII raw file: the header names the variables, one per line after 'Variables:'; after 'Values:' each point
    starts with its index, followed by the values of all variables, the first (frequency) on the index's line. In an
    AC analysis every value is a pair 're,im'. Returns the names and a (points x variables) array."""
    text = read_text(path)
    head, _, body = text.partition("Values:")
    names, flags, in_vars = [], "", False
    for line in head.splitlines():
        if line.startswith("Flags:"):
            flags = line
        elif line.startswith("Variables:"):
            in_vars = True
        elif in_vars and line.strip():
            names.append(line.split()[1])
    is_complex = "complex" in flags
    tokens = body.split()
    nv, rows, row, i = len(names), [], [], 0
    while i < len(tokens):
        if not row:                       # the point's index precedes its first value
            i += 1
        tok = tokens[i]
        if is_complex:
            re_, im_ = tok.split(",")
            row.append(complex(float(re_), float(im_)))
        else:
            row.append(float(tok))
        i += 1
        if len(row) == nv:
            rows.append(row)
            row = []
    return {"names": names, "data": np.array(rows), "flags": flags}


def col(raw: dict, name: str) -> np.ndarray:
    """A variable by name, case-insensitive. A .noise analysis names the input-referred noise I(inoise) when the input
    source is a current source and V(inoise) when it is a voltage source."""
    names = [n.lower() for n in raw["names"]]
    key = name.lower()
    if key not in names and key in ("v(inoise)", "i(inoise)"):
        key = "i(inoise)" if key == "v(inoise)" else "v(inoise)"
    return raw["data"][:, names.index(key)]


# ------------------------------------------------------------------ post-processing
def f3_peak(f: np.ndarray, z: np.ndarray) -> tuple[float, float]:
    """-3 dB frequency and peaking of |Z_T|, referred to its value at the first frequency (1 Hz). The -3 dB point is
    interpolated linearly in log f between the two points around it."""
    mag = np.abs(z)
    ref = mag[0]
    below = np.nonzero(mag < ref / math.sqrt(2.0))[0]
    f3 = float("nan")
    if below.size:
        i = below[0]
        x = np.interp(ref / math.sqrt(2.0), [mag[i], mag[i - 1]], [math.log10(f[i]), math.log10(f[i - 1])])
        f3 = float(10 ** x)
    return f3, float(20 * math.log10(mag.max() / ref))


def loop_gain(v_oa: np.ndarray, v_fb: np.ndarray, i_vinj: np.ndarray) -> np.ndarray:
    """Middlebrook's double injection. With the voltage source on, T_v = -V(oa)/V(fb); with the current source on,
    I = I(Vinj), the share of the injected current that flows through Vinj towards the output, and T_i = I/(1 - I).
    T = (T_v T_i - 1)/(T_v + T_i + 2), evaluated in the form multiplied through by (1 - I), which stays finite where
    an ideal output stage takes the whole injected current (I = 1)."""
    tv = -v_oa / v_fb
    return (tv * i_vinj - 1 + i_vinj) / (tv - tv * i_vinj + 2 - i_vinj)


def loop_metrics(f: np.ndarray, t: np.ndarray) -> dict:
    """Crossover where |T| first falls through 1 (interpolated in log |T| against log f), the phase margin as
    180 deg + arg T there, taken as the principal value at the crossover itself rather than unwrapped from 1 Hz, and
    the gain margin -20 log10 |T| where T next crosses the negative real axis."""
    mag = np.abs(t)
    above = mag >= 1
    idx = np.where(above[:-1] & ~above[1:])[0]
    res = {"f_c_Hz": None, "pm_deg": None, "gm_dB": None}
    if len(idx):
        i = idx[0]
        x = np.log(mag[i]) / (np.log(mag[i]) - np.log(mag[i + 1]))
        res["f_c_Hz"] = float(f[i] * (f[i + 1] / f[i]) ** x)
        tc = t[i] + (t[i + 1] - t[i]) * x
        res["pm_deg"] = float((180 + np.degrees(np.angle(tc)) + 180) % 360 - 180)
        for k in range(i, len(t) - 1):
            if t[k].real < 0 and t[k + 1].real < 0 and np.sign(t[k].imag) != np.sign(t[k + 1].imag):
                y = t[k].imag / (t[k].imag - t[k + 1].imag)
                res["gm_dB"] = float(-20 * np.log10(abs(t[k] + (t[k + 1] - t[k]) * y)))
                break
    return res


def band_integral(f: np.ndarray, s: np.ndarray, lo: float, hi: float) -> float:
    """Integral of s over exactly [lo, hi] by the trapezoid rule on the simulated points, the end values interpolated
    in log f."""
    inside = (f > lo) & (f < hi)
    ends = np.interp(np.log10([lo, hi]), np.log10(f), s)
    return float(TRAPZ(np.concatenate([[ends[0]], s[inside], [ends[1]]]), np.concatenate([[lo], f[inside], [hi]])))


def excess_noise_db(f: np.ndarray, i_n: np.ndarray, r_f: float, b: float) -> float:
    """Delta N of Eq. (16): the input-referred noise power over [1 Hz, B] against that of R_F alone, 4 k T / R_F."""
    return 10 * math.log10(band_integral(f, i_n ** 2, 1.0, b) / (FOUR_KT / r_f * (b - 1.0)))


# ------------------------------------------------------------------ the case
SCALE = (("meg", 1e6), ("t", 1e12), ("g", 1e9), ("k", 1e3), ("m", 1e-3), ("u", 1e-6), ("n", 1e-9), ("p", 1e-12),
         ("f", 1e-15))


def spice_number(s: str) -> float:
    m = re.match(r"^([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)([a-zA-Z]*)$", s)
    if not m:
        raise ValueError(f"not a SPICE number: {s}")
    suffix = m.group(2).lower()
    scale = next((v for k, v in SCALE if suffix.startswith(k)), 1.0)
    return float(m.group(1)) * scale


def feedback_resistance(net: Path) -> float:
    for line in read_text(net).splitlines():
        parts = line.split()
        if parts and parts[0].upper() == "RF":
            return spice_number(parts[3])
    raise ValueError(f"no RF line in {net}")


def stored_entry(case_dir: Path) -> dict | None:
    """The case's entry in data/results/spice_lut.json, three folders above the case folder, as a recommended design
    or as one of the alternatives that SPICE ran."""
    path = case_dir.resolve().parents[2] / "data" / "results" / "spice_lut.json"
    if not path.exists():
        return None
    cases = json.loads(path.read_text(encoding="utf-8"))["cases"]
    for k in (cases.values() if isinstance(cases, dict) else cases):
        for e in [k] + k.get("alternatives", []):
            if e["case"] == case_dir.name:
                return e
    return None


def fmt(x: float | None, spec: str) -> str:
    return "–" if x is None or (isinstance(x, float) and not math.isfinite(x)) else format(x, spec)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("case", type=Path)
    ap.add_argument("--band", type=float, default=None)
    ap.add_argument("--ltspice", default=None)
    ap.add_argument("--no-run", action="store_true")
    a = ap.parse_args()
    case = a.case
    stored = stored_entry(case)
    band = a.band or (stored or {}).get("band_Hz")
    r_f = feedback_resistance(case / "zt.net")
    print(f"Case {case.name}: R_F = {r_f:g} ohm, band B = {fmt(band, 'g')} Hz"
          + (" (from spice_lut.json)" if band and not a.band else ""))

    if not a.no_run:
        exe = ltspice_exe(a.ltspice)
        if not exe.exists():
            sys.exit(f"LTspice not found at {exe}; give --ltspice or set LTSPICE")
        for name in NETLISTS:
            log, dt = run_netlist(exe, case / f"{name}.net")
            errors = [ln.strip() for ln in log.splitlines() if "error" in ln.lower()]
            version = log.splitlines()[0].strip() if log else "?"
            print(f"  ran {name}.net in {dt:.1f} s ({version}); "
                  + ("errors: " + " | ".join(errors) if errors else "no errors in the log"))

    zt, lv, li, nz = (read_raw(case / f"{n}.raw") for n in NETLISTS)
    f = zt["data"][:, 0].real
    f3, peak = f3_peak(f, col(zt, "V(oa)"))
    t = loop_gain(col(lv, "V(oa)"), col(lv, "V(fb)"), col(li, "I(Vinj)"))
    lp = loop_metrics(lv["data"][:, 0].real, t)
    fn = nz["data"][:, 0].real
    dn = excess_noise_db(fn, np.abs(col(nz, "I(inoise)")), r_f, band) if band else None

    op_path = case / "zt.op.raw"
    if op_path.exists():                 # the DC operating point that LTspice solved before the AC analysis
        op = read_raw(op_path)
        show = [n for n in op["names"] if n.lower() in ("v(inm)", "v(oa)", "v(x)", "v(d)", "id(j1)", "ig(j1)")]
        print("  operating point (zt.op.raw): " + ", ".join(f"{n} = {col(op, n)[0]:.4g}" for n in show))

    s = (stored or {}).get("spice") or {}
    rows = [("f_-3dB of the transimpedance (Hz)", f3, s.get("f3_Hz"), ".6g"),
            ("peaking (dB)", peak, s.get("peak_dB"), ".3f"),
            ("loop-gain crossover (Hz)", lp["f_c_Hz"], s.get("f_c_Hz"), ".6g"),
            ("phase margin (deg)", lp["pm_deg"], s.get("pm_deg"), ".2f"),
            ("gain margin (dB)", lp["gm_dB"], s.get("gm_dB"), ".2f"),
            ("Delta N over [1 Hz, B] (dB)", dn, s.get("dN_dB"), ".3f")]
    print(f"  {'quantity':38s} {'this run':>14s} {'stored':>14s} {'difference':>12s}")
    for label, new, old, spec in rows:
        diff = (new - old) if (new is not None and old is not None) else None
        print(f"  {label:38s} {fmt(new, spec):>14s} {fmt(old, spec):>14s} {fmt(diff, '.2e'):>12s}")


if __name__ == "__main__":
    main()
