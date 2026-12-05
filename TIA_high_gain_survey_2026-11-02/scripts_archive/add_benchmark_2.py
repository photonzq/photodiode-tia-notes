"""Add benchmark 2 to the note: Section 6.11 and its pointers.

The note's designs are compared with a second commercial instrument, a switched-gain current
preamplifier called benchmark 2, at its specified settings on the 100-pF source of its specifications, with each of
its numbers explained from its schematic and the comparison carried to the note's photodiodes (analysis:
hg_benchmark_2.py). This script, run after the relabel of benchmark 1, inserts
  - Section 6.11, the text of benchmark_2_text.md, after the last paragraph of Section 6.10;
  - a front-matter bullet after benchmark 1's, and two sentences in step 11 of Section 10.1;
  - Appendix B.4: the bullet for hg_benchmark_2.py; Appendix C: item 28 on the reconstruction; Appendix D:
    [D38]-[D40]; Appendix E: Figure A.4 and the data and results files;
  - scripts_archive/README.md: the row for hg_benchmark_2.py, the order of running, the row of hg_appendix_tables.py
    and a section for the one-off edits of this round.
Every anchor is checked for its expected number of occurrences; if any count differs, nothing is written. LF line
endings are kept.

Usage: python add_benchmark_2.py <note folder> [--apply]     (without --apply: a dry run that prints the counts)
"""
from __future__ import annotations

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent

FRONT_BULLET = (
    "\n- **Against benchmark 2, a switched-gain current preamplifier** (Section 6.11), a bench instrument of "
    "$10^3$–$10^{12}$ V/A specified on a 100-pF source, whose manual gives its schematic, a design of this note held "
    "to its bands is 7.8–32.8 dB quieter in its low-noise mode by the manual's table. The input stage reconstructed "
    "from the schematic explains the excess: a T-network or a gain after the input stage costs 10 dB, both together "
    "20 dB, and the stages after the input stage dominate at 10 kΩ and 100 kΩ. By that circuit, and by the manual's "
    "own noise graphs, which lie up to 7.3 dB below its table, benchmark 2 is as quiet as the designs of this note "
    "at 10 MΩ and 1 GΩ in its low-noise mode, but over bands of 2 kHz and 15 Hz, 45 and 111 times narrower than "
    "those of the sweep's quietest designs.")

CONCLUSION = (
    " Benchmark 2, a switched-gain current preamplifier, is the slower of the two instruments: from $10^6$ V/A up "
    "its low-noise bands are 10–73 times narrower than benchmark 1's. Its T-network and the gain it places after its "
    "input stage each cost 10 dB, and its later stages dominate at 10 kΩ and 100 kΩ, so a design of this note held "
    "to its bands is 8.8–20 dB quieter by its reconstructed circuit wherever its 1-kΩ input stage is not used, and "
    "13–38 dB by its table, except at 10 MΩ and 1 GΩ in its low-noise mode, where benchmark 2 is as quiet over its "
    "bands of 2 kHz and 15 Hz (Section 6.11).")

B4_BULLET = (
    "- `hg_benchmark_2.py` compares the sweep's designs with benchmark 2 of Section 6.11, whose manual's values, "
    "input-stage parts, op amps and noise-graph readings `data/benchmark_2.json` holds. It reconstructs the input "
    "stage of each setting (`--check` prints the alternatives that the bandwidth rules out), computes its noise with "
    "the two-port model of Section 2.1, carries the manual's density to the note's photodiodes by Eq. (30d), holds "
    "the sweep's designs to benchmark 2's bands as `hg_commercial_benchmark.py` does, writes "
    "`data/results/benchmark_2.json` and Table 6.11, supplies Tables A.12a–c to `hg_appendix_tables.py` and draws "
    "Figure A.4; `--graphs` sets the circuit against every point read from the manual's noise graphs.\n")

C_ITEM = (
    "\n28. **The reconstruction of benchmark 2** (Section 6.11). The manual gives the parts of benchmark 2's input "
    "stage but not which resistor, T-network setting and later gain serve each setting. Table A.12a's choice rests on "
    "the DC input impedance, the T-network, the high-bandwidth mode's rule and the requirement that the compensation "
    "give the manual's bandwidth on 100 pF, which together leave one input stage per setting; the manual confirms "
    "one of them. The compensation fraction $\\alpha$ is fitted, not read, so the circuit reproduces the manual's "
    "bandwidths by construction, while its noise is a prediction from the op amps' data sheets and the parts' "
    "Johnson noise. Three observations are not explained by the parts: the later stages' noise, which the manual "
    "gives only at 1 mA/V and which its own table and graphs put at 43–114 nV/√Hz at the input stage's output "
    "depending on the setting; the 3.3 dB by which the graph at $10^7$ V/A in the high-bandwidth mode lies above "
    "the circuit, with the 100-kΩ resistor in the T-network; and the rise of the graph at $10^5$ V/A in the "
    "low-noise mode towards its band edge, 3.5 dB above the circuit at 90 kHz. The manual's table lies at or up to "
    "7.3 dB above its own graphs where both exist, and Section 6.11 gives both. A measurement of benchmark 2's "
    "output noise and response on a known source capacitance at each setting would settle the later stages and the "
    "T-network.")

