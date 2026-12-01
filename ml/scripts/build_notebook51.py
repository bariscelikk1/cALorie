#!/usr/bin/env python3
"""Build Notebook 51: 16-class candidate (front raise, rear delt fly) against final model v2.

Rule: ml/data/new_classes_v1/PLAN.md, section "16-class training rule". Forked from Notebook 47 (the v2 recipe).
Changes from Notebook 47, and only these:
  - the classifier has 16 outputs (14 original classes in their old order, then front_raise and rear_delt_fly);
  - fine labels in `finalize_new_classes_v1_round2.py` CLASSES become those two classes in every long training video;
  - training videos: the exact 32 long videos v2 trained on plus the 20 new training videos; test: the 6 locked new videos;
  - the control is final model v2 (not Notebook 46) and the scoring follows rule A (Viterbi judged, old decoder reported).
Inputs are pinned to the current git HEAD, which must already be pushed (`--require-pushed` is checked by the caller), and every
checksum is recomputed from the working tree.
"""
import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "ml/notebooks/47_long_video_round2.ipynb"
OUT = ROOT / "ml/notebooks/51_new_classes_16.ipynb"
NC = ROOT / "ml/data/new_classes_v1"
ART = "ml/artifacts/long_video_new_classes_v1/long_video_new_classes_v1_{vid}.zip"
ANN = "ml/data/new_classes_v1/annotations/{vid}.csv"

subprocess.run(["git", "-C", str(ROOT), "diff", "--quiet", "--", "ml/data", "ml/artifacts", "ml/scripts"], check=True)
COMMIT = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()


def sha(relative):
    return hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()


roles = {r["video_id"]: r["role"] for r in csv.DictReader((NC / "roles.csv").open())}
NEW_TRAIN = sorted(v for v, r in roles.items() if r == "train")
NEW_TEST = sorted(v for v, r in roles.items() if r == "test")
assert (len(NEW_TRAIN), len(NEW_TEST)) == (20, 6), (len(NEW_TRAIN), len(NEW_TEST))
lock = json.loads((NC / "LOCK.json").read_text())["videos"] + json.loads((NC / "LOCK_round2.json").read_text())["videos"]
assert sorted(lock) == NEW_TEST
minutes = json.loads((NC / "class_minutes_round2.json").read_text())
assert minutes["front_raise_verdict"]["trained_in_this_run"] and minutes["rear_delt_fly_verdict"]["trained_in_this_run"]

finalize = (ROOT / "ml/scripts/finalize_new_classes_v1_round2.py").read_text()
classes_block = re.search(r"CLASSES = (\{.*?\n\})", finalize, re.S).group(1)
CLASSES = eval(classes_block)  # two sets of fine labels, written by hand in that script
FINE_TO_NEW = {fine: name for name, labels in CLASSES.items() for fine in labels}


def patch(source, old, new, count=1):
    assert source.count(old) == count, (source.count(old), old[:80])
    return source.replace(old, new)


nb = json.loads(SRC.read_text())
cells = nb["cells"]
text = lambda i: "".join(cells[i]["source"])


def put(i, source):
    cells[i]["source"] = source.splitlines(True)


# ---- cell 0: description
put(0, f"""# cALorie Notebook 51 — 16 classes (front raise, rear delt fly)

**Runtime: T4 GPU on Colab. Run all.** Output: `calorie_new_classes_16_report.zip`.

Runs the "16-class training rule" in `ml/data/new_classes_v1/PLAN.md` once. Final model v2's recipe (Notebook 47) with one change:
the exercise classifier has 16 outputs (the 14 original classes, then `front_raise` and `rear_delt_fly`), trained on the 32 long videos v2
used plus {len(NEW_TRAIN)} new training videos. Seeds 42, 137, 2026.

- Control: final model v2 (frozen). One scoring on the {len(NEW_TEST)} locked new test videos, rule A, Viterbi decoder judged and old decoder reported.
- Nothing is tuned. The labels are one pass by Claude from stills and were not reviewed by a person; the notebook says so in its report.
- Input commit: `{COMMIT}`.
""")

