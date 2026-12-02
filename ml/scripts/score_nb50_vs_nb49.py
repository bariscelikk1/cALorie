#!/usr/bin/env python3
"""E6 of ml/data/improvement_cv_v1/PLAN.md: wide TCN (Notebook 50) against the small TCN (Notebook 49), out-of-fold, old decoder.

Scores every held-out video with the Notebook 50 fold model that did not train on it, then applies the five predeclared criteria
(pooled over the videos scored; seed 42 only). The verdict is only a verdict when all five folds (44 videos) are present;
otherwise the output says `partial_not_a_verdict`. Nothing here is tuned.
Usage: score_nb50_vs_nb49.py REPO_ROOT ZIP_DIR OUT_DIR [--device mps]
"""
import argparse
import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn

from evaluate_cv_fixes import annotations, decode, frame, load_scores
from extract_window_scores import window_scores
from score_long_video_test_v1 import SUPPORTED, STREAMS, TemporalBlock, load, metrics, truth_at

WEAK = ["tricep_extension", "lateral_raise", "bicep_curl", "dumbbell_row", "shoulder_press", "bench_press"]


class WideTCN(nn.Module):
    """Same blocks as SmallTCN, widths 128-256-384-512 (copied from Notebook 50)."""

    def __init__(self, features, classes):
        super().__init__()
        blocks, current = [], features
        for level, out in enumerate([128, 256, 384, 512]):
            blocks.append(TemporalBlock(current, out, 2 ** level))
            current = out
        self.features, self.classifier = nn.Sequential(*blocks), nn.Linear(current, classes)

    def forward(self, x):
        return self.classifier(self.features(x).mean(-1))


