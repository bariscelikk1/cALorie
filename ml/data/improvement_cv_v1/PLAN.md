# Improvement experiments v1: protocol and pass rules (written before any run)

Date: 2026-11-02. Status: **development evidence only.** Final model v2 stays the presented model. Nothing here is a locked-test
result, and nothing here can promote a model (a fresh locked test of new videos would be needed).

## Why

v2 calls 30-46% of real exercise time `unknown`. Three research reports (Reddit found nothing; internet; academic) mostly agree the gate
decision and the decoder are the weak part, not the amount of data. Their ideas, ranked by cost, are tested here.

## Data and folds

- 44 labeled long videos (all annotation files in `ml/data/long_video_*/annotations/`), from 44 different channels, so grouping
  by creator is the same as one video per group.
- `folds.csv`: 5 folds (9, 9, 9, 9, 8 videos), made by a fixed rule (largest groups first into the lightest fold, ties by SHA-256
  of "improvement_cv_v1" + channel). Do not re-draw folds after seeing any result.
- Out-of-fold scores: for fold k, train the same recipe (Notebook 48 flow) on the other 4 folds plus the short-clip pool, then
  save per-window raw outputs for fold k with `ml/scripts/extract_window_scores.py`. Every video is then scored by a model that never saw it.
- Already done and verified: `extract_window_scores.py` reproduces the saved v2 timelines on the two round-3 test videos
  exactly (0 of 4,654 and 0 of 3,376 windows differ, all 3 seeds).

## What each experiment changes (all on saved scores, no retraining unless stated)

| ID | Change | Retrain |
| --- | --- | --- |
| E1 | Two thresholds (enter high, leave low) and a per-video threshold | no |
| E2 | Viterbi decoding (15 states, one switch cost) instead of the 9-window vote | no |
| E3 | Score the 3-seed average (what the web page uses) | no |
| E4 | Energy score on the logits as the gate score | no |
| E5 | Explicit rest/other output in the classifier | yes |

Run order: E1, E2, E1+E2, E3, E4, then E5 only if E1 and E2 are scored. Parameters (cutoffs, switch cost) are chosen leaving the
scored video out.

## Pass rules (fixed now)

Baseline = the same out-of-fold models with the old rule (mean gate score, 0.65 cutoff, 9-window vote).
E1, E2, E1+E2 pass only if all hold, pooled over the 44 videos, seed medians:

1. Smoothed Macro F1 at least +2 points over baseline.
2. Exercise time called `unknown` down at least 5 points.
3. Rest/transition time called `unknown` no more than 5 points worse.
4. Macro F1 better than baseline in at least 60% of the videos.

E3 passes if the averaged model's Macro F1 is at least the seed median and its seed spread (max minus min) shrinks.
E4 passes if pooled AUROC (exercise vs non-exercise) rises at least 0.03 over the current gate score; otherwise it is dropped.
E5 passes if Macro F1 is up at least 3 points and the mean recall of the weak classes (tricep extension, lateral raise, bicep curl,
dumbbell row, shoulder press, bench press) is not worse than 3 points.

The video-level bootstrap interval is reported, not judged. If nothing passes, v2 stays and we say so.

## What can and cannot be claimed

- Can: "variant A beats the old rule on held-out videos, interval X."
- Cannot: a locked-test result, generalization to new gyms or cameras, or that a winner chosen on this same pool is unbiased.
- Cannot: use the old v2 models here. They trained on these videos.

## E6: wide residual network on pose (Notebook 50), rule fixed 2026-11-02 before any run

Change: classifier and the three gates use WideTCN (widths 128-256-384-512, about 2.85 M parameters, 10x the current model);
everything else is identical to Notebook 49 (same 5 folds, seed 42, data, recipe, decoder). Notebook 49 is the control.
Both are scored on the same held-out videos with the old decoder (mean gate score, 0.65 cutoff, 9-window vote). Pass only if all hold:

1. Pooled out-of-fold Macro F1 at least +2 points over Notebook 49.
2. Mean recall of the weak classes (tricep extension, lateral raise, bicep curl, dumbbell row, shoulder press, bench press)
   not worse than 3 points.
3. Exercise time called `unknown` not worse than 3 points.
4. Rest/transition time called `unknown` not worse than 5 points.
5. Better Macro F1 than Notebook 49 in at least 60% of the 44 videos.

