#!/usr/bin/env python3
"""Metadata-only search for long-video round 5 (rule: ml/data/long_video_round5_v1/PLAN.md). Never downloads media.
Usage: select_long_video_round5_v1.py REPO_ROOT
"""
import csv
import hashlib
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import select_long_video_test_v1 as base  # noqa: E402
import select_new_classes_v1 as one  # noqa: E402

LAT = base.EXERCISES["lat_pulldown"]
PULL = base.EXERCISES["pull_up"]
QUERIES = [
    "lat pulldown workout",
    "back workout lat pulldown gym follow along",
    "lat pulldown technique full workout",
    "back day lat pulldown seated row gym workout",
    "lat pulldown variations workout",
    "cable lat pulldown back workout real time",
    "pull day gym lat pulldown workout",
    "lat pulldown machine back and biceps workout",
    "pull ups workout follow along",
    "pull up routine bar workout real time",
    "pull up progression beginner workout",
    "calisthenics pull ups workout alone",
    "chin ups and pull ups workout at home bar",
    "pull up workout 20 minutes",
    "doorway pull up bar workout",
    "weighted pull ups workout gym",
]


def main():
    root = Path(sys.argv[1])
    data = root / "ml/data/long_video_round5_v1"
    bad_videos, bad_channels, bad_names = one.used_sources(root)
    r4 = list(csv.DictReader((root / "ml/data/long_video_round4_v1/candidates.csv").open()))
    bad_videos |= {r["video_id"] for r in r4}
    bad_channels |= {r["channel_id"] for r in r4}
    bad_names |= {r["channel"].strip().lower() for r in r4}
    hits = {}
    for q in QUERIES:
        page = one.yt("yt-dlp", "--flat-playlist", f"ytsearch30:{q}") or {}
        for e in page.get("entries") or []:
            if e.get("id"):
                hits.setdefault(e["id"], {"video_id": e["id"], "query": q, "title": e.get("title", ""), "duration_s": e.get("duration") or 0,
                                          "channel_id": e.get("channel_id") or "", "channel": e.get("channel") or e.get("uploader") or ""})

    def old(h):
        return h["video_id"] in bad_videos or h["channel_id"] in bad_channels or h["channel"].strip().lower() in bad_names
    todo = [h for h in hits.values() if not old(h) and 480 <= float(h["duration_s"] or 0) <= 2700]
    print(f"hits {len(hits)}, reading metadata for {len(todo)}", flush=True)
    with ThreadPoolExecutor(6) as pool:
        infos = dict(zip((h["video_id"] for h in todo), pool.map(lambda h: one.yt("yt-dlp", "--skip-download", f"https://www.youtube.com/watch?v={h['video_id']}"), todo)))
    rows, snapshot = [], {}
    for h in todo:
        info = infos.get(h["video_id"])
        if not info:
            continue
        keep = {k: info.get(k) for k in ("id", "title", "description", "chapters", "channel", "channel_id", "license", "duration")}
        snapshot[h["video_id"]] = keep
        text = base.text_of(keep)
        h = {**h, "channel_id": keep.get("channel_id") or h["channel_id"], "channel": keep.get("channel") or h["channel"]}
        if re.search(base.GROUP, text) or old(h):
            continue
        is_lat, is_pull = bool(re.search(LAT, text)), bool(re.search(PULL, text))
        group = "L" if is_lat else ("P" if is_pull else "")
        if not group:
            continue
        pat = LAT if group == "L" else PULL
        sec = sum((ch.get("end_time", 0) - ch.get("start_time", 0)) for ch in keep.get("chapters") or [] if re.search(pat, (ch.get("title") or "").lower()))
        rows.append({**h, "group": group, "target_chapter_s": round(sec), "role": "", "rank": ""})
    ranked = []
    for g in "LP":
        seen = set()
        grp = []
        for r in sorted((r for r in rows if r["group"] == g), key=lambda r: (-r["target_chapter_s"], hashlib.sha256(r["video_id"].encode()).hexdigest())):
            if r["channel_id"] not in seen:
                seen.add(r["channel_id"])
                grp.append(r)
        for i, r in enumerate(grp, 1):
            r["rank"] = i
        top = grp[:3]
        test = min(top, key=lambda r: hashlib.sha256(f"long_video_round5_test|{r['video_id']}".encode()).hexdigest()) if top else None
        for r in top:
            r["role"] = "test" if r is test else "train"
        ranked += grp
    (data / "search_snapshot.json").write_text(json.dumps({"queries": QUERIES, "hits": list(hits.values()), "infos": snapshot}, indent=1) + "\n")
    fields = ["group", "rank", "video_id", "channel_id", "channel", "title", "duration_s", "query", "target_chapter_s", "role"]
    with (data / "candidates.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(ranked)
    print(f"eligible {len(rows)} videos")
    for r in ranked:
        if r["rank"] <= 8:
            print(f"{r['group']}{r['rank']:>2} {r['role'] or '-':5s} {r['video_id']} {int(r['duration_s'])//60:>2}m ch={r['target_chapter_s']:>4}s | {r['channel'][:20]} | {r['title'][:55]}")


if __name__ == "__main__":
    main()
