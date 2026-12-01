"""Add the lookup of the single stage to use at a given gain and bandwidth: Table A6.42, its paragraph in Section 6.11,
panels (c) and (d) of Figure 34 in the caption, and one clause each in the opening of Chapter 6, Section 9.4 and
Appendix E. The numbers come from benchmark_commercial.py (its printout and --tables).

Usage: python add_single_stage_lookup.py NOTE EXPECTED_HASH [--dry-run]

The note is written only if it has the given hash and every anchor occurs exactly once.
"""
import hashlib
import sys
from pathlib import Path

LOOKUP_PARA = r"""**Which single stage to use at a given gain and bandwidth.** The same designs, held to a required band, give a lookup table (Table A6.42, Figure 34(c)–(d)). For a feedback resistor from 200 Ω to 100 kΩ, a transimpedance of 100 V/A to 50 kV/A into 50 Ω, and a band of 10, 30, 100 or 300 MHz, it gives the quietest production amplifier whose robust single stage reaches the band on this note's 1-pF node, with its input noise averaged over the band and its dark dynamic range over the band. A part whose larger swing gives at least 1 dB more dynamic range is named beside it, and OPA955 follows in brackets where it would be at least 0.5 dB quieter. A dash marks a band that no single stage reaches at that gain; there only a voltage amplifier after a smaller $R_F$ gives both the gain and the band. Four rules come out of the table.
- **OPA858 is the quietest production part from 1 kΩ to 100 kΩ in every band up to 100 MHz**, apart from OPA818 at 5 kΩ and 10 MHz and OPA856 at 1 kΩ and 100 MHz. In a 10-MHz band the quietest part lies 0.3–1.5 dB above the Johnson noise of $R_F$; at 100 kΩ, for example, it has 0.457 against 0.406 pA/√Hz. Below 1 kΩ, OPA856 and LMH6629 are the quietest. A 300-MHz band is reached by a single stage only up to 5 kΩ among the resistors of the table, and there OPA855 is the quietest from 1 kΩ up.
- **The wider the band, the further the noise lies above the resistor's.** At 2 kΩ the quietest part is 0.8 dB above the Johnson noise in 10 MHz, 2.3 dB in 100 MHz and 4.1 dB in 300 MHz, because the voltage noise acting on the node capacitance grows with frequency (Eq. (19)).
- **For dynamic range, the swing decides.** From 2 kΩ up, OPA818, which swings 5.4 V into 100 Ω on ±6.5 V against the 1.45 V of the 5-V parts, gives 8.5–11.5 dB more dark dynamic range than OPA858 in bands of 10 and 30 MHz, for 0.1–2.4 dB more noise. At 100 MHz the margin of the best part with more swing shrinks to 1.2–5.7 dB. Below 2 kΩ, at 100 and 300 MHz, OPA856 is held by the 350 V/µs of its datasheet's table, and OPA855, LMH6629 or OPA843 give 4.5–15.0 dB more.
- **OPA955, once released, would be 0.6–3.6 dB quieter than the best production part** in the cells where it is given, most at 100 and 300 MHz from 5 kΩ up.

"""

TA642 = r"""*Table A6.42. Which single stage to use at a given gain and bandwidth, on the 1-pF node with 0.35 pF of board capacitance and 0.1 pF across $R_F$, driving a 50-Ω load through a 50-Ω back-termination. For each $R_F$, with the transimpedance into 50 Ω, $R_F/2$, in brackets, and each band required, the cell gives the quietest production amplifier whose robust single stage (the rule of Table A6.41) reaches that band: its input-referred noise in the dark averaged over 10 kHz to the band, in pA/√Hz, and its dark dynamic range over the band, in dB (Eq. (50), with the ceiling of Eq. (26) into 100 Ω at a tone of two thirds of the band). A second part follows where its larger swing gives at least 1 dB more dynamic range, and OPA955, which is preproduction, in brackets where it would be at least 0.5 dB quieter. A dash: no single stage reaches the band at that gain, so a voltage amplifier after a smaller $R_F$ is needed. For reference, the Johnson noise of $R_F$ and the widest single stage, with the widest production part in brackets where OPA955 is wider. `scripts_archive/benchmark_commercial.py`. Amplifiers: the ten carried forward (rows: feedback resistors).*

| $R_F$ (transimpedance into 50 Ω) | Johnson noise of $R_F$ (pA/√Hz) | Widest single stage (MHz) | Band 10 MHz: part: noise (pA/√Hz); dynamic range (dB) | Band 30 MHz | Band 100 MHz | Band 300 MHz |
|---|---|---|---|---|---|---|
ROWS_PLACEHOLDER
"""

