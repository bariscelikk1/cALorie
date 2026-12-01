# New classes v1: evidence (2026-11-29)

16 per-video ZIPs (11 first picks and 5 replacements; verdicts in `ml/data/new_classes_v1/screening.csv`; 8 train and 3 test kept; roles in `ml/data/new_classes_v1/candidates.csv`) made by
`ml/scripts/long_video_intake_v1.py --prefix long_video_new_classes_v1`: 15-FPS pose, record, checksums. No video or stills.
Raw video was deleted after each one. Seven downloads failed on the first pass and succeeded on a second (both logged).
Labels, roles, and the test lock are in `ml/data/new_classes_v1/`.

## Round 2 (2026-12-02)

15 more per-video ZIPs from the same script (11 first picks, 4 replacements chosen by the fixed order recorded in
`ml/data/new_classes_v1/PLAN.md`; verdicts in `screening.csv`, roles in `candidates_round2.csv` plus the replacements listed in PLAN.md).
Four were rejected at screening (`GkZGLpJVC0Y`, `YxBpeOqvBWw`, `Xgmk_GYlSHw`, `DzA9iXAROCE`); their ZIPs stay here but are not inputs.
Same boundary as round 1: pose, record and checksums only, no video and no stills. Raw video was deleted after each one.

## Round 3 (2026-12-02)

Eight more per-video ZIPs for front raise (6 first picks and 2 replacements, order and rule in `ml/data/new_classes_v1/PLAN.md`).
Four were rejected at screening (`zmDG1wqj74E`, `Rom5pM3Gj8g`, `Df2lgTEd7kw`, `HePh1dLVxgA`); their ZIPs stay here but are not inputs.
Same boundary: pose, record and checksums only, no video and no stills; raw video deleted after each one.
