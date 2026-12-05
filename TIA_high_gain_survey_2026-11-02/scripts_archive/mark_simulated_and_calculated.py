"""State which results are simulated in SPICE and which are calculated.

This script
  - adds the section "Simulated and calculated results" to scripts_archive/README.md, before "## Analysis";
  - says in Section 6.11, Appendix B.4 and Appendix C item 28 that benchmark 2's comparison is calculated and not
    simulated, and lists the new --verify option of hg_benchmark_2.py in Appendix B.4 and in the README;
  - corrects the README row of hg_bootstrap.py, which still said "the commercial amplifier's band".
Every replacement is checked for its expected number of occurrences; if any count differs, nothing is written. LF
line endings are kept.

Usage: python mark_simulated_and_calculated.py <note folder> [--apply]   (without --apply: a dry run)
"""
from __future__ import annotations

import pathlib
import sys

SECTION = (
    "## Simulated and calculated results\n\n"
    "Most of the note is calculated, not simulated. `hg_model.py` evaluates the circuit of Section 2.1 with the "
    "data-sheet values of `data/amplifiers.json` (noise curves, gain–bandwidth, input capacitance, DC open-loop "
    "gain), and the scripts of the section below use it for the sweep and its tables, the designs held to common or "
    "benchmark bandwidths (Tables 6.8–6.11, A.10 and A.12), the two benchmarks (Eqs. (30c) and (30d)), the "
    "bootstrapped photodiode of Section 3.5, the noise at low frequency of Section 6.8 and the plots outside "
    "Chapter 9, apart from Figure A.1, which draws data-sheet values. None of them runs a simulator. Figure 24 (Section 9.7) also stays within the model: it compares the "
    "approximate formulas of Chapter 3 with the full model.\n\n"
    "SPICE results come only from the scripts that run ngspice or LTspice: `hg_spice.py`, `hg_ltspice.py`, "
    "`hg_spice_gbw_check.py`, `hg_spice_medium.py`, `hg_spice_lut.py` and `hg_if3601_checks.py`, with "
    "`ngspice_shared.py`, and `run_ltspice_case.py` to rerun one case of the look-up table by hand. Their results are "
    "Tables 9.1–9.8 and Figures 18–23 (Sections 9.1–9.6 and 9.8, through `hg_spice_tables.py` and "
    "`hg_spice_figures.py`), the look-up table of Appendix A.11 and the IF3601 checks of Section 6.10. They flow back "
    "into the calculated results in two places only: the open-loop shapes of OPA1656 and OPA2156 beyond a single "
    "pole, which `add_aol_shape.py` takes from their macromodels into `data/amplifiers.json` (Section 9.2), and the "
    "six recommendations of Table 6.10 that `hg_recommendation.py --reuse` takes from the look-up table (Appendix "
    "A.11). Section 3.5's bootstrapped design, Section 6.10's comparison apart from its paragraphs on SPICE, and all "
    "of Section 6.11 are calculated and not simulated.\n\n")

EDITS = [
    ("scripts_archive/README.md", [
        ("## Analysis\n", SECTION + "## Analysis\n", 1),
        ("held to the commercial amplifier's band, with the follower's", "held to benchmark 1's band, with the "
         "follower's", 1),
        (r"Usage: `python -B hg_benchmark_2.py [--reuse \| --check \| --graphs]` |",
         r"Usage: `python -B hg_benchmark_2.py [--reuse \| --check \| --graphs \| --verify]`; `--verify` "
         r"recomputes three settings from scratch and compares them with the results file |", 1),
        ("[D38]–[D40], the rows of Appendix E and of this README. Usage: `python add_benchmark_2.py <note folder> "
         "[--apply]` |",
         "[D38]–[D40], the rows of Appendix E and of this README. Usage: `python add_benchmark_2.py <note folder> "
         "[--apply]` |\n"
         "| `mark_simulated_and_calculated.py` | Adds the section 'Simulated and calculated results' above, states in "
         "Section 6.11, Appendix B.4 and Appendix C item 28 that benchmark 2's comparison is calculated and not "
         "simulated, lists `hg_benchmark_2.py --verify`, and corrects the row of `hg_bootstrap.py`. Usage: `python "
         "mark_simulated_and_calculated.py <note folder> [--apply]` |", 1),
    ]),
    ("parts/06_selection.md", [
        ("and so is the quietest design at its own bandwidth.",
         "and so is the quietest design at its own bandwidth. All of this section is calculated with that model, "
         "from the manual's numbers and the data sheets; none of it is simulated in SPICE (Appendix C, item 28).", 1),
    ]),
    ("parts/12_appendix_b_e.md", [
        ("and draws Figure A.4; `--graphs` sets the circuit against every point read from the manual's noise graphs.",
         "and draws Figure A.4; `--graphs` sets the circuit against every point read from the manual's noise graphs, "
         "and `--verify` recomputes three settings against the results file. It runs no simulator.", 1),
        ("while its noise is a prediction from the op amps' data sheets and the parts' Johnson noise.",
         "while its noise is a prediction from the op amps' data sheets and the parts' Johnson noise. Neither the "
         "reconstructed input stage nor the designs held to its bands has been simulated in SPICE.", 1),
    ]),
]


def main(argv: list[str]) -> None:
    root = pathlib.Path(argv[1])
    texts, ok_all = {}, True
    for rel, pairs in EDITS:
        text = (root / rel).read_bytes().decode("utf-8")
        if "\r\n" in text:
            print(f"  [MISMATCH] {rel} has CRLF line endings")
            ok_all = False
        for old, new, want in pairs:
            got = text.count(old)
            ok_all &= got == want
            print(f"  [{'ok' if got == want else 'MISMATCH'}] {rel}: found {got}, expected {want}: {old[:70]!r}")
            if got == want:
                text = text.replace(old, new)
        texts[rel] = text
    if not ok_all:
        print("Counts differ: nothing written.")
        sys.exit(1)
    if "--apply" in argv:
        for rel, text in texts.items():
            (root / rel).write_bytes(text.encode("utf-8"))
            print("written", rel)
    else:
        print("Dry run: all counts as expected; run with --apply to write.")


if __name__ == "__main__":
    main(sys.argv)