# ---- cell 2: setup and video lists
s = text(2)
s = patch(s, 'STAGE = "long_video_round2"', 'STAGE = "new_classes_16"')
s = patch(s, "    LONG_TRAIN = ROUND1_TRAIN_IDS + ROUND1_DEV_IDS + ROUND1_TEST_IDS + ROUND2_TRAIN_IDS\n    LONG_TEST = ROUND2_TEST_IDS\n",
          f"""    V2_LONG_TRAIN = ROUND1_TRAIN_IDS + ROUND1_DEV_IDS + ROUND1_TEST_IDS + ROUND2_TRAIN_IDS  # the exact 32 videos v2 trained on
    assert len(V2_LONG_TRAIN) == 32
    NEW_TRAIN_VIDEOS = {NEW_TRAIN!r}
    NEW_TEST_VIDEOS = {NEW_TEST!r}
    LONG_TRAIN = V2_LONG_TRAIN + NEW_TRAIN_VIDEOS
    LONG_TEST = NEW_TEST_VIDEOS
""")
s = patch(s, "RETIRED_CLASSES = {\"plank\"}\n",
          f"RETIRED_CLASSES = {{\"plank\"}}\nFINE_TO_NEW = {FINE_TO_NEW!r}  # fine label -> new class (finalize_new_classes_v1_round2.py CLASSES)\n")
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
    extra.append(f'    "long_{vid}.zip": (LONG_COMMIT, "{ART.format(vid=vid)}", "{sha(ART.format(vid=vid))}"),')
    extra.append(f'    "long_ann_{vid}.csv": (LONG_COMMIT, "{ANN.format(vid=vid)}", "{sha(ANN.format(vid=vid))}"),')
for key, rel in (("new_lock_round1.json", "ml/data/new_classes_v1/LOCK.json"), ("new_lock_round2.json", "ml/data/new_classes_v1/LOCK_round2.json"),
                 ("rule_b_verdict.json", "ml/artifacts/long_video_new_classes_v1/rule_b_score/verdict.json")):
    extra.append(f'    "{key}": (LONG_COMMIT, "{rel}", "{sha(rel)}"),')
for seed in (42, 137, 2026):
    for part in ("classifier", "joint_gate", "bone_gate", "velocity_gate"):
        rel = f"ml/artifacts/final_model_v2/models/seed_{seed}_{part}.pt"
        extra.append(f'    "v2_seed_{seed}_{part}.pt": (LONG_COMMIT, "{rel}", "{sha(rel)}"),')
marker = "}\nassert not any(\"youtube_creator_benchmark\""
s = patch(s, marker, "\n".join(extra) + "\n" + marker)
put(4, s)

# ---- cell 6: class lists
s = text(6)
s = patch(s, """ALL_CLASSES = sorted(np.unique(labels).tolist())
SUPPORTED_CLASSES = [name for name in ALL_CLASSES if name != "unknown"]
assert len(SUPPORTED_CLASSES) == 14, SUPPORTED_CLASSES
""", """ORIGINAL_ALL_CLASSES = sorted(np.unique(labels).tolist())
ORIGINAL_SUPPORTED = [name for name in ORIGINAL_ALL_CLASSES if name != "unknown"]
assert len(ORIGINAL_SUPPORTED) == 14, ORIGINAL_SUPPORTED
NEW_CLASSES = ["front_raise", "rear_delt_fly"]  # appended, so ids 0-13 match final model v2
ALL_CLASSES = ORIGINAL_ALL_CLASSES + NEW_CLASSES
SUPPORTED_CLASSES = ORIGINAL_SUPPORTED + NEW_CLASSES
assert len(SUPPORTED_CLASSES) == 16
""")
put(6, s)

# ---- cell 10: lock checks, label remap, original-class assertion
s = text(10)
s = patch(s, "assert lvscore.THRESHOLD == FIXED_THRESHOLD and lvscore.SUPPORTED == SUPPORTED_CLASSES",
          "assert lvscore.THRESHOLD == FIXED_THRESHOLD and lvscore.SUPPORTED == ORIGINAL_SUPPORTED")
