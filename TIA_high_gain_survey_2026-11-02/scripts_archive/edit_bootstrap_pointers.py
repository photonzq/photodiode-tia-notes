"""Exact, count-checked replacements for the pointers to the bootstrap of Section 3.5 elsewhere in the note:
the Section 6.7 bullet, Appendix C item 27, reference [D24], the Appendix B.4 line, and three rows of
scripts_archive/README.md.  Applied once; a record."""
from __future__ import annotations

import sys
from pathlib import Path

NOTE = Path(__file__).resolve().parents[1]

EDITS = {
    NOTE / "parts" / "06_selection.md": [(
        "- **Bootstrapping** removes the photodiode's capacitance from the op amp's loop. The noise is that of the "
        "bootstrap device's $e_n$ times $\\omega C_D$, but the bandwidth is set by the small remaining capacitance "
        "(Section 3.5). A BF862 follower with a precision op amp brings the 1-nF photodiode to 9.7–13.5 dB from "
        "100 kΩ to 10 MΩ over the commercial amplifier's bands of Section 6.10 (Section 3.5).",
        "- **Bootstrapping** removes the photodiode's capacitance from the op amp's loop. The noise is the "
        "follower's voltage noise times $\\omega(C_D + C_{gs})$, but the bandwidth is set by the small remaining "
        "capacitance (Section 3.5, Figure 10). A BF862 follower with a precision op amp brings the 1-nF photodiode "
        "to 9.7–13.5 dB from 100 kΩ to 10 MΩ over the commercial amplifier's bands of Section 6.10 (Section 3.5). "
        "The bootstrap leaves the photodiode's DC bias to a level shift in the follower's output (Eq. (29e)), so "
        "reverse bias remains available.")],
    NOTE / "parts" / "12_appendix_b_e.md": [
        ("27. **The bootstrapped photodiode** (Section 3.5). The design there is analytic. Its loop with the "
         "follower's own response in it, the photodiode's capacitance to its package and to ground, and the BF862's "
         "voltage noise below 100 kHz, which its data sheet gives only at 100 kHz, were not checked. A SPICE run "
         "with the LSBF862 card and a measurement on a board would settle them.",
         "27. **The bootstrapped photodiode** (Section 3.5). The design there is analytic, and five of its inputs "
         "were not checked: the loop with the follower's own response in it; the capacitance from the photodiode's "
         "far terminal to ground, which above $C'/(g_mr)$, 9.3 pF in the example, turns the follower's input "
         "conductance at the summing node negative; BF862's voltage noise at 10 mA and below 100 kHz, which its "
         "data sheet gives only at 100 kHz and at $V_{GS}$ = 0, that is at $I_{DSS}$; its gate current at the "
         "temperature to which its own 78 mW warm it; and the photodiode's bias, which Eq. (29e) ties to $V_{GS}$ "
         "and so to its spread between parts. A SPICE run with the LSBF862 card and a measurement on a board "
         "would settle them."),
        ("- [D24] NXP, BF862 product specification, Jan. 2000, through the companion note's device table.",
         "- [D24] NXP, BF862 N-channel junction FET, product specification, 5 Jan. 2000; pp. 2–4 read for "
         "Section 3.5 and Figure 10, the other values through the companion note's device table."),
        ("and `hg_bootstrap.py` works out the bootstrapped design of Section 3.5.",
         "and `hg_bootstrap.py` works out the bootstrapped design of Section 3.5, with the numbers of its bias "
         "paragraph and of Figure 10."),
    ],
    NOTE / "scripts_archive" / "README.md": [
        ("| `hg_bootstrap.py` | Section 3.5's bootstrapped photodiode, analytic only:",
         "| `hg_bootstrap.py` | Section 3.5's bootstrapped photodiode (Figure 10), analytic only:"),
        ("Seven precision op amps at 10 MΩ on 470 pF to 1 nF and at 1 MΩ and 100 kΩ on 1 nF. Writes nothing. "
         "Usage: `python -B hg_bootstrap.py` |",
         "Seven precision op amps at 10 MΩ on 470 pF to 1 nF and at 1 MΩ and 100 kΩ on 1 nF. It also prints the "
         "numbers of the bias paragraph and of Figure 10: the level shift for zero and 1 V of reverse bias "
         "(Eq. (29e)), the spread and drift of $V_{GS}$, J1's dissipation and warming, the noise of $R_{LS}$, the "
         "bound on the current source's noise, and the capacitance from P to ground at which the follower's input "
         "conductance turns negative. Writes nothing. Usage: `python -B hg_bootstrap.py` |"),
        ("parasitic elements grey, noise sources purple, light red, guards green, optional parts dashed. Needs "
         "schemdraw. |",
         "parasitic elements grey, noise sources purple, light red, guards green, optional parts dashed. N-channel "
         "JFETs are drawn by a class of its own with the gate arrow pointing into the channel, the data sheets' "
         "convention, since schemdraw's `JFetN` points it outward. Needs schemdraw. |"),
    ],
}

for path, pairs in EDITS.items():
    text = path.read_bytes().decode("utf-8")
    if "\r\n" in text:
        sys.exit(f"{path.name} is CRLF; adapt")
    for old, new in pairs:
        k = text.count(old)
        print(f"{path.name}: x{k} [{old[:60]}]")
        if k != 1:
            sys.exit("STOP")
        text = text.replace(old, new)
    path.write_bytes(text.encode("utf-8"))
print("applied")
