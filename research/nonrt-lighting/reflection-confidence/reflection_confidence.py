# SPDX-License-Identifier: GPL-3.0-or-later
"""Independent reference for conservative temporal stabilization of *fallback* reflections.
All inputs in current render-grid texels, scene-linear radiance, world normals.
No dependencies beyond NumPy; no game shader code copied."""
from dataclasses import dataclass
import numpy as np

LUMA = np.array([.2126,.7152,.0722])
@dataclass(frozen=True)
class Frame:
    serial: int
    view: int
    generation: int  # projection/jitter convention, camera-cut/exposure reset generation
    rgb: np.ndarray  # H,W,3, exposure-normalized fallback only
    depth: np.ndarray  # H,W, linear camera-view depth, metres
    normal: np.ndarray # H,W,3, normalized world-space surface normal
    rough: np.ndarray  # H,W, physical roughness [0,1]
    valid: np.ndarray # H,W, positive provenance/validity of fallback (not native ray)
    exposure: float = 1.
@dataclass(frozen=True)
class Reproject:
    prev_xy: np.ndarray # H,W,2 (x,y) prior pixel centre indices, not UV
    prev_depth: np.ndarray # H,W expected prior-camera linear depth of current surface
    valid: np.ndarray # H,W, verified per-pixel motion and prior-depth prediction

def sane(f,y,x):
    d,n,r,c=f.depth[y,x],f.normal[y,x],f.rough[y,x],f.rgb[y,x]
    return (f.valid[y,x] and np.isfinite(d) and d>0 and np.isfinite(n).all()
            and .99<=np.linalg.norm(n)<=1.01 and np.isfinite(r) and 0<=r<=1
            and np.isfinite(c).all() and np.all(c>=0))

def compatible(depth, normal, rough, f, y,x):
    return (sane(f,y,x) and abs(f.depth[y,x]-depth)<=max(.03,.025*depth)
            and np.dot(normal,f.normal[y,x])>=.95
            and abs(f.rough[y,x]-rough)<=.10)

def stabilize(cur, prev, reproj):
    out = cur.rgb.copy()
    wgt = np.zeros(cur.depth.shape)
    assert cur.rgb.shape == cur.depth.shape+(3,)
    H,W = cur.depth.shape
    # Caller carries verified opaque view and history generation. Never guess camera.
    if (prev is None or reproj is None or prev.serial+1 != cur.serial
        or prev.view != cur.view or prev.generation != cur.generation
        or prev.depth.shape != cur.depth.shape or not np.isfinite(cur.exposure)
        or not np.isfinite(prev.exposure) or min(cur.exposure,prev.exposure)<=0
        or abs(np.log2(cur.exposure/prev.exposure))>.25):
        return out,wgt
    for y,x in np.ndindex(H,W):
        if not sane(cur,y,x) or not reproj.valid[y,x]: continue
        px,py=reproj.prev_xy[y,x]
        pd=reproj.prev_depth[y,x]
        if not np.isfinite([px,py,pd]).all() or pd<=0 or not(0<=px<=W-1 and 0<=py<=H-1):
            continue
        # Require all nonzero bilinear taps compatible; no cross-edge partial history.
        x0,y0=int(np.floor(px)),int(np.floor(py)); tx,ty=px-x0,py-y0
        n,r,d=cur.normal[y,x],cur.rough[y,x],cur.depth[y,x]
        acc=np.zeros(3); ok=True
        for j,k,a in [(y0,x0,(1-tx)*(1-ty)),(y0,x0+1,tx*(1-ty)),
                      (y0+1,x0,(1-tx)*ty),(y0+1,x0+1,tx*ty)]:
            if a==0: continue
            if j>=H or k>=W or not compatible(pd,n,r,prev,j,k):
                ok=False; break
            acc+=a*prev.rgb[j,k]
        if not ok: continue
        # Compatible current neighborhood only; bright pixels across wall/window/depth edge
        # cannot raise clipping envelope. Do not use isolated pixel as a temporal anchor.
        samples=[cur.rgb[j,k] for j in range(max(0,y-1),min(H,y+2))
                 for k in range(max(0,x-1),min(W,x+2))
                 if compatible(d,n,r,cur,j,k)]
        if len(samples)<3: continue
        s=np.array(samples); mean=s.mean(axis=0); sig=s.std(axis=0)
        lo=np.maximum(s.min(axis=0),mean-1.5*sig)
        hi=np.minimum(s.max(axis=0),mean+1.5*sig)
        # Clamp per-component plus bound old luminance to robust median so isolated
        # hot specular history cannot persist on dark materials.
        hist=np.clip(acc,lo,hi)
        top=max(float(np.median(s@LUMA))*1.25,1e-6)
        lum=float(hist@LUMA)
        if lum>top: hist*=top/lum
        # Rough surfaces can share more temporal energy than shiny ones, as specular
        # image motion is not generally explained by surface motion alone.
        alpha=.15+.60*r
        # Additional current-v-history disagreement reduces temporal weight.
        # Never increase brightness past robust local bound if current is darker.
        here=cur.rgb[y,x]; delta=abs(float((hist-here)@LUMA))
        alpha*=np.exp(-delta/max(.03,.5*float(here@LUMA)))
        out[y,x]=(1-alpha)*here+alpha*hist
        wgt[y,x]=alpha
    return out,wgt

