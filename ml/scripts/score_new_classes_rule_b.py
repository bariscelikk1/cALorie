#!/usr/bin/env python3
"""Rule B of ml/data/new_classes_v1/PLAN.md: final model v2, old decoder vs frozen Viterbi, on the 3 locked test videos.

One scoring. Viterbi settings come from Notebook 49 (switch cost 8, extra entry cost 3); nothing is chosen here.
Usage: score_new_classes_rule_b.py REPO_ROOT OUT_DIR [--device mps]
"""
import argparse
import hashlib
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from evaluate_cv_fixes import decode, softmax
from extract_window_scores import window_scores
from score_long_video_test_v1 import STREAMS, metrics, truth_at
from score_nb47_round2_v1 import SEEDS, nb47_models

OLD, NEW = ("baseline", {}), ("E1E2_viterbi_asym", {"c": 8.0, "extra": 3.0})


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--device", default="cpu")
    args = ap.parse_args()
    data, art = args.root / "ml/data/new_classes_v1", args.root / "ml/artifacts/long_video_new_classes_v1"
    lock = json.loads((data / "LOCK.json").read_text())
    for name, expected in lock["annotations"].items():
        assert sha(data / "annotations" / name) == expected, f"Lock broken: {name}"
    for vid, expected in lock["evidence"].items():
        assert sha(art / f"long_video_new_classes_v1_{vid}.zip") == expected, f"Lock broken: {vid}"

    zips = [args.root / f"ml/artifacts/long_video_round2_training_v1/nb47_seed{s}.zip" for s in SEEDS]
    models, _ = nb47_models(zips, torch.device(args.device))
    frames = {}  # (decoder, seed) -> {video: frame}
    for vid in lock["videos"]:
        with zipfile.ZipFile(art / f"long_video_new_classes_v1_{vid}.zip") as z:
            pose = np.load(io.BytesIO(z.read(f"{vid}/pose.npz")))["landmarks"].astype(np.float32)
        ann = pd.read_csv(data / "annotations" / f"{vid}.csv").sort_values("start_s").reset_index(drop=True)
        for seed, model in zip(SEEDS, models.values()):
            times, logits, gate_logits = window_scores(pose, model, torch.device(args.device))
            gate = np.mean([softmax(gate_logits[s])[:, 1] for s in STREAMS], axis=0)
            truth, seg, guard = truth_at(times, ann)
            for method, params in (OLD, NEW):
                frames.setdefault((method, seed), {})[vid] = pd.DataFrame(
                    {"video_id": vid, "time_s": times, "truth": truth, "segment_type": seg, "guard": guard,
                     "pred": decode(method, params, softmax(logits), gate), "gate": gate})

    keys = ("macro_f1", "accuracy", "block_f1", "supported_called_unknown", "downtime_called_unknown")
    pooled = {m: {k: float(np.median([metrics(list(frames[(m, s)].values()))[k] for s in SEEDS])) for k in keys} for m, _ in (OLD, NEW)}
    per_video = {v: {m: float(np.median([metrics([frames[(m, s)][v]])["macro_f1"] for s in SEEDS])) for m, _ in (OLD, NEW)} for v in lock["videos"]}
    old, new = pooled[OLD[0]], pooled[NEW[0]]
    better = sum(p[NEW[0]] > p[OLD[0]] for p in per_video.values())
    criteria = {"macro_f1_gain_at_least_2pp": new["macro_f1"] - old["macro_f1"] >= 0.02,
                "exercise_called_unknown_down_at_least_5pp": old["supported_called_unknown"] - new["supported_called_unknown"] >= 0.05,
                "rest_called_unknown_not_worse_than_5pp": old["downtime_called_unknown"] - new["downtime_called_unknown"] <= 0.05,
                "better_in_at_least_two_thirds_of_videos": better >= 2 * len(per_video) / 3}
    verdict = {"rule": "B", "passes": all(criteria.values()), "criteria": {k: bool(v) for k, v in criteria.items()},
               "old_decoder": old, "viterbi": new, "per_video_macro_f1": per_video, "videos_better": better, "videos": len(per_video)}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "verdict.json").write_text(json.dumps(verdict, indent=2) + "\n")
    for (method, seed), by_video in frames.items():
        pd.concat(by_video.values()).to_csv(args.out / f"timeline_{method}_seed{seed}.csv.gz", index=False)
    print(json.dumps(verdict, indent=2))


if __name__ == "__main__":
    main()
