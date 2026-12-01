# New classes v1: front raise and rear delt fly (2026-11-29)

Status: **rules approved by the user on 2026-11-29, before any video for this plan was searched, downloaded, or seen.**

## Starting minutes (44 labeled long videos, exercise segments, single movements only)

| Class | Fine labels counted | Minutes | Videos |
| --- | --- | ---: | ---: |
| front_raise | front_raise, front_raises, dumbbell_front_raise, alternating_front_raise | 6.8 | 6 |
| rear_delt_fly | bent_over_reverse_fly, rear_delt_fly, dumbbell_rear_delt_fly, rear_delt_flyes, reverse_fly | 8.1 | 8 |

Not counted: combined movements (for example curl into front raise), which stay `unknown`. Borderline front-raise variants
(cross body, with rotation, with twist; 3.6 min) stay `unknown`.

Target: 30 training minutes per class. A class with under 20 training minutes after collection is dropped from this run.

## Test set

New videos from channels not used before, locked by SHA-256 before training. A new class is judged only if the test videos hold
at least 3 minutes of it in at least 2 videos. Test videos are scored once.

## Models

- Control: final model v2 (Notebook 47), which has no output for the new classes.
- Candidate: the same recipe with 16 exercise classes, trained on all non-test long videos, seeds 42, 137, 2026. Seed medians.
- The candidate also has more training data than v2, so a difference is not due to the new classes alone.

## Rule A: add the new classes (smoothed, old decoder; all must hold)

1. Each judged new class: time recall at least 50%.
2. Each judged new class: precision at least 50%.
3. Macro F1 over the original 15 labels (new classes counted as `unknown` in truth and prediction) not more than 2 points below v2.
4. Mean recall of tricep_extension, lateral_raise, bicep_curl, dumbbell_row, shoulder_press, bench_press not more than 3 points below v2.
5. Rest/transition time called `unknown` not more than 5 points worse than v2.

## Rule B: confirm the Viterbi decoder (same model, same test videos; all must hold)

Settings are frozen from Notebook 49: switch cost 8, extra entry cost 3.
Applied to v2, because v2 is the model in use. The candidate is reported too, not judged.

1. Macro F1 at least 2 points above the old decoder.
2. Exercise time called `unknown` down at least 5 points.
3. Rest/transition time called `unknown` not more than 5 points worse.
4. Better Macro F1 in at least two thirds of the test videos.

## What happens after

Rule A and rule B are judged separately. A pass is evidence from a small test set and is reported with its video count.
Changing the web page or the presented model is the user's decision. Nothing is tuned from the test result.

## Log

- 2026-11-29 screening (`screening.csv`): rejected `8cnL67zUqyk`, `XjL57Tb74pU`, `yCF6DYTTSXs` (train), `MDoTKCuLZcQ`, `lQ1fxbs-knw` (test).
  Replacements by the fixed order, user approved the download: test `LMtyf0D_W7Q`, `ZK8gKAhHATg`; train `VSSFzNPh0LU`, `LBYFbV5FOZU`,
  `8kCSyzJrDjk`. Rejected videos keep their role in `candidates.csv`; `screening.csv` says they are out. Their evidence ZIPs stay in the
  artifact folder but are not inputs.
- 2026-11-29 **amendment, user decision** ("Count them"), made after 5 of 11 videos were labeled and the test minutes looked short;
  no model had been run on any of these videos and nothing was locked: one-arm and underhand-grip versions count. Added fine labels
  `single_arm_front_raise`, `underhand_front_raise` (front_raise) and `single_arm_rear_delt_fly` (rear_delt_fly). Cross-body,
  rotation, twist, plank, and combined movements still stay `unknown`. The same list applies to training and test.
- 2026-11-29 labeling finished (8 train, 3 test), test set locked (`LOCK.json`), counts in `class_minutes.json`:
  **front_raise 14.9 training minutes, rear_delt_fly 15.8. Both are under the 20-minute floor, so both classes are dropped from this
  run and rule A is not run.** Labels are single-pass (one still every 2-8 s, timers and on-screen names), not reviewed by a person.
  Left `unknown` by judgment: `leaning_bent_elbow_rear_fly` and its one-arm form in `VSSFzNPh0LU` (3.3 min; reads between a fly and
  a row); counting them would give 19.1 minutes, still under the floor. Combined and twisting movements stay `unknown`.
  Rule B (decoder confirmation with v2) does not depend on the new classes and has not been run yet.

## Result: rule B passes (2026-11-29, scored once)

Final model v2 (seed medians) on the 3 locked test videos, `ml/scripts/score_new_classes_rule_b.py`.