def test():
    H,W=9,11
    Y,X=np.mgrid[:H,:W]; xy=np.stack([X,Y],axis=-1).astype(float)
    z=np.full((H,W),4.); n=np.zeros((H,W,3)); n[:,:,2]=1.
    r=np.full((H,W),.8); valid=np.ones((H,W),bool)
    rgb=np.full((H,W,3),.2)
    def frame(serial,c=rgb,d=z,norm=n,rough=r,v=valid,view=1,generation=1,exposure=1):
        return Frame(serial,view,generation,c,d,norm,rough,v,exposure)
    def reproj(pos=xy,dep=z,v=valid):
        return Reproject(pos,dep,v)
    # Steady scene, noisy coherent estimate, known projected motion.
    rng=np.random.default_rng(123)
    noisy=np.clip(rgb+rng.normal(0,.05,rgb.shape),0,None)
    out,w=stabilize(frame(2,noisy),frame(1),reproj())
    e0=np.mean((noisy-rgb)**2); e1=np.mean((out-rgb)**2)
    assert e1 < .75*e0 and np.mean(w)>.15
    # Exact geometry boundary, disocclusion and material/normal changes.
    old_z=z.copy(); old_z[4,5]=12.
    old_n=n.copy(); old_n[4,5]=[0,1,0]
    old_r=r.copy(); old_r[4,5]=.1
    old_hot=rgb.copy(); old_hot[4,5]=50.
    for prev in [frame(1,old_hot,d=old_z),frame(1,old_hot,norm=old_n),frame(1,old_hot,rough=old_r),
                 frame(1,view=2),frame(1,generation=2),frame(0),frame(1,exposure=2)]:
        out,w=stabilize(frame(2),prev,reproj())
        assert np.allclose(out[4,5],rgb[4,5]) and w[4,5]==0
    # A very bright window beside the receiver is a different depth; no leakage.
    cur=rgb.copy(); cur[:,6:]=50; zd=z.copy(); zd[:,6:]=20
    out,w=stabilize(frame(2,cur,d=zd),frame(1,old_hot),reproj(dep=zd))
    assert np.max(out[:,:6])<=.2+1e-12
    # Pixel-space reprojection with fractional taps: reject if any tap incompatible.
    pos=xy.copy(); pos[4,4]=[4.5,4]; out,w=stabilize(frame(2),frame(1,old_hot,d=old_z),reproj(pos))
    assert w[4,4]==0
    # Camera z differs between frames; rely on predicted depth in PREVIOUS camera.
    out,w=stabilize(frame(2,d=z),frame(1,d=z+2),reproj(dep=z+2))
    assert w[4,5]>.15
    out,w=stabilize(frame(2,d=z),frame(1,d=z+2),reproj(dep=z))
    assert w[4,5]==0
    # No verified motion/depth means identity: no accidental stale view reuse.
    out,w=stabilize(frame(2),frame(1),None); assert np.array_equal(out,rgb) and not np.any(w)
    bad=valid.copy();bad[4,5]=False;out,w=stabilize(frame(2,v=bad),frame(1,old_hot),reproj())
    assert w[4,5]==0
    print(f"synthetic MSE {e0:.8f} -> {e1:.8f} ({(1-e1/e0)*100:.1f}% reduction); all rejection assertions passed")

if __name__=="__main__": test()
