"""Summarize old and current Vodka interval logs without exposing raw log text.

This is diagnostic evidence, not a controlled benchmark or frame-time percentile.
"""
import argparse
import bisect
import datetime as dt
import hashlib
import json
import re
import statistics as stats
from pathlib import Path

ANSI = re.compile(r"(?:\x1b|\\u001[bB])\[[0-?]*[ -/]*[@-~]")
STAMP = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z")
NUM = r"([0-9]+(?:\.[0-9]+)?)"
HOST = re.compile(
    r"larp_gpu::host:\s*" + NUM + r" fps, " + NUM + r" ms/frame \("
    + NUM + r" ms preparing: copies " + NUM + r" ms " + NUM + r" MB; "
    + NUM + r" ms on the GPU; " + NUM + r" ms copying back " + NUM
    + r" MB\), " + NUM + r" draws/frame; dropped per frame: "
    + NUM + r" without a host pipeline \(" + NUM + r" being made\), "
    + NUM + r" indirect executions"
)
HOST_KEYS = ("host_fps", "interval_mean_frame_ms", "submission_prepare_ms",
             "copies_ms", "copies_mb", "submission_gpu_wait_ms", "copyback_ms",
             "copyback_mb", "draws", "dropped", "pipelines_making", "indirect")
MESH_KEYS = {"direct", "indirect", "flushes", "avg_batch", "arena_ovf", "hwm_seen",
             "gt1k", "max", "shadow_skip", "direct_groups", "direct_Mverts",
             "fast_direct", "fast_indirect", "fast_wide", "fast_wide_cap_miss",
             "indexed_unpack", "prep_skipped", "scoped_barriers", "global_barriers",
             "imm_scoped", "imm_global", "prep_root_elided", "extra_root_elided",
             "shared_split_snapshots"}
TRACE_KEYS = {"frames", "claims", "busy", "polls", "samples", "words", "wait_ns", "poll_ns"}
FLUSH_KEYS = {"slot_reuse", "item_limit", "arena_full", "ordering"}
PAIR = re.compile(r"\b([A-Za-z_][A-Za-z_0-9]*)=" + NUM + r"(?![.\d])")
BUILD = re.compile(r"VODKA-BUILD-ID:([a-fA-F0-9]{7,40}-\d{14});")
RECEIPT = re.compile(r"host device: selected hardware adapter.*?vendor=(0x[0-9a-fA-F]+).*?device=(0x[0-9a-fA-F]+).*?vram_mib=(\d+)")


def stamp(value):
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def events(raw):
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16", errors="replace")
    else:
        text = raw.decode("utf-8-sig", errors="replace")
    text = ANSI.sub("", text)
    # PowerShell's older Tee/NativeCommandError wraps words, even inside
    # timing fields. Reassemble a single timestamped record but never span
    # another timestamp. Ignore any text not matched by the numeric schemas.
    matches = list(STAMP.finditer(text))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        payload = re.sub(r"\r\n|\r|\n", "", text[m.end():end])
        yield stamp(m[0]), payload


def fields(payload, keys, required):
    result = {}
    for k, v in PAIR.findall(payload):
        if k not in keys:
            continue
        if k in result:
            return None
        result[k] = float(v) if "." in v else int(v)
    return result if required <= result.keys() else None


def parse(raw):
    sessions = []
    def empty():
        return dict(build=None, adapter=None, host=[], mesh=[], flush=[], trace=[])
    current = empty()
    def finish():
        nonlocal current
        if any(current[k] for k in ("host", "mesh", "flush", "trace")):
            sessions.append(current)
        current = empty()
    last = None
    for at, payload in events(raw):
        build = BUILD.search(payload)
        adapter = RECEIPT.search(payload)
        if last is not None and (last - at).total_seconds() > 2:
            finish()
        if build and any(current[k] for k in ("host", "mesh", "trace", "flush")):
            finish()
        if build:
            current["build"] = build[1]
        if adapter and current["host"]:
            finish()
        if adapter:
            current["adapter"] = dict(vendor=adapter[1], device=adapter[2], vram_mib=int(adapter[3]))
        last = at
        host = HOST.search(payload)
        if host:
            current["host"].append((at, dict(zip(HOST_KEYS, map(float, host.groups())))))
        for marker, name, keys, required in (
            ("mesh_emu/frame:", "mesh", MESH_KEYS, {"direct", "indirect", "flushes", "avg_batch"}),
            ("mesh flush reasons/frame:", "flush", FLUSH_KEYS, FLUSH_KEYS),
            ("mesh HWM CPU trace interval", "trace", TRACE_KEYS, TRACE_KEYS),
        ):
            if marker in payload:
                f = fields(payload.split(marker, 1)[1], keys, required)
                if f is not None and (name != "trace" or f["frames"] > 0):
                    current[name].append((at, f))
    finish()
    return sessions


