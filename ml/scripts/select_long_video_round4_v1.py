#!/usr/bin/env python3
"""Metadata-only search for long-video round 4 (rule: ml/data/long_video_round4_v1/PLAN.md). Never downloads media.
Usage: select_long_video_round4_v1.py REPO_ROOT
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

TARGETS = ["pull_up", "lat_pulldown", "jumping_jack", "sit_up", "push_up", "squat", "lateral_raise"]
QUERIES = [
    "pull up and lat pulldown back workout follow along",
    "back workout lat pulldown pull ups gym follow along",
    "pull-up progression workout follow along",
    "pull day gym workout lat pulldown pull ups rows",
    "bodyweight workout pull ups push ups squats sit ups follow along",
    "full body bodyweight workout jumping jacks push ups squats follow along 30 minutes",
    "hiit workout jumping jacks squats push ups follow along",
    "cardio and strength workout jumping jacks squats lunges push ups no equipment",
    "ab workout sit ups crunches follow along 20 minutes",
    "push ups and sit ups workout challenge follow along",
    "calisthenics workout pull ups push ups follow along",
    "home workout no equipment push ups squats sit ups jumping jacks real time",
    "gym full body workout lat pulldown squats push ups",
    "dumbbell lateral raises shoulder and back workout lat pulldown follow along",
    "resistance band lat pulldown pull workout follow along",
    "30 minute full body workout squats push ups lunges sit ups jumping jacks timer",
    "upper body workout pull ups lateral raises push ups follow along",
    "strength circuit pull ups squats push ups gym",
]


def main():
    root = Path(sys.argv[1])
    data = root / "ml/data/long_video_round4_v1"
    bad_videos, bad_channels, bad_names = one.used_sources(root)
    hits = {}
    for q in QUERIES:
        page = one.yt("yt-dlp", "--flat-playlist", f"ytsearch30:{q}") or {}
        for e in page.get("entries") or []:
            if e.get("id"):
                hits.setdefault(e["id"], {"video_id": e["id"], "query": q, "title": e.get("title", ""), "duration_s": e.get("duration") or 0,
                                          "channel_id": e.get("channel_id") or "", "channel": e.get("channel") or e.get("uploader") or ""})

    def old(h):
        return h["video_id"] in bad_videos or h["channel_id"] in bad_channels or h["channel"].strip().lower() in bad_names
    todo = [h for h in hits.values() if not old(h) and 1200 <= float(h["duration_s"] or 0) <= 2700]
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
        named = [c for c, p in base.EXERCISES.items() if re.search(p, text)]
        tnamed = [c for c in named if c in TARGETS]
        h = {**h, "channel_id": keep.get("channel_id") or h["channel_id"], "channel": keep.get("channel") or h["channel"]}
        if len(tnamed) < 2 or len(named) < 3 or re.search(base.GROUP, text) or old(h):
            continue
        tsec = sum((ch.get("end_time", 0) - ch.get("start_time", 0)) for ch in keep.get("chapters") or []
                   if any(re.search(base.EXERCISES[c], (ch.get("title") or "").lower()) for c in tnamed))
        rows.append({**h, "exercises": ";".join(named), "targets": ";".join(tnamed), "n_targets": len(tnamed), "target_chapter_s": round(tsec), "role": "", "rank": ""})
    seen, ranked = set(), []
    for r in sorted(rows, key=lambda r: (-r["n_targets"], -r["target_chapter_s"], hashlib.sha256(r["video_id"].encode()).hexdigest())):
        if r["channel_id"] not in seen:
            seen.add(r["channel_id"])
            ranked.append(r)
    for i, r in enumerate(ranked, 1):
        r["rank"] = i
    top = ranked[:12]
    tests = sorted(top, key=lambda r: hashlib.sha256(f"long_video_round4_test|{r['video_id']}".encode()).hexdigest())[:3]
    for r in top:
        r["role"] = "test" if r in tests else "train"
    (data / "search_snapshot.json").write_text(json.dumps({"queries": QUERIES, "hits": list(hits.values()), "infos": snapshot}, indent=1) + "\n")
    fields = ["rank", "video_id", "channel_id", "channel", "title", "duration_s", "query", "exercises", "targets", "n_targets", "target_chapter_s", "role"]
    with (data / "candidates.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(ranked)
    print(f"eligible {len(rows)} videos, {len(ranked)} channels")
    for r in ranked[:24]:
        print(f"{r['rank']:>2} {r['role'] or '-':5s} {r['video_id']} {int(r['duration_s'])//60:>2}m t={r['n_targets']} {r['targets']} | {r['channel'][:20]} | {r['title'][:50]}")


if __name__ == "__main__":
    main()
