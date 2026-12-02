"""Count proposed OLD strings in the note and list related mentions (one-off)."""
import re
import sys
from pathlib import Path

note = Path(sys.argv[1]).read_text(encoding="utf-8")

OLD = [
    "It understates the gain margin by 18.5 dB (23.7 against 42.2 dB) and crosses 0 dB again at 10.6 GHz, where the loop does not.",
    "207 MHz, 57.3°, 23.7 dB; false second crossing at 10.6 GHz",
    "786 MHz, 46.3°, 9.7 dB; false second crossing at 13.7 GHz",
    "with the digitized datasheet curve, drawn to the end of that curve at 9.7 GHz.",
    r"one circle per scan point, against Eq. (47) with $\lvert A_-(f_{180})\rvert$ = 5.3. Up to",
    "Peaking is drawn only where the loop is stable (gain margin ≥ 0 dB); its rise above 0.42 pF is the 3-GHz resonance as the gain margin approaches 0 dB.",
    "with the designs of Table A8.11 marked; along each curve",
    "A thin line joins the two for each amplifier. The shaded band in (b) lies below the 150-MHz requirement.",
    "OPA657 (17.2 dB) is drawn at the top edge.",
    "The shaded band in (a) lies below 150 MHz.",
    "Below their bandwidths the TIAs' values do not depend on the tone.",
]
for s in OLD:
    print(f"{note.count(s)}  {s[:90]}")

print("\n--- related mentions")
for pat in ["10.6 GHz", "13.7 GHz", "10.4 GHz", "13.4 GHz", "second crossing", "central to high",
            "present design", "bottom right", "OPA846 (45", "drawn throughout", "where the loop is stable",
            "10–14 GHz", "COMP HI"]:
    hits = [m.start() for m in re.finditer(re.escape(pat), note)]
    print(f"\n[{pat}] {len(hits)} hit(s)")
    for h in hits[:12]:
        line_no = note.count("\n", 0, h) + 1
        a = max(0, h - 110)
        print(f"  L{line_no}: ...{note[a:h + 110]!r}...")
