#!/usr/bin/env python3
"""Check the new-classes v1 labels, count class minutes, and lock the test set by SHA-256 (ml/data/new_classes_v1/PLAN.md)."""
import csv
import glob
import hashlib
import io
import json
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DATA, ART = ROOT / "ml/data/new_classes_v1", ROOT / "ml/artifacts/long_video_new_classes_v1"
CLASSES = {  # fine labels counted (PLAN.md and its 2026-11-29 amendment)
    "front_raise": {"front_raise", "front_raises", "dumbbell_front_raise", "alternating_front_raise", "single_arm_front_raise", "underhand_front_raise"},
    "rear_delt_fly": {"bent_over_reverse_fly", "rear_delt_fly", "dumbbell_rear_delt_fly", "rear_delt_flyes", "reverse_fly", "single_arm_rear_delt_fly"},
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


roles = {r["video_id"]: r["role"] for r in csv.DictReader((DATA / "candidates.csv").open()) if r["role"]}
kept = {r["video_id"]: roles[r["video_id"]] for r in csv.DictReader((DATA / "screening.csv").open()) if r["verdict"] == "keep"}
assert sorted(kept) == sorted(p.stem for p in (DATA / "annotations").glob("*.csv")), "kept videos and label files differ"
with (DATA / "roles.csv").open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["video_id", "role"])
    w.writerows(sorted(kept.items()))

for vid in kept:
    rows = list(csv.DictReader((DATA / "annotations" / f"{vid}.csv").open()))
    with zipfile.ZipFile(ART / f"long_video_new_classes_v1_{vid}.zip") as z:
        total = len(np.load(io.BytesIO(z.read(f"{vid}/pose.npz")))["landmarks"]) / 15
    assert float(rows[0]["start_s"]) == 0 and abs(float(rows[-1]["end_s"]) - total) < 0.2, vid
    assert all(float(a["end_s"]) == float(b["start_s"]) and float(a["end_s"]) > float(a["start_s"]) for a, b in zip(rows, rows[1:])), vid
    assert all(r["split"] == kept[vid] and r["video_id"] == vid for r in rows), vid

paths = [Path(p) for p in glob.glob(str(ROOT / "ml/data/long_video_*/annotations/*.csv"))] + sorted((DATA / "annotations").glob("*.csv"))
minutes = {}
for path in paths:
    role = kept.get(path.stem, "train") if path.parent.parent == DATA else "train"
    for r in csv.DictReader(path.open()):
        if r["segment_type"] != "exercise":
            continue
        for name, labels in CLASSES.items():
            if r["fine_label"] in labels:
                key = (name, role)
                seconds, videos = minutes.setdefault(key, [0.0, set()])
                minutes[key][0] = seconds + float(r["end_s"]) - float(r["start_s"])
                videos.add(path.stem)
summary = {f"{name}_{role}": {"minutes": round(s / 60, 1), "videos": len(v)} for (name, role), (s, v) in sorted(minutes.items())}
for name in CLASSES:
    train = summary.get(f"{name}_train", {"minutes": 0})["minutes"]
    test = summary.get(f"{name}_test", {"minutes": 0, "videos": 0})
    summary[f"{name}_verdict"] = {"trained_in_this_run": train >= 20, "judged_on_test": train >= 20 and test["minutes"] >= 3 and test["videos"] >= 2}

test_ids = sorted(v for v, r in kept.items() if r == "test")
lock = {"locked_on": "2026-11-29", "videos": test_ids,
        "annotations": {f"{v}.csv": sha(DATA / "annotations" / f"{v}.csv") for v in test_ids},
        "evidence": {v: sha(ART / f"long_video_new_classes_v1_{v}.zip") for v in test_ids}}
lock_path = DATA / "LOCK.json"
if lock_path.exists():
    old = json.loads(lock_path.read_text())
    assert old["annotations"] == lock["annotations"] and old["evidence"] == lock["evidence"], "Lock broken"
else:
    lock_path.write_text(json.dumps(lock, indent=2) + "\n")
(DATA / "class_minutes.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
print("test:", test_ids, "| train:", sum(r == "train" for r in kept.values()))
