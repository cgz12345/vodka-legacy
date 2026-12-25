#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Analytic boxes, independent camera-depth queries, and finite-segment reference.
Replicates the optional WORLD_VISIBILITY depth confidence and WORLD_DIFFUSE
depth-aware interpolation equations. No game assets or GPU performance claims.
"""
import math
import json
from typing import Optional

Vec=tuple[float,float,float]
Box=tuple[Vec,Vec]

def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def add(a,b): return tuple(x+y for x,y in zip(a,b))
def scale(a,s): return tuple(x*s for x in a)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def length(a): return math.sqrt(dot(a,a))
def smoothstep(lo,hi,x):
    t=max(0.,min(1.,(x-lo)/(hi-lo)))
    return t*t*(3-2*t)

def intersect(o:Vec,d:Vec,box:Box,tmax:float)->Optional[float]:
    lo,hi=0.000001,tmax
    for i in range(3):
        if abs(d[i])<1e-12:
            if not box[0][i]<=o[i]<=box[1][i]: return None
        else:
            x=(box[0][i]-o[i])/d[i]; y=(box[1][i]-o[i])/d[i]
            lo=max(lo,min(x,y));hi=min(hi,max(x,y))
            if hi<lo:return None
    return lo

def camera_depth(uv,boxes,tan=.65,aspect=16/9,far=1000.):
    d=((2*uv[0]-1)*tan*aspect,-(2*uv[1]-1)*tan,1.)
    hits=[h for b in boxes if (h:=intersect((0.,0.,0.),d,b,far)) is not None]
    return min(hits,default=far) # Valid reverse-Z clear depth=0 -> far

def anchor_visibility(receiver:Vec,anchor:Vec,boxes,tan=.65,aspect=16/9,near=.1):
    delta=sub(anchor,receiver);distance=length(delta)
    if distance<.2:return 0.
    valid=0;visibility=1.
    for i in range(1,13):
        t=i/13.;v=add(receiver,scale(delta,t))
        if v[2]<=near or t*distance<max(.12,.01*receiver[2]):continue
        uv=(.5+.5*v[0]/(v[2]*tan*aspect),.5-.5*v[1]/(v[2]*tan))
        if not (0<=uv[0]<1 and 0<=uv[1]<1):continue
        scene=camera_depth(uv,boxes,tan,aspect)
        thickness=max(.06,.015*scene);gap=v[2]-scene
        if gap>max(.35,.12*scene):continue # unrelated foreground depth, unknown
        valid+=1
        visibility=min(visibility,1.-smoothstep(thickness,3*thickness,gap))
    return visibility*(.2+.8*min(1.,valid/12.))

def segment_visible(receiver,anchor,boxes):
    d=sub(anchor,receiver)
    return float(not any(intersect(receiver,d,b,.999) is not None for b in boxes))

def diffuse_weight(receiver,anchor,normal,rgb,vis,off=1.,fade=1.):
    d=sub(anchor,receiver);dist2=dot(d,d)
    if dist2<.04 or dist2>144:return (0.,0.,0.)
    cosine=max(0.,dot(scale(d,1/math.sqrt(dist2)),normal))
    weight=cosine*off*fade*.20/max(1.,dist2)*vis
    value=scale(rgb,weight);lum=dot(value,(.2126,.7152,.0722))
    return scale(value,min(1.,.04/max(lum,1e-12)))

def sample_depth_aware(samples,f,z,low=.025,high=.08):
    result=[0.,0.,0.]
    for i,(rgb,depth) in enumerate(samples):
        w=(f[0] if i&1 else 1-f[0])*(f[1] if i&2 else 1-f[1])
        compatible=1-smoothstep(low,high,abs(z-depth)/max(z,.01)) if depth>0 else 0
        for c in range(3):result[c]+=max(rgb[c],0)*w*compatible
    return tuple(result)

def main():
    receiver=(0.,0.,5.);anchor=(7.,0.,5.)
    scenarios={
        "clear_near":[ ],
        "wall_crossing":[((2.5,-2.,4.6),(3.5,2.,5.4))],
        "thin_panel":[((2.65,-2.,4.8),(2.85,2.,5.2))],
        "foreground_unrelated_occluder":[((.8,-2.,1.4),(1.7,2.,1.8))],
        "hidden_far_wall":[((6.3,-2.,4.8),(6.7,2.,5.2))],
    }
    rows=[]
    for name,boxes in scenarios.items():
        truth=segment_visible(receiver,anchor,boxes);estimate=anchor_visibility(receiver,anchor,boxes)
        rows.append(dict(scene=name,analytic_segment_visible=truth,old_unoccluded=1.,new_confidence=estimate,
                         old_abs_error=abs(1-truth),new_abs_error=abs(estimate-truth)))
    clear=rows[0]["new_confidence"];wall=rows[1]["new_confidence"]
    assert clear>.75 and wall<.05,(clear,wall)
    assert anchor_visibility(receiver,(4.,0.,5.),[])>.99
    assert all(0<=r["new_confidence"]<=1 for r in rows)
    # Off-screen beyond the camera: no proven visibility gives limited confidence.
    unknown=anchor_visibility((9.,0.,5.),(10.,0.,5.),[])
    assert abs(unknown-.2)<1e-9
    # Facing away never increases diffuse; visible lamp bounded by luminance.
    toward=diffuse_weight(receiver,anchor,(1.,0.,0.),(50.,25.,10.),clear)
    away=diffuse_weight(receiver,anchor,(-1.,0.,0.),(50.,25.,10.),clear)
    blocked=diffuse_weight(receiver,anchor,(1.,0.,0.),(50.,25.,10.),wall)
    assert dot(toward,(.2126,.7152,.0722))<=.04+1e-8 and away==(0.,0.,0.) and length(blocked)<length(toward)
    # Bright far-depth probe cannot reweight across the door/window edge.
    samples=[((.1,.08,.04),5.),((50.,50.,50.),30.),((.1,.08,.04),5.),((0.,0.,0.),0.)]
    mid=sample_depth_aware(samples,(.5,.5),5.)
    assert all(abs(a-b)<1e-9 for a,b in zip(mid,(.05,.04,.02)))
    # Camera movement across two adjacent probe centers gives continuous output.
    contiguous=[((.1,.08,.04),5.),((.2,.12,.06),5.),((.1,.08,.04),5.),((.2,.12,.06),5.)]
    left=sample_depth_aware(contiguous,(.49,.5),5.);right=sample_depth_aware(contiguous,(.51,.5),5.)
    assert max(abs(a-b) for a,b in zip(left,right))<=.0021
    print(json.dumps({"cases":rows,"unknown_confidence":unknown,"depth_edge_sample":mid,
        "mean_absolute_error_old":sum(r["old_abs_error"] for r in rows)/len(rows),
        "mean_absolute_error_new":sum(r["new_abs_error"] for r in rows)/len(rows),
        "note":"Foreground unrelated and offscreen occluders are deliberately included; proxy is not exact world visibility."},indent=2))
if __name__=="__main__":main()
