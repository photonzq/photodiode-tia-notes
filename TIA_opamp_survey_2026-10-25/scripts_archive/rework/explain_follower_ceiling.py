"""Put the pHEMT composite into the 50-ohm benchmark at the ceiling that its OPA859 follower's input range allows,
1.1 V typical, and explain in the note which limits count as a ceiling: hard limits of the output path at typical
datasheet values (Eq. (26), now with the follower's input common-mode range as a further one), against distortion
requirements, which the application sets and which the benchmark chain cannot be held to.  Also compares the
follower's limit with OPA855's swing on typical values throughout Section 7.1, Section 9.4 and Table A7.4.  The new
benchmark rows and numbers come from benchmark_50ohm.py (with --tables) and fet_front_end/discrete_distortion_numbers.py.

Usage: python explain_follower_ceiling.py NOTE EXPECTED_HASH [--dry-run]

Run after revise_discrete_section.py.  The note is written only if it has the given hash and every anchor occurs
exactly once; its line endings are kept.
"""
import hashlib
import sys
from pathlib import Path

SUBS = []      # (what, old, new): old occurs exactly once in the text
BLOCKS = []    # (what, line_prefix, new): the unique line starting with line_prefix is replaced by new
INSERTS = []   # (what, line_prefix, new): new inserted after the unique line starting with line_prefix


def sub(what, old, new):
    SUBS.append((what, old, new))


# --- Section 3.8: what kind of limit Eq. (26) is
sub("3.8: hard limits after Eq. (26)",
    "With DC coupling, $V_{\\mathrm{sw}}$ is the smaller distance from the DC output level to either limit.",
    "With DC coupling, $V_{\\mathrm{sw}}$ is the smaller distance from the DC output level to either limit. These are "
    "hard limits: beyond any of them the amplifier leaves its linear range, whatever distortion an application would "
    "accept, and the note takes them at typical datasheet values. A stage whose input follows its output, such as the "
    "unity follower of the pHEMT composite (Section 7.1), has a fourth, its input common-mode range (Section 6.8). A "
    "distortion requirement is a different kind of limit, which the application sets (Sections 4.10, 6.4.4 and 7.1).")

# --- Section 6.8: the designs, and which limits count
sub("6.8: where the ceilings come from",
    "their band noise and their ceiling at a 100-MHz tone come from those tables, the pHEMT composite's from the ideal "
    "model of Table A7.4, whose 1.5-V ceiling its construction circuit does not reach (Section 7.1).",
    "their band noise and their ceiling at a 100-MHz tone come from those tables, except that the pHEMT composite's "
    "ceiling is the 1.1 V that its OPA859 follower's input range allows, not the 1.5 V of the follower's output range "
    "in Table A7.4 (next paragraph).")
INSERTS.append(("6.8: which limits set a ceiling", "We now set the leading designs against the benchmark family of Section 2.1", r"""
**Which limits set a design's ceiling here.** A comparison of dynamic ranges is fair only if every ceiling is the same kind of limit. Every ceiling in this section is a hard limit of the output path, taken at typical datasheet values as in Eq. (26) and Table A6.25: the swing, slew rate or output current beyond which the circuit leaves its linear range, whatever distortion an application would accept. In the inverting TIA these are the limits of the op amp's output stage, because its inputs stay at a fixed DC voltage. A unity follower is different. Its input carries the whole output signal, so its input common-mode range is a further hard limit, and on the positive side it ends before the output stage does: OPA859 on ±2.5 V accepts +1.1 V at its input typically and +0.9 V guaranteed, from 3.6 and 3.4 V on a 0–5 V supply with a CMRR above 66 dB (SBOS852A p6), while its output reaches +1.6 and +1.45 V into 200 Ω (p7). The pHEMT composite's buffer is such a follower, with its output at 0 V (Figure 35), so its ceiling is 1.1 V, not the 1.5 V of the follower's output range that the ideal model of Table A7.4 assumes. The typical value is the like-for-like one, since the op amps' swings are typical too; the guaranteed 0.9 V would lower the composite by another 1.7 dB, and returning the follower's input resistor $R_B$ to about −0.15 V instead of ground would centre it in its typical range, −1.4 to +1.1 V, and give 1.25 V. At 1.1 V the composite's largest tone is

$$
I_{\max}=\frac{V_{\mathrm{pk}}}{\sqrt2\,\lvert Z_T\rvert}=\frac{1.1\ \mathrm V}{\sqrt2\times1.80\ \mathrm{k\Omega}}=0.432\ \mathrm{mA\ rms},
$$

and its electronic dynamic range at 0, 0.1, 1 and 10 mA is 81.5, 74.8, 65.8 and 55.9 dB: 0.7 dB above OPA855's 80.8 dB in the dark, but 1.2–1.9 dB below its 76.0, 67.6 and 57.8 dB from 0.1 mA up (Table A6.33), although its band noise is lower. A distortion requirement is a limit of another kind, which the application sets rather than the circuit. It cannot enter this comparison, because the benchmark chain is described only by its noise figure and its compression level, with no model of its harmonics, so holding one design to such a requirement would compare two different criteria. For the op amps the distinction makes no difference: OPA855's datasheet gives −65 dBc of second harmonic at 1 V peak and 100 MHz (Table A6.31), which stays below −60 dBc up to its 1.52-V swing. For the pHEMT composite it does: its single input transistor's second harmonic limits it to 45–63 mV at −60 dBc at 100 MHz (Section 7.1, Eq. (63c)), so for an application that needs that linearity its dynamic range lies 24–30 dB below OPA855's.
"""))
sub("6.8: P_eq and P_x",
    "For the op amps and the pHEMT composite $P_{\\mathrm{eq}}$ is −24.4 to −20.9 dBm, so $P_x$ falls from −10.6 to "
    "−5.9 dBm in the dark to −20.4 to −17.3 dBm at 1 mA and −23.7 to −20.3 dBm at 10 mA.",
    "For the op amps and the pHEMT composite $P_{\\mathrm{eq}}$ is −26.3 to −20.9 dBm, so $P_x$ falls from −10.6 to "
    "−7.2 dBm in the dark to −22.2 to −17.3 dBm at 1 mA and −25.7 to −20.3 dBm at 10 mA.")
