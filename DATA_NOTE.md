# About the data in this repository (2026-11-28)

No video and no video frames are published here. Earlier copies of the evidence ZIPs contained still frames from creators'
videos; they were removed and this repository was republished without them. Body keypoints (`pose.npz`), labels, records,
and metrics are unchanged.

- `ml/data/redacted_checksums_2026-11-28.csv` lists each rewritten ZIP with its SHA-256 before and after.
- Test `LOCK.json` files and `SHA256SUMS.txt` lists now carry the new checksums. Keypoint and label files are byte-identical.
- Older text that mentions "stills" describes what existed when the work was done.
- Older notebooks download inputs from commits that are not part of this repository, so they need rebuilding before a new run.
