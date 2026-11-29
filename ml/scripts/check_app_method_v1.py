#!/usr/bin/env python3
"""Score the web page's exact method (3-seed average, then Viterbi) on the 8 unused-by-v2 videos of new_classes_v1.

Rule: ml/data/new_classes_v1/PLAN.md. Also runs the page's rep/calorie summary on each timeline as a crash check.
Usage: check_app_method_v1.py REPO_ROOT OUT_DIR
"""
import argparse
import csv
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("root", type=Path)
ap.add_argument("out", type=Path)
args = ap.parse_args()
sys.path[:0] = [str(args.root.resolve() / "ml/app"), str(args.root.resolve() / "ml/scripts")]

import calorie_pipeline as cp  # noqa: E402
import reps_and_calories as rc  # noqa: E402
from score_long_video_test_v1 import metrics, smooth, truth_at  # noqa: E402

device = torch.device("cpu")
models = cp.load_final_model(device)
data = args.root / "ml/data/new_classes_v1"
videos = [r["video_id"] for r in csv.DictReader((data / "roles.csv").open()) if r["role"] == "train"]
frames = {k: [] for k in ("app_average", "seed42", "seed137", "seed2026", "old_decoder_average")}
smoke = {}
for vid in videos:
    with zipfile.ZipFile(args.root / f"ml/artifacts/long_video_new_classes_v1/long_video_new_classes_v1_{vid}.zip") as z:
        pose = np.load(io.BytesIO(z.read(f"{vid}/pose.npz")))["landmarks"].astype(np.float32)
    ann = pd.read_csv(data / "annotations" / f"{vid}.csv").sort_values("start_s").reset_index(drop=True)
    for name, used in (("app_average", models), ("seed42", models[:1]), ("seed137", models[1:2]), ("seed2026", models[2:])):
        times, probs, gate = cp.predict_windows(pose, used, device)
        truth, seg, guard = truth_at(times, ann)
        base = {"video_id": vid, "time_s": times, "truth": truth, "segment_type": seg, "guard": guard, "gate": gate}
        frames[name].append(pd.DataFrame({**base, "pred": cp.viterbi(probs, gate, cp.COST_IN, cp.COST_OUT)}))
        if name == "app_average":
            old = np.array([cp.SUPPORTED[e] if g >= 0.65 else "unknown" for e, g in zip(probs.argmax(1), gate)], dtype=object)
            frames["old_decoder_average"].append(pd.DataFrame({**base, "pred": smooth(old)}))
    summary = rc.summarize_exercises(cp.timeline(pose, "cpu", models), pose, 70.0, rc.EFFORT["Moderate"])
    smoke[vid] = {"exercises": int(len(summary)), "kcal": float(summary.kcal.sum()) if len(summary) else 0.0}
    print(vid, "done", smoke[vid], flush=True)

keys = ("macro_f1", "accuracy", "block_f1", "supported_called_unknown", "downtime_called_unknown")
scores = {name: {k: float(metrics(f)[k]) for k in keys} for name, f in frames.items()}
median = float(np.median([scores[s]["macro_f1"] for s in ("seed42", "seed137", "seed2026")]))
verdict = {"passes": bool(scores["app_average"]["macro_f1"] >= median), "single_seed_median_macro_f1": median,
           "videos": len(videos), "scores": scores, "page_summary_per_video": smoke}
args.out.mkdir(parents=True, exist_ok=True)
(args.out / "verdict.json").write_text(json.dumps(verdict, indent=2) + "\n")
print(json.dumps(verdict, indent=2))