sub("6.8: clip points",
    "0.76–0.83 mA for OPA955, OPA855 and the pHEMT composite, 1.14 mA for OPA818",
    "0.76–0.77 mA for OPA955 and OPA855, 0.61 mA for the pHEMT composite, 1.14 mA for OPA818")
sub("6.8: where the chain overtakes",
    "The chain overtakes OPA955, OPA855 and the pHEMT composite at 1.16–1.25 mA whatever its compression level",
    "The chain overtakes the pHEMT composite at 0.98 mA and OPA955 and OPA855 at 1.16–1.17 mA whatever its compression "
    "level")
sub("6.8: the composite at 0.1 mA",
    "The pHEMT composite's 59.1 dB rests on the ideal model's ceiling; its construction circuit, held by its second "
    "harmonic to 45–63 mV at −60 dBc at 100 MHz, clips above 25–35 µA and reaches 47.1–50.0 dB at 0.1 mA (Section 7.1), "
    "so that OPA955's 59.0 dB is the best at 0.1 mA.",
    "The pHEMT composite keeps its 59.1 dB at 0.1 mA at its lower ceiling, because the light, not the ceiling, limits "
    "the tone there.")
sub("Figure 33 caption",
    "the pHEMT composite of Section 7.1, a cascoded CE3512K2 at the summing node followed by an OPA859 buffer, at the "
    "1.5-V ceiling of its ideal model (Table A7.4); and the high-voltage composite",
    "the pHEMT composite of Section 7.1, a cascoded CE3512K2 at the summing node followed by an OPA859 follower, with "
    "the 1.1-V ceiling of the follower's input range and the band noise of Table A7.4; and the high-voltage composite")
sub("Table A6.35 caption",
    "the pHEMT composite of Section 7.1 at the 1.5-V ceiling of its ideal model (CE3512K2, Table A7.4);",
    "the pHEMT composite of Section 7.1 at the 1.1-V ceiling of its follower's input range (CE3512K2; band noise and "
    "transimpedance of Table A7.4);")
BLOCKS.append(("Table A6.35: pHEMT row", "| pHEMT composite (CE3512K2) | 36.5 | 0.589; 0.83 |",
               "| pHEMT composite (CE3512K2) | 36.5 | 0.432; 0.61 | −26.3 | 17.7 / 11.3 / 4.1 / 0.6 / 0.3 | "
               "−8.6 / −15.0 / −22.2 / −25.7 / −26.0 |\n"))
BLOCKS.append(("Table A6.36: pHEMT row", "| pHEMT composite (CE3512K2) | 59.1 / 68.5 / 58.6 / 55.6 |",
               "| pHEMT composite (CE3512K2) | 59.1 / 65.8 / 55.9 / 52.9 | 0.98 / 0.98 / 0.98 |\n"))

# --- Chapter 9
sub("9: where the benchmark wins",
    "For large signals the benchmark wins from about 1.2 mA up, because its ceiling is higher.",
    "For large signals the benchmark wins from about 1 mA up, because its ceiling is higher.")