EDITS = [  # (what, old, new); old must occur exactly once
    ("Section 6.11: the lookup paragraph",
     "**What the comparison shows.** Built for the same gain,",
     LOOKUP_PARA + "**What the comparison shows.** Built for the same gain,"),
    ("Chapter 6 opening",
     "Section 6.11 closes the chapter by setting single-stage designs against the commercial current amplifiers of "
     "Section 2.7, at the same gain.",
     "Section 6.11 closes the chapter by setting single-stage designs against the commercial current amplifiers of "
     "Section 2.7, at the same gain, and turns them into a lookup of the single stage to use for a given gain and band."),
    ("Section 9.4: pointer to the lookup",
     "after an $R_F$ of at most 6.1, 11.1 and 19.7 kΩ, which can only add noise.",
     "after an $R_F$ of at most 6.1, 11.1 and 19.7 kΩ, which can only add noise. Table A6.42 turns the same designs into a "
     "lookup of the single stage to use for a given gain and band."),
    ("Appendix E: results file",
     "the single-stage designs at every matched feedback resistor, the bandwidth a single stage reaches against the gain, "
     "and each comparison, from",
     "the single-stage designs at every matched feedback resistor, the bandwidth a single stage reaches against the gain, "
     "each comparison, and the lookup of Table A6.42, from"),
    ("Table A6.42",
     "\n### A7. Tables of Chapter 7: Composite front ends",
     "\nTABLE_PLACEHOLDER\n### A7. Tables of Chapter 7: Composite front ends"),
]

CAPTION_START = "*Figure 34. "
CAPTION = r"""*Figure 34. Single-stage TIAs at each gain, against the commercial current amplifiers of Section 2.7 (a, b) and as a lookup for a required band (c, d). Equal gain into a 50-Ω load takes $R_F$ = 2 × the transimpedance, with a 50-Ω back-termination; 1-pF node with 0.35 pF of board capacitance and 0.1 pF across $R_F$; the ten amplifiers carried forward, each in its robust design of Section 6.10, with capacitance added at the input only where needed. (a) −3 dB bandwidth: the widest single stage at each gain (solid), the pole of $R_F$ with 0.1 pF (dashed) and each instrument setting (open markers). (b) Input-referred noise in the dark, averaged over the band that each instrument and the design compared with it both cover (Section 6.11): the instrument (open markers; for the variable-gain amplifier a bar from white noise at its 1-MHz density to its integrated figure), the design compared (filled markers of the same shape) and the Johnson noise of the matched $R_F$ (dotted). Squares: fixed-gain amplifiers; circles and triangles: the variable-gain amplifier's low-noise and high-speed modes, drawn slightly apart where both share a gain. (c) The lowest input noise of a production single stage for a band of 10, 30, 100 and 300 MHz, averaged over the band, with the Johnson noise of $R_F$ (dotted). (d) The largest dark dynamic range of a production single stage for the same bands: that of the quietest part, or that of the part with more swing named beside it in Table A6.42. Values in Tables A6.40–A6.42.*"""


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    path, expected, dry = Path(sys.argv[1]), sys.argv[2], "--dry-run" in sys.argv
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != expected:
        sys.exit(f"{path.name} has hash {digest}, not {expected}; nothing written")
    text = raw.decode("utf-8")
    ok = True
    for what, old, new in EDITS:
        n = text.count(old)
        print(f"{'ok ' if n == 1 else 'BAD'} {what}: {n}")
        ok &= n == 1
        if n == 1:
            text = text.replace(old, new)
    text = text.replace("\nTABLE_PLACEHOLDER\n", "\n" + TA642.replace("ROWS_PLACEHOLDER\n", ROWS) + "\n")
    i = text.find(CAPTION_START)
    j = text.find("\n", i)
    good = text.count(CAPTION_START) == 1 and i >= 0
    print(f"{'ok ' if good else 'BAD'} Figure 34 caption: {text.count(CAPTION_START)}")
    ok &= good
    if good:
        text = text[:i] + CAPTION + text[j:]
    if not ok:
        sys.exit("an anchor did not occur exactly once; nothing written")
    if dry:
        print("dry run; nothing written")
        return
    data = text.encode("utf-8")
    path.write_bytes(data)
    print(f"written; new hash {hashlib.sha256(data).hexdigest()[:12]}")


