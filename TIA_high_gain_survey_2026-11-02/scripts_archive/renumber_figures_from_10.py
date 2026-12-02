"""Renumber the high-gain note's Figures 10-23 to 11-24 for the new Figure 10 (the bootstrapped photodiode).

Dry run by default: prints every change with its context.  With --apply it writes the files.  Applied once,
before the new Section 3.5 text with Figure 10 was inserted; the docstrings of hg_schematics.py (Figures 12-16
to 13-17, and the new Figure 10 in its list) were renumbered in the same pass.  A record: the files have
changed since, so it does not apply to them again.
Only the note's own figures, spelled "Figure"/"Figures", are touched in parts/; "Fig." references are other
documents' figures and stay.  The schematics lists get the new Figure 10 explicitly.  Historical rows of
scripts_archive/README.md (what past edit scripts did) are left as they are.
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOTE = ROOT / "TIA_high_gain_survey_2026-11-02"
APPLY = "--apply" in sys.argv

GENERIC = [NOTE / "parts" / f for f in ("04_maps.md", "05_amplifiers.md", "07_beyond.md", "09_checks.md",
                                        "12_appendix_b_e.md")]
SCHEM_OLD = "Figures 1, 4, 6–9 and 12–16"
SCHEM_NEW = "Figures 1, 4, 6–10 and 13–17"
PAT = re.compile(r"(Figures?\s+)(\d+(?:\s*(?:–|-|,|and|to)\s*\d+)*)")

EXACT = {
    NOTE / "scripts_archive" / "README.md": [
        ("| `hg_figures.py` | Figures 2, 3, 5, 10 and 11 (PNG", "| `hg_figures.py` | Figures 2, 3, 5, 11 and 12 (PNG"),
        ("| `hg_schematics.py` | The schematics, Figures 1, 4, 6–9 and 12–16, written as `figures/schem_*`: the circuit "
         "with its noise sources, the feedback resistor as an RC line, the driven conductors and the guarded split "
         "resistor, equalization, the T-network, the discrete-JFET composite",
         "| `hg_schematics.py` | The schematics, Figures 1, 4, 6–10 and 13–17, written as `figures/schem_*`: the circuit "
         "with its noise sources, the feedback resistor as an RC line, the driven conductors and the guarded split "
         "resistor, equalization, the T-network, the bootstrapped photodiode, the discrete-JFET composite"),
        ("| `hg_spice_figures.py` | Figures 17–23 (PNG", "| `hg_spice_figures.py` | Figures 18–24 (PNG"),
    ],
    NOTE / "scripts_archive" / "hg_spice_figures.py": [
        ('"""Figures 17-23 of the high-gain TIA note', '"""Figures 18-24 of the high-gain TIA note'),
    ],
    NOTE / "scripts_archive" / "hg_figures.py": [
        ("    Fig. 10  dominant noise term over R_F and frequency (two photodiodes)\n"
         "    Fig. 11  input-referred noise spectra at the five gain decades\n",
         "    Fig. 11  dominant noise term over R_F and frequency (two photodiodes)\n"
         "    Fig. 12  input-referred noise spectra at the five gain decades\n"),
    ],
    ROOT / "README.md": [
        ("| `figures/` | Figures 1–23 and A.1–A.3 as PNG and PDF; Appendix E of the note maps",
         "| `figures/` | Figures 1–24 and A.1–A.3 as PNG and PDF; Appendix E of the note maps"),
    ],
}


def bump(m: re.Match) -> str:
    nums = re.sub(r"\d+", lambda d: str(int(d.group()) + 1) if int(d.group()) >= 10 else d.group(), m.group(2))
    return m.group(1) + nums


def show(path: Path, text: str, start: int, old: str, new: str) -> None:
    ln = text.count("\n", 0, start) + 1
    ctx = text[max(0, start - 50):start].replace("\n", " ")
    print(f"  {path.name}:{ln}: ...{ctx}[{old}] -> [{new}]")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:12]


total = 0
for path in GENERIC:
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    print(f"{path.name} (sha {sha(raw)}, CRLF {'\r\n' in text})")
    n_s = text.count(SCHEM_OLD)
    text = text.replace(SCHEM_OLD, "\x00SCHEM\x00")
    out, last = [], 0
    for m in PAT.finditer(text):
        new = bump(m)
        if new != m.group(0):
            show(path, text, m.start(), m.group(0), new)
            total += 1
        out.append(text[last:m.start()])
        out.append(new)
        last = m.end()
    out.append(text[last:])
    text2 = "".join(out).replace("\x00SCHEM\x00", SCHEM_NEW)
    if n_s:
        print(f"  {path.name}: [{SCHEM_OLD}] -> [{SCHEM_NEW}] x{n_s}")
        total += n_s
    if APPLY and text2 != text.replace("\x00SCHEM\x00", SCHEM_OLD):
        path.write_bytes(text2.encode("utf-8"))

for path, pairs in EXACT.items():
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    crlf = "\r\n" in text
    print(f"{path.name} (sha {sha(raw)}, CRLF {crlf})")
    for old, new in pairs:
        if crlf:
            old, new = old.replace("\n", "\r\n"), new.replace("\n", "\r\n")
        k = text.count(old)
        print(f"  exact x{k}: [{old[:70]}...]")
        if k != 1:
            sys.exit(f"STOP: expected exactly one occurrence in {path}")
        text = text.replace(old, new)
        total += 1
    if APPLY:
        path.write_bytes(text.encode("utf-8"))

print(f"\n{total} changes; {'APPLIED' if APPLY else 'dry run'}")
