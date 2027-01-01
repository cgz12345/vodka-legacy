"""Summarize existing mesh statistics without redistributing the log."""
import hashlib,json,re,statistics,sys
from pathlib import Path
raw=Path(sys.argv[1]).read_bytes()
mesh=[]; reasons=[]; refused=[]
for line in raw.decode("utf-8",errors="replace").splitlines():
    if "mesh_emu/frame:" in line:
        c={k:float(v) for k,v in re.findall(r"\b([a-zA-Z0-9_]+)=([\d.]+)",line)}
        if c.get("direct",0)+c.get("indirect",0)>=1000: mesh.append(c)
    if "mesh flush reasons/frame:" in line:
        c={k:float(v) for k,v in re.findall(r"([a-z_]+)=([\d.]+)",line)}
        if sum(c.values())>=50: reasons.append(c)
    if "mesh fast candidate refused" in line:
        m=re.search(r'shader="([^"]+)".*?reason="([^"]+)".*?detail="([^"]+)".*?count=(\d+)',line)
        if m: refused.append({"shader_id":m[1],"reason":m[2],"detail":m[3],"reported_count":int(m[4])})
def stats(cases,k):
    x=[v[k] for v in cases if k in v]
    return {"median":statistics.median(x),"min":min(x),"max":max(x)} if x else None
out={"source_sha256":hashlib.sha256(raw).hexdigest(),"mesh_windows":len(mesh),
     "per_frame":{k:stats(mesh,k) for k in ("direct","indirect","flushes","avg_batch","arena_ovf","fast_direct","fast_indirect","global_barriers","scoped_barriers","imm_global","indexed_unpack","prep_skipped")},
     "windows_with_any_fast":sum(v.get("fast_direct",0)+v.get("fast_indirect",0)>0 for v in mesh),
     "flush_reason_windows":len(reasons),"flush_reasons_per_frame":{k:stats(reasons,k) for k in ("slot_reuse","item_limit","arena_full","ordering")},
     "sampled_compiler_refusals":refused}
print(json.dumps(out,indent=2))
