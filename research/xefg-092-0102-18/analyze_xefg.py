"""Read-only analysis of Legacy XeFG meter logs; no raw log text or paths in output."""
import argparse
import hashlib
import json
import re
import statistics
from pathlib import Path

BUILD = re.compile(r'\bvodka: vodka build version="([^"]+)" build="VODKA-BUILD-ID:([0-9a-f]+-\d{14});"')
ADAPTER = re.compile(r'larp_gpu::host: host device: selected hardware adapter .*?driver_umd=([\d.]+).*?vendor=0x([0-9a-f]+) device=0x([0-9a-f]+) vram_mib=(\d+)')
CONTEXT = re.compile(r'larp_gpu::dlss: upscaler: the title made its FidelityFX context upscaler="([^"]+)".*?max_render=(\d+x\d+) max_upscale=(\d+x\d+)')
NATIVE = re.compile(r'larp_gpu::draw: TAAU XeSS FG: native resolve inputs validated render=\[(\d+), (\d+)\] output=\[(\d+), (\d+)\]')
SETTINGS = re.compile(r'\b(frame_rate|upscaler|upscaler_mode|upscaler_sharpening|frame_generation|frame_generator|resolution)=([A-Za-z0-9_.-]+)')
CHAIN = re.compile(r'larp_gpu::xefg: XeSS frame generation: its swap chain presents version="([^"]+)" asked=(\d+) most=(\d+) multiplier=(\d+)')
HOST = re.compile(r'larp_gpu::host: [^\n]*? (\d+) draws/frame')
METER = re.compile(r'larp_gpu::xefg: XeSS frame generation: ([\d.]+) presents a second, ([\d.]+) pictures shown; between presents longest ([\d.]+) ms, (\d+) over 50 ms, (\d+) over 100 ms; (\d+) without inputs, (\d+) paused;')
TIME = re.compile(r'\b(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z)\b')
RECEIPTS = re.compile(r'input_receipts=InputReceipts \{([^}]+)\}')
PAIR = re.compile(r'paired_tag_outcomes_one_extra_unknown=PairedOutcomes \{([^}]+)\}')
FIELDS = ('accepted','history_reset','explicit_missing','sdk_present_failed')
CLASSES = ('continuous','input_reset','reenable','both_reset')

def mean(x):
    return round(statistics.mean(x), 4) if x else None

def aggregate(rows):
    if not rows:
        return {'windows': 0, 'base_rate_mean': None,'shown_rate_mean': None,
                'shown_per_present': None,'receipt_totals': None,'paired_outcomes':None}
    base = [x['base'] for x in rows]
    shown = [x['shown'] for x in rows]
    peaks = [x['peak'] for x in rows]
    # Rate estimates, not measured display intervals or exact frame counts.
    receipt_rows = [x['receipts'] for x in rows if x['receipts'] is not None]
    pairs = [x['pairs'] for x in rows if x['pairs'] is not None]
    totals = {k:sum(r[k] for r in receipt_rows) for k in FIELDS} if len(receipt_rows)==len(rows) else None
    paired = ({k:[sum(r[k][i] for r in pairs) for i in range(3)] for k in CLASSES}
            | {'no_matching_tag':sum(r['no_matching_tag'] for r in pairs)}) if len(pairs)==len(rows) else None
    paired_rates = {}
    for k in CLASSES:
        if paired is not None:
            one,extra,unknown=paired[k]
            paired_rates[k]=round(extra/(one+extra),4) if one+extra else None
    return {
        'windows':len(rows),'base_rate_mean':mean(base),'shown_rate_mean':mean(shown),
        'shown_per_present':round(sum(shown)/sum(base),4),
        'windows_ratio_below_1_9':sum(y/x<1.9 for x,y in zip(base,shown)),
        'median_window_longest_base_interval_ms':round(statistics.median(peaks),3),
        'windows_peak_over_200_ms':sum(x>200 for x in peaks),
        'without_inputs':sum(x['missing'] for x in rows),'paused':sum(x['paused'] for x in rows),
        'receipt_windows':len(receipt_rows),'receipt_totals':totals,
        'history_reset_per_accepted':round(totals['history_reset']/totals['accepted'],4) if totals and totals['accepted'] else None,
        'paired_windows':len(pairs),'paired_outcomes':paired,'paired_extra_fraction_known':paired_rates or None,
    }

