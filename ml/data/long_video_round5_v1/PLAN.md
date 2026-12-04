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

## Result (2026-12-04)

Search: 330 hits, 101 read, 73 eligible (group L lat pulldown, group P pull-up). Twelve videos were downloaded (the 6 picks plus 6 replacements); 2 were
kept, 10 rejected on viewing (`screening.csv`). The block lasted about two hours (YouTube bot check, not bypassed).

Deviations from the rule, recorded because they were judgment calls: (1) replacements were not taken strictly in rank order: in group P, rank 7
(`e_qAb9j-Ws0`, title says follow along) was downloaded together with ranks 4 and 5, and rank 6 (`CGAqIFxl43Q`) was never downloaded; (2) only ranks 4 to 6 of
group L and ranks 4, 5 and 7 of group P were tried, ranks 7 and 8 of group L and ranks 8 and higher of group P were not; (3) the test video was
`eIRLK_KdzTg` (P rank 1, by the hash rule); the group L test slot stayed empty because no lat pulldown video survived screening.

Kept: `eIRLK_KdzTg` (test): a 500 pull-up challenge, fixed back view, one performer, 28.9 minutes labeled `pull_up` (sets with short hangs; boundaries from pose and a
visual check); `e_qAb9j-Ws0` (train): door-bar workout, 2.5 minutes of pull-ups (wide, slow 3-second, underhand, neutral burnout), static holds, eccentrics and hanging ab
raises labeled `unknown`.

Not met: lat_pulldown has no data after two rounds. Most lat pulldown and pull-up videos on the platform are edited instruction, review or vlog content;
continuous single-performer sessions were rare in this search. The pull-up test is one video, one performer, one camera angle, mostly one long set pattern,
so it can only show whether the model recognizes pull-ups from the back; it says nothing about lat pulldowns. Nothing was trained or scored.
