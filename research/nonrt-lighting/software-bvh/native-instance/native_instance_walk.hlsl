// SPDX-License-Identifier: GPL-3.0-or-later
// Bounded synthetic verified-instance traversal; no native TLAS node decoder, DXR or console exact hit ABI.
StructuredBuffer<uint> words : register(t0);
// Validated derived instance table, NOT a raw native TLAS/64-byte title record.
// 3 affine inverse rows; conservative world AABB, ray mask and provenance flags;
// BLAS-private DWORD subrange and local native root, stable instance ID.
struct Instance {float4 inv0,inv1,inv2;float3 lo;uint mask;float3 hi;uint flags;uint baseWord,wordCount,root,id;};
StructuredBuffer<Instance> instances : register(t1);
static const uint BOUNDS_VALID=1u, OPAQUE_COMPLETE=2u, INSTANCE_VALID=4u;
struct Ray {float3 o;float tmin;float3 d;float tmax;uint skip;uint anyHit;uint2 pad;};
struct Hit {float t;uint id;};
StructuredBuffer<Ray> rays:register(t2);
RWStructuredBuffer<Hit> hits:register(u0);
cbuffer Params:register(b0){uint wordCount;uint maxVisits;uint rayCount;uint instanceCount;uint coverageComplete;uint maxCandidates;uint2 padding;};
static const uint MISS=0xffffffffu,INVALID=0xfffffffeu;
bool finite3(float3 a){return all(isfinite(a));}
bool box_hit(float3 lo,float3 hi,Ray r,float limit){
 float a=r.tmin,b=limit;
 [unroll]for(uint k=0;k<3;k++){
  if(r.d[k]==0){if(r.o[k]<lo[k]||r.o[k]>hi[k])return false;continue;}
  float x=(lo[k]-r.o[k])/r.d[k],y=(hi[k]-r.o[k])/r.d[k];
  a=max(a,min(x,y));b=min(b,max(x,y));if(a>b)return false;
 }return true;
}
float half_word(uint offset,uint k){
 uint w=words[offset+k/2];return f16tof32((w>>((k&1)*16))&0xffffu);
}
float3 vertex(uint offset,uint index){
 uint a=offset+3*index;return asfloat(uint3(words[a],words[a+1],words[a+2]));
}
bool test_triangle(float3 a,float3 b,float3 c,Ray r,float limit,out float dist){
 float3 e=b-a,f=c-a,p=cross(r.d,f);float det=dot(e,p),scale=sqrt(dot(e,e)*dot(p,p));dist=limit;
 if(!isfinite(det)||!isfinite(scale)||scale==0||abs(det)<=1e-7*scale)return false;
 float inv=1/det;float3 s=r.o-a,q=cross(s,e);float u=dot(s,p)*inv,v=dot(r.d,q)*inv;
 dist=dot(f,q)*inv;
 return u>=0&&v>=0&&u+v<=1&&isfinite(dist)&&dist>=r.tmin&&dist<=limit;
}
uint3 map_triangle(uint k){
 if(k==0)return uint3(0,1,2);
 if(k==1)return uint3(1,3,2);
 if(k==2)return uint3(2,3,4);
 return uint3(2,4,0);
}
// Returns native leaf pointer internally; per-instance identity is surfaced by scene query.
// Global visit budget shared across candidate instances.
Hit trace_blas(Instance inst,Ray r,inout uint visits){
 Hit result;result.t=r.tmax;result.id=MISS;bool bad=false;
 uint stack[64];uint sp=0;
 if(inst.root!=MISS)stack[sp++]=inst.root;
 [loop]while(sp>0&&!bad){
  if(++visits>maxVisits){bad=true;break;}
  uint p=stack[--sp];if(p==MISS)continue;
  uint kind=p&7u,base=p&~7u;
  if(base>0x1fffffffu){bad=true;break;}
  // byte offset = base*8, hence word offset = base*2.
  uint offset=base*2,required=(kind==5)?32:16;
  if(offset>inst.wordCount||required>inst.wordCount-offset){bad=true;break;}
  offset+=inst.baseWord;
  if(kind==4||kind==5){
   [loop]for(int j=3;j>=0;j--){
    uint child=words[offset+uint(j)];if(child==MISS)continue;
    float3 lo,hi;uint v=offset+4+uint(j)*(kind==4?3:6);
    if(kind==4){lo=float3(half_word(v,0),half_word(v,1),half_word(v,2));hi=float3(half_word(v,3),half_word(v,4),half_word(v,5));}
    else{lo=asfloat(uint3(words[v],words[v+1],words[v+2]));hi=asfloat(uint3(words[v+3],words[v+4],words[v+5]));}
    if(!finite3(lo)||!finite3(hi)||any(lo>hi)){bad=true;break;}
    if(box_hit(lo,hi,r,result.t)){
     if(sp>=64){bad=true;break;}
     stack[sp++]=child;
    }
   }
  }else if(kind<4){
   uint3 v=map_triangle(kind);float3 a=vertex(offset,v.x),b=vertex(offset,v.y),c=vertex(offset,v.z);
   if(!finite3(a)||!finite3(b)||!finite3(c)){bad=true;break;}
   
   float d;
   if(test_triangle(a,b,c,r,result.t,d)&&(result.id==MISS||d<result.t||(d==result.t&&p<result.id))){
    result.t=d;result.id=p;
    if(r.anyHit!=0)break;
   }
  }else{bad=true;break;}
 }

 if(bad){result.t=0;result.id=INVALID;}
 return result;
}
bool valid_inverse(Instance a){
 if(!all(isfinite(a.inv0))||!all(isfinite(a.inv1))||!all(isfinite(a.inv2)))return false;
 float3 p=a.inv0.xyz,q=a.inv1.xyz,v=a.inv2.xyz;
 float scale=length(p)*length(q)*length(v),det=dot(p,cross(q,v));
 return isfinite(scale)&&isfinite(det)&&scale>0&&abs(det)>1e-6*scale;
}
Ray to_local(Instance a,Ray r){
 float4 o=float4(r.o,1),d=float4(r.d,0);
 r.o=float3(dot(a.inv0,o),dot(a.inv1,o),dot(a.inv2,o));
 r.d=float3(dot(a.inv0,d),dot(a.inv1,d),dot(a.inv2,d));
 // No normalization: t is the original ray parameter under arbitrary affine scaling.
 return r;
}
Hit trace_scene(Ray r,uint n,uint instanceCapacity){
 Hit result;result.t=r.tmax;result.id=MISS;
 bool bad=(coverageComplete!=1u||wordCount>n||instanceCount>instanceCapacity||instanceCount>256u||
  maxVisits==0||maxVisits>4096u||maxCandidates==0||maxCandidates>64u||
  !finite3(r.o)||!finite3(r.d)||!isfinite(r.tmin)||!isfinite(r.tmax)||r.tmin<0||r.tmax<r.tmin||
  dot(r.d,r.d)<=0||r.pad.x==0||r.pad.x>255u);
 uint visits=0,candidates=0;
 [loop]for(uint i=0;i<instanceCount&&!bad;i++){
  Instance inst=instances[i];
  // Missing mask or bounds cannot be treated as a disjoint candidate.
  if(inst.mask>255u||(inst.flags&BOUNDS_VALID)==0||!finite3(inst.lo)||!finite3(inst.hi)||any(inst.lo>inst.hi)){bad=true;break;}
  if((inst.mask&r.pad.x)==0)continue;
  if(!box_hit(inst.lo,inst.hi,r,r.tmax))continue;
  if(++candidates>maxCandidates){bad=true;break;}
  if(inst.flags!=(BOUNDS_VALID|OPAQUE_COMPLETE|INSTANCE_VALID)||inst.id>=INVALID||
     inst.root==MISS||inst.baseWord>wordCount||inst.wordCount>wordCount-inst.baseWord||
     !valid_inverse(inst)){bad=true;break;}
  Ray local=to_local(inst,r);
  if(!finite3(local.o)||!finite3(local.d)||dot(local.d,local.d)<=0){bad=true;break;}
  // Do not prune unverified candidate instances or cut off the scene on any hit.
  // A user can separately distinguish UNKNOWN from a known opaque scene hit.
  local.tmax=r.tmax;local.anyHit=0;
  Hit hit=trace_blas(inst,local,visits);
  if(hit.id==INVALID){bad=true;break;}
  if(hit.id!=MISS&&(result.id==MISS||hit.t<result.t||(hit.t==result.t&&inst.id<result.id))){
   result.t=hit.t;result.id=inst.id;
  }
 }
 if(bad){result.t=0;result.id=INVALID;}
 return result;
}
[numthreads(64,1,1)]
void main(uint3 tid:SV_DispatchThreadID){
 uint i=tid.x,n,ns,rn,rs,hn,hs,inCount,instanceStride;
 words.GetDimensions(n,ns);instances.GetDimensions(inCount,instanceStride);rays.GetDimensions(rn,rs);hits.GetDimensions(hn,hs);
 if(i>=rayCount||i>=rn||i>=hn)return;
 if(ns!=4u||instanceStride!=96u||rs!=48u||hs!=8u){Hit fault;fault.t=0;fault.id=INVALID;hits[i]=fault;return;}
 hits[i]=trace_scene(rays[i],n,inCount);
}