| | Old decoder | Viterbi (frozen settings) |
| --- | ---: | ---: |
| Smoothed Macro F1 (15 labels) | 27.8% | 30.8% (+3.0) |
| Accuracy | 69.6% | 69.4% |
| Block F1 | 40.6% | 49.2% |
| Exercise called unknown | 48.1% | 36.3% |
| Rest called unknown | 93.5% | 91.6% |

Better Macro F1 in 3 of 3 videos (one, `ZK8gKAhHATg`, only barely: 30.1 -> 30.4). Limits: three videos, single-pass unreviewed
labels, absolute scores are low, and accuracy did not improve. The presented model and web page are unchanged; switching the
decoder is the user's decision. This test set has now been used once.

## Collection round 2 (2026-11-29, user: "more data"; written before this search)

Reason: both classes are under the 20-minute floor (14.9 and 15.8) and rear delt fly test time is under 3 minutes. Floor, judging
conditions, class label lists, and rules A and B are unchanged. Same exclusions and screening as round 1, plus every channel
already given a role. Up to 8 more training and 3 more test videos (`candidates_round2.csv`), roles fixed from listings before any
footage is seen. The 3 existing test videos stay; their labels stay locked. New test videos are added to a new lock file before
any 16-class model exists. Rule B is already done and is not re-run.
- Round 2 download (2026-11-29, user approved): all 11 failed; YouTube answered with a "confirm you're not a bot" check. The check
  was not worked around (no cookies). No video, pose, or label was obtained. Round 2 is stopped unless retried later.

## Check: the web page's exact method (rule fixed 2026-11-30 before running)

The web page averages the 3 seeds' probabilities and then runs Viterbi; rules above scored seeds one at a time. Check on the 8
videos with role `train` here (v2 never trained on them; the 3 locked test videos are not touched). Passes if the averaged
method's pooled Macro F1 is at least the median of the 3 single seeds (the E3 rule). The old decoder is shown for context only.
No setting is chosen from this.

Result (2026-11-30): PASS. `ml/artifacts/long_video_new_classes_v1/app_method_check/verdict.json`. Averaged method Macro F1 38.2%
against single-seed median 34.4% (seeds 38.0, 34.4, 33.3); exercise called unknown 16.4%. With the old decoder on the same
average: 36.8%. The page's rep and calorie summary ran on all 8 timelines without errors (not a check of its accuracy). These 8
videos have single-pass unreviewed labels, and no real file upload was tested.
- 2026-12-02 round 2 downloads worked this time (YouTube did not block; 11 videos, no workaround used). Screening (`screening.csv`):
  rejected test video `GkZGLpJVC0Y` under the same rule that rejected `lQ1fxbs-knw` in round 1 (mostly talking, few reps, edited cuts).
  Replacement by the fixed round 2 test order (most rear delt chapter time, then hash order, new channel): `R_FZKjzd3_E`.
  The rejected video's evidence ZIP stays in the artifact folder but is not an input. Labels for round 2 are written by Claude from
  stills in one pass (like round 1), not reviewed by a person.
- 2026-12-02 screening: rejected train video `YxBpeOqvBWw` (two performers exercising side by side throughout; same rule as `yCF6DYTTSXs` in
  round 1). Replacement by the fixed round 2 train order (most chapter time on the two classes, then both classes named, then hash order,
  new channel): `DzA9iXAROCE`.
- 2026-12-02 screening: rejected train video `Xgmk_GYlSHw` (phone vlog, mostly talking, moving camera, other people, many cuts; same rule as
  `lQ1fxbs-knw` in round 1). Replacement by the same fixed train order: `Ke_Dwxlp4Bw`.
- 2026-12-02 screening: rejected replacement `DzA9iXAROCE` (edited compilation of clips of different people with animations; same rule as
  `8cnL67zUqyk` and `XjL57Tb74pU` in round 1). Next in the same fixed train order: `lpc3tnwBReg`.

## Round 2 result (2026-12-02): rear delt fly passes the floor, front raise does not

Eleven videos were downloaded and four were rejected at screening; four replacements followed the fixed order (the last, `lpc3tnwBReg`,
was kept). 11 videos were labeled by Claude from stills in one pass, not reviewed by a person. Counts over all labeled videos
(`class_minutes_round2.json`, `ml/scripts/finalize_new_classes_v1_round2.py`):

| Class | Training minutes (floor 20) | Videos | Test minutes | Test videos |
| --- | ---: | ---: | ---: | ---: |
| front_raise | 19.0 | 16 | 4.9 | 4 |
| rear_delt_fly | 21.8 | 19 | 6.1 | 5 |

