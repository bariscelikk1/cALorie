# Long-video round 4 - plan (fixed 2026-12-04 before any search result was seen; user asked for about 3 hours of collection)

Why: exercise minutes in the 44 labeled long videos (training role only): pull_up 0.0, lat_pulldown 0.0, jumping_jack 0.8,
sit_up 11.0, push_up 10.0, squat 12.5, lateral_raise 12.1 minutes. Pull-up (2.8 min) and lat pulldown (5.0 min) exist only in the
locked test videos, so the model has never trained on them in a long session.

Rule (nothing tuned after seeing results):
- Metadata-only search first, then download only the picked videos.
- Targets: pull_up, lat_pulldown, jumping_jack, sit_up, push_up, squat, lateral_raise (names found in title, description, chapters).
- 12 videos, 20-45 min only if they name at least 2 targets and 3 supported exercises; new creators only (same exclusion set as earlier rounds);
  one video per channel; no group classes or partners.
- Ranking: most target classes named, then most target chapter time, then SHA-256 order of the video id.
- Roles: 9 train, 3 test (the 3 test are the picks whose hash of "long_video_round4_test|id" ranks lowest); test fingerprints locked
  before any model scores them. Nothing here changes a model; this round only collects and labels.
- Labels: made from stills in one pass by Claude (not reviewed by a person), same as rounds 2 and 3.
- A video that fails to download twice, or whose pose is found in under 80% of frames, is replaced by the next one in rank order; the swap is logged.
