#!/usr/bin/env python3
"""Build Notebook 52: final model v2's recipe plus the round 4 and 5 training videos, against frozen v2 (rule E8).

Rule: ml/data/new_data_train_v1/PLAN.md. Forked from Notebook 47 (the v2 recipe). Changes from Notebook 47, and only these:
  - training videos: the exact 32 long videos v2 trained on plus the 9 new training videos (8 round 4, 1 round 5);
  - test videos: the 3 locked new videos (2 round 4, 1 round 5), scored once; the control is final model v2 (frozen);
  - scoring follows rule E8 (Viterbi judged, old decoder reported). Classes are unchanged (14 plus unknown).
Inputs are pinned to the current git HEAD, which must already be pushed, and every checksum is recomputed from the working tree.
Documented exception: the round 4 and 5 labels fail `audit_timeline_annotations.py --strict` (coarse boundaries); see the plan.
"""
import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "ml/notebooks/47_long_video_round2.ipynb"
OUT = ROOT / "ml/notebooks/52_new_data_round45.ipynb"
ROUNDS = {4: "ml/data/long_video_round4_v1", 5: "ml/data/long_video_round5_v1"}
ART = {4: "ml/artifacts/long_video_round4_v1/long_video_round4_v1_{vid}.zip", 5: "ml/artifacts/long_video_round5_v1/long_video_round5_v1_{vid}.zip"}

subprocess.run(["git", "-C", str(ROOT), "diff", "--quiet", "--", "ml/data", "ml/artifacts", "ml/scripts"], check=True)
COMMIT = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()


def sha(relative):
    return hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()


role_of, round_of = {}, {}
for r, d in ROUNDS.items():
    for row in csv.DictReader((ROOT / d / "roles.csv").open()):
        role_of[row["video_id"]], round_of[row["video_id"]] = row["role"], r
NEW_TRAIN = sorted(v for v, r in role_of.items() if r == "train")
NEW_TEST = sorted(v for v, r in role_of.items() if r == "test")
assert (len(NEW_TRAIN), len(NEW_TEST)) == (9, 3), (len(NEW_TRAIN), len(NEW_TEST))
lock_videos = sorted(k[:-4] for r, d in ROUNDS.items() for k in json.loads((ROOT / d / "LOCK.json").read_text())["annotations"])
assert lock_videos == NEW_TEST, (lock_videos, NEW_TEST)


def art(v):
    return ART[round_of[v]].format(vid=v)


def ann(v):
    return f"{ROUNDS[round_of[v]]}/annotations/{v}.csv"


def patch(source, old, new, count=1):
    assert source.count(old) == count, (source.count(old), old[:80])
    return source.replace(old, new)


nb = json.loads(SRC.read_text())
cells = nb["cells"]
text = lambda i: "".join(cells[i]["source"])


def put(i, source):
    cells[i]["source"] = source.splitlines(True)


# ---- cell 0: description
put(0, f"""# cALorie Notebook 52 — final model v2 recipe plus the round 4 and 5 videos

**Runtime: T4 GPU on Colab. Run all.** Output: `calorie_new_data_round45_report.zip`.

Runs rule E8 in `ml/data/new_data_train_v1/PLAN.md` once. Final model v2's recipe (Notebook 47), unchanged, trained on the 32 long videos v2
used plus {len(NEW_TRAIN)} new training videos. Seeds 42, 137, 2026.

- Control: final model v2 (frozen). One scoring on the {len(NEW_TEST)} locked new test videos, Viterbi decoder judged and old decoder reported.
- Nothing is tuned. The labels are one pass by Claude from stills and were not reviewed by a person. They fail the strict annotation audit
  (boundaries only accurate to about 5-10 s); training on them is a documented exception decided by the user. The report says so.
- Input commit: `{COMMIT}`.
""")

