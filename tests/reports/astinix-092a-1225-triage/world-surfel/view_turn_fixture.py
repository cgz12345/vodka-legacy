#!/usr/bin/env python3
"""Synthetic fixed-receiver camera-turn test for persistent observed surfels.

Not an implementation of the game's ambient shader. The scene is synthetic,
linear radiance is known, and the box is an exact occluder oracle analogous
to *proved* geometry. Unknown/never-observed surfels are absent. No
performance or full scene-coverage inference from this CPU fixture.
"""
import argparse, json
from pathlib import Path
import numpy as np
LUMA=np.array([.2126,.7152,.0722])
PILLAR=(np.array([.45,0.,.45]),np.array([1.45,2.5,1.45]))
RECEIVER=np.array([0.,.02,0.])
CAMERA=np.array([0.,1.6,-.5])
NORMAL=np.array([0.,1.,0.])


def scene():
    points=[]; normals=[]; colors=[]; areas=[]
    for axis,sign,color in [(0,1,[.30,.24,.12]),(0,-1,[.16,.20,.34]),
                            (2,1,[.54,.16,.07]),(2,-1,[.08,.20,.58])]:
        normal=np.zeros(3);normal[axis]=-sign
        for t in (-3.75+np.arange(16)*.5):
            for y in (.25+np.arange(6)*.5):
                point=np.array([0.,y,0.]);point[axis]=sign*4
                point[2-axis]=t
                rgb=np.array(color)
                # Bright warm panel centered on the +Z wall, partially
                # blocked from the receiver by the pillar.
                if axis==2 and sign==1 and 0.25<t<2.25 and 1<y<2.5:
                    rgb=np.array([4.,1.25,.22])
                points.append(point);normals.append(normal.copy());colors.append(rgb);areas.append(.25)
    return tuple(np.asarray(a) for a in (points,normals,colors,areas))


def occluded(origin, points):
    lo,hi=PILLAR;d=points-origin
    lower=np.full(len(points),1e-5);upper=np.full(len(points),1-1e-5)
    valid=np.ones(len(points),dtype=bool)
    for a in range(3):
        zero=np.abs(d[:,a])<1e-12
        if not lo[a]<=origin[a]<=hi[a]:valid&=~zero
        inv=np.divide(1.,d[:,a],out=np.zeros(len(points)),where=~zero)
        t0=(lo[a]-origin[a])*inv;t1=(hi[a]-origin[a])*inv
        lower=np.maximum(lower,np.where(zero,-np.inf,np.minimum(t0,t1)))
        upper=np.minimum(upper,np.where(zero,np.inf,np.maximum(t0,t1)))
    return valid&(lower<upper)


def visible(yaw,points,normals):
    a=np.deg2rad(yaw)
    forward=np.array([np.sin(a),0.,np.cos(a)])
    right=np.array([np.cos(a),0.,-np.sin(a)])
    delta=points-CAMERA
    depth=delta@forward
    half=np.tan(np.deg2rad(43))
    inside=(depth>.1)&(np.abs(delta@right)<depth*half)&(np.abs(delta[:,1])<depth*half*.68)
    facing=np.sum(-delta*normals,axis=1)>0
    return inside&facing&~occluded(CAMERA,points)


def irradiance_weights(points,normals,area):
    d=points-RECEIVER;dist2=np.sum(d*d,axis=1)
    direction=d/np.sqrt(dist2)[:,None]
    return area*np.maximum(direction@NORMAL,0)*np.maximum(np.sum(-direction*normals,axis=1),0)/(np.pi*dist2)


def metric(samples,truth):
    samples=np.asarray(samples);truth=np.asarray(truth)
    target=truth@LUMA;lum=samples@LUMA
    return dict(relative_rgb_rmse=float(np.sqrt(np.mean((samples-truth)**2))/np.sqrt(np.mean(truth**2))),
                relative_luma_rmse=float(np.sqrt(np.mean((lum-target)**2))/np.sqrt(np.mean(target**2))),
                luma_cv=float(np.std(lum)/max(np.mean(lum),1e-10)),
                min_luma=float(lum.min()),max_luma=float(lum.max()))


