#!/usr/bin/env python3
"""Choose a bounded set of exact recorded no-depth PSO keys for offline replay.

Input is an existing log, not a driver cache. Do not edit the cache automatically.
A key's overlapping title-thread waits are represented by the maximum per
frame, not their sum. The resulting score is wait exposure, not recovered FPS.
"""
import argparse
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re

LIMIT = 64
FIELDS = re.compile(r'\b(\w+)=(?:"([^"]*)"|([^\s]+))')
FREEZE = re.compile(r'freeze: frame (\d+) took (\d+) ms')


def extract(raw):
    text = re.sub(r"\x1b\[[0-9;]*m", "", raw.decode(errors="replace"))
    freezes = {}
    events = defaultdict(dict)
    for line in text.splitlines():
        f = FREEZE.search(line)
        if f and int(f[2]) >= 2000 and "menu open: no" in line and "loading pipelines: no" in line:
            freezes[int(f[1])] = int(f[2])
        if "pipeline: stall on draw/dispatch" not in line:
            continue
        fields = {k: a or b for k, a, b in FIELDS.findall(line)}
        key = fields.get("key", "")
        if fields.get("kind") != "graphics_no_depth" or not re.fullmatch("[0-9a-f]{32}", key):
            continue
        try:
            frame, ms = int(fields["frame"]), int(fields["ms"])
        except (ValueError, KeyError):
            continue
        if not 0 <= frame <= 2**64-1 or not 50 <= ms <= 60_000:
            continue
        events[key][frame] = max(ms, events[key].get(frame, 0))
    ranked = []
    for key, frames in events.items():
        frozen = sum(ms for frame, ms in frames.items() if frame in freezes)
        ranked.append((frozen, sum(frames.values()), key))
    ranked.sort(key=lambda row: (-row[0], -row[1], row[2]))
    selected = ranked[:LIMIT]
    return selected, {
        "freeze_frames": freezes,
        "unique_no_depth_keys": len(events),
        "freeze_keys": sum(score != 0 for score, _, _ in ranked),
        "selected_keys": len(selected),
        "selected_freeze_keys": sum(score != 0 for score, _, _ in selected),
        "observed_freeze_wait_exposure_ms": sum(score for score, _, _ in ranked),
        "selected_freeze_wait_exposure_ms": sum(score for score, _, _ in selected),
        "selected": [{"key": key, "freeze_wait_score_ms": score, "all_wait_score_ms": total}
                     for score, total, key in selected],
    }


def selftest():
    key = "a" * 32
    other = "b" * 32
    raw = (
        'freeze: frame 7 took 3000 ms; menu open: no, loading pipelines: no\n'
        f'pipeline: stall on draw/dispatch ms=100 kind="graphics_no_depth" frame=7 key={key}\n'
        f'pipeline: stall on draw/dispatch ms=120 kind="graphics_no_depth" frame=7 key={key}\n'
        f'pipeline: stall on draw/dispatch ms=999 kind="graphics_no_depth" frame=9 key={other}\n'
        f'pipeline: stall on draw/dispatch ms=4000 kind="compute" frame=7 key={other}\n'
        'pipeline: stall on draw/dispatch ms=4000 kind="graphics_no_depth" frame=7 key=bad\n'
    ).encode()
    selected, summary = extract(raw)
    assert selected == [(120,120,key),(0,999,other)]
    assert summary["observed_freeze_wait_exposure_ms"] == 120
    records = [f'pipeline: stall on draw/dispatch ms={100+i} kind="graphics_no_depth" frame=7 key={i:032x}' for i in range(100)]
    a, _ = extract("\n".join(records).encode())
    assert len(a) == LIMIT and a[0][2] == f"{99:032x}"
    assert extract(b"")[0] == []


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("log", type=Path, nargs="?")
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--summary", type=Path)
    args = parser.parse_args()
    selftest()
    if args.log:
        raw = args.log.read_bytes()
        selected, summary = extract(gzip.decompress(raw) if args.log.suffix==".gz" else raw)
        summary["source_sha256"] = hashlib.sha256(raw).hexdigest()
        if args.profile:
            args.profile.write_text("".join(key+"\n" for _,_,key in selected), encoding="ascii")
        if args.summary:
            args.summary.write_text(json.dumps(summary, indent=2)+"\n")
        else:
            print(json.dumps(summary, indent=2))
