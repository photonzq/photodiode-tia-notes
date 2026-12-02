"""Append the Appendix A4 table rows that the corrected model step changes, and the matching sentences, to the
figure-review pairs file (one-off).  Old rows come from the published case_studies_note_tables.md (git HEAD), new
rows from the regenerated file; each old row must occur once in the note."""
import subprocess
import sys
from pathlib import Path

NOTE_DIR = Path(sys.argv[1])                      # TIA_opamp_survey_2026-10-25
PAIRS = NOTE_DIR / "scripts_archive" / "rework" / "figure_review_text_pairs.txt"
rel = "TIA_opamp_survey_2026-10-25/data/results/case_studies_note_tables.md"
old = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=NOTE_DIR.parent, capture_output=True, check=True).stdout
old = old.decode("utf-8").replace("\r\n", "\n").split("\n")
new = (NOTE_DIR / "data" / "results" / "case_studies_note_tables.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
assert len(old) == len(new)
note = (NOTE_DIR / "TIA_opamp_survey.md").read_bytes().decode("utf-8")
rows = [(o, n) for o, n in zip(old, new) if o != n and o.startswith("|")]   # the table rows, not the captions
for o, n in rows:
    assert note.count(o) == 1, o
blocks = ["", "Tables A4.1 and A4.2: our model's step, now integrated over the whole period of the transform",
          "(case_studies.Analytic.step), settles at Z_T(0) x 10 uA; the rows are those that case_studies.py",
          "notetables writes after case_studies.py modelstep."]
for o, n in rows:
    blocks += ["=== OLD", o, "=== NEW", n, "=== END", ""]
text = PAIRS.read_text(encoding="utf-8")
PAIRS.write_text(text.rstrip("\n") + "\n" + "\n".join(blocks), encoding="utf-8", newline="\n")
print(len(rows), "row pairs appended")
