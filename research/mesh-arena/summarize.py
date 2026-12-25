"""Read public issue #320's launcher log without copying private paths or raw logs."""
import argparse
import bisect
import datetime as dt
import hashlib
import json
import re
import statistics as st
from pathlib import Path

STAMP = re.compile(r"\[stderr\] (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d+Z)")
FPS = re.compile(r"larp_gpu::host: ([\d.]+) fps, .*?, (\d+) draws/frame;")
MESH = re.compile(r"mesh_emu/frame: direct=(\d+).*?indirect=(\d+).*?flushes=(\d+) \(avg_batch=([\d.]+), arena_ovf=(\d+)\), hwm_seen=(\d+) \(gt1k=(\d+), max=(\d+)\)")
FLUSH = re.compile(r"mesh flush reasons/frame: slot_reuse=([\d.]+), item_limit=([\d.]+), arena_full=([\d.]+), ordering=([\d.]+)")
MEM = re.compile(r"streaming memory level=(\d+).*?local_mb=Some\((\d+)\) effective_budget_mb=Some\((\d+)\) target_mb=Some\((\d+)\)")
POOL = re.compile(r"mesh emulation runtime buffers ready arenas=(\d+) arena_mb=(\d+) output_mb=(\d+) compact_kb=(\d+) ring=(\d+) pool_mb=(\d+) adaptive_wide=(\w+)")


def parse(raw):
    fps, mesh, flush, mem, pool = [], [], [], [], []
    for line in raw.decode(errors="replace").splitlines():
        stamp = STAMP.search(line)
        if not stamp:
            continue
        at = dt.datetime.fromisoformat(stamp[1].replace('Z', '+00:00'))
        for pattern, dest, types in [(FPS, fps, (float, int)), (MESH, mesh, (int,int,int,float,int,int,int,int)),
                (FLUSH, flush, (float,)*4), (MEM, mem, (int,)*4), (POOL, pool, (int,)*6+(str,))]:
            match = pattern.search(line)
            if match:
                dest.append((at, *[cast(value) for cast, value in zip(types, match.groups())]))
    return fps, mesh, flush, mem, pool


def nearest(rows, at):
    ts = [r[0] for r in rows]
    i = bisect.bisect_left(ts, at)
    options = rows[max(0, i-1):i+1]
    if not options:
        return None
    row = min(options, key=lambda r: abs(r[0]-at))
    return row if abs((row[0]-at).total_seconds()) <= .5 else None


def summarize(raw):
    fps, mesh, flush, mem, pool = parse(raw)
    aligned = []
    for at, rate, draws in fps:
        m, f = nearest(mesh, at), nearest(flush, at)
        if m and f and m[3] > 0:
            aligned.append((at, rate, draws, m[3], f[3], m[4], m[8], m[2], m[1]))
    def group(rows):
        if not rows:
            return {'samples': 0}
        cols = list(zip(*rows))
        keys = ('fps', 'draws', 'flushes', 'arena_full', 'avg_batch', 'hwm_max', 'indirect', 'direct')
        return dict(samples=len(rows), **{k: st.median(v) for k,v in zip(keys, cols[1:])},
                    fraction_full=sum(cols[4])/sum(cols[3]))
    dense = [r for r in aligned if r[2] > 5000]
    mid = dt.datetime.fromisoformat('2026-12-25T19:03:00+00:00')
    first = dt.datetime.fromisoformat('2026-12-25T16:00:00+00:00')
    late_mem = [r for r in mem if r[0] >= mid]
    return {'sha256': hashlib.sha256(raw).hexdigest(), 'aligned': len(aligned),
        'dense_all': group(dense), 'first_session_dense': group([r for r in dense if r[0] < first]),
        'second_earlier_dense': group([r for r in dense if first <= r[0] < mid]),
        'second_late_dense': group([r for r in dense if r[0] >= mid]),
        'pool_configs': [list(r[1:]) for r in pool],
        'late_memory_samples': [{'level':r[1],'used_mb':r[2],'budget_mb':r[3],'target_mb':r[4]} for r in late_mem]}

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.log.read_bytes()), indent=2))
