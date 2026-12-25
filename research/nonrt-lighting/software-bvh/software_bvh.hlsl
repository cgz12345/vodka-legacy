// SPDX-License-Identifier: GPL-3.0-or-later
// Standalone compute-only probe; no RayQuery/DXR dependency.
// StructuredBuffer stride: Node 32, Triangle 48, Ray 48, Hit 8 bytes.
struct Node { float3 lo; uint payload; float3 hi; uint escape; };
struct Triangle { float3 a; uint id; float3 b; uint pad0; float3 c; uint pad1; };
struct Ray { float3 o; float tmin; float3 d; float tmax; uint skip; uint anyHit; uint2 pad; };
struct Hit { float t; uint id; };
StructuredBuffer<Node> nodes : register(t0);
StructuredBuffer<Triangle> tris : register(t1);
StructuredBuffer<Ray> rays : register(t2);
RWStructuredBuffer<Hit> hits : register(u0);
cbuffer Params : register(b0) { uint nodeCount; uint triangleCount; uint rayCount; uint reserved; };
static const uint MISS=0xffffffffu, INVALID=0xfffffffeu, LEAF=0x80000000u, INDEX_MASK=0x1fffffffu;
bool box_hit(Node n, Ray r, float limit) {
 float lo=r.tmin, hi=limit;
 [unroll] for(uint k=0;k<3;k++) {
  float d=r.d[k],o=r.o[k];
  if(d==0){if(o<n.lo[k]||o>n.hi[k])return false;continue;}
  float a=(n.lo[k]-o)/d,b=(n.hi[k]-o)/d;
  lo=max(lo,min(a,b));hi=min(hi,max(a,b));if(lo>hi)return false;
 }
 return true;
}
bool tri_hit(Triangle t,Ray r,float limit,out float dist){
 float3 e1=t.b-t.a,e2=t.c-t.a,p=cross(r.d,e2);
 float det=dot(e1,p),scale=sqrt(dot(e1,e1)*dot(p,p));
 dist=limit;
 if(!isfinite(det)||!isfinite(scale)||scale==0||abs(det)<=1e-7*scale)return false;
 float inv=1/det;float3 s=r.o-t.a,q=cross(s,e1);
 float u=dot(s,p)*inv,v=dot(r.d,q)*inv;
 dist=dot(e2,q)*inv;
 return u>=0&&v>=0&&u+v<=1&&isfinite(dist)&&dist>=r.tmin&&dist<=limit;
}
[numthreads(64,1,1)]
void main(uint3 tid:SV_DispatchThreadID){
 uint index=tid.x,nn,ns,tn,ts,rn,rs,hn,hs;
 nodes.GetDimensions(nn,ns);tris.GetDimensions(tn,ts);rays.GetDimensions(rn,rs);hits.GetDimensions(hn,hs);
 if(index>=rayCount||index>=rn||index>=hn)return;
 Ray r=rays[index];Hit h;h.t=r.tmax;h.id=MISS;
 if(nn<nodeCount||tn<triangleCount||!all(isfinite(r.o))||!all(isfinite(r.d))||!isfinite(r.tmin)||!isfinite(r.tmax)||r.tmin<0||r.tmax<r.tmin||dot(r.d,r.d)<=0){h.id=INVALID;h.t=0;hits[index]=h;return;}
 uint i=0;
 [loop] while(i<nodeCount) {
  Node n=nodes[i];
  // Monotonic traversal, reject damaged metadata before reading it.
  if(n.escape<=i||n.escape>nodeCount){h.id=INVALID;h.t=0;break;}
  if(!box_hit(n,r,h.t)){i=n.escape;continue;}
  if((n.payload&LEAF)!=0){
   uint first=n.payload&INDEX_MASK,count=((n.payload>>29)&3)+1;
   if(first>triangleCount||count>triangleCount-first){h.id=INVALID;h.t=0;break;}
   [loop] for(uint j=first;j<first+count;j++){
    Triangle t=tris[j];float d;
    if(t.id!=r.skip&&tri_hit(t,r,h.t,d)&&(h.id==MISS||d<h.t||(d==h.t&&t.id<h.id))){h.t=d;h.id=t.id;if(r.anyHit!=0){hits[index]=h;return;}}
   }
   i=n.escape;
  }else{if(i+1>=n.escape){h.id=INVALID;h.t=0;break;}i++;}
 }
 hits[index]=h;
}
