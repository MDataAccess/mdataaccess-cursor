"""Compare the pinned v1 selector and the current revision with a fixed browser control."""
import argparse
import importlib.util
from pathlib import Path
import read_evidence_holdout as harness
import read_evidence as revision

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("version", choices=("original", "revised"))
p.add_argument("questions", type=Path)
p.add_argument("snapshots", type=Path)
p.add_argument("output", type=Path)
p.add_argument("--original", required=True, type=Path)
p.add_argument("--chromium", default="/usr/bin/chromium")
a = p.parse_args()
spec = importlib.util.spec_from_file_location("evidence_v1", a.original)
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
harness._SHAPES = original._SHAPES
harness._passages = original._passages
if a.version == "original":
    harness.select_evidence = original.select_evidence
else:
    # The revised selector infers anchors itself. The original browser arm stays fixed.
    harness.auto_anchor = lambda _question: "(inferred)"
    harness.select_evidence = lambda response, question, _anchors, shape: revision.select_question_evidence(
        response, question, shape
    )
harness.freeze_lookup(a.questions, a.snapshots, a.output, a.chromium)