D_REFS = (
    "\n- [D38] Manufacturer's manual of benchmark 2, the switched-gain current preamplifier of Section 6.11, revision "
    "of August 2015."
    "\n- [D39] Analog Devices, AD743 data sheet, Rev. E, July 2003."
    "\n- [D40] Analog Devices, AD546 data sheet, Rev. A, July 1989, marked obsolete.")

E_DATA_ROW = (
    "\n| `data/benchmark_2.json` | The manual's values of benchmark 2 of Section 6.11 and Table A.12a, the parts of "
    "its input stage, the data of its two op amps with their pages, and the readings of its noise graphs "
    "(Table A.12b) |")

README_ROW = (
    "\n| `hg_benchmark_2.py` | Section 6.11: this note's designs against benchmark 2, a switched-gain current "
    "preamplifier, at 10 kΩ to 1 GΩ in its low-noise and high-bandwidth modes. Its manual's values, the parts of its "
    "input stage, its two op amps' data and the readings of the manual's noise graphs are in `data/benchmark_2.json`. "
    "The script reconstructs the input stage of each setting (resistor, T-network, gain after the input stage, op "
    "amp; `--check` prints the alternatives that the bandwidth rules out), fits the compensation fraction to the "
    "manual's bandwidth on 100 pF, computes the circuit's noise with the two-port model of Section 2.1, carries the "
    "manual's density to the 20-pF and 380-pF photodiodes by Eq. (30d), and holds the sweep's designs to benchmark "
    "2's bands with `hg_commercial_benchmark.held_candidate`. Writes `data/results/benchmark_2.json`, Table 6.11 to "
    "`data/results/note_tables/table_6_11.md` and Figure A.4 (`figures/fig_benchmark_2.png` at 600 dpi and `.pdf`), "
    "and supplies Tables A.12a–c and Figure A.4 with its caption to `hg_appendix_tables.py`; `--graphs` prints the "
    "circuit against every point read from the manual's noise graphs. Run `hg_analysis.py` first; `--reuse` redraws "
    "the table and the figure from the results file. Usage: `python -B hg_benchmark_2.py [--reuse \\| --check \\| "
    "--graphs]` |")

README_SECTION = (
    "\n\n## One-off edits of the benchmark round\n\n"
    "These record the edits that named the two commercial instruments benchmark 1 and benchmark 2 and added "
    "Section 6.11; they do not apply to the present files again.\n\n"
    "| Script | What it does |\n|---|---|\n"
    "| (relabel of benchmark 1) | Called the variable-gain commercial amplifier of Section 6.10 'benchmark 1' "
    "throughout: a new heading and opening for Section 6.10 with the specification lists of both instruments, run-in "
    "headings as statements (also the three of Section 3.5's bootstrap), every page reference to its datasheet "
    "removed (in the note, the data file and the scripts), and the strings that the scripts write into tables, "
    "captions and figures; added `--reuse` to `hg_commercial_benchmark.py` and Appendix A.12 to "
    "`hg_appendix_tables.py`. The script that made these edits is kept outside this repository, because its "
    "search strings quote the page references it removed. |\n"
    "| `add_benchmark_2.py`, `benchmark_2_text.md` | Insert Section 6.11, the text in `benchmark_2_text.md`, and its "
    "pointers: the front-matter bullet, step 11 of Section 10.1, Appendix B.4, Appendix C item 28, references "
    "[D38]–[D40], the rows of Appendix E and of this README. Usage: `python add_benchmark_2.py <note folder> "
    "[--apply]` |")


def section_6_11() -> str:
    return (HERE / "benchmark_2_text.md").read_bytes().decode("utf-8").rstrip("\n")