- Rear delt fly: over the floor, and the test side holds at least 3 minutes in at least 2 videos, so it can be judged.
- Front raise: 1.0 minute under the floor. By the rule above it is dropped from this run. The floor is not changed.
- New test videos `R_FZKjzd3_E`, `VpJuGZ_9D78`, `aNOrjEiYuKU` are locked in `LOCK_round2.json` (SHA-256 of labels and evidence ZIPs).
  Round 1's `LOCK.json` is unchanged and still checked. No 16-class model exists yet, and no test video has been scored.
- Labeling cautions: `bent_elbow_rear_fly`, combined movements, pulses, isometric holds, plank and floor work stay `unknown`. Some blocks had
  no timer or captions (`yfLEfZjYZwE`, `YQxrTcdY4kc`); several of their boundaries are rough and some blocks are left unidentified.
- Not decided yet: how rule A applies with one new class (a 15-class candidate), or whether to collect more front raise first.
  Rule A text above assumes both classes and is unchanged; any adjustment is written before a model is trained and needs the user's decision.

## Collection round 3 (2026-12-02, user: "Collect more"; written before this search)

Reason: front_raise has 19.0 training minutes, 1.0 under the 20-minute floor. Rear delt fly is already over (21.8), so round 3 looks for
front raise only. Floor, judging conditions, label lists, screening rules and the ordering style are unchanged.

- Metadata-only search first (`ml/scripts/select_new_classes_v1_round3.py`), with queries aimed at front raise. Same filters as rounds 1 and 2
  (10-45 minutes, no group or partner workouts, new channels only, one video per channel). Excluded: every video already screened or given a
  role in any round, and every channel those videos came from.
- Train roles only (up to 6). Order: most front raise chapter time, then front raise named in title or description, then hash order
  (salt `new_classes_v1_round3_train`). Roles are fixed from listings before any footage is seen. A video rejected at screening is
  replaced by the next one in the same order.
- Test side needs nothing for front raise (4.9 minutes in 4 videos, over the 3 minutes / 2 videos condition). The round 2 lock is unchanged;
  no new test videos are added.
- Stop rule: once training minutes reach 30 (the target) or six videos have been labeled, collection stops. If front raise is still under 20
  after those videos, it stays dropped from this run and is reported as such.
- 2026-12-02 round 3 screening: all six picks downloaded. Rejected `zmDG1wqj74E` (a different presenter per exercise, app overlays) and
  `Rom5pM3Gj8g` (animated figures only). Replacements by the fixed round 3 order: `Df2lgTEd7kw`, then `HePh1dLVxgA`.

## Round 3 result (2026-12-02): both new classes are over the floor

Six picks plus two replacements were downloaded; four were rejected at screening (an app compilation with a different presenter per
exercise, animated figures only, a talking gym vlog, slide-style timers with no person). The two replacements were never needed for the
count: the six-video cap and the stop rule were reached with four usable videos (`FciFnTussJI`, `LEHcotte5Po`, `tHGmBlbFLfY`,
`_kdRtLzlqXI`), labeled by Claude from stills in one pass, not reviewed by a person. They add 2.7 minutes of front raise.
Final counts (`class_minutes_round2.json`, `ml/scripts/finalize_new_classes_v1_round2.py`):

| Class | Training minutes (floor 20) | Videos | Test minutes | Test videos |
| --- | ---: | ---: | ---: | ---: |
| front_raise | 21.7 | 19 | 4.9 | 4 |
| rear_delt_fly | 22.5 | 20 | 6.1 | 5 |

Both classes pass the floor, and both test sides hold at least 3 minutes in at least 2 videos, so both can be judged. They are
only 1.7 and 2.5 minutes over the floor and well under the 30-minute target, so this is thin. The rounds 1-3 test videos (round 1 `LOCK.json`
plus round 2 `LOCK_round2.json`) are unchanged and no test video has been scored. No model has been trained.
Not decided yet: the exact rule for the 16-class training run. Rule A above is written for this case (both classes judged), but it needs the
user's go-ahead, and anything changed has to be written before any model is trained.

## 16-class training rule (written 2026-12-02 after round 3, before any model is trained; final once the user approves it)

This section applies rule A to the data we now have. It replaces nothing in rules A and B except where it says so. If the user changes
anything below, the change is written here before any training starts. No 16-class model exists and no new test video has been scored.

**Test set (locked, unchanged).** Six videos: `LMtyf0D_W7Q`, `ZK8gKAhHATg`, `ksIWhKkyZBM` (`LOCK.json`) and `R_FZKjzd3_E`, `VpJuGZ_9D78`,
`aNOrjEiYuKU` (`LOCK_round2.json`). Front raise has 4.9 test minutes in 4 videos and rear delt fly 6.1 in 5, so both classes can be judged.
The three round 1 test videos were scored once before (rule B, final model v2, old decoder against Viterbi); nothing was tuned from that.
Each test video is scored once for this rule.

