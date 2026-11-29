#!/usr/bin/env python3
"""Metadata-only search for new-classes v1 (front raise, rear delt fly). Never downloads media.

Selection rule, written before any result was seen: new channels only; 10-45 min; no group or partner workouts; title,
description, or chapter titles name front raise or rear delt / reverse fly; one video per channel. Test (3) is drawn first, in
SHA-256 hash order (salt `new_classes_v1_test`), from videos naming both classes. Train (8) is then taken from the rest by most
chapter time on the two classes, then both classes named, then hash order. Roles are fixed before any footage is seen; a video
rejected at screening is replaced by the next one in the same order.

Usage: select_new_classes_v1.py REPO_ROOT [--yt-dlp PATH]
"""
import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import select_long_video_test_v1 as base  # noqa: E402

QUERIES = [
    "shoulder workout dumbbells follow along front raise rear delt fly",
    "dumbbell shoulder workout at home follow along 20 minutes",
    "30 minute shoulder workout follow along real time dumbbells",
    "boulder shoulders dumbbell workout follow along",
    "delt workout follow along dumbbells front side rear",
    "rear delt reverse fly workout follow along",
    "front raise lateral raise rear delt fly follow along workout",
    "shoulder day follow along home dumbbells with timer",
    "women shoulder workout dumbbells follow along",
    "shoulders and back dumbbell workout follow along",
    "shoulders and arms dumbbell workout follow along real time",
    "gym shoulder workout follow along real time",
    "3d delts workout with me dumbbells",
    "push pull shoulders dumbbell workout follow along no repeats",
    "upper body dumbbell workout front raise reverse fly follow along",
    "shoulder superset dumbbell workout follow along",
]
CLASSES = {"front_raise": r"front(al)?[\s-]*(delt[\s-]*)?raise|forward raise",
           "rear_delt_fly": r"rear[\s-]*delt(oid)?[\s-]*(fly|flye|flies|flys|flyes|raise)|reverse[\s-]*(dumbbell[\s-]*)?(fly|flye|flies|flys|flyes)|bent[\s-]*over[\s-]*(lateral|side)[\s-]*raise"}
MIN_S, MAX_S, PER_QUERY, TEST_N, TRAIN_N = 600, 2700, 30, 3, 8


def yt(binary, *args):
    out = subprocess.run([binary, "--no-warnings", "--ignore-errors", "-J", *args], capture_output=True, text=True, timeout=300).stdout
    return json.loads(out) if out.strip() and out.strip() != "null" else None


def used_sources(root):
    videos, channels, names = set(), set(), set()
    videos |= {p.stem for p in (root / "ml/data").glob("long_video_*/annotations/*.csv")}
    for path in (root / "ml/data").rglob("*.csv"):
        rows = list(csv.DictReader(path.open()))
        if not rows:
            continue
        if path.name == "folds.csv":
            names |= {(r.get("channel") or "").strip().lower() for r in rows}
        elif "exclusion" in path.name or "excluded" in path.name:
            videos |= {r.get("video_id", "") for r in rows}
            channels |= {r.get("channel_id", "") for r in rows}
            names |= {(r.get("creator") or r.get("channel") or "").strip().lower() for r in rows}
        elif "candidates" in path.name:
            for r in rows:
                if r.get("role") or r.get("video_id") in videos or "youtube_creator_benchmark" in str(path):
                    channels.add(r.get("channel_id", ""))
                    names.add((r.get("channel") or r.get("creator") or "").strip().lower())
        elif path.name == "screening.csv":
            videos |= {r["video_id"] for r in rows if r.get("verdict") == "reject"}
    return videos - {""}, channels - {""}, names - {""}