EDITS = [
    ("parts/06_selection.md", [
        ("Below 47 pF at 10 MΩ the LSK170 composite remains a secondary option on the model's numbers.\n",
         "Below 47 pF at 10 MΩ the LSK170 composite remains a secondary option on the model's numbers.\n\n"
         + "@SECTION@" + "\n", 1),
    ]),
    ("parts/00_front.md", [
        ("Table 6.10 lists the design to build and a secondary option for every gain and photodiode capacitance from "
         "1 pF to 1 nF, and Appendix A.11 checks each recommendation in SPICE with the manufacturer's model.",
         "Table 6.10 lists the design to build and a secondary option for every gain and photodiode capacitance from "
         "1 pF to 1 nF, and Appendix A.11 checks each recommendation in SPICE with the manufacturer's model."
         + FRONT_BULLET, 1),
    ]),
    ("parts/10_conclusions.md", [
        ("the design to build and a secondary option, and Appendix A.11 checks each in SPICE.",
         "the design to build and a secondary option, and Appendix A.11 checks each in SPICE." + CONCLUSION, 1),
    ]),
    ("parts/12_appendix_b_e.md", [
        ("- `assemble_note.py` assembles this note from `parts/`", B4_BULLET + "- `assemble_note.py` assembles this "
         "note from `parts/`", 1),
        ("A SPICE run with the LSBF862 card and a measurement on a board would settle them.",
         "A SPICE run with the LSBF862 card and a measurement on a board would settle them." + C_ITEM, 1),
        ("- [D37] InterFET, CTC-023 SPICE Modeling, IF39004.R00, Sept. 2023.",
         "- [D37] InterFET, CTC-023 SPICE Modeling, IF39004.R00, Sept. 2023." + D_REFS, 1),
        ("| `figures/` | Figures 1–24 and A.1–A.3 as PNG (600 dpi) and PDF.",
         "| `figures/` | Figures 1–24 and A.1–A.4 as PNG (600 dpi) and PDF.", 1),
        ("`fig_commercial_benchmark` is Figure A.2 and `fig_recommendation_map` is Figure A.3.",
         "`fig_commercial_benchmark` is Figure A.2, `fig_recommendation_map` is Figure A.3 and `fig_benchmark_2` is "
         "Figure A.4.", 1),
        ("| `data/commercial_amplifier.json` | The datasheet values of benchmark 1, the variable-gain commercial "
         "amplifier of Section 6.10 and Table A.10a |",
         "| `data/commercial_amplifier.json` | The datasheet values of benchmark 1, the variable-gain commercial "
         "amplifier of Section 6.10 and Table A.10a |" + E_DATA_ROW, 1),
        ("`commercial_benchmark.json`, `recommendations.json` and `tables.md` |",
         "`commercial_benchmark.json`, `recommendations.json`, `benchmark_2.json` and `tables.md` |", 1),
    ]),
    ("scripts_archive/README.md", [
        ("Usage: `python hg_recommendation.py [--reuse]` |", "Usage: `python hg_recommendation.py [--reuse]` |"
         + README_ROW, 1),
        ("`hg_tables.py`, `hg_commercial_benchmark.py`, `hg_recommendation.py`,",
         "`hg_tables.py`, `hg_commercial_benchmark.py`, `hg_benchmark_2.py`, `hg_recommendation.py`,", 1),
        ("and Table A.11 from `hg_spice_lut.py`, whose results file must exist.",
         "Table A.11 from `hg_spice_lut.py`, and Tables A.12a–c and Figure A.4 with its caption from "
         "`hg_benchmark_2.py`, whose results files must exist.", 1),
        ("Appendix B.4 and three rows of this README. Usage: `python edit_bootstrap_pointers.py` |",
         "Appendix B.4 and three rows of this README. Usage: `python edit_bootstrap_pointers.py` |"
         + README_SECTION, 1),
    ]),
]


def main(argv: list[str]) -> None:
    root = pathlib.Path(argv[1])
    apply = "--apply" in argv
    section = section_6_11()
    texts, ok_all = {}, True
    for rel, pairs in EDITS:
        text = texts.get(rel, (root / rel).read_bytes().decode("utf-8"))
        if "\r\n" in text or "\r\n" in section:
            print(f"  [MISMATCH] CRLF line endings in {rel} or in the section text")
            ok_all = False
        for old, new, want in pairs:
            got = text.count(old)
            ok = got == want
            ok_all &= ok
            print(f"  [{'ok' if ok else 'MISMATCH'}] {rel}: found {got}, expected {want}: {old[:70]!r}")
            if ok:
                text = text.replace(old, new.replace("@SECTION@", section))
        texts[rel] = text
    for label, needle, rel in (("Section 6.11 heading", "### 6.11 ", "parts/06_selection.md"),
                               ("Eq. (30d)", "\\tag{30d}", "parts/06_selection.md"),
                               ("Table 6.11 placeholder", "<!-- table: table_6_11 -->", "parts/06_selection.md")):
        n = texts[rel].count(needle)
        print(f"  [{'ok' if n == 1 else 'MISMATCH'}] after the edits, {label} appears {n} time(s) in {rel}")
        ok_all &= n == 1
    if not ok_all:
        print("Counts differ: nothing written.")
        sys.exit(1)
    if apply:
        for rel, text in texts.items():
            (root / rel).write_bytes(text.encode("utf-8"))
            print("written", rel)
    else:
        print("Dry run: all counts as expected; run with --apply to write.")


if __name__ == "__main__":
    main(sys.argv)