def fold_model(path, fold, held_out, device):
    with zipfile.ZipFile(path) as z:
        meta = json.loads(z.read("run_metadata.json"))
        assert meta["held_out_fold"] == fold and not meta["dry_run"] and set(meta["held_out_videos"]) == held_out, path
        assert meta["architecture"].startswith("WideTCN"), meta["architecture"]
        assert not held_out & set(meta["long_train_videos"]), "Held-out video was trained on"
        for line in z.read("SHA256SUMS.txt").decode().splitlines():
            expected, name = line.split("  ", 1)
            assert hashlib.sha256(z.read(name)).hexdigest() == expected, f"Checksum failed inside {path.name}: {name}"
        ck = load(z.read("models/seed_42_classifier.pt"), device)
        assert list(ck["supported_classes"]) == SUPPORTED
        cls = WideTCN(100, 14).to(device)
        cls.load_state_dict(ck["exercise_state_dict"])
        gates = {}
        for stream, width in STREAMS.items():
            gate = WideTCN(width, 2).to(device)
            gate.load_state_dict(load(z.read(f"models/seed_42_{stream}_gate.pt"), device)["state_dict"])
            gates[stream] = gate.eval()
    return cls.eval(), gates


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("zips", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--device", default="cpu")
    args = ap.parse_args()
    device = torch.device(args.device)
    folds = {}
    for row in csv.DictReader((args.root / "ml/data/improvement_cv_v1/folds.csv").open()):
        folds.setdefault(int(row["fold"]), set()).add(row["video_id"])
    have = sorted(k for k in folds if (args.zips / f"nb50_fold{k}.zip").exists())
    scores = args.out / "window_scores_nb50"
    scores.mkdir(parents=True, exist_ok=True)
    for k in have:
        model = fold_model(args.zips / f"nb50_fold{k}.zip", k, folds[k], device)
        for vid in sorted(folds[k]):
            target = scores / f"cv_{vid}.npz"
            if target.exists():
                continue
            found = sorted((args.root / "ml/artifacts").glob(f"long_video_*/long_video_*_v1_{vid}.zip"))
            assert len(found) == 1, (vid, found)
            with zipfile.ZipFile(found[0]) as z:
                pose = np.load(io.BytesIO(z.read(f"{vid}/pose.npz")))["landmarks"].astype(np.float32)
            times, logits, gate_logits = window_scores(pose, model, device)
            np.savez_compressed(target, time_s=times, cls_logits=logits, **{f"gate_{s}": v for s, v in gate_logits.items()})
        print("fold", k, "scored", len(folds[k]), "videos", flush=True)

    vids = sorted(v for k in have for v in folds[k])
    old_scores = args.root / "ml/artifacts/improvement_cv_v1/window_scores"
    frames = {"nb49": {}, "nb50": {}}
    for arm, folder in (("nb49", old_scores), ("nb50", scores)):
        for v in vids:
            times, logits, gate = load_scores(folder / f"cv_{v}.npz")
            probs = np.exp(logits - logits.max(1, keepdims=True))
            probs /= probs.sum(1, keepdims=True)
            truth, seg, guard = truth_at(times, annotations(args.root, v))
            frames[arm][v] = frame(v, times, truth, seg, guard, decode("baseline", {}, probs, gate), gate)
    m = {arm: metrics([frames[arm][v] for v in vids]) for arm in frames}
    weak = {arm: float(np.mean([m[arm][f"recall__{w}"] for w in WEAK])) for arm in m}
    wins = float(np.mean([metrics([frames["nb50"][v]])["macro_f1"] > metrics([frames["nb49"][v]])["macro_f1"] for v in vids]))
    criteria = {"macro_f1_gain_at_least_2pp": m["nb50"]["macro_f1"] - m["nb49"]["macro_f1"] >= 0.02,
                "weak_class_recall_not_worse_than_3pp": weak["nb49"] - weak["nb50"] <= 0.03,
                "exercise_called_unknown_not_worse_than_3pp": m["nb50"]["supported_called_unknown"] - m["nb49"]["supported_called_unknown"] <= 0.03,
                "rest_called_unknown_not_worse_than_5pp": m["nb49"]["downtime_called_unknown"] - m["nb50"]["downtime_called_unknown"] <= 0.05,
                "better_in_at_least_60pct_of_videos": wins >= 0.60}
    rng = np.random.default_rng(20261202)
    diffs = []
    for _ in range(1000):
        pick = [vids[i] for i in rng.integers(0, len(vids), len(vids))]
        diffs.append(metrics([frames["nb50"][v] for v in pick])["macro_f1"] - metrics([frames["nb49"][v] for v in pick])["macro_f1"])
    complete = len(vids) == 44
    verdict = {"rule": "E6 (ml/data/improvement_cv_v1/PLAN.md)", "folds_present": have, "videos": len(vids), "complete": complete,
               "verdict": ("keep_small_model" if not all(criteria.values()) else "wide_passes") if complete else "partial_not_a_verdict",
               "criteria": {k: bool(v) for k, v in criteria.items()}, "win_rate": wins,
               "nb49_small": {k: float(m["nb49"][k]) for k in ("macro_f1", "accuracy", "supported_called_unknown", "downtime_called_unknown")} | {"weak_recall": weak["nb49"]},
               "nb50_wide": {k: float(m["nb50"][k]) for k in ("macro_f1", "accuracy", "supported_called_unknown", "downtime_called_unknown")} | {"weak_recall": weak["nb50"]},
               "macro_f1_gain": float(m["nb50"]["macro_f1"] - m["nb49"]["macro_f1"]),
               "macro_f1_gain_bootstrap_95ci_reported_only": [float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))],
               "per_fold_macro_f1_gain": {str(k): float(metrics([frames["nb50"][v] for v in sorted(folds[k])])["macro_f1"]
                                                         - metrics([frames["nb49"][v] for v in sorted(folds[k])])["macro_f1"]) for k in have}}
    (args.out / "verdict.json").write_text(json.dumps(verdict, indent=2) + "\n")
    print(json.dumps(verdict, indent=2))


if __name__ == "__main__":
    main()
