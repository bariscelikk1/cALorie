#!/usr/bin/env python3
"""Score every long video with the Notebook 49 fold model that did not train on it (ml/data/improvement_cv_v1/PLAN.md).

Writes one `cv_<video_id>.npz` per video for evaluate_cv_fixes.py.
Usage: extract_cv49_scores.py REPO_ROOT OUT_DIR [--device mps]
"""
import argparse
import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import torch

from extract_window_scores import window_scores
from score_long_video_test_v1 import STREAMS, SUPPORTED, SmallTCN, load


def fold_model(path, fold, held_out, device):
    with zipfile.ZipFile(path) as z:
        meta = json.loads(z.read("run_metadata.json"))
        assert meta["held_out_fold"] == fold and not meta["dry_run"] and set(meta["held_out_videos"]) == held_out, path
        assert not held_out & set(meta["long_train_videos"]), "Held-out video was trained on"
        for line in z.read("SHA256SUMS.txt").decode().splitlines():
            expected, name = line.split("  ", 1)
            assert hashlib.sha256(z.read(name)).hexdigest() == expected, f"Checksum failed inside {path.name}: {name}"
        ck = load(z.read("models/seed_42_classifier.pt"), device)
        assert list(ck["supported_classes"]) == SUPPORTED
        cls = SmallTCN(100, 14).to(device)
        cls.load_state_dict(ck["exercise_state_dict"])
        gates = {}
        for stream, width in STREAMS.items():
            gate = SmallTCN(width, 2).to(device)
            gate.load_state_dict(load(z.read(f"models/seed_42_{stream}_gate.pt"), device)["state_dict"])
            gates[stream] = gate.eval()
    return cls.eval(), gates


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--device", default="cpu")
    args = ap.parse_args()
    device = torch.device(args.device)
    folds = {}
    for row in csv.DictReader((args.root / "ml/data/improvement_cv_v1/folds.csv").open()):
        folds.setdefault(int(row["fold"]), set()).add(row["video_id"])
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for fold, videos in sorted(folds.items()):
        model = fold_model(args.root / f"ml/artifacts/improvement_cv_v1/nb49_fold{fold}.zip", fold, videos, device)
        for vid in sorted(videos):
            found = sorted((args.root / "ml/artifacts").glob(f"long_video_*/long_video_*_v1_{vid}.zip"))
            assert len(found) == 1, (vid, found)
            with zipfile.ZipFile(found[0]) as z:
                pose = np.load(io.BytesIO(z.read(f"{vid}/pose.npz")))["landmarks"].astype(np.float32)
            times, logits, gate_logits = window_scores(pose, model, device)
            np.savez_compressed(args.out_dir / f"cv_{vid}.npz", time_s=times, cls_logits=logits,
                                **{f"gate_{s}": v for s, v in gate_logits.items()})
        print("fold", fold, "scored", len(videos), "videos", flush=True)


if __name__ == "__main__":
    main()
