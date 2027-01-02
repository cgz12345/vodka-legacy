#!/usr/bin/env python3
"""Aggregate the explicitly supplied #347 log; no raw log or identifiers emitted."""
import collections
import hashlib
import json
import pathlib
import re
import statistics
import sys

EXPECTED = "a7d8fa990eee9ce05d86096c9e2dcb4a63cbeb3996fa7ff799879b6c59747b93"
if len(sys.argv) != 2:
    raise SystemExit("usage: analyze.py <explicit launcher.log>")
p = pathlib.Path(sys.argv[1])
if not p.is_file() or p.stat().st_size > 50_000_000:
    raise SystemExit("one bounded log required")
raw = p.read_bytes()
if hashlib.sha256(raw).hexdigest() != EXPECTED:
    raise SystemExit("not exact #347 attachment")
lines = raw.decode("utf-8", errors="replace").splitlines()

def stats(values):
    return {"n": len(values), "median": statistics.median(values),
            "min": min(values), "max": max(values)} if values else None

minutes, fps, hitches, cards = [], [], [], []
reset = collections.Counter()
reset_windows = 0
max_delta = 0

for line in lines:
    if "session watch (LARP" in line:
        m = re.search(r"minute (\d+): in the world ([\d.]+) fps with ([\d.]+) ms", line)
        if m:
            fields = dict((k, int(v)) for k, v in re.findall(
                r"(the card's own in use|its budget|the PC's shared with the card in use|system commit headroom) (\d+)", line))
            minutes.append((int(m[1]), float(m[2]), float(m[3]), fields))
    if "INFO larp_gpu::host: " in line and "fps," in line:
        m = re.search(r"host: ([\d.]+) fps, ([\d.]+) ms/frame \(([\d.]+) ms preparing: copies ([\d.]+) ms [\d.]+ MB; ([\d.]+) ms on the GPU;.*?\), (\d+) draws/frame", line)
        if m and int(m[6]) >= 1000:
            fps.append(tuple(float(m[i]) for i in range(1, 7)))
    if "hitch: frame interval" in line:
        hitches.append({k: float(v) for k,v in re.findall(r"(\w+)=([\d.]+)", line)})
    if 'upscaler temporal history resets backend="XeSS"' in line:
        d = {k: int(v) for k,v in re.findall(r"(\w+)=(\d+)", line)}
        max_delta = max(max_delta, d.pop("frame_gap_max_forward_delta", 0))
        reset.update(d)
        reset_windows += 1
    if "card memory summary" in line:
        cards.append({k: float(v) for k,v in re.findall(r"([\w_]+)=(?:Some\()?([\d.]+)", line)})

out = {
    "source_sha256": EXPECTED, "bytes": len(raw), "lines": len(lines),
    "world_minutes": {
        "native_fps": stats([m[1] for m in minutes]),
        "gpu_wait_ms": stats([m[2] for m in minutes]),
        "local_MiB": stats([m[3]["the card's own in use"] for m in minutes]),
        "budget_MiB": stats([m[3]["its budget"] for m in minutes]),
        "over_budget": sum(m[3]["the card's own in use"] > m[3]["its budget"] for m in minutes),
        "shared_MiB": stats([m[3]["the PC's shared with the card in use"] for m in minutes]),
        "system_commit_headroom_MiB": stats([m[3]["system commit headroom"] for m in minutes if "system commit headroom" in m[3]])
    },
    "active_host_windows_ge1000_draws": {
        "fps": stats([v[0] for v in fps]), "reported_gpu_ms": stats([v[4] for v in fps])
    },
    "hitches": {},
    "xess_printed_reset_windows": {"count": reset_windows, "counts": dict(reset), "max_forward_delta": max_delta},
    "card_summary": {key: stats([x[key] for x in cards if key in x]) for key in
      ["pc_ram_free_mb", "pc_commit_free_mb", "pool_mb", "pool_budget_mb", "refused", "level", "kept_mb",
       "pooled_slack_mb", "over_budget_mb", "made", "loaded", "compiling", "waiting",
       "paged", "paging_refused", "views_waited", "queue_waits", "window_refused"]},
    "error_receipts": {x: sum(x.lower() in l.lower() for l in lines) for x in
       ["0xc0000005", "0x887a0006", "0x887a0005", "0x8007000e", "stall: no frame", "world frame freeze", "mesh_emu/frame"]}
}
for t in (50,100,250,1000):
    rows = [h for h in hitches if h["dt_ms"] >= t]
    out["hitches"][str(t)] = {"count": len(rows),
        "components_at_least_half": {k: sum(h.get(k,0) >= h["dt_ms"]/2 for h in rows) for k in
        ["gpu_wait_ms","thin_wait_ms","pso_wait_ms","heapfeed_ms","prep_ms","residency_ms"]},
        "component_medians": {k: stats([h.get(k,0) for h in rows]) for k in
        ["gpu_wait_ms","thin_wait_ms","pso_wait_ms","heapfeed_ms","prep_ms","residency_ms"]}}
print(json.dumps(out,indent=2))
