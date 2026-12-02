"""List the note's figures: number, image file, caption (one-off, for the figure inspection)."""
import json
import re
import sys
from pathlib import Path

note = Path(sys.argv[1])
out = Path(sys.argv[2])
lines = note.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
figs = []
for i, line in enumerate(lines):
    m = re.match(r"^!\[Figure (\d+)\]\((figures/[^)]+)\)", line)
    if not m:
        continue
    cap = ""
    for j in range(i + 1, min(i + 6, len(lines))):
        if lines[j].startswith("*Figure " + m.group(1) + "."):
            cap = lines[j].strip("*")
            break
    # section heading above
    sec = ""
    for j in range(i, 0, -1):
        if lines[j].startswith("#"):
            sec = lines[j].lstrip("#").strip()
            break
    figs.append(dict(n=int(m.group(1)), file=m.group(2), line=i + 1, section=sec, caption=cap))
out.write_text(json.dumps(figs, indent=1, ensure_ascii=False), encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8")
for f in figs:
    print(f"{f['n']:>2}  {f['file']:<52} L{f['line']:<5} {f['section'][:48]}")
