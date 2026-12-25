"""Deduplicate a cumulative public log against the verified original prefix."""
import argparse
import collections
import hashlib
import json
import re
import statistics
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("log", type=Path)
p.add_argument("--prefix", type=Path, default=Path(__file__).with_name("aggregate.json"))
args = p.parse_args()
previous = json.loads(args.prefix.read_text())
data = args.log.read_bytes()
n = previous["bytes"]
assert hashlib.sha256(data[:n]).hexdigest() == previous["sha256"], "not the same exact session prefix"
assert data[n - 1:n] == b"\n", "prefix ends inside a line"
lines = data[n:].decode("utf-8", errors="replace").splitlines()
timestamps = [m[1] for line in lines if (m := re.match(r"\[stderr\] (\d{4}-\d\d-\d\dT\S+Z)", line))]
fps, hitches, fg = [], [], []
for line in lines:
    m = re.search(r"larp_gpu::host: ([0-9.]+) fps, ([0-9.]+) ms/frame .*?([0-9.]+) draws/frame", line)
    if m and float(m[3]) > 1000:
        fps.append(float(m[1]))
    if "hitch: frame interval" in line:
        d = {k: float(v) for k, v in re.findall(r"(\w+)=(-?\d+(?:\.\d+)?)", line)}
        if d.get("draws", 0) > 1000:
            hitches.append(d)
    m = re.search(r"XeSS frame generation: ([0-9.]+) presents a second, ([0-9.]+) pictures shown; "
                  r"between presents longest ([0-9.]+) ms, (\d+) over 50 ms, (\d+) over 100 ms; "
                  r"(\d+) without inputs, (\d+) paused", line)
    if m:
        fg.append(tuple(map(float, m.groups())))

def stats(values):
    v = sorted(values)
    return dict(n=len(v), min=v[0], median=statistics.median(v),
                p95_nearest_lower=v[int(.95*(len(v)-1))], max=v[-1]) if v else None

active = [r for r in fg if r[1] > r[0] + .1]
waits = ["prep_ms", "present_ms", "gpu_wait_ms", "thin_wait_ms", "pso_wait_ms", "frame_wait_ms"]
result = {
    "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
    "exact_original_prefix_bytes": n, "suffix_lines": len(lines),
    "first_suffix_utc": timestamps[0], "last_suffix_utc": timestamps[-1],
    "dense_logged_fps": stats(fps),
    "dense_logged_hitch_timings": {k: stats([d[k] for d in hitches if k in d])
                                   for k in ["dt_ms", "thin_wait_ms", "gpu_wait_ms", "pso_wait_ms", "draws"]},
    "largest_logged_wait_field": dict(collections.Counter(max(waits, key=lambda k:d.get(k,0)) for d in hitches)),
    "xefg_logged_windows": len(fg),
    "near_two_times_windows": sum(r[1] >= 1.9*r[0] for r in fg if r[0] > 0),
    "partial_generation_windows": sum(r[0]+.1 < r[1] < 1.9*r[0] for r in fg),
    "no_reported_output_uplift_windows": sum(r[1] <= r[0]+.1 for r in fg),
    "active_output_uplift_windows": len(active),
    "active_windows_with_missing_inputs": sum(r[5] > 0 for r in active),
    "active_windows_with_pauses": sum(r[6] > 0 for r in active),
    "active_median_real_present_rate": statistics.median(r[0] for r in active),
    "active_median_reported_output_rate": statistics.median(r[1] for r in active),
    "active_present_intervals_over_100_ms": int(sum(r[4] for r in active)),
    "sdk_interpolation_failure_warnings": sum("XeSS frame generation: generating failed" in x for x in lines),
    "error_or_device_loss_or_unhandled": sum(bool(re.search(r"ERROR |DeviceRemoved|0x887A000[56]|unhandled exception", x, re.I)) for x in lines),
}
print(json.dumps(result, indent=2))
