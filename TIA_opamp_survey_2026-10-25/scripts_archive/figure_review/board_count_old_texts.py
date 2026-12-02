"""count each proposed OLD text in the note and the README (must be exactly 1), read-only."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
note = (ROOT / "TIA_opamp_survey.md").read_text(encoding="utf-8")
readme = (ROOT / "scripts_archive" / "README.md").read_text(encoding="utf-8")

OLD = {
    "note, Section 4.11.4": (note, "Without this condition the best $\\varepsilon$ lies among unstable loops. With the datasheet curve and the input pole it is 2.05 % at $C_T$ = 5.03 pF and $C_F$ = 0.040 pF, a phase margin of −16.5°, against 1.91 % for the best stable loop. Figure 10a shows the two valleys of $\\varepsilon$ on either side of the zero-margin line, which runs near $C_F$ = 0.22 pF for any $C_T$ from 4.5 to 9 pF."),
    "note, Figure 10 caption": (note, "(a) The search: the rms relative residual $\\varepsilon$ of Eq. (36j) over node and feedback capacitance (contours, %) with the datasheet open-loop curve and the 50-Ω, 14-pF chain. Below the red line the loop is unstable (shaded). The open circle is the best fit without the stability condition, the filled circle the best stable loop, and the square the parasitic alone of Table 1.1 on the 5.15-pF node of Section 4.10."),
    "note, Figure 11 caption": (note, "(a) At the oscilloscope's input: the floor without light, $S_0$ (light grey symbols), the oscilloscope's own record with the TIA off on the same ±50-mV range (grey line), the TIA's part $X$ of Eq. (36l) (dark symbols),"),
    "note, Figure 12 caption": (note, "those of the macromodel fits lie at 0.89–0.95 pF."),
    "README, compare entry": (readme, "It prints the fits with and without the stability condition, the range of"),
}
for k, (txt, s) in OLD.items():
    print(f"{k}: {txt.count(s)} occurrence(s)")
print("note line endings:", "CRLF" if "\r\n" in note else "LF")
