"""Follow the shift of Figures 36-60 to 37-61 (renumber_figures_from_36.py, which made room for the new Figure 36 of
Section 7.1, the DC-coupled variant of the construction circuit) in the files outside the note that point at those
numbers: the repository's README, the archive's README and the Appendix G index, the docstrings and comments of the
current scripts, the text of the interactive layout pages, and pcbcap's one pointer.  The files and strings are those
that renumber_pointers_figure_34.py updated, at their present numbers; the template of Section G.14 is renumbered by
renumber_figures_from_36.py itself.

Usage: python renumber_pointers_figure_36.py [--dry-run]

Each entry gives the text to replace and how often it must occur; nothing is written unless every entry matches.
Where two numbers of one file both move, the higher one is replaced first, so that no number moves twice.
Historical one-off edit scripts, their README rows and the run records keep the numbers of their time.  Pointers to
other documents' figures stay as they are: the LMP7721 data sheet's Figure 54 and the side note's Figure 122 in
g_eight_lead_3d.py, the side note's Figures 1-4, and the AD620 data sheet's Figure 50 in pcbcap.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]           # TIA_notes
NOTE = "TIA_opamp_survey_2026-10-25/"
ARCH = NOTE + "scripts_archive/"
NUM = ARCH + "parasitic_cf/numerical/"
VIEWS = NOTE + "figures/layout_views/"


def shift(m):
    """Add one to the figure number in group 2."""
    return m.group(1) + str(int(m.group(2)) + 1) + m.group(3)


EXACT = [  # (file, old, new, expected count); applied in this order
    ("README.md", "| `figures/` | Figures 1–60 as PNG and PDF; Appendix E of the note maps",
     "| `figures/` | Figures 1–61 as PNG and PDF; Appendix E of the note maps", 1),
    (ARCH + "README.md", "# Figure 1 and Figures 35-40 and 42-46 (schematics)",
     "# Figure 1 and Figures 35-41 and 43-47 (schematics)", 1),
    (ARCH + "README.md", "`fig21`–`fig31` (Figures 35–40 and 42–46: the two composites of Chapter 7,",
     "`fig21`, `fig21b` and `fig22`–`fig31` (Figures 35–41 and 43–47: the pHEMT composite's construction circuit "
     "and its DC-coupled variant, the high-voltage composite of Chapter 7,", 1),
    (ARCH + "README.md", "it also draws Figure 41 (`figures/fig26b_sink_vs_plain`",
     "it also draws Figure 42 (`figures/fig26b_sink_vs_plain`", 1),
    (ARCH + "parasitic_cf/INDEX.md",
     "Draws Figures 53–60, in the files `fig44`–`fig51`, from the records (Figures 54c and 55 solve the 0402 model once).",
     "Draws Figures 54–61, in the files `fig44`–`fig51`, from the records (Figures 55c and 56 solve the 0402 model once).", 1),
    (ARCH + "parasitic_cf/INDEX.md", "(the mesh of Figures 54c and 55)", "(the mesh of Figures 55c and 56)", 1),
    (ARCH + "parasitic_cf/INDEX.md", "for the text beside Figure 55.", "for the text beside Figure 56.", 1),
    (ARCH + "parasitic_cf/INDEX.md", "and the OPA855 network of Figure 52.", "and the OPA855 network of Figure 53.", 1),
    (ARCH + "parasitic_cf/INDEX.md", "The potentials in Figures 49–51 come from", "The potentials in Figures 50–52 come from", 1),
    (ARCH + "parasitic_cf/INDEX.md", "Draws Figures 47–52 of Appendix G", "Draws Figures 48–53 of Appendix G", 1),
    (ARCH + "sink_vs_plain_hv.py", "With --figure it also draws Figure 41 of the note",
     "With --figure it also draws Figure 42 of the note", 1),
    (ARCH + "sink_vs_plain_hv.py", '"""Figure 41: Eqs. (1) and (2) in dB', '"""Figure 42: Eqs. (1) and (2) in dB', 1),
    (ARCH + "sink_vs_plain_hv.py", 'print(f"Figure 41 written to', 'print(f"Figure 42 written to', 1),
    (NUM + "g_closed_forms_2d.py", "# Figure 52 so that A lies at +x", "# Figure 53 so that A lies at +x", 1),
    (NUM + "g_eight_lead_3d.py", "Figure 55).  The OPA846 cases", "Figure 56).  The OPA846 cases", 1),
    (NUM + "make_numerical_figures.py",
     '"""Figures 53-60 of Appendix G (the numerical section; files fig44-fig51), from the recorded results.',
     '"""Figures 54-61 of Appendix G (the numerical section; files fig44-fig51), from the recorded results.', 1),
    (NUM + "make_numerical_figures.py", "Only Figures 54c and 55 (fig44, fig45) need a field",
     "Only Figures 55c and 56 (fig44, fig45) need a field", 1),
    (NUM + "make_numerical_figures.py", "The feedback network of Figure 52 in three dimensions",
     "The feedback network of Figure 53 in three dimensions", 1),
    (NUM + "field_regions.py", "those of Figures 54c and 55 (make_numerical_figures.py, solved_0402)",
     "those of Figures 55c and 56 (make_numerical_figures.py, solved_0402)", 1),
    (NUM + "render_layout_views.py", "and Figure 60 of the note", "and Figure 61 of the note", 1),
    (NUM + "render_layout_views.py", "and Figure 59 of the note", "and Figure 60 of the note", 1),
    (NUM + "development/check_iso_faces.py", "view of the published Figures 54, 59 and 60, files fig44, fig50 and fig51).",
     "view of the published Figures 55, 60 and 61, files fig44, fig50 and fig51).", 1),
    ("pcbcap/pcbcap/parts.py", "Symbols as in the companion note's Figure 47.", "Symbols as in the companion note's Figure 48.", 1),
    (VIEWS + "index.html", "Figure 60 of the note", "Figure 61 of the note", 3),
    (VIEWS + "index.html", "Figure 59 of the note", "Figure 60 of the note", 1),
    (VIEWS + "opa846_sot23_around_0402.html", "Figure 60 of the note", "Figure 61 of the note", 1),
    (VIEWS + "opa846_sot23_double_sided_0402.html", "Figure 60 of the note", "Figure 61 of the note", 1),
    (VIEWS + "opa846_sot23_under_body_0402.html", "Figure 60 of the note", "Figure 61 of the note", 1),
    (VIEWS + "opa855_network.html", "Figure 59 of the note", "Figure 60 of the note", 1),
]
PATTERNS = [  # (file, regex with three groups, replacement, expected count): every match is one of the note's figures
    (ARCH + "parasitic_cf/make_parasitic_cf_figures.py", r"(Figures )(47)(-52)", lambda m: "Figures 48-53", 1),
    (ARCH + "parasitic_cf/make_parasitic_cf_figures.py", r"(Figure )(4[7-9]|5[0-2])(\b)", shift, 12),
    (NUM + "field_regions.py", r"(Figure )(55)([ab]?\b)", shift, 5),
    (NUM + "g_resistor_3d.py", r"(Figure )(52)(\b)", shift, 5),
]


def main():
    dry = "--dry-run" in sys.argv
    texts, ok = {}, True
    for rel, old, new, want in EXACT:
        path = ROOT / rel
        text = texts.setdefault(rel, path.read_bytes().decode("utf-8"))
        got = text.count(old)
        print(f"{'ok ' if got == want else 'BAD'} {rel}: {got} of {want}  {old[:60]!r}")
        ok &= got == want
        texts[rel] = text.replace(old, new)
    for rel, pat, rep, want in PATTERNS:
        path = ROOT / rel
        text = texts.setdefault(rel, path.read_bytes().decode("utf-8"))
        for m in re.finditer(pat, text):
            line = text.count("\n", 0, m.start()) + 1
            print(f"      {rel}:{line}: {m.group(0)!r} -> {rep(m)!r}")
        new_text, got = re.subn(pat, rep, text)
        print(f"{'ok ' if got == want else 'BAD'} {rel}: {got} of {want}  /{pat}/")
        ok &= got == want
        texts[rel] = new_text
    if not ok:
        sys.exit("a count did not match; nothing written")
    if dry:
        print("dry run; nothing written")
        return
    for rel, text in texts.items():
        (ROOT / rel).write_bytes(text.encode("utf-8"))
    print(f"written: {len(texts)} files")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