def parse_receipts(line):
    m=RECEIPTS.search(line)
    if not m:return None
    r={k:int(v) for k,v in re.findall(r'(\w+): (\d+)',m[1])}
    return {k:r[k] for k in FIELDS} if all(k in r for k in FIELDS) else None

def parse_pairs(line):
    m=PAIR.search(line)
    if not m:return None
    r={k:list(map(int,v)) for k,*v in re.findall(r'(\w+): \[(\d+), (\d+), (\d+)\]',m[1])}
    n=re.search(r'no_matching_tag: (\d+)',m[1])
    return {k:r[k] for k in CLASSES}|{'no_matching_tag':int(n[1])} if n and all(k in r for k in CLASSES) else None

def analyze(data):
    """Split each startup at exact build receipt; unknown prefix is not counted."""
    sessions=[]; current=None; draws=None; dropped_prefix=0
    for line in data.decode('utf-8',errors='replace').splitlines():
        m=BUILD.search(line)
        if m:
            current={'version':m[1],'build_id':m[2],'adapters':set(),'contexts':set(),
                'chains':set(),'native_extents':set(),'settings':set(),'rows':[],'timestamps':{},'duplicates':0,'conflicts':0,'zero_rate':0}
            sessions.append(current);draws=None;continue
        meter=METER.search(line)
        if current is None:
            if meter:dropped_prefix+=1
            continue
        for pat,key in [(ADAPTER,'adapters'),(CONTEXT,'contexts'),(CHAIN,'chains'),(NATIVE,'native_extents')]:
            m=pat.search(line)
            if m:current[key].add(m.groups())
        if line.startswith('[stdout] settings') and 'options set:' in line:
            values = line.split('options set:',1)[1]
            if 'upscaler=Game Default (TAAU)' in values:
                values=values.replace('upscaler=Game Default (TAAU)','upscaler=native_taau')
            current['settings'].update(SETTINGS.findall(values))
        m=HOST.search(line)
        if m:draws=int(m[1])
        if meter:
            base,shown,peak=map(float,meter.groups()[:3]);missing,paused=map(int,meter.groups()[5:7])
            if base<=0:
                current['zero_rate']+=1;continue
            row=dict(base=base,shown=shown,peak=peak,missing=missing,paused=paused,draws=draws,
                     receipts=parse_receipts(line),pairs=parse_pairs(line))
            ts=TIME.search(line)
            if ts:
                prior=current['timestamps'].get(ts[1])
                if prior is not None:
                    k='duplicates' if prior==row else 'conflicts'
                    current[k]+=1
                    continue
                current['timestamps'][ts[1]]=row
            current['rows'].append(row)
    result=[]
    for s in sessions:
        rows=s.pop('rows');s.pop('timestamps')
        restricted=[r for r in rows if r['missing']==0 and r['paused']==0]
        narrow=[r for r in restricted if r['draws'] is not None and 6000<=r['draws']<=8500]
        for key in ('adapters','contexts','chains','native_extents','settings'):s[key]=sorted(s[key])
        s['all_meter_windows']=aggregate(rows)
        s['continuous_input_windows']=aggregate(restricted)
        s['continuous_share']=round(len(restricted)/len(rows),4) if rows else None
        s['continuous_draws_6000_8500']=aggregate(narrow)
        result.append(s)
    return {'sha256':hashlib.sha256(data).hexdigest(),'excluded_unidentified_prefix_windows':dropped_prefix,'sessions':result}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('logs',nargs='+',type=Path)
    args=p.parse_args()
    print(json.dumps([analyze(f.read_bytes()) for f in args.logs],indent=2,allow_nan=False))

if __name__=='__main__':main()
