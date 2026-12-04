# E8: train on the round 4 and 5 videos - plan (fixed 2026-12-04 before any run)

Question: does adding the nine new training videos (8 from round 4, 1 from round 5; about 3.9 hours of video) to
final model v2's recipe (Notebook 47) help, measured once on the three new locked test videos?

Documented exception (user decision, 2026-12-04): `audit_timeline_annotations.py --strict` FAILS on the round 4 and round 5 labels. The only failure is
"boundary precision is coarse": most boundaries are accurate to about 5-10 s (rounds 2 and 3, which passed strict, were within 2 s), and the audit has 0 errors.
`ml/AGENTS.md` says to fix such a failure or keep the data out of training and document why. The user chose to train anyway. Consequence: every result
below carries the caveat that about 10-30% of the frames of a segment can sit within a few seconds of a boundary and may be mislabeled.

Design (nothing tuned after seeing results):
- Candidate: Notebook 47 recipe, same hyperparameters, seeds 42, 137, 2026, trained on the 32 long videos v2 used plus the 9 new training videos.
- Control: final model v2, frozen (not retrained). Classes unchanged (14 plus unknown).
- Test (locked, scored once, never trained on): `TQ_w_x1w6Sg`, `BBIlRSlkDjs` (round 4), `eIRLK_KdzTg` (round 5). 3 videos, two HIIT sessions and one 29-minute pull-up set.
- Decoder judged: Viterbi (frozen costs 7.0 in, 4.0 out). Old decoder reported. Seed medians. Window and metric code as in Notebook 51.

Pass rule (all must hold, pooled over the 3 test videos, Viterbi):
1. Macro F1 at least +3 points over the control.
2. Pull-up time recall at least 50% and at least 10 points above the control.
3. Squat, push-up, and jumping-jack time recall each not worse than 5 points against the control (each has at least 3 test minutes).
4. Exercise time called `unknown` not worse than 3 points.
5. Rest and transition time called `unknown` not worse than 5 points.
6. Internal development test Macro F1 not more than 2 points below the control.

Limits known beforehand: three test videos and one performer for pull-ups give a wide interval (video bootstrap reported, not judged); a pass cannot promote
anything: only a decision by the user, and a new larger locked test, can change the web page or the final model. Labels are one pass by Claude from
stills and were not reviewed by a person. Lat pulldown has no data and is not judged.

## Build log (2026-12-04)

Notebook 52 (`ml/notebooks/52_new_data_round45.ipynb`, built by `ml/scripts/build_notebook52.py`) is pinned to inputs commit `b77a8a7` (120 inputs repinned, 38 added;
the builder recomputes every checksum from the working tree). Local dry run (one epoch, one seed, subsamples) passed: test lock verified for the 3 videos, control parity
with `lvscore.predict` passed, 41 training videos, every judged class has at least 3 test minutes (squat 6.8, push-up 3.6, jumping jack 4.1, pull-up 28.9). The dry run is
machinery only and says nothing about the result. The real run (three seeds, Colab T4) has not been done.
