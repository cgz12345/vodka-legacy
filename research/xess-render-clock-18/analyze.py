"""Reparse the two contributor logs locally; no external files are uploaded."""
import json
import re
import sys
from pathlib import Path
from statistics import mean

def parse(path):
    clocks, reset, fg, rates = [], [], [], []
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        c = re.search(r'XeSS clocks .*?mode=(\d+).*?gaps=\[(.*?)\] repeats=\[(.*?)\]', line)
        if c:
            clocks.append((int(c[1]), [int(i) for i in c[2].split(',')], [int(i) for i in c[3].split(',')]))
        if 'upscaler temporal history resets backend="XeSS"' in line:
            reset.append({k: int(v) for k,v in re.findall(r'\b(\w+)=(\d+)', line)})
        if 'XeSS frame generation:' in line and 'input_receipts=' in line:
            f = {k:int(v) for k,v in re.findall(r'\b(\w+): (\d+)', line)}
            fg.append(f)
            m = re.search(r'([\d.]+) presents a second, ([\d.]+) pictures shown; between presents longest ([\d.]+) ms.*?; (\d+) without inputs, (\d+) paused', line)
            if m and f.get('accepted', 0) >= 20 and int(m[4]) == int(m[5]) == 0:
                rates.append(tuple(map(float, m.groups()[:3])))
    sums = lambda rows, keys: {k:sum(r.get(k,0) for r in rows) for k in keys}
    out = sums(fg, ['accepted','history_reset','explicit_missing','sdk_present_failed'])
    return {'modes': sorted({c[0] for c in clocks}), 'clock_reports':len(clocks),
            'gaps':[sum(c[1][i] for c in clocks) for i in range(3)],
            'repeats':[sum(c[2][i] for c in clocks) for i in range(3)],
            'sr':sums(reset,['frame_gap','frame_gap_forward_one_skipped','requested_or_invalid_time','initial_or_invalidated','experimental_xess_single_gap_skipped']),
            'fg':out, 'fg_reset_pct':100*out['history_reset']/out['accepted'] if out['accepted'] else None,
            'active':{'windows':len(rates),'presents_per_s':mean(r[0] for r in rates),'pictures_per_s':mean(r[1] for r in rates),'max_interval_ms':max(r[2] for r in rates)} if rates else None}
if __name__ == '__main__':
    print(json.dumps({Path(p).name: parse(p) for p in sys.argv[1:]}, indent=2))
