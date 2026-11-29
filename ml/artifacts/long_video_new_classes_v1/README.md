# New classes v1: evidence (2026-11-29)

16 per-video ZIPs (11 first picks and 5 replacements; verdicts in `ml/data/new_classes_v1/screening.csv`; 8 train and 3 test kept; roles in `ml/data/new_classes_v1/candidates.csv`) made by
`ml/scripts/long_video_intake_v1.py --prefix long_video_new_classes_v1`: 15-FPS pose, record, checksums. No video or stills.
Raw video was deleted after each one. Seven downloads failed on the first pass and succeeded on a second (both logged).
Labels, roles, and the test lock are in `ml/data/new_classes_v1/`.
