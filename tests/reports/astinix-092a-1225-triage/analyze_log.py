"""Extract only aggregate, non-identifying performance and renderer flags."""
import argparse
import collections
import hashlib
import json
import re
import statistics
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("log", type=Path)
args = p.parse_args()
data = args.log.read_bytes()
lines = data.decode("utf-8", errors="replace").splitlines()
world = next(i for i, x in enumerate(lines) if "ambient fallback: enabled automatically" in x)
run = lines[world:]
fps = []
hitches = []
for line in run:
    a = re.search(r"larp_gpu::host: ([0-9.]+) fps, ([0-9.]+) ms/frame .*?([0-9.]+) draws/frame", line)
    if a and float(a[3]) > 1000:
        fps.append(float(a[1]))
    if "hitch: frame interval" in line:
        d = {k: float(v) for k, v in re.findall(r"(\w+)=(-?\d+(?:\.\d+)?)", line)}
        if d.get("draws", 0) > 1000:
            hitches.append(d)


def stats(vals):
    vals = sorted(vals)
    if not vals:
        return None
    return {"n": len(vals), "min": vals[0], "median": statistics.median(vals),
            "p95_nearest_lower": vals[int(.95 * (len(vals) - 1))], "max": vals[-1]}


wait_fields = ["prep_ms", "present_ms", "gpu_wait_ms", "thin_wait_ms", "pso_wait_ms", "frame_wait_ms"]
dominant = collections.Counter(max(wait_fields, key=lambda k: d.get(k, 0)) for d in hitches)
root = {
    "sha256": hashlib.sha256(data).hexdigest(),
    "bytes": len(data),
    "lines": len(lines),
    "first_ambient_utc": lines[world].split()[1],
    "last_log_utc": lines[-1].split()[1],
    "dense_draw_threshold_gt": 1000,
    "dense_logged_fps": stats(fps),
    "dense_logged_hitch_timings": {k: stats([d[k] for d in hitches if k in d])
                                    for k in ["dt_ms", "thin_wait_ms", "prep_ms", "pre_prep_ms",
                                              "present_ms", "gpu_wait_ms", "pso_wait_ms", "copies_ms", "draws"]},
    "largest_logged_wait_field": dict(dominant),
    "error_or_device_loss_or_unhandled": sum(bool(re.search(r"ERROR |DeviceRemoved|0x887A000[56]|unhandled exception", x, re.I)) for x in run),
    "freeze_entries": sum("freeze: frame" in x for x in run),
    "no_frame_stall_entries": sum("stall: no frame begun" in x for x in run),
}
print(json.dumps(root, indent=2))
