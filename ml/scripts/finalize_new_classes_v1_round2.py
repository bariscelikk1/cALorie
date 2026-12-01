#!/usr/bin/env python3
"""Rounds 2 and 3 of ml/data/new_classes_v1/PLAN.md: check the new labels, count class minutes over everything, lock the new test videos.

Roles come from candidates.csv (round 1) and candidates_round2.csv, plus the replacements recorded in PLAN.md (a rejected video is
replaced by the next one in the fixed order). Round 1's lock (LOCK.json) must stay unchanged; the new test videos go into LOCK_round2.json.
"""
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
CLASSES = {
    "front_raise": {"front_raise", "front_raises", "dumbbell_front_raise", "alternating_front_raise", "single_arm_front_raise", "underhand_front_raise"},
    "rear_delt_fly": {"bent_over_reverse_fly", "rear_delt_fly", "dumbbell_rear_delt_fly", "rear_delt_flyes", "reverse_fly", "single_arm_rear_delt_fly"},
}
REPLACEMENT_ROLES = {"R_FZKjzd3_E": "test", "Ke_Dwxlp4Bw": "train", "lpc3tnwBReg": "train",  # PLAN.md, 2026-12-02
                     "Df2lgTEd7kw": "train", "HePh1dLVxgA": "train"}  # round 3 replacements, PLAN.md, 2026-12-02


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


roles = {}
for name in ("candidates.csv", "candidates_round2.csv", "candidates_round3.csv"):
    roles.update({r["video_id"]: r["role"] for r in csv.DictReader((DATA / name).open()) if r["role"]})
roles.update(REPLACEMENT_ROLES)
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
                seconds, videos = minutes.setdefault((name, role), [0.0, set()])
                minutes[(name, role)][0] = seconds + float(r["end_s"]) - float(r["start_s"])
                videos.add(path.stem)
summary = {f"{name}_{role}": {"minutes": round(s / 60, 1), "videos": len(v)} for (name, role), (s, v) in sorted(minutes.items())}
for name in CLASSES:
    train = summary.get(f"{name}_train", {"minutes": 0})["minutes"]
    test = summary.get(f"{name}_test", {"minutes": 0, "videos": 0})
    summary[f"{name}_verdict"] = {"trained_in_this_run": train >= 20, "judged_on_test": train >= 20 and test["minutes"] >= 3 and test["videos"] >= 2}

old = json.loads((DATA / "LOCK.json").read_text())
assert all(sha(DATA / "annotations" / n) == h for n, h in old["annotations"].items()), "Round 1 lock broken"
new_ids = sorted(v for v, r in kept.items() if r == "test" and v not in old["videos"])
lock = {"locked_on": "2026-12-02", "round": 2, "videos": new_ids,
        "annotations": {f"{v}.csv": sha(DATA / "annotations" / f"{v}.csv") for v in new_ids},
        "evidence": {v: sha(ART / f"long_video_new_classes_v1_{v}.zip") for v in new_ids}}
lock_path = DATA / "LOCK_round2.json"
if lock_path.exists():
    prev = json.loads(lock_path.read_text())
    assert prev["annotations"] == lock["annotations"] and prev["evidence"] == lock["evidence"], "Round 2 lock broken"
else:
    lock_path.write_text(json.dumps(lock, indent=2) + "\n")
(DATA / "class_minutes_round2.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
print("new test:", new_ids, "| train videos:", sum(r == "train" for r in kept.values()), "| test videos:", sum(r == "test" for r in kept.values()))