old_lock = s[s.index("if ROUND2_READY:\n    lock = json.loads"):s.index("def long_pose(vid):")]
s = patch(s, old_lock, """lock_annotations, lock_evidence = {}, {}
for lock_name in ("new_lock_round1.json", "new_lock_round2.json"):
    lock = json.loads(Path(PATHS[lock_name]).read_text())
    lock_annotations.update(lock["annotations"]); lock_evidence.update(lock["evidence"])
assert sorted(lock_annotations) == sorted(v + ".csv" for v in LONG_TEST), "Locked test videos differ from the notebook's test list"
for vid in LONG_TEST:
    assert sha256(PATHS[f"long_ann_{vid}.csv"]) == lock_annotations[vid + ".csv"], f"Lock broken: annotation {vid}"
    assert sha256(PATHS[f"long_{vid}.zip"]) == lock_evidence[vid], f"Lock broken: evidence {vid}"
print("New-classes test lock verified for", len(LONG_TEST), "videos")


""")
s = patch(s, """def long_annotation(vid):
    ann = pd.read_csv(PATHS[f"long_ann_{vid}.csv"]).sort_values("start_s").reset_index(drop=True)
    assert set(ann.review_status) <= {"reviewed", "adjudicated"} and not ann.needs_second_review.astype(str).str.lower().eq("true").any()
    return ann
""", """def long_annotation(vid, new_classes=True):
    \"\"\"Labels with the 16-class mapping (default) or the original 15-label view (new_classes=False).\"\"\"
    ann = pd.read_csv(PATHS[f"long_ann_{vid}.csv"]).sort_values("start_s").reset_index(drop=True)
    assert set(ann.review_status) <= {"reviewed", "adjudicated"} and not ann.needs_second_review.astype(str).str.lower().eq("true").any()
    if new_classes:
        mapped = ann.fine_label.map(FINE_TO_NEW)
        use = (ann.segment_type == "exercise") & mapped.notna()
        ann.loc[use, "current_tcn_label"] = mapped[use]
    return ann
""")
put(10, s)

# ---- cell 14: the frozen 14-class checkpoint keeps its own size
s = text(14)
s = patch(s, "frozen_exercise_model = SmallTCN(FEATURE_DIM, len(SUPPORTED_CLASSES)).to(DEVICE)",
          "frozen_exercise_model = SmallTCN(FEATURE_DIM, len(ORIGINAL_SUPPORTED)).to(DEVICE)")
put(14, s)

# ---- cell 16: internal metrics reported on the original 15 labels (new classes count as unknown)
s = text(16)
s = patch(s, """def internal_metrics(gate_scores, class_prob):
    pred = np.asarray([SUPPORTED_CLASSES[c] if s >= FIXED_THRESHOLD else "unknown" for s, c in zip(gate_scores, class_prob.argmax(1))])
    truth = labels[test_idx].astype(str)
    recall = {c: float((pred[truth == c] == c).mean()) for c in ALL_CLASSES if (truth == c).any()}
    return {"end_to_end_macro_f1": float(f1_score(truth, pred, labels=ALL_CLASSES, average="macro", zero_division=0)),""",
          """def internal_metrics(gate_scores, class_prob):
    names = SUPPORTED_CLASSES if class_prob.shape[1] == len(SUPPORTED_CLASSES) else ORIGINAL_SUPPORTED
    pred = np.asarray([names[c] if s >= FIXED_THRESHOLD else "unknown" for s, c in zip(gate_scores, class_prob.argmax(1))])
    pred = np.where(np.isin(pred, NEW_CLASSES), "unknown", pred)  # reported on the original 15 labels
    truth = labels[test_idx].astype(str)
    recall = {c: float((pred[truth == c] == c).mean()) for c in ORIGINAL_ALL_CLASSES if (truth == c).any()}
    return {"end_to_end_macro_f1": float(f1_score(truth, pred, labels=ORIGINAL_ALL_CLASSES, average="macro", zero_division=0)),""")
put(16, s)

