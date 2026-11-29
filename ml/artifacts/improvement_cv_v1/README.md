# Improvement experiments v1: Notebook 49 results (2026-11-29)

Rules: `ml/data/improvement_cv_v1/PLAN.md`, written before any run. **Development evidence only.** Not a locked-test result;
final model v2 and its decoder are unchanged.

Notebook 49 ran on a Colab T4 (seed 42, five folds). Each of the 44 long videos is scored by the fold model that did not train
on it. The five returned ZIPs are archived unchanged (`SHA256SUMS.txt`).

| Method | Macro F1 | Gain | 95% interval of gain | Exercise called unknown | Rest called unknown | Better in videos | Verdict |
| --- | ---: | ---: | --- | ---: | ---: | ---: | --- |
| Baseline (old rule) | 53.1% | - | - | 46.3% | 85.0% | - | - |
| E1 two thresholds | 54.0% | +0.9 | not computed | 33.3% | 76.8% | 80% | fail (gain) |
| E1 per-video cutoff | 51.0% | -2.1 | not computed | 26.6% | 67.6% | 75% | fail (gain) |
| E2 Viterbi | 57.0% | +3.9 | +2.2 to +6.2 | 35.5% | 82.0% | 80% | pass |
| E1+E2 Viterbi, asymmetric | 57.5% | +4.4 | +2.8 to +6.7 | 36.6% | 82.9% | 86% | pass |

- E4 (energy score as gate) is dropped: mean per-video AUROC 0.695 against 0.781 for the current gate.
- E3 (seed average) was not run: these folds have one seed. E5 (explicit rest class) needs retraining and was not run.
- The chosen settings (switch cost 8, extra entry cost 3) are the largest values in the grid. The grid was not extended after
  seeing results.
- The interval is reported, not judged. A winner picked on this pool is not an unbiased estimate; a new locked test is needed
  before any claim about the final model.
- One seed per fold; round-3 labels are unreviewed.
- `evaluate_cv_fixes.py` was fixed before this run: it split file names wrongly for video IDs containing "_". No rule changed.

Reproduce: `extract_cv49_scores.py`, then `evaluate_cv_fixes.py`, then `bootstrap_cv49_v1.py` (all in `ml/scripts/`).
