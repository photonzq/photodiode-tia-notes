"""Replace the bootstrap paragraphs of Section 3.5 (from '**Bootstrapping the photodiode.**' to the end of the
'**What a bootstrap needs.**' paragraph) with bootstrap_text.md.  Prints the old and new paragraph heads.  Applied once; a record."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

PART = Path(__file__).resolve().parents[1] / "parts" / "03_bandwidth.md"
BLOCK = Path(__file__).with_name("bootstrap_text.md")

raw = PART.read_bytes()
text = raw.decode("utf-8")
print("sha before", hashlib.sha256(raw).hexdigest()[:12], "CRLF", "\r\n" in text)
a = text.find("**Bootstrapping the photodiode.**")
k = text.find("**What a bootstrap needs.**", a)
b = text.find("\n", k)
if min(a, k, b) < 0 or text.count("**Bootstrapping the photodiode.**") != 1:
    sys.exit("anchors not found")
old = text[a:b]
new = BLOCK.read_text(encoding="utf-8").rstrip("\n")
print("old paragraphs:", [p[:40] for p in old.split("\n\n")])
print("new paragraphs:", [p[:40] for p in new.split("\n\n")])
text2 = text[:a] + new + text[b:]
PART.write_bytes(text2.encode("utf-8"))
print("sha after ", hashlib.sha256(text2.encode("utf-8")).hexdigest()[:12])
