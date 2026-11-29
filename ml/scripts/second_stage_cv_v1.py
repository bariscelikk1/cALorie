#!/usr/bin/env python3
"""E7 of ml/data/improvement_cv_v1/PLAN.md: small second-stage TCN on saved out-of-fold window scores vs frozen Viterbi.

All settings are fixed in the plan; nothing is chosen here.
Usage: second_stage_cv_v1.py REPO_ROOT OUT_DIR
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import recall_score
from torch import nn
from torch.nn import functional as F

from evaluate_cv_fixes import annotations, decode, frame, softmax
from score_long_video_test_v1 import LABELS, STREAMS, metrics, truth_at

SEEDS, EPOCHS, LR, SMOOTH = (42, 137, 2026), 40, 1e-3, 0.15
CONTROL = ("E1E2_viterbi_asym", {"c": 8.0, "extra": 3.0})
WEAK = ["tricep_extension", "lateral_raise", "bicep_curl", "dumbbell_row", "shoulder_press", "bench_press"]


class Layer(nn.Module):
    def __init__(self, width, dilation):
        super().__init__()
        self.net = nn.Sequential(nn.Conv1d(width, width, 3, padding=dilation, dilation=dilation), nn.ReLU(),
                                 nn.Conv1d(width, width, 1), nn.Dropout(0.3))

    def forward(self, x):
        return x + self.net(x)


def stage(cin):
    return nn.Sequential(nn.Conv1d(cin, 32, 1), *[Layer(32, 2 ** i) for i in range(6)], nn.Conv1d(32, len(LABELS), 1))


class TwoStage(nn.Module):
    def __init__(self):
        super().__init__()
        self.first, self.second = stage(17), stage(len(LABELS))

    def forward(self, x):
        a = self.first(x)
        return a, self.second(a.softmax(1))


def loss_fn(outputs, target):
    total = 0.0
    for out in outputs:
        logp = out.log_softmax(1)
        step = (logp[:, :, 1:] - logp.detach()[:, :, :-1]) ** 2
        total = total + F.cross_entropy(out, target) + SMOOTH * step.clamp(max=16).mean()
    return total


def train(videos, data, seed):
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    model = TwoStage()
    opt = torch.optim.Adam(model.parameters(), lr=LR)
    for _ in range(EPOCHS):
        for i in rng.permutation(len(videos)):
            d = data[videos[i]]
            opt.zero_grad()
            loss_fn(model(d["x"]), d["y"]).backward()
            opt.step()
    return model.eval()


def weak_recall(frames):
    t = np.concatenate([f.truth.to_numpy(object) for f in frames])
    p = np.concatenate([f.pred.to_numpy(object) for f in frames])
    return float(recall_score(t, p, labels=WEAK, average="macro", zero_division=0))


def summary(frames):
    return {**metrics(frames), "weak_recall": weak_recall(frames)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("out", type=Path)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    folds = {r["video_id"]: int(r["fold"]) for r in csv.DictReader((args.root / "ml/data/improvement_cv_v1/folds.csv").open())}
    data = {}
    for vid in sorted(folds):
        z = np.load(args.root / f"ml/artifacts/improvement_cv_v1/window_scores/cv_{vid}.npz")
        cls_p = softmax(z["cls_logits"])
        gates = [softmax(z[f"gate_{s}"])[:, 1] for s in STREAMS]
        truth, seg, guard = truth_at(z["time_s"], annotations(args.root, vid))
        x = np.concatenate([cls_p, np.stack(gates, 1)], 1).T[None].astype(np.float32)
        data[vid] = {"x": torch.from_numpy(x), "y": torch.tensor([[LABELS.index(t) for t in truth]]), "time": z["time_s"],
                     "truth": truth, "seg": seg, "guard": guard, "cls_p": cls_p, "gate": np.mean(gates, 0)}

    def as_frame(vid, pred):
        d = data[vid]
        return frame(vid, d["time"], d["truth"], d["seg"], d["guard"], pred, d["gate"])

    control = {v: as_frame(v, decode(*CONTROL, d["cls_p"], d["gate"])) for v, d in data.items()}
    runs = {}
    for seed in SEEDS:
        runs[seed] = {}
        for fold in sorted(set(folds.values())):
            model = train([v for v in data if folds[v] != fold], data, seed)
            with torch.no_grad():
                for v in (v for v in data if folds[v] == fold):
                    pred = model(data[v]["x"])[1][0].argmax(0).numpy()
                    runs[seed][v] = as_frame(v, np.array([LABELS[i] for i in pred], dtype=object))
            print(f"seed {seed} fold {fold} done", flush=True)

    vids = sorted(data)
    base = summary([control[v] for v in vids])
    per_seed = [summary([runs[s][v] for v in vids]) for s in SEEDS]
    new = {k: float(np.median([m[k] for m in per_seed])) for k in base}
    f1 = lambda f: metrics([f])["macro_f1"]
    wins = float(np.mean([np.median([f1(runs[s][v]) for s in SEEDS]) > f1(control[v]) for v in vids]))
    criteria = {"macro_f1_gain_at_least_2pp": new["macro_f1"] - base["macro_f1"] >= 0.02,
                "weak_recall_not_worse_than_3pp": base["weak_recall"] - new["weak_recall"] <= 0.03,
                "exercise_called_unknown_not_worse_than_3pp": new["supported_called_unknown"] - base["supported_called_unknown"] <= 0.03,
                "rest_called_unknown_not_worse_than_5pp": base["downtime_called_unknown"] - new["downtime_called_unknown"] <= 0.05,
                "better_in_at_least_60pct_of_videos": wins >= 0.60}
    rng = np.random.default_rng(0)
    diffs = []
    for _ in range(500):
        pick = [vids[i] for i in rng.integers(0, len(vids), len(vids))]
        diffs.append(np.median([metrics([runs[s][v] for v in pick])["macro_f1"] for s in SEEDS]) - metrics([control[v] for v in pick])["macro_f1"])
    verdict = {"rule": "E7", "passes": bool(all(criteria.values())), "criteria": {k: bool(v) for k, v in criteria.items()},
               "control_viterbi": base, "second_stage_median": new, "second_stage_per_seed_macro_f1": [m["macro_f1"] for m in per_seed],
               "win_rate": wins, "macro_f1_gain_95_interval": [float(np.percentile(diffs, q)) for q in (2.5, 97.5)], "videos": len(vids)}
    (args.out / "verdict.json").write_text(json.dumps(verdict, indent=2) + "\n")
    print(json.dumps(verdict, indent=2))


if __name__ == "__main__":
    main()