def medians(rows):
    keys = set().union(*(r.keys() for r in rows)) if rows else set()
    return {key: {"median": stats.median(vals), "samples": len(vals)}
            for key in sorted(keys)
            if (vals := [r[key] for r in rows if key in r])}


def aligned(host, other, tolerance=.35):
    # Only a mutually unique nearby sample can form a pair; no reuse,
    # guessed merge across runs, or filling absent counters with zeros.
    other = sorted(other, key=lambda row: row[0])
    times = [at for at, _ in other]
    delta = dt.timedelta(seconds=tolerance)
    hits = [range(bisect.bisect_left(times, at-delta), bisect.bisect_right(times, at+delta))
            for at, _ in host]
    counts = {}
    for row in hits:
        for i in row:
            counts[i] = counts.get(i, 0) + 1
    return [(h, other[row[0]][1]) for (_, h), row in zip(host, hits)
            if len(row) == 1 and counts[row[0]] == 1]


def summarize(raw, min_draws=0, start=None, end=None):
    output = []
    for session in parse(raw):
        def in_window(at):
            return (start is None or at >= start) and (end is None or at <= end)
        host = [(at, r) for at, r in session["host"] if in_window(at) and r["draws"] >= min_draws]
        mesh = [(at, r) for at, r in session["mesh"] if in_window(at)]
        flush = [(at, r) for at, r in session["flush"] if in_window(at)]
        trace = [(at, r) for at, r in session["trace"] if in_window(at)]
        mp, fp, tp = (aligned(host, other) for other in (mesh, flush, trace))
        hwm = None
        if tp:
            total = {k: sum(r[k] for _, r in tp) for k in TRACE_KEYS}
            frames = total["frames"]
            hwm = dict(aligned_intervals=len(tp), reported_frames=frames,
                       claims_per_reported_frame=total["claims"]/frames,
                       busy_per_reported_frame=total["busy"]/frames,
                       polls_per_reported_frame=total["polls"]/frames,
                       completed_samples_per_reported_frame=total["samples"]/frames,
                       words_per_reported_frame=total["words"]/frames,
                       cpu_lock_wait_ms_per_reported_frame=total["wait_ns"]/frames/1e6,
                       cpu_poll_wall_ms_per_reported_frame=total["poll_ns"]/frames/1e6)
        output.append(dict(build=session["build"], adapter=session["adapter"],
                           host_samples=len(host),
                           host=medians([r for _, r in host]),
                           mesh_aligned_samples=len(mp),
                           mesh=medians([r for _,r in mp]),
                           flush_aligned_samples=len(fp),
                           flush=medians([r for _,r in fp]),
                           hwm_cpu=hwm))
    return dict(sha256=hashlib.sha256(raw).hexdigest(), min_draws=min_draws,
                note="Interval medians, not 1% lows or a matched scene comparison; CPU durations are not GPU execution.",
                sessions=output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, nargs="+")
    parser.add_argument("--min-draws", type=int, default=0)
    parser.add_argument("--start", type=stamp)
    parser.add_argument("--end", type=stamp)
    args = parser.parse_args()
    if args.min_draws < 0 or (args.start and args.end and args.start > args.end):
        parser.error("invalid filter")
    print(json.dumps([summarize(p.read_bytes(), args.min_draws, args.start, args.end) for p in args.log], indent=2))