# ---- cells 17-22: control, treatment, rule (written for this plan)
cells[17]["source"] = ["## Control: final model v2 (frozen), and the scoring helpers\n"]
put(18, '''VITERBI_COST_IN, VITERBI_COST_OUT = 7.0, 4.0  # frozen from Notebook 49 / ml/data/improvement_cv_v1 (switch cost 8, extra entry cost 3)
RULE_A_SEEDS_NOTE = "seed medians"


def viterbi_path(class_prob, gate, names, cost_in=VITERBI_COST_IN, cost_out=VITERBI_COST_OUT):
    """Best path over the exercise names plus unknown (copy of ml/scripts/evaluate_cv_fixes.viterbi, any number of classes)."""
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
DEV_ANN16 = {vid: long_annotation(vid, new_classes=True) for vid in LONG_DEV}
DEV_ANN15 = {vid: long_annotation(vid, new_classes=False) for vid in LONG_DEV}
DECODERS = ("viterbi", "old")


def dev_frames(model, names):
    """{decoder: {video: frame}}. Columns truth/pred are the original 15 labels (new classes counted as unknown), truth16/pred16 keep them."""
    out = {d: {} for d in DECODERS}
    for vid in LONG_DEV:
        times, probs, gate = window_probs(DEV_POSE[vid], model)
        truth16, seg, guard = lvscore.truth_at(times, DEV_ANN16[vid])
        truth15, _, _ = lvscore.truth_at(times, DEV_ANN15[vid])
        assert set(truth15) <= set(ORIGINAL_ALL_CLASSES)
        for decoder, pred16 in (("viterbi", viterbi_path(probs, gate, names)), ("old", old_decoder(probs, gate, names))):
            pred15 = np.where(np.isin(pred16, NEW_CLASSES), "unknown", pred16).astype(object)
            out[decoder][vid] = pd.DataFrame({"video_id": vid, "time_s": times, "truth": truth15, "segment_type": seg, "guard": guard,
                                              "pred": pred15, "gate": gate, "truth16": truth16, "pred16": pred16})
    return out


v2_states = {}
for seed in CONTROL_SEEDS:
    v2_ck = torch.load(PATHS[f"v2_seed_{seed}_classifier.pt"], map_location=DEVICE, weights_only=False)
    assert list(v2_ck["supported_classes"]) == ORIGINAL_SUPPORTED, "v2 class order differs"
    v2_states[seed] = (v2_ck["exercise_state_dict"],
                       {s: torch.load(PATHS[f"v2_seed_{seed}_{s}_gate.pt"], map_location=DEVICE, weights_only=False)["state_dict"] for s in STREAMS})
control_frames, control_internal = {}, []
for seed in CONTROL_SEEDS:
    model = build_arm(*v2_states[seed], ORIGINAL_SUPPORTED)
    cls, gates = model
    control_frames[seed] = dev_frames(model, ORIGINAL_SUPPORTED)
    control_internal.append({"arm": "control_v2", "seed": seed, **internal_metrics(fused_score(gates, test_idx), class_probabilities(cls, test_idx))})

# Parity 1: the scorer above reproduces score_long_video_test_v1.predict for v2 (same labels, old decoder, first test video).
parity_vid = LONG_DEV[0]
cls0, gates0 = build_arm(*v2_states[CONTROL_SEEDS[0]], ORIGINAL_SUPPORTED)
_, raw_ref, _ = lvscore.predict(DEV_POSE[parity_vid], (cls0, gates0), DEVICE)
assert (lvscore.smooth(raw_ref.copy()) == control_frames[CONTROL_SEEDS[0]]["old"][parity_vid].pred16.to_numpy(object)).all(), "Scorer differs from lvscore.predict"
# Parity 2: v2 on the three round-1 test videos reproduces the stored rule B score (old decoder, seed medians).
rule_b = json.loads(Path(PATHS["rule_b_verdict.json"]).read_text())
round1_videos = list(json.loads(Path(PATHS["new_lock_round1.json"]).read_text())["videos"])
ref_f1 = float(np.median([lvscore.metrics([control_frames[s]["old"][v] for v in round1_videos])["macro_f1"] for s in CONTROL_SEEDS]))
assert abs(ref_f1 - rule_b["old_decoder"]["macro_f1"]) < 0.003, (ref_f1, rule_b["old_decoder"]["macro_f1"])
print("Control parity passed: scorer matches lvscore.predict; v2 on the round-1 test videos matches rule B (", round(ref_f1, 4), ").")
''')
cells[19]["source"] = ["## Treatment: 16-class classifier and gates, three seeds\n"]
s = text(20)
s = patch(s, 'REPORT = WORK / "calorie_long_video_round2_report"', 'REPORT = WORK / "calorie_new_classes_16_report"')
s = patch(s, """    treatment_frames[seed] = dev_frames((classifier, gates))
    treatment_dev.append({"arm": "treatment", "seed": seed, **lvscore.metrics(list(treatment_frames[seed].values()))})
""", """    treatment_frames[seed] = dev_frames((classifier, gates), SUPPORTED_CLASSES)
""")
s = patch(s, "treatment_frames, treatment_dev, treatment_internal, history_rows, best_rows = {}, [], [], [], []",
          "treatment_frames, treatment_internal, history_rows, best_rows = {}, [], [], []")
s = patch(s, 'display(pd.DataFrame(treatment_dev)[["arm", "seed", "macro_f1", "supported_called_unknown", "downtime_called_unknown"]])\n',
          'print("Treatment seeds trained:", sorted(treatment_frames))\n')