sub("9: where the chain overtakes",
    "The chain's usable dynamic range overtakes OPA855's and OPA955's at 1.16–1.17 mA and OPA818's at 1.56 mA",
    "The chain's usable dynamic range overtakes the pHEMT composite's at 0.98 mA, OPA855's and OPA955's at 1.16–1.17 mA "
    "and OPA818's at 1.56 mA")
sub("9: P_eq of the composite",
    "−23.6 dBm for the pHEMT composite at its ideal model's 1.5-V ceiling,",
    "−26.3 dBm for the pHEMT composite, whose follower's input range holds it to 1.1 V (Section 6.8),")
sub("9.4: the composites' ceiling",
    "Their ceiling is lower: OPA859 as a follower accepts at most +0.9 V at its input, and the transistor's second "
    "harmonic holds the pHEMT construction circuit to 45–63 mV at −60 dBc at 100 MHz, so that under that limit it has "
    "24–30 dB less dynamic range than OPA855 at a 100-MHz tone (Section 7.1, Table 7.2).",
    "Their ceiling is lower. OPA859 as a follower accepts only +1.1 V at its input (typical), a hard limit that alone "
    "leaves the pHEMT composite 1.2–1.9 dB below OPA855 from 0.1 mA up and 0.7 dB above it in the dark (Section 6.8); "
    "where an application needs −60 dBc of second harmonic, the transistor holds it to 45–63 mV at 100 MHz, 24–30 dB "
    "below OPA855 (Section 7.1, Table 7.2).")

# --- Section 7.1: typical against typical
sub("7.1: the noise-only bound",
    "A discrete input stage does not keep that ceiling: OPA859 as a follower accepts at most +0.9 V at its input, and "
    "the transistor's second harmonic limits the construction circuit of Figure 35 at 100 MHz to 45–63 mV at −60 dBc, "
    "against OPA855's 1.52 V (Table 7.2, Eq. (63c)).",
    "A discrete input stage does not keep that ceiling. OPA859 as a follower accepts +1.1 V at its input (typical), "
    "against the 1.52 V of OPA855's swing, a hard limit that applies whatever the distortion requirement (Section 6.8); "
    "and a −60-dBc second-harmonic requirement limits the construction circuit of Figure 35 at 100 MHz to 45–63 mV "
    "(Table 7.2, Eq. (63c)).")
sub("7.1: the dynamic-range bullet",
    "The construction circuit has a lower ceiling: its follower accepts at most +0.9 V at its input, and its second "
    "harmonic limits it to 45–63 mV at −60 dBc at 100 MHz (Table 7.2, Eq. (63c)).",
    "The construction circuit has a lower ceiling. Its follower accepts +1.1 V at its input (typical), which gives "
    "81.5, 74.8, 65.8 and 55.9 dB, 1.2–1.9 dB below OPA855 from 0.1 mA up (Section 6.8); and a −60-dBc second-harmonic "
    "requirement limits it to 45–63 mV at 100 MHz (Table 7.2, Eq. (63c)).")
sub("7.1: the bias bullet",
    "Whatever the bias, OPA859 as a unity follower on ±2.5 V accepts at most +0.9 V at its input (p6), while its output "
    "reaches +1.45 V into 200 Ω (p7), so a 1.5-V peak around 0 V is not available (the follower's input range, below).",
    "Whatever the bias, OPA859 as a unity follower on ±2.5 V accepts +1.1 V at its input typically and +0.9 V "
    "guaranteed (p6), while its output reaches +1.6 and +1.45 V into 200 Ω (p7), so a 1.5-V peak around 0 V is not "
    "available (the follower's input range, below).")
BLOCKS.append(("7.1: the follower's input range", "**The follower's input range limits the swing.**", r"""**The follower's input range limits the swing.** On ±2.5 V, OPA859's input common-mode range reaches +1.1 V typically and +0.9 V at minimum, from its limits of 3.6 V typical and 3.4 V minimum on 0–5 V with a CMRR above 66 dB (p6). A unity follower's input follows its output, so around 0 V a positive peak above those voltages leaves that range, although the output stage reaches +1.6 V typically into 200 Ω (p7). This is a hard limit of the same kind as the output swing of Eq. (26), and on the typical values that every ceiling of this note uses it sets the composite's ceiling to 1.1 V, 2.8 dB below OPA855's 1.52 V (Section 6.8). For its own checks the construction circuit takes 0.8 V, inside the guaranteed 0.9 V, as its largest peak; at that amplitude Q2's drain–source voltage swings between 1.26 and 2.79 V, inside the recommended 1–3 V. Returning $R_B$ to about −0.15 V instead of ground would centre the follower in the overlap of its typical input and output ranges, −1.4 to +1.1 V (pp. 6–7), and allow ±1.25 V, 1.1 dB more; that helps only at tones below about 19–22 MHz, where the second harmonic (Eq. (63c)) stays under −60 dBc at 1.1 V.
"""))
sub("7.1: heading of the distortion paragraph",
    "**The second harmonic sets the ceiling at high frequencies.**",
    "**Under a distortion requirement, the second harmonic sets the ceiling at high frequencies.**")
