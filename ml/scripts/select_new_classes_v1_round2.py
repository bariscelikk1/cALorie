#!/usr/bin/env python3
"""Metadata-only search, collection round 2 for new-classes v1. Never downloads media. Same filters as round 1.

Roles: test (up to 3) first from videos naming rear delt fly, preferring most rear delt chapter time (the short class on test),
then hash order. Train (up to 8): most chapter time on the two classes, then both classes named, then hash order.
Usage: select_new_classes_v1_round2.py REPO_ROOT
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
    "rear delt fly front raise dumbbell workout follow along timer",
    "shoulder tabata dumbbells front raise reverse fly",
    "10 minute shoulder workout dumbbells follow along front raise",
    "40 minute shoulders and back follow along dumbbells reverse fly",
    "rear delt and upper back dumbbell workout follow along",
    "shoulder sculpt dumbbell workout follow along no repeat",
    "dumbbell delts supersets follow along real time sets and reps",
    "seated dumbbell shoulder workout follow along",
    "posture workout dumbbells reverse fly follow along",
    "light weight shoulder burnout follow along front raise rear fly",
    "men shoulder workout at home dumbbells follow along timer",
    "toned shoulders dumbbell routine follow along women timer",
]


def main():
    root = Path(sys.argv[1])
    data = root / "ml/data/new_classes_v1"
    bad_videos, bad_channels, bad_names = one.used_sources(root)

    previous = json.loads((data / "search_snapshot.json").read_text())
    for r in csv.DictReader((data / "candidates.csv").open()):  # everything already given a role in round 1
        if r["role"]:
            info = previous["infos"].get(r["video_id"], {})
            bad_videos.add(r["video_id"])
            bad_channels |= {c for c in (r["channel_id"], info.get("channel_id")) if c}
            bad_names |= {n.strip().lower() for n in (r["channel"], info.get("channel")) if n}

    def old(h):
        return h["video_id"] in bad_videos or h["channel_id"] in bad_channels or h["channel"].strip().lower() in bad_names

    hits = {h["video_id"]: h for h in previous["hits"]}
    for query in QUERIES:
        page = one.yt("yt-dlp", "--flat-playlist", f"ytsearch{one.PER_QUERY}:{query}") or {}
        for e in page.get("entries") or []:
            if e.get("id"):
                hits.setdefault(e["id"], {"video_id": e["id"], "query": query, "title": e.get("title", ""), "duration_s": e.get("duration") or 0,
                                          "channel_id": e.get("channel_id") or "", "channel": e.get("channel") or e.get("uploader") or ""})
    todo = [h for h in hits.values() if not old(h) and one.MIN_S <= float(h["duration_s"] or 0) <= one.MAX_S]
    infos = dict(previous["infos"])
    missing = [h for h in todo if h["video_id"] not in infos]
    print(f"hits {len(hits)}, new metadata to read {len(missing)}", flush=True)
    with ThreadPoolExecutor(6) as pool:
        for h, info in zip(missing, pool.map(lambda h: one.yt("yt-dlp", "--skip-download", f"https://www.youtube.com/watch?v={h['video_id']}"), missing)):
            if info:
                infos[h["video_id"]] = {k: info.get(k) for k in ("id", "title", "description", "chapters", "channel", "channel_id", "license", "duration")}
    rows = []
    for h in todo:
        info = infos.get(h["video_id"])
        if not info:
            continue
        text = one.base.text_of(info)
        named = [c for c, p in one.CLASSES.items() if re.search(p, text, re.I)]
        seconds = {c: sum(ch["end_time"] - ch["start_time"] for ch in info.get("chapters") or [] if re.search(p, ch.get("title") or "", re.I))
                   for c, p in one.CLASSES.items()}
        h = {**h, "channel_id": info.get("channel_id") or h["channel_id"], "channel": info.get("channel") or h["channel"]}
        if not named or re.search(one.base.GROUP, text) or old(h):
            continue
        rows.append({**h, "classes": ";".join(named), "front_raise_chapter_s": round(seconds["front_raise"]),
                     "rear_delt_fly_chapter_s": round(seconds["rear_delt_fly"]), "role": ""})
    taken = set()

    def assign(role, number, pool):
        for r in pool:
            if sum(x["role"] == role for x in rows) < number and not r["role"] and r["channel_id"] not in taken:
                r["role"] = role
                taken.add(r["channel_id"])

    assign("test", 3, sorted((r for r in rows if "rear_delt_fly" in r["classes"]),
                             key=lambda r: (-r["rear_delt_fly_chapter_s"], one.order("new_classes_v1_round2_test", r["video_id"]))))
    assign("train", 8, sorted(rows, key=lambda r: (-(r["front_raise_chapter_s"] + r["rear_delt_fly_chapter_s"]), -r["classes"].count(";"),
                                                   one.order("new_classes_v1_round2_train", r["video_id"]))))
    (data / "search_snapshot_round2.json").write_text(json.dumps({"queries": QUERIES, "hits": list(hits.values()),
                                                                 "infos": {r["video_id"]: infos[r["video_id"]] for r in rows}}, indent=1) + "\n")
    with (data / "candidates_round2.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["video_id", "channel_id", "channel", "title", "duration_s", "query", "classes",
                                          "front_raise_chapter_s", "rear_delt_fly_chapter_s", "role"], lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["video_id"]))
    print(f"eligible {len(rows)}, channels {len({r['channel_id'] for r in rows})}")
    for r in sorted((r for r in rows if r["role"]), key=lambda r: (r["role"], r["video_id"])):
        print(f"{r['role']:5s} {r['video_id']} {int(r['duration_s']) // 60:>2}m front {r['front_raise_chapter_s']:>4}s rear {r['rear_delt_fly_chapter_s']:>4}s | {r['channel'][:22]} | {r['title'][:50]}")


if __name__ == "__main__":
    main()