def order(salt, video_id):
    return hashlib.sha256(f"{salt}|{video_id}".encode()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--yt-dlp", default="yt-dlp")
    args = ap.parse_args()
    out = args.root / "ml/data/new_classes_v1"
    bad_videos, bad_channels, bad_names = used_sources(args.root)

    def old(h):
        return h["video_id"] in bad_videos or h["channel_id"] in bad_channels or h["channel"].strip().lower() in bad_names

    hits = {}
    for query in QUERIES:
        page = yt(args.yt_dlp, "--flat-playlist", f"ytsearch{PER_QUERY}:{query}") or {}
        for e in page.get("entries") or []:
            if e.get("id"):
                hits.setdefault(e["id"], {"video_id": e["id"], "query": query, "title": e.get("title", ""), "duration_s": e.get("duration") or 0,
                                          "channel_id": e.get("channel_id") or "", "channel": e.get("channel") or e.get("uploader") or ""})
    todo = [h for h in hits.values() if not old(h) and MIN_S <= float(h["duration_s"] or 0) <= MAX_S]
    print(f"hits {len(hits)}, reading metadata for {len(todo)}", flush=True)
    with ThreadPoolExecutor(6) as pool:
        infos = dict(zip((h["video_id"] for h in todo),
                         pool.map(lambda h: yt(args.yt_dlp, "--skip-download", f"https://www.youtube.com/watch?v={h['video_id']}"), todo)))
    snapshot, rows = {}, []
    for h in todo:
        info = infos.get(h["video_id"])
        if not info:
            continue
        keep = {k: info.get(k) for k in ("id", "title", "description", "chapters", "channel", "channel_id", "license", "duration")}
        snapshot[h["video_id"]] = keep
        text = base.text_of(keep)
        named = [c for c, pattern in CLASSES.items() if re.search(pattern, text, re.I)]
        seconds = {c: sum(ch["end_time"] - ch["start_time"] for ch in keep["chapters"] or [] if re.search(p, ch.get("title") or "", re.I))
                   for c, p in CLASSES.items()}
        if not named or re.search(base.GROUP, text) or old(h):
            continue
        rows.append({**h, "classes": ";".join(named), "front_raise_chapter_s": round(seconds["front_raise"]),
                     "rear_delt_fly_chapter_s": round(seconds["rear_delt_fly"]), "role": ""})
    both = sorted((r for r in rows if ";" in r["classes"]), key=lambda r: order("new_classes_v1_test", r["video_id"]))
    taken = set()
    for r in both:
        if sum(x["role"] == "test" for x in rows) < TEST_N and r["channel_id"] not in taken:
            r["role"] = "test"
            taken.add(r["channel_id"])
    rest = sorted((r for r in rows if not r["role"]), key=lambda r: (-(r["front_raise_chapter_s"] + r["rear_delt_fly_chapter_s"]),
                                                                    -r["classes"].count(";"), order("new_classes_v1_train", r["video_id"])))
    for r in rest:
        if sum(x["role"] == "train" for x in rows) < TRAIN_N and r["channel_id"] not in taken:
            r["role"] = "train"
            taken.add(r["channel_id"])
    out.mkdir(parents=True, exist_ok=True)
    (out / "search_snapshot.json").write_text(json.dumps({"queries": QUERIES, "hits": list(hits.values()), "infos": snapshot}, indent=1) + "\n")
    fields = ["video_id", "channel_id", "channel", "title", "duration_s", "query", "classes", "front_raise_chapter_s", "rear_delt_fly_chapter_s", "role"]
    with (out / "candidates.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["video_id"]))
    print(f"eligible videos {len(rows)}, channels {len({r['channel_id'] for r in rows})}, naming both {len(both)}")
    for role in ("test", "train"):
        print("---", role)
        for r in sorted((x for x in rows if x["role"] == role), key=lambda x: x["video_id"]):
            print(f"{r['video_id']} {int(r['duration_s']) // 60:>2} min | front {r['front_raise_chapter_s']:>4}s rear {r['rear_delt_fly_chapter_s']:>4}s | "
                  f"{r['classes']} | {r['channel'][:24]} | {r['title'][:60]}")


if __name__ == "__main__":
    main()
