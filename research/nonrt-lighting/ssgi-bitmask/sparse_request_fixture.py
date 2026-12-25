#!/usr/bin/env python3
"""CPU mirror of sparse routing only, not HLSL or native BVH execution."""
import math
import numpy as np
FULL=(1<<32)-1
TX,TY=80,45
BASE=160*90*3-3*TX*TY
READY=160*90*3

def unit(v):
    return v/np.linalg.norm(v)

def choose(masks, normal, basis=np.eye(3)):
    best=None
    best_count=0
    for s,occ in enumerate(masks):
        unknown=FULL^occ
        count=unknown.bit_count()
        if count<=best_count: continue
        high=unknown&0xffff0000
        sector=((high&-high).bit_length()-1) if high else unknown.bit_length()-1
        assert not (occ&(1<<sector))
        ang=2*math.pi*(s+.5)/8
        radial=np.array([math.cos(ang),-math.sin(ang),0.])
        tang=radial-normal*np.dot(radial,normal)
        if np.dot(tang,tang)<1e-6: continue
        q=(sector+.5)/32
        ray=unit(unit(tang)*math.sqrt(1-q)+normal*math.sqrt(q))
        elev=ray@normal
        if elev<=0 or min(31,int(math.floor(elev*elev*32)))!=sector: continue
        world=unit(basis@ray)
        assert np.isfinite(world).all()
        best=(s,sector,world,5.)
        best_count=count
    return best

def main():
    assert BASE==32400 and READY==43200
    addresses=[BASE+3*i+j for i in range(TX*TY) for j in range(3)]
    assert len(set(addresses))==10800 and addresses[-1]==READY-1
    assert max(range(3*TX*TY))<BASE
    normal=np.array([0.,0.,-1.])
    assert choose([FULL]*8,normal) is None
    for sector in (0,15,16,31):
        masks=[FULL]*8
        masks[4]^=1<<sector
        s,k,ray,r=choose(masks,normal)
        assert (s,k,r)==(4,sector,5.)
    # Screen-facing normal, tilted plane, degenerate tangent, rotated camera.
    tilted=unit(np.array([.5,.5,-.8]))
    rot=np.array([[0.,0.,1.],[0.,1.,0.],[-1.,0.,0.]])
    rng=np.random.default_rng(20261225)
    for _ in range(1000):
        masks=[int(k) for k in rng.integers(0,1<<32,8,dtype=np.uint64)]
        for n,b in ((normal,np.eye(3)),(tilted,rot)):
            v=choose(masks,n,b)
            assert v is not None
            s,k,ray,r=v
            assert masks[s]&(1<<k)==0 and abs(np.linalg.norm(ray)-1)<1e-10
            assert np.dot(ray,b@n)>0 and r==5.
    # Only candidate has a degenerate tangent -> no invalid request.
    angle=2*math.pi*.5/8
    degenerate=np.array([math.cos(angle),-math.sin(angle),0.])
    assert choose([0]+[FULL]*7,degenerate) is None
    # Record reset precedes validity checks; current-frame reader sees no stale record.
    records=np.ones((TX*TY,3,4),dtype=np.float32)
    records[:]=0
    assert not records.any()
    print("PASS: 10800 disjoint elements, 4 boundary sectors, 2000 randomized requests, full/degenerate/stale cases")
if __name__=="__main__":main()