# ---- cell 2: setup and video lists
s = text(2)
s = patch(s, 'STAGE = "long_video_round2"', 'STAGE = "new_data_round45"')
s = patch(s, "    LONG_TRAIN = ROUND1_TRAIN_IDS + ROUND1_DEV_IDS + ROUND1_TEST_IDS + ROUND2_TRAIN_IDS\n    LONG_TEST = ROUND2_TEST_IDS\n",
          f"""    V2_LONG_TRAIN = ROUND1_TRAIN_IDS + ROUND1_DEV_IDS + ROUND1_TEST_IDS + ROUND2_TRAIN_IDS  # the exact 32 videos v2 trained on
    assert len(V2_LONG_TRAIN) == 32
    NEW_TRAIN_VIDEOS = {NEW_TRAIN!r}
    NEW_TEST_VIDEOS = {NEW_TEST!r}
    LONG_TRAIN = V2_LONG_TRAIN + NEW_TRAIN_VIDEOS
    LONG_TEST = NEW_TEST_VIDEOS
""")
put(2, s)

# ---- cell 4: inputs (re-pin every commit, recompute every checksum, add the new inputs)
s = text(4)
s = re.sub(r'^(\w+_COMMIT = )"[0-9a-f]{40}"', rf'\g<1>"{COMMIT}"', s, flags=re.M)
n_commits = len(re.findall(r'^\w+_COMMIT = "' + COMMIT + '"', s, re.M))
assert n_commits == 5, n_commits
changed = [0]


def repin(match):
    new = sha(match.group(2))
    changed[0] += new != match.group(3)
    return match.group(1) + new + match.group(4)


s, n_inputs = re.subn(r'(\(\w+_COMMIT, "([^"]+)", ")([0-9a-f]{64})(")', repin, s)
extra = []
for vid in NEW_TRAIN + NEW_TEST:
    extra.append(f'    "long_{vid}.zip": (LONG_COMMIT, "{art(vid)}", "{sha(art(vid))}"),')
    extra.append(f'    "long_ann_{vid}.csv": (LONG_COMMIT, "{ann(vid)}", "{sha(ann(vid))}"),')
for r, d in ROUNDS.items():
    extra.append(f'    "new_lock_round{r}.json": (LONG_COMMIT, "{d}/LOCK.json", "{sha(d + "/LOCK.json")}"),')
for seed in (42, 137, 2026):
    for part in ("classifier", "joint_gate", "bone_gate", "velocity_gate"):
        rel = f"ml/artifacts/final_model_v2/models/seed_{seed}_{part}.pt"
        extra.append(f'    "v2_seed_{seed}_{part}.pt": (LONG_COMMIT, "{rel}", "{sha(rel)}"),')
marker = "}\nassert not any(\"youtube_creator_benchmark\""
s = patch(s, marker, "\n".join(extra) + "\n" + marker)
put(4, s)

# ---- cell 10: lock checks for the new test videos
s = text(10)
old_lock = s[s.index("if ROUND2_READY:\n    lock = json.loads"):s.index("def long_pose(vid):")]
s = patch(s, old_lock, """lock_annotations, lock_evidence = {}, {}
for lock_name in ("new_lock_round4.json", "new_lock_round5.json"):
    lock = json.loads(Path(PATHS[lock_name]).read_text())
    lock_annotations.update(lock["annotations"]); lock_evidence.update(lock["evidence"])
assert sorted(lock_annotations) == sorted(v + ".csv" for v in LONG_TEST), "Locked test videos differ from the notebook's test list"
for vid in LONG_TEST:
    assert sha256(PATHS[f"long_ann_{vid}.csv"]) == lock_annotations[vid + ".csv"], f"Lock broken: annotation {vid}"
    assert sha256(PATHS[f"long_{vid}.zip"]) == lock_evidence[vid], f"Lock broken: evidence {vid}"
print("New-data test lock verified for", len(LONG_TEST), "videos")


""")
put(10, s)