sub("7.1: where the follower takes over",
    "so the −60-dBc amplitude reaches the follower's 0.9 V at $100\\ \\mathrm{MHz}\\times(45.1\\ \\mathrm{mV}/0.9\\ "
    "\\mathrm V)^{1/1.91}$ = 20.9 MHz, or 24.9 MHz with the typical curve. Below those tones the follower's input range "
    "sets the ceiling, 4.6 dB below OPA855's 1.52 V.",
    "so the −60-dBc amplitude reaches the follower's typical 1.1 V at $100\\ \\mathrm{MHz}\\times(45.1\\ \\mathrm{mV}/"
    "1.1\\ \\mathrm V)^{1/1.91}$ = 18.8 MHz, or 22.4 MHz with the datasheet's transfer curve. Below those tones the "
    "follower's input range sets the ceiling, 2.8 dB below OPA855's 1.52 V.")
sub("7.1: the closing paragraph",
    "Its ceiling is lower at every tone, 0.9 V from the follower below about 21–25 MHz and the second harmonic above, "
    "so that under a −60-dBc limit it has 24–30 dB less dynamic range than OPA855 at a 100-MHz tone and does not replace "
    "the single-stage designs of Chapter 6.",
    "Its ceiling is lower at every tone. The follower's input range alone holds it to 1.1 V, which leaves it 1.2–1.9 dB "
    "below OPA855 from 0.1 mA up and 0.7 dB above in the dark (Section 6.8); where an application needs −60 dBc of "
    "second harmonic, the transistor holds it far lower above about 19–22 MHz, 24–30 dB below OPA855 at a 100-MHz tone. "
    "It does not replace the single-stage designs of Chapter 6.")
sub("7.1: the DC variant's margin",
    "0.58 V below OPA859's +0.9-V limit on ±2.5 V",
    "0.58 V below OPA859's guaranteed +0.9-V limit on ±2.5 V")
sub("Table A7.4 caption",
    "the construction circuit of Figure 35 is limited to +0.9 V by its follower's input range and to 45–63 mV at "
    "−60 dBc at 100 MHz by its second harmonic (Section 7.1, Table 7.2).",
    "the construction circuit of Figure 35 is limited to 1.1 V (typical) by its follower's input range, and, under a "
    "−60-dBc second-harmonic requirement, to 45–63 mV at 100 MHz (Sections 6.8 and 7.1, Table 7.2).")


def line_start(text, prefix):
    """Positions where a line starts with prefix."""
    hits, i = [], text.find(prefix)
    while i >= 0:
        if i == 0 or text[i - 1] == "\n":
            hits.append(i)
        i = text.find(prefix, i + 1)
    return hits


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    path, expected, dry = Path(sys.argv[1]), sys.argv[2], "--dry-run" in sys.argv
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    if digest != expected:
        sys.exit(f"{path.name} has hash {digest}, not {expected}; nothing written")
    text = raw.decode("utf-8")
    crlf = "\r\n" in text
    text = text.replace("\r\n", "\n")
    ok = True
    for what, old, new in SUBS:
        n = text.count(old)
        print(f"{'ok ' if n == 1 else 'BAD'} sub    {what}: {n}")
        ok &= n == 1
        if n == 1:
            text = text.replace(old, new)
    for what, prefix, new in BLOCKS:
        hits = line_start(text, prefix)
        good = len(hits) == 1
        print(f"{'ok ' if good else 'BAD'} line   {what}: {len(hits)}")
        ok &= good
        if good:
            i = hits[0]
            j = text.index("\n", i) + 1
            text = text[:i] + new + text[j:]
    for what, prefix, new in INSERTS:
        hits = line_start(text, prefix)
        good = len(hits) == 1
        print(f"{'ok ' if good else 'BAD'} insert {what}: {len(hits)}")
        ok &= good
        if good:
            j = text.index("\n", hits[0]) + 1
            text = text[:j] + new + text[j:]
    if not ok:
        sys.exit("an anchor did not match exactly once; nothing written")
    if dry:
        print("dry run; nothing written")
        return
    if crlf:
        text = text.replace("\n", "\r\n")
    data = text.encode("utf-8")
    path.write_bytes(data)
    print(f"written; new hash {hashlib.sha256(data).hexdigest()[:12]}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
