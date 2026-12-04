# Long-video round 5 - evidence (2026-12-04)

2 per-video ZIPs (train `e_qAb9j-Ws0`, test `eIRLK_KdzTg`; roles in `ml/data/long_video_round5_v1/roles.csv`), produced locally by
`ml/scripts/long_video_intake_v1.py --prefix long_video_round5_v1`: 15-FPS pose for the full video and a per-video checksum list.
No video or stills are kept. Raw video was deleted after each video. The test video is locked by `ml/data/long_video_round5_v1/LOCK.json`;
with one test video any score is informational only.

Rule, written before any search result was seen: `ml/data/long_video_round5_v1/PLAN.md`. Ten more downloaded videos were rejected on viewing
(`screening.csv`): lectures and product reviews, edited instructional videos, gym demos with close-ups and cuts, a talking-head podcast.
Their ZIPs are not kept. YouTube's bot check blocked downloads for about two hours (not bypassed); the failed attempts are in `intake_log.jsonl`.
Labels were made by Claude from stills, not reviewed by a person. Boundaries: about 3 s where on-screen text shows the exercise, about 5-10 s elsewhere.
`SHA256SUMS.txt` lists every ZIP and the intake log.
