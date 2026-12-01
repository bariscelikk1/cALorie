#!/usr/bin/env python3
"""Metadata-only search, collection round 3 for new-classes v1 (front raise only). Never downloads media.

Rule: ml/data/new_classes_v1/PLAN.md, "Collection round 3". Train roles only, up to 6, most front raise chapter time first,
then front raise named, then hash order. Excludes every video already screened or given a role, and their channels.
Usage: select_new_classes_v1_round3.py REPO_ROOT
"""
import csv
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import select_new_classes_v1 as one  # noqa: E402

QUERIES = [
    "front raise dumbbell workout follow along timer",
    "dumbbell front raises lateral raises shoulder workout follow along real time",
    "front delt workout dumbbells follow along",
    "shoulder workout dumbbells follow along 3 sets front raise lateral raise overhead press",
    "full upper body dumbbell workout follow along front raise",
    "15 minute shoulder workout dumbbells front raises follow along",
    "dumbbell shoulder circuit follow along timer front raise",
    "upper body dumbbell workout at home timer no talking front raise",
    "shoulders arms dumbbell workout follow along rest timer front raises",
    "shoulder day dumbbells only front raises lateral raises rear delts follow along",
]
FRONT = one.CLASSES["front_raise"]


def main():
    root = Path(sys.argv[1])
    data = root / "ml/data/new_classes_v1"
    bad_videos, bad_channels, bad_names = one.used_sources(root)
    infos_all = {}
    for name in ("search_snapshot.json", "search_snapshot_round2.json"):
        infos_all.update(json.loads((data / name).read_text())["infos"])
    seen = {r["video_id"] for r in csv.DictReader((data / "screening.csv").open())}
    for name in ("candidates.csv", "candidates_round2.csv"):
        seen |= {r["video_id"] for r in csv.DictReader((data / name).open()) if r["role"]}
    for v in seen:
        bad_videos.add(v)
        info = infos_all.get(v, {})
        for c in (info.get("channel_id"),):
            if c:
                bad_channels.add(c)
        if info.get("channel"):
            bad_names.add(info["channel"].strip().lower())
    for name in ("candidates.csv", "candidates_round2.csv"):  # channels of screened videos not present in the snapshots
        for r in csv.DictReader((data / name).open()):
            if r["video_id"] in seen:
                bad_channels.add(r["channel_id"])
                bad_names.add(r["channel"].strip().lower())

    def old(h):
        return h["video_id"] in bad_videos or h["channel_id"] in bad_channels or h["channel"].strip().lower() in bad_names

    hits = {}
    for query in QUERIES:
        page = one.yt("yt-dlp", "--flat-playlist", f"ytsearch{one.PER_QUERY}:{query}") or {}
        for e in page.get("entries") or []:
            if e.get("id"):
                hits.setdefault(e["id"], {"video_id": e["id"], "query": query, "title": e.get("title", ""), "duration_s": e.get("duration") or 0,
                                          "channel_id": e.get("channel_id") or "", "channel": e.get("channel") or e.get("uploader") or ""})
    todo = [h for h in hits.values() if not old(h) and one.MIN_S <= float(h["duration_s"] or 0) <= one.MAX_S]
    print(f"hits {len(hits)}, reading metadata for {len(todo)}", flush=True)
    with ThreadPoolExecutor(6) as pool:
        infos = dict(zip((h["video_id"] for h in todo),
                         pool.map(lambda h: one.yt("yt-dlp", "--skip-download", f"https://www.youtube.com/watch?v={h['video_id']}"), todo)))
    rows, snapshot = [], {}
    for h in todo:
        info = infos.get(h["video_id"])
        if not info:
            continue
        keep = {k: info.get(k) for k in ("id", "title", "description", "chapters", "channel", "channel_id", "license", "duration")}
        snapshot[h["video_id"]] = keep
        text = one.base.text_of(keep)
        named = [c for c, p in one.CLASSES.items() if re.search(p, text, re.I)]
        h = {**h, "channel_id": keep.get("channel_id") or h["channel_id"], "channel": keep.get("channel") or h["channel"]}
        if "front_raise" not in named or re.search(one.base.GROUP, text) or old(h):
            continue
        front_s = sum(ch["end_time"] - ch["start_time"] for ch in keep.get("chapters") or [] if re.search(one.CLASSES["front_raise"], ch.get("title") or "", re.I))
        rows.append({**h, "classes": ";".join(named), "front_raise_chapter_s": round(front_s), "role": ""})
    taken = set()
    for r in sorted(rows, key=lambda r: (-r["front_raise_chapter_s"], one.order("new_classes_v1_round3_train", r["video_id"]))):
        if sum(x["role"] == "train" for x in rows) < 6 and r["channel_id"] not in taken:
            r["role"] = "train"
            taken.add(r["channel_id"])
    (data / "search_snapshot_round3.json").write_text(json.dumps({"queries": QUERIES, "hits": list(hits.values()), "infos": snapshot}, indent=1) + "\n")
    fields = ["video_id", "channel_id", "channel", "title", "duration_s", "query", "classes", "front_raise_chapter_s", "role"]
    with (data / "candidates_round3.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["video_id"]))
    print(f"eligible {len(rows)}, channels {len({r['channel_id'] for r in rows})}")
    for r in sorted((r for r in rows if r["role"]), key=lambda r: (-r["front_raise_chapter_s"], r["video_id"])):
        print(f"train {r['video_id']} {int(r['duration_s']) // 60:>2}m front {r['front_raise_chapter_s']:>4}s | {r['channel'][:22]} | {r['title'][:60]}")
    print("all eligible, in order:")
    for r in sorted(rows, key=lambda r: (-r["front_raise_chapter_s"], one.order("new_classes_v1_round3_train", r["video_id"]))):
        print(f"  {r['video_id']} {r['role'] or '-':5s} {int(r['duration_s']) // 60:>2}m | {r['channel'][:22]} | {r['title'][:55]}")


if __name__ == "__main__":
    main()