One seed per fold, so a gain under about 2-3 points cannot be told apart from seed noise; the rule is deliberately not looser. If it fails,
we keep the small model and say that size did not help. The video-bootstrap interval is reported, not judged.

## E7: second-stage temporal model on saved scores, rule fixed 2026-11-30 before any run

Change: a small two-stage dilated TCN (MS-TCN style) reads each video's saved out-of-fold window scores (14 class probabilities and
3 gate probabilities per window) and outputs one of the 15 labels per window. No smoothing or Viterbi after it.

Fixed now, nothing tuned: 2 stages, 6 residual layers each (dilations 1 to 32), 32 channels, dropout 0.3; one video per step;
cross-entropy on both stages plus 0.15 x truncated smoothing loss; Adam, learning rate 0.001; 40 epochs; last epoch used;
seeds 42, 137, 2026, seed medians. Same 5 folds: train on 4, predict the 5th.

Control: Viterbi with the frozen settings (switch cost 8, extra entry cost 3), the decoder the web page uses, on the same scores.
Pass only if all hold, pooled over the 44 videos:

1. Macro F1 at least +2 points over the control.
2. Mean recall of the weak classes (as in E5) not worse than 3 points.
3. Exercise time called `unknown` not worse than 3 points.
4. Rest/transition time called `unknown` not worse than 5 points.
5. Better Macro F1 than the control in at least 60% of videos.

Limit known beforehand: the stage-two training videos were scored by first-stage models that had seen the held-out video
(ordinary stacking). The held-out video is never seen by the second stage, and its own scores are out-of-fold. A pass would still
need a new locked test before any change to the web page. The video-bootstrap interval is reported, not judged.

### E7 result (2026-11-30): FAIL

`ml/artifacts/improvement_cv_v1/second_stage/verdict.json`. Second stage (median of 3 seeds) against frozen Viterbi: Macro F1
57.5% -> 41.8% (95% video interval of the difference -20.1 to -7.5), weak-class recall 55.4% -> 52.1%, exercise called unknown
36.6% -> 42.1%, better in 32% of videos. Only the rest-time rule held. It never predicted jumping jack, lat pulldown, or pull-up
correctly (each has about 5 minutes or less, in 2 to 4 videos), and several larger classes also fell. Likely too little data to
train a second model, but that was not tested. No settings were retried. Viterbi stays.

### E6 progress note (2026-12-02): three of five folds
Notebook 50 folds 0-2 arrived intact (checksums, held-out lists and fold ids verified); folds 3 and 4 were still to run. The scorer
`ml/scripts/score_nb50_vs_nb49.py` applies the five E6 criteria above unchanged and labels any run with fewer than 44 videos
`partial_not_a_verdict`. A partial read on the 27 videos of folds 0-2 (informational only, not a result, rule not changed):
Macro F1 wide 44.9% against small 45.0% (-0.1 points, 95% video interval -4.5 to +5.8); exercise called unknown 39.9% against 48.3%;
weak-class recall 51.5% against 47.1%; wide better in 63% of videos; the gain is mostly fold 0 (+10.6), folds 1 and 2 are near zero.
Criterion 1 (at least +2 points) is not met on these 27 videos. The verdict is given only when all five folds are scored.

### E6 result (2026-12-04): FAIL, keep the small model
All five Notebook 50 folds (44 videos) scored by `ml/scripts/score_nb50_vs_nb49.py` (seed 42, old decoder, rule unchanged);
`ml/artifacts/improvement_cv_v1/nb50_wide/` (five ZIPs, SHA256SUMS.txt, e6_verdict/verdict.json). Wide against small: Macro F1
54.2% against 53.1% (+1.05 points, needed +2; 95% video interval -2.2 to +4.4, reported only); weak-class recall 53.9% against 45.8%;
exercise called unknown 36.7% against 46.3%; rest called unknown 80.8% against 85.0%; wide better in 68% of videos. Four of five
criteria hold, criterion 1 does not. Per-fold Macro F1 gain: +10.6, -2.1, -0.1, 0.0, +5.9. The small TCN stays; the web page and
the final model do not change. The wide TCN gave no reliable gain at this data size.