# ---- cells 17-22: control, treatment, rule E8 (written for this plan)
cells[17]["source"] = ["## Control: final model v2 (frozen), and the scoring helpers\n"]
put(18, '''VITERBI_COST_IN, VITERBI_COST_OUT = 7.0, 4.0  # frozen from Notebook 49 / ml/data/improvement_cv_v1 (switch cost 8, extra entry cost 3)


def viterbi_path(class_prob, gate, names, cost_in=VITERBI_COST_IN, cost_out=VITERBI_COST_OUT):
    """Best path over the exercise names plus unknown (copy of ml/scripts/evaluate_cv_fixes.viterbi)."""
    labels_k = list(names) + ["unknown"]
    n, eps = len(gate), 1e-6
    g = np.clip(gate, eps, 1 - eps)
    emit = np.concatenate([np.log(g[:, None] * np.clip(class_prob, eps, 1)), np.log(1 - g)[:, None]], axis=1)
    k = emit.shape[1]
    trans = np.zeros((k, k))
    trans[:k - 1, :k - 1] = cost_in + cost_out
    trans[k - 1, :k - 1] = cost_in
    trans[:k - 1, k - 1] = cost_out
    np.fill_diagonal(trans, 0.0)
    score, back = emit[0].copy(), np.zeros((n, k), dtype=np.int16)
    for t in range(1, n):
        cand = score[:, None] - trans
        back[t] = cand.argmax(0)
        score = cand.max(0) + emit[t]
    path = np.empty(n, dtype=np.int16)
    path[-1] = score.argmax()
    for t in range(n - 1, 0, -1):
        path[t - 1] = back[t, path[t]]
    return np.array([labels_k[i] for i in path], dtype=object)


def old_decoder(class_prob, gate, names):
    raw = np.array([names[e] if g >= FIXED_THRESHOLD else "unknown" for e, g in zip(class_prob.argmax(1), gate)], dtype=object)
    return lvscore.smooth(raw)


def window_probs(pose, model, batch=256):
    """Same dense windows as score_long_video_test_v1.predict, but returns class probabilities and the fused gate score."""
    cls, gates = model
    centers = np.arange(0, len(pose), lvscore.STEP)
    probs, scores = [], []
    with torch.no_grad():
        for i in range(0, len(centers), batch):
            idx = [np.clip(np.arange(c - lvscore.WINDOW // 2, c + lvscore.WINDOW // 2), 0, len(pose) - 1) for c in centers[i:i + batch]]
            wins = [pose[j] for j in idx]
            x = torch.from_numpy(np.stack([lvscore.features(w) for w in wins]).transpose(0, 2, 1).astype(np.float32)).to(DEVICE)
            probs.append(cls(x).softmax(1).cpu().numpy())
            scores.append(np.mean([gates[s](torch.from_numpy(np.stack([lvscore.stream(w, s) for w in wins]).transpose(0, 2, 1).astype(np.float32)).to(DEVICE)).softmax(1)[:, 1].cpu().numpy()
                                   for s in STREAMS], axis=0))
    return centers / lvscore.FPS, np.concatenate(probs), np.concatenate(scores)


def build_arm(classifier_state, gate_states, classes):
    cls = SmallTCN(FEATURE_DIM, len(classes)).to(DEVICE); cls.load_state_dict(classifier_state); cls.eval()
    gates = {}
    for s in STREAMS:
        g = SmallTCN(STREAMS[s], 2).to(DEVICE); g.load_state_dict(gate_states[s]); gates[s] = g.eval()
    return cls, gates


DEV_POSE = {vid: long_pose(vid)[0] for vid in LONG_DEV}
DEV_ANN = {vid: long_annotation(vid) for vid in LONG_DEV}
DECODERS = ("viterbi", "old")


def dev_frames(model, names):
    """{decoder: {video: frame}} with the columns score_long_video_test_v1.metrics expects."""
    out = {d: {} for d in DECODERS}
    for vid in LONG_DEV:
        times, probs, gate = window_probs(DEV_POSE[vid], model)
        truth, seg, guard = lvscore.truth_at(times, DEV_ANN[vid])
        for decoder, pred in (("viterbi", viterbi_path(probs, gate, names)), ("old", old_decoder(probs, gate, names))):
            out[decoder][vid] = pd.DataFrame({"video_id": vid, "time_s": times, "truth": truth, "segment_type": seg, "guard": guard,
                                              "pred": pred, "gate": gate})
    return out


v2_states = {}
for seed in CONTROL_SEEDS:
    v2_ck = torch.load(PATHS[f"v2_seed_{seed}_classifier.pt"], map_location=DEVICE, weights_only=False)
    assert list(v2_ck["supported_classes"]) == SUPPORTED_CLASSES, "v2 class order differs"
    v2_states[seed] = (v2_ck["exercise_state_dict"],
                       {s: torch.load(PATHS[f"v2_seed_{seed}_{s}_gate.pt"], map_location=DEVICE, weights_only=False)["state_dict"] for s in STREAMS})
control_frames, control_internal = {}, []
for seed in CONTROL_SEEDS:
    model = build_arm(*v2_states[seed], SUPPORTED_CLASSES)
    cls, gates = model
    control_frames[seed] = dev_frames(model, SUPPORTED_CLASSES)
    control_internal.append({"arm": "control_v2", "seed": seed, **internal_metrics(fused_score(gates, test_idx), class_probabilities(cls, test_idx))})

# Parity: the scorer above reproduces score_long_video_test_v1.predict for v2 (same labels, old decoder, first test video).
parity_vid = LONG_DEV[0]
cls0, gates0 = build_arm(*v2_states[CONTROL_SEEDS[0]], SUPPORTED_CLASSES)
_, raw_ref, _ = lvscore.predict(DEV_POSE[parity_vid], (cls0, gates0), DEVICE)
assert (lvscore.smooth(raw_ref.copy()) == control_frames[CONTROL_SEEDS[0]]["old"][parity_vid].pred.to_numpy(object)).all(), "Scorer differs from lvscore.predict"
print("Control parity passed: scorer matches lvscore.predict for v2.")
''')
cells[19]["source"] = ["## Treatment: v2 recipe plus the new training videos, three seeds\n"]
s = text(20)
s = patch(s, 'REPORT = WORK / "calorie_long_video_round2_report"', 'REPORT = WORK / "calorie_new_data_round45_report"')
s = patch(s, """    treatment_frames[seed] = dev_frames((classifier, gates))
    treatment_dev.append({"arm": "treatment", "seed": seed, **lvscore.metrics(list(treatment_frames[seed].values()))})
""", """    treatment_frames[seed] = dev_frames((classifier, gates), SUPPORTED_CLASSES)
""")
s = patch(s, "treatment_frames, treatment_dev, treatment_internal, history_rows, best_rows = {}, [], [], [], []",
          "treatment_frames, treatment_internal, history_rows, best_rows = {}, [], [], []")
