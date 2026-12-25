#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Independent 2-D screen-slice finite-thickness visibility mask prototype.

No game assets. A camera ray casts analytic segments into a one-dimensional
depth/radiance buffer; only this buffer is consumed by the estimators.
"""
from __future__ import annotations
import argparse
import json
import math
import time
from pathlib import Path
import numpy as np

PI = math.pi
INF = 1e30

def normalize(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

def cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]

# x horizontal, z vertical. Each segment consists of endpoints and Lambertian
# outgoing radiance (scalar, linear units). Geometry is two-sided for tests.
def scene(kind):
    segments = [((-9., 0.), (9., 0.), .10),
                ((-9., 0.), (-9., 5.), .15),
                ((9., 0.), (9., 5.), .15),
                ((-9., 5.), (9., 5.), .15)]
    # Finite wall, bright rectangle top/wall facing receiver.
    if kind in ("thin_wall", "occluded_lamp"):
        wall_h = 1.55 if kind == "thin_wall" else 3.1
        segments.append(((.05, 0.), (.05, wall_h), .03))
    segments.append(((2.2, 1.4), (2.2, 3.2), 8.0))
    return segments

def intersect(origin, ray, segments):
    t_best = np.full(ray.shape[:-1], INF)
    light = np.zeros_like(t_best)
    for a, b, value in segments:
        a = np.array(a)
        d = np.array(b) - a
        denom = cross(ray, d)
        valid = np.abs(denom) > 1e-12
        denom = np.where(valid, denom, 1.)
        t = cross(a-origin, d)/denom
        u = cross(a-origin, ray)/denom
        hit = valid & (t > 1e-4) & (u >= 0) & (u <= 1) & (t < t_best)
        t_best = np.where(hit, t, t_best)
        light = np.where(hit, value, light)
    return t_best, light

def camera_buffers(segments, camera, aim=(0., 1.3), pixels=640, fov=110.):
    eye = np.array(camera)
    forward = normalize(np.array(aim) - eye)
    side = np.array([forward[1], -forward[0]])
    x = ((np.arange(pixels)+.5)/pixels*2-1)*math.tan(math.radians(fov)/2)
    rays = normalize(forward + x[:,None]*side)
    t, light = intersect(eye, rays, segments)
    valid = t < INF/2
    return eye, eye + rays[valid]*t[valid,None], light[valid]

def basis(point, normal, samples):
    tangent = np.array([normal[1], -normal[0]])
    delta = samples-point
    forward = delta@normal
    lateral = delta@tangent
    theta = np.arctan2(lateral, forward)
    dist = np.linalg.norm(delta, axis=1)
    return theta, dist, tangent

def irradiance_reference(point, normal, geometry, count=16384):
    # Integrate the projected hemisphere of the 2-D slice.
    theta = -PI/2 + (np.arange(count)+.5)*PI/count
    tangent = np.array([normal[1], -normal[0]])
    rays = np.cos(theta[:,None])*normal + np.sin(theta[:,None])*tangent
    _, rad = intersect(point+normal*.002, rays, geometry)
    return float(np.dot(rad,np.cos(theta))*PI/count/2)

def baseline(point, normal, surface, light):
    # Current ambient gather in the source uses projected area / (distance²+r²),
    # with directional harmonics and mean-hold at later resolve. This slice
    # models just the unoccluded local gather; it is NOT a pixel-exact clone.
    d = surface-point
    dd = np.sum(d*d, axis=1)
    w = 1/(dd+.25)
    front = (d@normal) > .005
    w = w*front
    return float(w@light / max(w.sum(),1e-10))

def interval_mask(lo, hi, count):
    lo=max(lo,-PI/2); hi=min(hi,PI/2)
    if hi<=lo: return 0
    # Center-sample sectors, avoiding inflation by two boundary sectors.
    a=max(0, math.ceil((lo+PI/2)*count/PI-.5))
    b=min(count-1, math.floor((hi+PI/2)*count/PI-.5))
    return 0 if b<a else ((1 << (b-a+1))-1)<<a

def visibility_mask(point, normal, eye, surface, light, count=32, thickness=.12, horizon=False):
    # A depth sample represents a finite slab extending behind it along the
    # view ray. Union angular occupancy in near-to-far order (first hit).
    theta, distance, _ = basis(point, normal, surface)
    valid = (distance>.035) & (theta>-PI/2) & (theta<PI/2)
    near = surface[valid]
    radiance = light[valid]
    distance = distance[valid]
    # Adjacent camera rays supply a screen footprint: estimate half the adjacent
    # visible position spacing but cap it at depth discontinuities.
    left = np.r_[np.linalg.norm(np.diff(surface, axis=0),axis=1),0.]
    right = np.r_[0.,np.linalg.norm(np.diff(surface, axis=0),axis=1)]
    footprint = np.clip(np.maximum(np.minimum(left,right), .005)*.5,.0025,.065)[valid]
    back = near + normalize(near-eye)*thickness
    theta_back, _, _ = basis(point,normal,back)
    theta_near=theta[valid]
    spread=np.arctan2(footprint,distance)
    lo=np.minimum(theta_near,theta_back)-spread
    hi=np.maximum(theta_near,theta_back)+spread
    # Ignore slabs that wrap around the entire hemisphere when behind receiver.
    near_weight=np.cos(theta_near)>0
    edges=np.linspace(-PI/2,PI/2,count+1)
    weights=(np.sin(edges[1:])-np.sin(edges[:-1]))/2
    occupied=0; result=0.; updates=0
    for i in np.argsort(distance,kind="stable"):
        if not near_weight[i]: continue
        # One-sided horizon approximation fills all lower-elevation sectors,
        # while the finite bitmask can leave holes behind thin blockers.
        low, high = float(lo[i]), float(hi[i])
        if horizon:
            if theta_near[i] < 0: low = -PI/2
            else: high = PI/2
        mask=interval_mask(low,high,count)
        new=mask & ~occupied
        while new:
            bit=new & -new
            idx=bit.bit_length()-1
            result+=float(radiance[i]*weights[idx])
            updates+=1
            new ^= bit
        occupied |= mask
        if occupied == (1<<count)-1: break
    # Unknown sectors do NOT become black rays, and are not renormalized.
    # Report observed coverage; a production blend should preserve the baseline
    # outside observed sectors.
    coverage = float(sum(weights[k] for k in range(count) if occupied & (1<<k)))
    # Explicit baseline for uncovered sectors: avoid manufacturing zero light.
    return result + (1-coverage)*baseline(point,normal,surface,light), coverage, updates

def run(pixels=640,sectors=32):
    records=[]
    costs = dict(baseline=0., mask=0., horizon=0.)
    for name in ("thin_wall","occluded_lamp","open_view"):
        segments=scene(name)
        points=[np.array([x,.005]) for x in (-2.0,-1.5,-1.0,-.5,1.5)]
        normal=np.array([0.,1.])
        for camera in [(-2.3,4.5),(-4.0,4.7),(-1.2,4.2)]:
            eye,surface,light=camera_buffers(segments,camera,pixels=pixels)
            for p in points:
                ref=irradiance_reference(p,normal,segments)
                t=time.perf_counter()
                base=baseline(p,normal,surface,light)
                costs["baseline"]+=time.perf_counter()-t
                t=time.perf_counter()
                mask,cov,updates=visibility_mask(p,normal,eye,surface,light,sectors)
                costs["mask"]+=time.perf_counter()-t
                t=time.perf_counter()
                horizon,hcov,_=visibility_mask(p,normal,eye,surface,light,sectors,horizon=True)
                costs["horizon"]+=time.perf_counter()-t
                records.append(dict(scene=name,camera=camera,point=p.tolist(),reference=ref,baseline=base,mask=mask,horizon=horizon,coverage=cov,horizon_coverage=hcov,sector_updates=updates))
    metrics={}
    for name in ("thin_wall","occluded_lamp","open_view"):
        rows=[r for r in records if r["scene"]==name]
        r=np.array([[x["reference"],x["baseline"],x["mask"],x["horizon"]] for x in rows])
        err=np.abs(r[:,1:]-r[:,:1])
        # Camera-motion error: reference fixed per world sample, so camera-to-camera
        # absolute standard deviation measures estimator instability.
        camera_std=np.std(r.reshape(3,5,4),axis=0).mean(axis=0)
        metrics[name]={"mean_absolute_error_baseline":float(err[:,0].mean()),
                       "mean_absolute_error_mask":float(err[:,1].mean()),
                       "mean_absolute_error_horizon":float(err[:,2].mean()),
                       "mean_baseline":float(r[:,1].mean()),"mean_mask":float(r[:,2].mean()),
                       "mean_reference":float(r[:,0].mean()),
                       "camera_std_baseline":float(camera_std[1]), "camera_std_mask":float(camera_std[2]), "camera_std_horizon":float(camera_std[3]),
                       "mean_observed_coverage":float(np.mean([x["coverage"] for x in rows]))}
    return {"pixels":pixels,"sectors":sectors,"metrics":metrics,"records":records,
            "mean_cpu_us_per_receiver":{k:v*1e6/len(records) for k,v in costs.items()}}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,default=Path("ssgi_visibility_bitmask_results.json"))
    ap.add_argument("--pixels",type=int,default=640)
    ap.add_argument("--sectors",type=int,choices=[16,32,64],default=32)
    a=ap.parse_args()
    assert a.pixels>=64
    # Deterministic interval invariants including the 32-bit upper boundary.
    for n in (16,32,64):
        assert interval_mask(-PI/2,PI/2,n)==(1<<n)-1
        assert interval_mask(0,0,n)==0
        assert interval_mask(-PI,-PI/2,n)==0
        assert interval_mask(PI/2,PI,n)==0
        assert interval_mask(-PI/2,0,n).bit_count()==n//2
    start=time.perf_counter()
    report=run(a.pixels,a.sectors)
    report["elapsed_cpu_s_including_reference"]=time.perf_counter()-start
    for row in report["records"]:
        assert 0<=row["coverage"]<=1+1e-12
        assert 0<=row["sector_updates"]<=a.sectors
        assert all(math.isfinite(row[k]) and row[k]>=0 for k in ("reference","baseline","mask"))
    a.out.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report["metrics"],indent=2))
if __name__=="__main__":
    main()
