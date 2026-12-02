"""Count each proposed OLD string in the note and the README (read only; one-off)."""
from pathlib import Path

base = Path(__file__).resolve().parents[2]
note = (base / "TIA_opamp_survey.md").read_text(encoding="utf-8")
readme = (base / "scripts_archive" / "README.md").read_text(encoding="utf-8")
olds = [
    (note, "a horizontal bar extends to the high estimate where it differs (OPA858, OPA859, OPA818, LTC6268-10 and OPA955)."),
    (note, "For the FET-input parts and OPA955 a bar runs to the high estimate of Section 3.7, which lies 0.3–2.7 dB above the central one."),
    (note, "For the parts of Chapter 6 the high estimate lies 0.3–2.7 dB above the central one in band noise (Section 6.3), and OPA955, whose curve also rises, is treated the same way."),
    (note, "The three dotted curves coincide below 1.26 mA, where the light, not the amplifier, limits the benchmark, and separate at 1.26, 4.0 and 12.6 mA."),
    (note, "for the variable-gain amplifier a bar from white noise at its 1-MHz density to its integrated figure)"),
    (note, "the design compared (filled markers of the same shape)"),
    (readme, "and `--figure` draws Figure 34 (`figures/fig20b_benchmark_commercial`, PNG at 600 dpi and PDF) in the style of `make_narrative_figures.py`. Runs no simulation; about five minutes, the design searches. Usage: `python benchmark_commercial.py [--tables or --figure]` |"),
]
for text, s in olds:
    print(text.count(s), "|", s[:100])
print("note line endings:", "CRLF" if "\r\n" in note else "LF", "| README line endings:", "CRLF" if "\r\n" in readme else "LF")
