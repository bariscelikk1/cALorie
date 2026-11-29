#!/usr/bin/env python3
"""Video-level bootstrap of the Macro F1 gain for the decoder fixes (reported, not judged; see improvement_cv_v1/PLAN.md).

Uses the parameters evaluate_cv_fixes.py chose (the same set for every held-out video).
Usage: bootstrap_cv49_v1.py REPO_ROOT SCORES_DIR OUT_JSON
"""
import json
import sys
from pathlib import Path

import numpy as np

from evaluate_cv_fixes import annotations, decode, load_scores, softmax
from score_long_video_test_v1 import LABELS, truth_at

root, scores, out = map(Path, sys.argv[1:4])
chosen = {"baseline": {}, "E2_viterbi": {"c": 8.0}, "E1E2_viterbi_asym": {"c": 8.0, "extra": 3.0}}
index = {label: i for i, label in enumerate(LABELS)}
counts = {m: [] for m in chosen}  # one 15x15 confusion matrix per video
for path in sorted(scores.glob("cv_*.npz")):
    vid = path.stem[3:]
    times, logits, gate = load_scores(path)
    truth, _, _ = truth_at(times, annotations(root, vid))
    for method, params in chosen.items():
        matrix = np.zeros((15, 15))
        for t, p in zip(truth, decode(method, params, softmax(logits), gate)):
            matrix[index[t], index[p]] += 1
        counts[method].append(matrix)


def macro_f1(matrix):
    return float(np.mean(2 * np.diag(matrix) / np.maximum(matrix.sum(0) + matrix.sum(1), 1)))


counts = {m: np.stack(v) for m, v in counts.items()}
n = len(counts["baseline"])
rng = np.random.default_rng(20261129)
samples = rng.integers(0, n, size=(2000, n))
result = {"videos": n, "resamples": 2000}
for method in chosen:
    result[method] = {"macro_f1": macro_f1(counts[method].sum(0))}
    if method != "baseline":
        delta = [macro_f1(counts[method][s].sum(0)) - macro_f1(counts["baseline"][s].sum(0)) for s in samples]
        result[method]["gain_95ci"] = [float(np.percentile(delta, q)) for q in (2.5, 97.5)]
out.write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
