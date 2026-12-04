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

## Result (2026-12-04)

Collected in about 3 hours of wall time: 10 accepted videos (8 train, 2 test), 276 minutes of video, 766 labeled segments (`annotations/`, audit: 0 errors,
766 coarse-boundary warnings, `annotation_audit.json`). Search gave 410 hits; 63 passed the metadata filter; 23 were eligible; the top 12 plus 5 replacements
were downloaded (17). Seven were rejected on viewing (two animated, one gym class, two with two or more performers, one rapid mixed circuit, one unlabelable
mixed HIIT); details in `screening.csv`. Replacements were taken in rank order (13 to 17); role rule for replacements: the two test videos kept the
test role they got by hash (TQ_w_x1w6Sg, BBIlRSlkDjs); the third test video (rsVQwbsM2uY) was rejected and its replacement was assigned train, so the
test set is two videos, not three (a deviation from "9 train, 3 test", recorded here).

Supported-class exercise minutes added (see `class_minutes_round4.json`):

| class | train min (videos) | test min (videos) | train min before |
| --- | ---: | ---: | ---: |
| squat | 28.6 (7) | 6.8 (2) | 12.5 |
| push_up | 17.4 (6) | 3.5 (2) | 10.0 |
| sit_up | 10.5 (3) | 1.3 (1) | 11.0 |
| pull_up | 8.6 (3) | 0.0 (0) | 0.0 |
| jumping_jack | 4.7 (2) | 4.1 (2) | 0.8 |
| lunge | 2.0 (2) | 1.3 (1) | 28.6 |
| lat_pulldown | 0 | 0 | 0 |

Not met: lat_pulldown has no new data (no candidate named it with a usable single-performer video); pull_up has no test minutes; both test videos are
HIIT-style, so they cannot support a claim about pull-ups, lat pulldowns, or sit-ups. In one video (Cindy) the pull movement is an inverted ring row and is
labeled `unknown`, not `pull_up`. Labels come from one pass by Claude and are unreviewed; pose-derived boundaries (about 3 s) were checked visually on a few
rounds only. Nothing was trained or scored; no model, page, or test result changed. The test lock is `LOCK.json`.