put(20, s)
cells[21]["source"] = ["## Predeclared rule A and report\n"]
put(22, '''WEAK = ["tricep_extension", "lateral_raise", "bicep_curl", "dumbbell_row", "shoulder_press", "bench_press"]
JUDGED_NEW = ["front_raise", "rear_delt_fly"]
med = lambda values: float(np.median(np.asarray(values, dtype=float)))
STEP_MIN = lvscore.STEP / lvscore.FPS / 60  # minutes per scored window


def views(frames_by_video, videos=None):
    return [frames_by_video[v] for v in (videos or LONG_DEV)]


def pooled(frames_by_decoder, decoder, videos=None):
    return lvscore.metrics(views(frames_by_decoder[decoder], videos))


def class_time_scores(frames_by_decoder, decoder, name):
    d = pd.concat(views(frames_by_decoder[decoder]))
    truth, pred = d.truth16.to_numpy(object), d.pred16.to_numpy(object)
    recall = float((pred[truth == name] == name).mean()) if (truth == name).any() else float("nan")
    precision = float((truth[pred == name] == name).mean()) if (pred == name).any() else 0.0
    return {"recall": recall, "precision": precision, "truth_minutes": float((truth == name).sum() * STEP_MIN), "predicted_minutes": float((pred == name).sum() * STEP_MIN)}


def original_class_recall(frames_by_decoder, decoder):
    d = pd.concat(views(frames_by_decoder[decoder]))
    truth, pred = d.truth.to_numpy(object), d.pred.to_numpy(object)
    return {c: float((pred[truth == c] == c).mean()) for c in ORIGINAL_SUPPORTED if (truth == c).any()}


# Judged-class condition (PLAN.md): at least 3 minutes of the class in at least 2 test videos.
truth_minutes = {c: {v: 0.0 for v in LONG_DEV} for c in JUDGED_NEW}
ref_frames = control_frames[CONTROL_SEEDS[0]]["viterbi"]
for c in JUDGED_NEW:
    for v in LONG_DEV:
        truth_minutes[c][v] = float((ref_frames[v].truth16 == c).sum() * STEP_MIN)
judged = {c: (sum(truth_minutes[c].values()) >= 3.0 and sum(m > 0 for m in truth_minutes[c].values()) >= 2) for c in JUDGED_NEW}
assert all(judged.values()) or DRY_RUN, ("A new class cannot be judged on this test set", judged)

report = {}
for decoder in DECODERS:
    ctrl = {s: pooled(control_frames[s], decoder) for s in CONTROL_SEEDS}
    treat = {s: pooled(treatment_frames[s], decoder) for s in RUN_SEEDS}
    ctrl_weak = {s: original_class_recall(control_frames[s], decoder) for s in CONTROL_SEEDS}
    treat_weak = {s: original_class_recall(treatment_frames[s], decoder) for s in RUN_SEEDS}
    weak_present = [w for w in WEAK if all(w in r for r in list(ctrl_weak.values()) + list(treat_weak.values()))]
    weak_c = float(np.mean([med([ctrl_weak[s][w] for s in CONTROL_SEEDS]) for w in weak_present]))
    weak_t = float(np.mean([med([treat_weak[s][w] for s in RUN_SEEDS]) for w in weak_present]))
    new_scores = {c: {k: med([class_time_scores(treatment_frames[s], decoder, c)[k] for s in RUN_SEEDS])
                      for k in ("recall", "precision", "truth_minutes", "predicted_minutes")} for c in JUDGED_NEW}
    report[decoder] = {
        "control_macro_f1_15": med([m["macro_f1"] for m in ctrl.values()]), "treatment_macro_f1_15": med([m["macro_f1"] for m in treat.values()]),
        "control_downtime_called_unknown": med([m["downtime_called_unknown"] for m in ctrl.values()]),
        "treatment_downtime_called_unknown": med([m["downtime_called_unknown"] for m in treat.values()]),
        "control_supported_called_unknown": med([m["supported_called_unknown"] for m in ctrl.values()]),
        "treatment_supported_called_unknown": med([m["supported_called_unknown"] for m in treat.values()]),
        "control_accuracy": med([m["accuracy"] for m in ctrl.values()]), "treatment_accuracy": med([m["accuracy"] for m in treat.values()]),
        "weak_classes_scored": weak_present, "weak_recall_control": weak_c, "weak_recall_treatment": weak_t, "new_classes": new_scores,
        "treatment_macro_f1_by_seed": {str(s): m["macro_f1"] for s, m in treat.items()},
        "control_macro_f1_by_seed": {str(s): m["macro_f1"] for s, m in ctrl.items()},
    }

R = report["viterbi"]
criteria = {
    **{f"{c}_time_recall_at_least_50pct": bool(R["new_classes"][c]["recall"] >= 0.5) for c in JUDGED_NEW},
    **{f"{c}_precision_at_least_50pct": bool(R["new_classes"][c]["precision"] >= 0.5) for c in JUDGED_NEW},
    "macro_f1_15_not_more_than_2pp_below_v2": bool(R["treatment_macro_f1_15"] >= R["control_macro_f1_15"] - 0.02),
    "weak_class_mean_recall_not_more_than_3pp_below_v2": bool(R["weak_recall_treatment"] >= R["weak_recall_control"] - 0.03),
    "rest_called_unknown_not_more_than_5pp_worse": bool(R["treatment_downtime_called_unknown"] >= R["control_downtime_called_unknown"] - 0.05),
}
# Rule A is "all must hold"; a class that fails 1 or 2 stays out, and the report says which.
class_pass = {c: bool(criteria[f"{c}_time_recall_at_least_50pct"] and criteria[f"{c}_precision_at_least_50pct"]) for c in JUDGED_NEW}
verdict = "dry_run_not_a_result" if DRY_RUN else ("add_new_classes" if all(criteria.values()) else "keep_v2")

rng = np.random.default_rng(20261202)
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
                per_video.append({"arm": name, "seed": seed, "decoder": decoder, "video_id": v, **lvscore.metrics([by_decoder[decoder][v]]),
                                  **{f"{c}_truth_minutes": float((by_decoder[decoder][v].truth16 == c).sum() * STEP_MIN) for c in JUDGED_NEW},
                                  **{f"{c}_recall": float((by_decoder[decoder][v].pred16[by_decoder[decoder][v].truth16 == c] == c).mean())
                                     if (by_decoder[decoder][v].truth16 == c).any() else float("nan") for c in JUDGED_NEW}})
per_video_df = pd.DataFrame(per_video)
internal = pd.DataFrame(control_internal + treatment_internal)

stopping_rule = {
    "stage": STAGE, "verdict": verdict, "judged_decoder": "viterbi (frozen costs 7.0 in, 4.0 out; old decoder reported)",
    "criteria": criteria, "per_class_pass": class_pass, "judged_new_classes_have_enough_test_time": judged,
    "test_minutes_by_video": truth_minutes, "report": report, "macro_f1_difference_bootstrap_95ci_reported_only": bootstrap,
    "test_videos": LONG_DEV, "dry_run": DRY_RUN, "production_promotion_allowed": False,
    "labels_note": "Labels were written by Claude in one pass from stills (annotation_source claude_visual_overview_*), not reviewed by a person.",
    "rule": "ml/data/new_classes_v1/PLAN.md, section '16-class training rule'. Only a decision by the user can change the web page or the presented model.",
}
print(json.dumps(stopping_rule, indent=2))
display(per_video_df[per_video_df.decoder == "viterbi"][["arm", "seed", "video_id", "macro_f1", "supported_called_unknown", "downtime_called_unknown"]])
display(internal[["arm", "seed", "end_to_end_macro_f1", "unknown_recall", "uncovered_mean_recall"]])

run_metadata = {
    "notebook": "51_new_classes_16.ipynb", "experiment": "new_classes_16", "stage": STAGE, "plan": "ml/data/new_classes_v1/PLAN.md",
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
    "# cALorie new classes, 16-class candidate (Notebook 51)\\n\\n"
    + ("DRY RUN: one epoch on subsamples. Not a result.\\n\\n" if DRY_RUN else "")
    + "Final model v2 recipe plus front_raise and rear_delt_fly; control is frozen v2; scored once on the six locked new test videos. "
    "Non-promotable. Labels are one pass by Claude from stills, not reviewed by a person. Verdict: " + verdict + "\\n")
lines = [f"{sha256(p)}  {p.relative_to(REPORT)}" for p in sorted(q for q in REPORT.rglob("*") if q.is_file())]
(REPORT / "SHA256SUMS.txt").write_text("\\n".join(lines) + "\\n")
zip_path = Path(shutil.make_archive(str(WORK / ("calorie_new_classes_16_report" + ("_DRYRUN" if DRY_RUN else ""))), "zip", root_dir=REPORT))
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