s = patch(s, 'display(pd.DataFrame(treatment_dev)[["arm", "seed", "macro_f1", "supported_called_unknown", "downtime_called_unknown"]])\n',
          'print("Treatment seeds trained:", sorted(treatment_frames))\n')
put(20, s)
cells[21]["source"] = ["## Predeclared rule E8 and report\n"]
put(22, '''med = lambda values: float(np.median(np.asarray(values, dtype=float)))
STEP_MIN = lvscore.STEP / lvscore.FPS / 60  # minutes per scored window
JUDGED = ["squat", "push_up", "jumping_jack"]


def views(frames_by_video):
    return [frames_by_video[v] for v in LONG_DEV]


def pooled(frames_by_decoder, decoder):
    return lvscore.metrics(views(frames_by_decoder[decoder]))


truth_minutes = {c: float(sum((control_frames[CONTROL_SEEDS[0]]["viterbi"][v].truth == c).sum() for v in LONG_DEV) * STEP_MIN)
                 for c in JUDGED + ["pull_up"]}
assert DRY_RUN or all(truth_minutes[c] >= 3.0 for c in JUDGED + ["pull_up"]), ("A judged class has under 3 test minutes", truth_minutes)

report = {}
for decoder in DECODERS:
    ctrl = {s: pooled(control_frames[s], decoder) for s in CONTROL_SEEDS}
    treat = {s: pooled(treatment_frames[s], decoder) for s in RUN_SEEDS}
    key = lambda arm, k: med([m[k] for m in arm.values()])
    report[decoder] = {
        "control": {k: key(ctrl, k) for k in ("macro_f1", "accuracy", "supported_called_unknown", "downtime_called_unknown")},
        "treatment": {k: key(treat, k) for k in ("macro_f1", "accuracy", "supported_called_unknown", "downtime_called_unknown")},
        "class_recall_control": {c: key(ctrl, f"recall__{c}") for c in JUDGED + ["pull_up", "sit_up", "lunge"]},
        "class_recall_treatment": {c: key(treat, f"recall__{c}") for c in JUDGED + ["pull_up", "sit_up", "lunge"]},
        "treatment_macro_f1_by_seed": {str(s): m["macro_f1"] for s, m in treat.items()},
        "control_macro_f1_by_seed": {str(s): m["macro_f1"] for s, m in ctrl.items()},
    }

R = report["viterbi"]
internal = pd.DataFrame(control_internal + treatment_internal)
int_ctrl = med(internal[internal.arm == "control_v2"].end_to_end_macro_f1)
int_treat = med(internal[internal.arm != "control_v2"].end_to_end_macro_f1)
criteria = {
    "macro_f1_gain_at_least_3pp": bool(R["treatment"]["macro_f1"] - R["control"]["macro_f1"] >= 0.03),
    "pull_up_recall_at_least_50pct_and_10pp_above_control": bool(R["class_recall_treatment"]["pull_up"] >= 0.5 and
                                                                 R["class_recall_treatment"]["pull_up"] - R["class_recall_control"]["pull_up"] >= 0.10),
    **{f"{c}_recall_not_worse_than_5pp": bool(R["class_recall_treatment"][c] >= R["class_recall_control"][c] - 0.05) for c in JUDGED},
    "exercise_called_unknown_not_worse_than_3pp": bool(R["treatment"]["supported_called_unknown"] <= R["control"]["supported_called_unknown"] + 0.03),
    "rest_called_unknown_not_worse_than_5pp": bool(R["treatment"]["downtime_called_unknown"] >= R["control"]["downtime_called_unknown"] - 0.05),
    "internal_macro_f1_not_more_than_2pp_below_control": bool(int_treat >= int_ctrl - 0.02),
}
verdict = "dry_run_not_a_result" if DRY_RUN else ("candidate_passes" if all(criteria.values()) else "keep_v2")

rng = np.random.default_rng(20261204)
deltas = []
for _ in range(500):
    sample = list(rng.choice(LONG_DEV, size=len(LONG_DEV), replace=True))
    arm = {name: np.median([lvscore.metrics([fr["viterbi"][v] for v in sample])["macro_f1"] for fr in frames.values()])
           for name, frames in (("control", control_frames), ("treatment", treatment_frames))}
    deltas.append(arm["treatment"] - arm["control"])
bootstrap = (float(np.percentile(deltas, 2.5)), float(np.percentile(deltas, 97.5)))

per_video = []
for name, frames in (("control_v2", control_frames), ("treatment", treatment_frames)):
    for seed, by_decoder in frames.items():
        for decoder in DECODERS:
            for v in LONG_DEV:
                per_video.append({"arm": name, "seed": seed, "decoder": decoder, "video_id": v, **lvscore.metrics([by_decoder[decoder][v]])})
per_video_df = pd.DataFrame(per_video)

stopping_rule = {
    "stage": STAGE, "verdict": verdict, "judged_decoder": "viterbi (frozen costs 7.0 in, 4.0 out; old decoder reported)",
    "criteria": criteria, "report": report, "internal_macro_f1": {"control": int_ctrl, "treatment": int_treat},
    "test_minutes_by_class": truth_minutes, "macro_f1_difference_bootstrap_95ci_reported_only": bootstrap,
    "test_videos": LONG_DEV, "dry_run": DRY_RUN, "production_promotion_allowed": False,
    "documented_exception": "round 4 and 5 labels fail the strict annotation audit (coarse boundaries, about 5-10 s); training on them was a user decision recorded in the plan",
    "labels_note": "Labels were written by Claude in one pass from stills (annotation_source claude_visual_overview_*), not reviewed by a person.",
    "rule": "ml/data/new_data_train_v1/PLAN.md. Only a decision by the user can change the web page or the presented model.",
}
print(json.dumps(stopping_rule, indent=2))
display(per_video_df[per_video_df.decoder == "viterbi"][["arm", "seed", "video_id", "macro_f1", "supported_called_unknown", "downtime_called_unknown"]])
display(internal[["arm", "seed", "end_to_end_macro_f1", "unknown_recall", "uncovered_mean_recall"]])

run_metadata = {
    "notebook": "52_new_data_round45.ipynb", "experiment": "new_data_round45", "stage": STAGE, "plan": "ml/data/new_data_train_v1/PLAN.md",
    "inputs_commit": LONG_COMMIT, "training_commit": TRAINING_COMMIT, "dry_run": DRY_RUN, "device": str(DEVICE), "run_seeds": RUN_SEEDS,
    "control": "final model v2 (frozen, ml/artifacts/final_model_v2)", "max_epochs": MAX_EPOCHS, "patience": PATIENCE,
    "fixed_fusion": FIXED_FUSION, "fixed_threshold": FIXED_THRESHOLD, "repcount_cap": REPCOUNT_CAP, "long_gate_share": LONG_GATE_SHARE,
    "supported_classes": SUPPORTED_CLASSES, "long_train_videos": LONG_TRAIN, "long_test_videos": LONG_DEV,
    "long_train_windows": int(len(long_train_idx)), "nothing_tuned": True, "internal_test_used_for_selection": False,
    "production_promoted": False, "input_hashes": {name: sha256(path) for name, path in PATHS.items()},
}
(REPORT / "run_metadata.json").write_text(json.dumps(run_metadata, indent=2) + "\\n")
(REPORT / "stopping_rule.json").write_text(json.dumps(stopping_rule, indent=2) + "\\n")
per_video_df.to_csv(REPORT / "test_metrics_by_video.csv", index=False)
internal.to_csv(REPORT / "internal_test_metrics.csv", index=False)
pd.DataFrame(history_rows).to_csv(REPORT / "training_history.csv", index=False)
pd.DataFrame(best_rows).to_csv(REPORT / "best_validation_macro_f1.csv", index=False)
long_audit.to_csv(REPORT / "long_video_window_audit.csv", index=False)
for name, frames in (("control_v2", control_frames), ("treatment", treatment_frames)):
    for seed, by_decoder in frames.items():
        for decoder in DECODERS:
            pd.concat(by_decoder[decoder].values()).to_csv(REPORT / f"test_timeline_{name}_seed{seed}_{decoder}.csv.gz", index=False)
pd.DataFrame({"delta": deltas}).to_csv(REPORT / "bootstrap_macro_f1_delta.csv", index=False)
sampler_audit.to_csv(REPORT / "sampler_audit.csv", index=False)
(REPORT / "README.md").write_text(
    "# cALorie, v2 recipe plus the round 4 and 5 videos (Notebook 52)\\n\\n"
    + ("DRY RUN: one epoch on subsamples. Not a result.\\n\\n" if DRY_RUN else "")
    + "Final model v2 recipe trained on 41 long videos (32 plus 9 new); control is frozen v2; scored once on the three locked new test videos. "
    "Non-promotable. Labels are one pass by Claude from stills, not reviewed by a person, and fail the strict annotation audit (coarse boundaries): "
    "training on them is a documented exception. Verdict: " + verdict + "\\n")
lines = [f"{sha256(p)}  {p.relative_to(REPORT)}" for p in sorted(q for q in REPORT.rglob("*") if q.is_file())]
(REPORT / "SHA256SUMS.txt").write_text("\\n".join(lines) + "\\n")
zip_path = Path(shutil.make_archive(str(WORK / ("calorie_new_data_round45_report" + ("_DRYRUN" if DRY_RUN else ""))), "zip", root_dir=REPORT))
print("Created:", zip_path, round(zip_path.stat().st_size / 1e6, 1), "MB")
try:  # on Colab, hand the ZIP to the browser automatically
    from google.colab import files
    files.download(str(zip_path))
except ImportError:
    pass
''')
# the last original cells (zip and download) stay as they are
OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
print(OUT, "pinned to", COMMIT[:8], "| inputs repinned", n_inputs, "| checksums changed", changed[0], "| added", len(extra))
