# Long-video round 4 - evidence (2026-12-04)

10 per-video ZIPs (8 train, 2 test; roles in `ml/data/long_video_round4_v1/roles.csv`), produced locally by
`ml/scripts/long_video_intake_v1.py --prefix long_video_round4_v1`: 15-FPS pose for the full video and a per-video checksum list.
No video or stills are kept (stills stay only in the local work folder). Raw video was deleted after each video.
The two test videos are locked by `ml/data/long_video_round4_v1/LOCK.json`; with two test videos any score is informational only.

Rule, written before any search result was seen: `ml/data/long_video_round4_v1/PLAN.md`. Selector: `ml/scripts/select_long_video_round4_v1.py`.
Videos that failed screening (ZIPs not kept) are in `ml/data/long_video_round4_v1/screening.csv`: two animated, one gym class, two with two or
more performers, one rapid mixed circuit, one unlabelable mixed HIIT. Six downloads failed once when the network dropped and succeeded on a retry
(both attempts are in `intake_log.jsonl`); one retry left a partial raw file that the script's own check caught, and it was deleted before the rerun.

Labels were made by Claude from stills (not reviewed by a person). Boundaries are about 3 s where they come from on-screen timers or from pose runs
(pose geometry plus a visual check) and about 10 s where they come from 10-s contact sheets. Compound or unclear moves are `unknown`, not guessed.
`SHA256SUMS.txt` lists every ZIP and the intake log.
