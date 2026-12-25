"""Verify the exact 48781ba 5-run builder gate evidence without reading game assets."""
import argparse
import gzip
import json
import re
from pathlib import Path

def audit(report):
    rows = []
    for path in sorted((report / "crashes/grp-d-title-bvh").glob("*/err.txt.gz")):
        with gzip.open(path, "rt", errors="replace") as f:
            log = re.sub(r"\x1b\[[0-9;]*m", "", f.read())
        queued = re.findall(r"queued spilled compute pipeline shader=([0-9a-f]+)", log)
        dropped = set(re.findall(r'a dispatch over structures nothing has built is dropped.*?hash="([0-9a-f]+)".*?why="its walks', log))
        skipped = [int(v) for v in re.findall(r'direct compute dispatch recorded=false count=(\d+) reason="bind"', log)]
        rows.append(dict(run=path.parent.name, queue_events=len(queued), queue_unique=len(set(queued)),
                         dropped_builder=sorted(set(queued)&dropped), dropped_nonbuilder=sorted(dropped-set(queued)),
                         observed_bind_failures_at_least=max(skipped,default=0)))
    assert len(rows)==5
    assert all(len(r["dropped_builder"])==21 and len(r["dropped_nonbuilder"])==5 for r in rows)
    assert all(r["dropped_builder"]==rows[0]["dropped_builder"] and r["dropped_nonbuilder"]==rows[0]["dropped_nonbuilder"] for r in rows)
    return rows

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--source",type=Path,required=True)
    a=p.parse_args()
    rows=audit(a.report)
    src=(a.source/"crates/larp-gpu/src/bvh.rs").read_text()
    allowed=src.split("const BUILDER_RAW_MEMORY: &[&str] = &[",1)[1].split("];",1)[0]
    hashes=re.findall(r'"([0-9a-f]{16})"',allowed)
    assert hashes==rows[0]["dropped_builder"],"allowlist does not exactly match the repeated log intersection"
    print(json.dumps(rows,indent=2))