**Training data.** The exact 32 long videos final model v2 trained on, plus the 20 training videos of this plan (roles in `roles.csv`:
8 from round 1, 8 from round 2, 4 from round 3), plus the same short-clip pool and RepCount cap as Notebook 47. Left out on purpose to keep the
change small: the 6 round-2 test videos of the v2 test, and the 4 round 3 training videos of the old Notebook 48 (not in v2). Fine labels in
`finalize_new_classes_v1_round2.py` (`CLASSES`) become `front_raise` and `rear_delt_fly` in every training video, old and new; every other
fine label keeps its existing class or `unknown`. Combined, pulsed, held, cross-body, twisting, plank and floor movements stay `unknown`.

**Models.** Candidate: Notebook 47's recipe with 16 exercise classes for the classifier (the gates stay two-class), seeds 42, 137, 2026,
seed medians. Nothing else in the recipe changes: same windows, features, class weights, gate fusion (mean of three streams), long-video
gate share 25%, epochs 40, patience 8. Notebook 51 is built from Notebook 47 by a script that changes only the class list, the label
mapping and the video lists, and is pinned to a pushed commit with checksums.
Control: final model v2 (as in rule A). Matched control, reported but not judged: the same recipe with 15 classes on the same 52 videos
(new classes as `unknown`), run only if the candidate passes rule A, to show how much of any change comes from the extra videos.

**Decoder (amendment to rule A).** Rule A says "smoothed, old decoder". The web page now uses the Viterbi decoder, so the judged scores use
Viterbi with the frozen settings (switch cost 8, extra entry cost 3), extended to 17 states for the candidate. The old decoder is reported
next to it, not judged. No decoder setting is chosen from this test.

**Pass rule (rule A, unchanged wording, on the six test videos; all must hold).**
1. Each judged new class (front raise, rear delt fly): time recall at least 50%.
2. Each judged new class: precision at least 50%.
3. Macro F1 over the original 15 labels (new classes counted as `unknown` in truth and prediction) not more than 2 points below v2.
4. Mean recall of tricep_extension, lateral_raise, bicep_curl, dumbbell_row, shoulder_press, bench_press not more than 3 points below v2.
5. Rest/transition time called `unknown` not more than 5 points worse than v2.
A class that fails 1 or 2 stays out and is reported as such; if only one class passes, that is reported, and adding it alone needs the user's decision.
Per-class and per-video results are reported with video counts. A video-level bootstrap interval is reported, not judged.

**What this cannot show.** The test side has under 5 and 7 minutes of the new classes, the labels are one pass by Claude from stills and not
reviewed by a person, and the training side is only 1.7 and 2.5 minutes over the floor, so a pass would be weak evidence and a fail would
not prove the classes are impossible with more data. A pass does not change the web page or the presented model; that is the user's decision.

**Before handoff.** Run `ml/scripts/audit_timeline_annotations.py` on the new annotation folder and report the result; build Notebook 51
and check it with a dry run on CPU; push the commit it pins; give a direct Colab link. The T4 run takes about as long as Notebook 47's three seeds.

- 2026-12-02 audit of the new labels (`audit_timeline_annotations.py`, report in `ml/data/new_classes_v1/annotation_audit.json`): 11 errors, all the
  same vocabulary problem (`warmup` and `stretch` are not allowed segment types). Fixed: `warmup` became `transition`, `stretch` became `cooldown`
  (9 files, 11 rows; only the segment type column changed). Both count as non-exercise time in every metric, so no score can change, and class minutes
  are unchanged. One affected file is a locked test video, `aNOrjEiYuKU` (old SHA-256 `cdf108ff...4e06d1`); `LOCK_round2.json` was rebuilt for it before any
  model was trained or any test video was scored. Round 1's `LOCK.json` files were not touched (checked). Audit now: 0 errors, 715 warnings
  (all "boundary precision is coarse", which is true and is listed in the cautions above).

- 2026-12-02 Notebook 51 built (`ml/scripts/build_notebook51.py` -> `ml/notebooks/51_new_classes_16.ipynb`), forked from Notebook 47 with only the changes the
  16-class rule lists. Local dry run (CALORIE_DRY_RUN=1, one epoch, Mac GPU): finished without errors; the notebook's own checks passed (test lock for 6 videos,
  scorer equal to `score_long_video_test_v1.predict`, v2 on the three round-1 test videos equal to the stored rule B score 0.2783). 52 training videos, 6 test videos;
  test minutes front raise 4.9 and rear delt fly 6.1, as counted. The dry-run scores are not a result. Not yet run on a T4; inputs are pinned to commit
  `0409df22` and become valid once that commit is pushed.