ROWS = r"""| 200 Ω (100 V/A) | 9.07 | OPA855, 1238 | OPA856: 10.5; 103.6 | OPA856: 10.5; 98.9 | OPA856: 10.6; 88.9; OPA855 (input C added): 11.0; 93.4 | OPA856: 11.2; 73.8; OPA855 (input C added): 13.1; 87.1 |
| 500 Ω (250 V/A) | 5.74 | OPA855, 1260 | LMH6629 (input C added): 6.46; 101.3; OPA843 (input C added): 7.57; 105.7 | LMH6629 (input C added): 6.52; 96.5; OPA843 (input C added): 7.85; 100.6 | OPA856: 6.64; 84.9; LMH6629 (input C added): 7.16; 90.5 | OPA856: 7.36; 69.1; OPA855 (input C added): 7.37; 84.1 |
| 1 kΩ (500 V/A) | 4.06 | OPA858, 1080 | OPA858: 4.82; 96.4; OPA843: 5.33; 102.7 (OPA955: 4.19; 97.8) | OPA858: 4.82; 91.6; OPA843: 5.42; 97.8 (OPA955: 4.29; 92.8) | OPA856: 4.98; 81.2; OPA843: 6.39; 88.4 | OPA855: 5.53; 80.4 |
| 2 kΩ (1 kV/A) | 2.87 | OPA858, 737 | OPA858: 3.16; 94.1; OPA818 (input C added): 3.21; 105.2 (OPA955: 2.96; 94.8) | OPA858: 3.20; 89.2; OPA818 (input C added): 4.22; 98.0 (OPA955: 2.99; 89.9) | OPA858: 3.75; 82.5; OPA843: 5.20; 83.7 (OPA955: 3.40; 83.6) | OPA855: 4.62; 75.7 |
| 5 kΩ (2.5 kV/A) | 1.81 | OPA955, 447 (OPA858, 408) | OPA818: 1.89; 102.1 | OPA858: 1.98; 85.4; OPA818: 2.09; 96.5 | OPA858: 2.77; 77.2; OPA818: 3.67; 82.9 (OPA955: 2.05; 80.0) | OPA855: 3.99; 69.1 (OPA955: 2.95; 72.4) |
| 10 kΩ (5 kV/A) | 1.28 | OPA955, 232 (OPA855, 200) | OPA858: 1.33; 87.6; OPA818: 1.34; 99.1 | OPA858: 1.45; 82.1; OPA818: 1.59; 92.8 | OPA858: 2.41; 72.7; OPA818: 3.30; 76.8 (OPA955: 1.59; 76.5) | – |
| 20 kΩ (10 kV/A) | 0.907 | OPA818, 98.3 | OPA858: 0.940; 84.6; OPA818: 0.961; 95.9 | OPA858: 1.10; 78.6; OPA818: 1.28; 88.5 | – | – |
| 50 kΩ (25 kV/A) | 0.574 | OPA818, 46.4 | OPA858: 0.612; 80.5; OPA818: 0.647; 91.5 | OPA858: 0.844; 74.2; OPA818: 1.06; 82.7 | – | – |
| 100 kΩ (50 kV/A) | 0.406 | OPA846, 22.5 | OPA858: 0.457; 77.6; OPA818: 0.503; 88.1 | – | – | – |
"""

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
