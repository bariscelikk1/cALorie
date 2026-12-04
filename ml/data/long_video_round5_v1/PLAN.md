# Long-video round 5 - plan (fixed 2026-12-04 before any search result was seen; user asked to find lat pulldown and pull-up videos)

Why: after round 4 lat_pulldown has 0 minutes and pull_up has 8.6 train minutes and 0 test minutes. Round 4's selector required 20+ minutes and two
target classes in one video, which excluded most back-workout videos.

Rule (nothing tuned after seeing results):
- Metadata-only search first; download only the picked videos. New creators only (same exclusion set as earlier rounds, plus every round 4 candidate).
- Duration 8 to 45 minutes; one video per channel; no group classes, partners, or several performers; one performer visible.
- Group L (lat pulldown): title, description, or chapters name lat pulldown. Group P (pull-up): they name pull-up or chin-up and not lat pulldown.
- Ranking inside a group: most seconds of target chapters, then SHA-256 order of the video id.
- Pick 3 from each group (6 in all). Roles: the lowest hash of "long_video_round5_test|id" in each group is test (2 test, 4 train).
- Screening on viewing as in round 4 (animated, group, several performers, rapid mixed circuits, unlabelable); a reject is replaced by the next one in
  rank order in the same group and the swap is logged. Rejects are never silently dropped.
- Labels: Claude from stills in one pass, not reviewed by a person; compound or unclear moves are unknown. Nothing here trains or scores a model.
