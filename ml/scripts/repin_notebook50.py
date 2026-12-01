#!/usr/bin/env python3
"""Point the Notebook 50 fold notebooks at the republished repository.

The repository was republished on 2026-11-29 as one commit, so the old commit pins do not exist and rewritten ZIPs have new
checksums. This changes only the pinned commits and the SHA-256 values of the inputs; training code is left as it was.
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUBLIC_COMMIT = "e84a3ceb649867ea80ed5c1d7c78bd160403462e"  # first commit of the public repository
COMMIT_LINE = re.compile(r'^(\w+_COMMIT = )"[0-9a-f]{40}"', re.M)
INPUT_LINE = re.compile(r'(\(\w+_COMMIT, "([^"]+)", ")([0-9a-f]{64})(")')


def digest(relative):
    return hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()


for fold in range(5):
    path = ROOT / f"ml/notebooks/50_wide512_fold{fold}.ipynb"
    notebook = json.loads(path.read_text())
    commits = inputs = changed = 0
    for cell in notebook["cells"]:
        source = "".join(cell["source"])
        source, n = COMMIT_LINE.subn(rf'\g<1>"{PUBLIC_COMMIT}"', source)
        commits += n

        def repin(match):
            global changed
            new = digest(match.group(2))
            changed += new != match.group(3)
            return match.group(1) + new + match.group(4)

        source, n = INPUT_LINE.subn(repin, source)
        inputs += n
        cell["source"] = source.splitlines(True)
    assert commits == 5 and inputs > 100, (fold, commits, inputs)
    path.write_text(json.dumps(notebook, indent=1, ensure_ascii=False) + "\n")
    print(f"fold {fold}: {commits} commit pins, {inputs} inputs, {changed} checksums changed")
