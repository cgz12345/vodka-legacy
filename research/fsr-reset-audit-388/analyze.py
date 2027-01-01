"""Summarize an existing #388 log without exporting raw log lines."""
import collections
import hashlib
import json
import re
import statistics
import sys
from pathlib import Path

raw=Path(sys.argv[1]).read_bytes()
lines=raw.decode("utf-8",errors="replace").splitlines()
sr=collections.defaultdict(collections.Counter)
fg=collections.Counter()
active=[]
hitches=[]
keys=("dispatches","requested_or_invalid_time","initial_or_invalidated","frame_gap",
      "frame_gap_forward_one_skipped","frame_gap_forward_large","frame_gap_backwards",
      "experimental_xess_single_gap_skipped","render_changed","output_changed")
for l in lines:
    if "upscaler temporal history resets" in l:
        m=re.search(r'backend="([^"]+)"',l)
        if m:
            b=sr[m[1]]
            b["lines"]+=1
            for key in keys:
                value=re.search(r"(?<!\w)"+key+r"=(\d+)",l)
                if value: b[key]+=int(value[1])
    if "XeSS frame generation:" in l and (m:=re.search(r"input_receipts=InputReceipts \{([^}]+)\}",l)):
        fg.update({k:int(v) for k,v in re.findall(r"(\w+): (\d+)",m[1])})
    if "INFO larp_gpu::host:" in l and (m:=re.search(r"([\d.]+) fps, ([\d.]+) ms/frame .*? (\d+) draws/frame;",l)):
        f,t,d=float(m[1]),float(m[2]),int(m[3])
        if d>=1000: active.append((f,t,d))
    if "hitch: frame interval exceeded threshold" in l:
        nums={k:float(v) for k,v in re.findall(r"\b([a-z_]+)=([\d.]+)",l)}
        if nums.get("draws",0)>=1000 and nums.get("dt_ms",0)>250: hitches.append(nums)
dominance={}
for k in ("gpu_wait_ms","thin_wait_ms","pso_wait_ms","copies_ms","residency_ms","heapfeed_ms","present_ms","fg_submit_ms"):
    dominance[k]={"median":statistics.median(x.get(k,0) for x in hitches) if hitches else None,
                  "at_least_half_interval":sum(x.get(k,0)>=x["dt_ms"]*.5 for x in hitches)}
result={"source_sha256":hashlib.sha256(raw).hexdigest(),"lines":len(lines),"sr_printed_reset_windows":sr,
        "fg_receipts":fg,"fg_reset_fraction":fg["history_reset"]/fg["accepted"] if fg["accepted"] else None,
        "native_5s_intervals_draws_ge1000":{"samples":len(active),"median_fps":statistics.median(x[0] for x in active) if active else None,
         "min_fps":min((x[0] for x in active),default=None),"max_fps":max((x[0] for x in active),default=None),
         "mean_interval_over250":sum(x[1]>250 for x in active)},
        "hitches_draws_ge1000_over250":{"count":len(hitches),"dominance":dominance}}
print(json.dumps(result,indent=2))
