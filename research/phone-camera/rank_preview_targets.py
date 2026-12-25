"""Rank square color targets from existing Vodka diagnostic capture dumps.

This is a review aid, not proof of title-camera identity or a GPU execution trace.
Only compare frames from the same process; addresses may be recycled even there.
"""
import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from PIL import Image, ImageChops

NAME = re.compile(r'^frame-(\d+)-(\d+)-(0x[\da-fA-F]+)-(\d+)x(\d+)-f(\d+)\.png$')
ADDRESS = re.compile(r'(?<![\da-fA-F])0x[\da-fA-F]+(?![\da-fA-F])')
# Color formats suitable for visual triage, not every format supported by D3D12.
COLOR = {10, 24, 26, 27, 28, 29, 87, 88, 90, 91, 92, 93}


def picture(path, crop=None):
    with Image.open(path) as original:
        rgb = original.convert('RGB')
    if crop:
        rgb = rgb.crop(crop)
    r,g,b = rgb.split()
    peak = ImageChops.lighter(ImageChops.lighter(r,g),b)
    hist = peak.histogram()
    count = sum(hist)
    return {'width':rgb.width,'height':rgb.height,'black_fraction_le_3': sum(hist[:4])/count,
        'peak_mean': sum(i*n for i,n in enumerate(hist))/count,
        'rgb_sha256': hashlib.sha256(rgb.tobytes()).hexdigest()}


def ops_for(folder, frame, address):
    p = folder / f'frame-{frame}-ops.txt'
    if not p.is_file():
        return {'mentions': 0, 'sample': [], 'available': False}
    count, sample = 0, []
    with p.open(encoding='utf-8', errors='replace') as stream:
        for i,line in enumerate(stream,1):
            # Exact token matching, never confuse 0x12 with 0x123.
            if address.lower() not in {a.lower() for a in ADDRESS.findall(line)}:
                continue
            count += 1
            if len(sample) < 6:
                sample.append({'line':i, 'record':line.rstrip()[:1000]})
    return {'mentions':count,'sample':sample,'available':True}


def rank(folder):
    groups = defaultdict(list)
    for p in sorted(folder.glob('frame-*-f*.png')):
        m = NAME.match(p.name)
        if not m:
            continue
        frame, order, address, w, h, fmt = m.groups()
        frame, order,w,h,fmt = map(int,(frame,order,w,h,fmt))
        if fmt not in COLOR or min(w,h) < 128 or max(w,h)/min(w,h) > 1.1:
            continue
        stats = picture(p)
        # Current capture supports half and full sizes; reject inconsistent data.
        if (stats['width'],stats['height']) not in [(w,h),(max(1,w//2),max(1,h//2))]:
            continue
        groups[(address.lower(),w,h,fmt)].append(dict(frame=frame, order=order, path=p.name, **stats))
    result=[]
    for (address,w,h,fmt),rows in groups.items():
        rows.sort(key=lambda a:(a['frame'],a['order']))
        for row in rows:
            row['ops'] = ops_for(folder,row['frame'],address)
        result.append(dict(address=address, width=w,height=h, format=fmt, frames=len({r['frame'] for r in rows}),
                           all_dark=all(r['black_fraction_le_3']>=.99 for r in rows),
                           same_rgb=len({r['rgb_sha256'] for r in rows})==1, samples=rows))
    return sorted(result,key=lambda g:(-g['frames'],g['width'],g['address']))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture',type=Path)
    args=p.parse_args()
    print(json.dumps(rank(args.capture),indent=2))