def experiment(points,normals,radiance,weights,blocked,keys,warm,measure,capacity,ttl,dynamic=False,reset=False):
    cache={};bad_cache={};out={k:[] for k in ("screen_only","screen_normalized","cached_no_occlusion","cached_known_occlusion","cached_without_exposure_receipt")}
    coverage=[];truths=[];overshoots=[]
    change=len(warm)+20 if dynamic else -1
    for frame,yaw in enumerate(np.r_[warm,measure]):
        rgb=radiance.copy()
        if dynamic and frame>=change: rgb[radiance[:,0]>3.]=[.05,.04,.03]
        if reset and frame==change:cache.clear();bad_cache.clear()
        truth=np.sum(rgb*(weights*~blocked)[:,None],axis=0)
        mask=visible(yaw,points,normals)
        exposure=1+.55*np.sin(np.deg2rad(yaw)+.4)
        for i in np.flatnonzero(mask):
            key=keys[i]
            # Synthetic exposure receipt is known exactly; a real cache
            # cannot assume this domain or divide a guessed value.
            observed=rgb[i]*exposure
            cache[key]=(i,frame,observed/exposure)
            bad_cache[key]=(i,frame,observed)
        for table in (cache,bad_cache):
            for k,(_,last,_) in list(table.items()):
                if frame-last>ttl:del table[k]
            while len(table)>capacity:
                oldest=min(table,key=lambda k:table[k][1]);del table[oldest]
        if frame<len(warm):continue
        truths.append(truth)
        screen=np.sum(rgb*(weights*mask*~blocked)[:,None],axis=0)
        out["screen_only"].append(screen)
        # Naive normalization is not the title's actual fallback.
        denom=np.sum(weights*mask*~blocked)
        out["screen_normalized"].append(screen*(np.sum(weights*~blocked)/denom) if denom>1e-9 else np.zeros(3))
        ids=np.array([v[0] for v in cache.values()],dtype=int)
        val=np.array([v[2] for v in cache.values()])
        held=np.sum(val*weights[ids,None],axis=0)
        exact=np.sum(val*(weights[ids]*~blocked[ids])[:,None],axis=0)
        out["cached_no_occlusion"].append(held)
        out["cached_known_occlusion"].append(exact)
        bid=np.array([v[0] for v in bad_cache.values()],dtype=int)
        bval=np.array([v[2] for v in bad_cache.values()])
        out["cached_without_exposure_receipt"].append(np.sum(bval*(weights[bid]*~blocked[bid])[:,None],axis=0))
        coverage.append(float(np.sum(weights[ids]*~blocked[ids])/np.sum(weights*~blocked)))
        overshoots.append(float(max(0.,(exact@LUMA)/(truth@LUMA)-1)))
        # Only immutable and exposure-normalized radiance guarantees this
        # energy bound. Turning offscreen emissive content off invalidates it.
        if not dynamic or reset:
            assert np.all(exact<=truth+1e-12) and np.all(exact>=0.)
        assert len(cache)<=capacity
    metrics={k:metric(v,truths) for k,v in out.items()}
    return {"capacity":capacity,"ttl_frames":ttl,"warmup_frames":len(warm),"measured_frames":len(measure),
            "cache_visible_weight_coverage":{"min":min(coverage),"mean":float(np.mean(coverage))},
            "max_cached_luma_excess_fraction":max(overshoots),"metrics":metrics}


def run():
    points,normals,radiance,area=scene();weights=irradiance_weights(points,normals,area)
    blocked=occluded(RECEIVER,points)
    truth=np.sum(radiance*(weights*~blocked)[:,None],axis=0)
    assert np.any(blocked) and np.any(~blocked)
    keys=[tuple(np.rint(p*4).astype(int))+tuple(n.astype(int)) for p,n in zip(points,normals)]
    assert len(set(keys))==len(keys)
    measure=np.r_[np.arange(0,181,5),np.full(8,180),np.arange(180,359,5),[0]*10]
    common=(points,normals,radiance,weights,blocked,keys)
    warm=np.arange(0,360,5)
    full=experiment(*common,warm,measure,512,100)
    partial=experiment(*common,np.arange(0,50,5),measure,128,24)
    dynamic=experiment(*common,warm,measure,512,100,dynamic=True)
    reset=experiment(*common,warm,measure,512,100,dynamic=True,reset=True)
    m=full["metrics"]
    assert m["cached_known_occlusion"]["relative_rgb_rmse"] < m["screen_only"]["relative_rgb_rmse"]
    assert m["cached_known_occlusion"]["relative_rgb_rmse"] < m["cached_no_occlusion"]["relative_rgb_rmse"]
    assert m["cached_known_occlusion"]["relative_rgb_rmse"] < m["cached_without_exposure_receipt"]["relative_rgb_rmse"]
    assert partial["cache_visible_weight_coverage"]["min"]<.9
    assert dynamic["max_cached_luma_excess_fraction"]>0.01
    assert reset["max_cached_luma_excess_fraction"]<1e-10
    return {"surfaces":len(points),"initial_reference_rgb":truth.tolist(),"known_occluded_surfaces":int(blocked.sum()),
            "fully_warmed_static_oracle":full,"partial_short_cache":partial,
            "unobserved_light_changes_without_invalidation":dynamic,"light_change_with_known_epoch_reset":reset,
            "caveat":"Synthetic geometric/radiance oracle, exact exposure, not game shader output. Fully warmed case has complete coverage by construction; incomplete cache and stale lights can be bad. Unknown occlusion, changing emissivity, view/material identity, exposure domain and GPU budget need actual receipts and tests."}


if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--out",type=Path)
    a=parser.parse_args();text=json.dumps(run(),indent=2)+"\n"
    if a.out:a.out.write_text(text)
    print(text,end="")
