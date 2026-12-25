// SPDX-License-Identifier: GPL-3.0-or-later
// Opaque synthetic native-format BLAS walker; no TLAS, DXR or console exact hit ABI.
StructuredBuffer<uint> words : register(t0);
struct Ray {float3 o;float tmin;float3 d;float tmax;uint skip;uint anyHit;uint2 pad;};
struct Hit {float t;uint id;};
StructuredBuffer<Ray> rays:register(t2);
RWStructuredBuffer<Hit> hits:register(u0);
cbuffer Params:register(b0){uint wordCount;uint maxVisits;uint rayCount;uint root;};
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
[numthreads(64,1,1)]
void main(uint3 tid:SV_DispatchThreadID){
 uint i=tid.x,n,ns,rn,rs,hn,hs;
 words.GetDimensions(n,ns);rays.GetDimensions(rn,rs);hits.GetDimensions(hn,hs);
 if(i>=rayCount||i>=rn||i>=hn)return;
 Ray r=rays[i];Hit result;result.t=r.tmax;result.id=MISS;
 bool bad=(wordCount>n||maxVisits==0||maxVisits>4096||!finite3(r.o)||!finite3(r.d)||!isfinite(r.tmin)||!isfinite(r.tmax)||r.tmin<0||r.tmax<r.tmin||dot(r.d,r.d)<=0);
 uint stack[64];uint sp=0,visits=0;
 if(root!=MISS)stack[sp++]=root;
 [loop]while(sp>0&&!bad){
  if(++visits>maxVisits){bad=true;break;}
  uint p=stack[--sp];if(p==MISS)continue;
  uint kind=p&7u,base=p&~7u;
  if(base>0x1fffffffu){bad=true;break;}
  // byte offset = base*8, hence word offset = base*2.
  uint offset=base*2,required=(kind==5)?32:16;
  if(offset>wordCount||required>wordCount-offset){bad=true;break;}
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
   if(p==r.skip)continue;
   float d;
   if(test_triangle(a,b,c,r,result.t,d)&&(result.id==MISS||d<result.t||(d==result.t&&p<result.id))){
    result.t=d;result.id=p;
    if(r.anyHit!=0)break;
   }
  }else{bad=true;break;}
 }
 if(bad){result.t=0;result.id=INVALID;}
 hits[i]=result;
}
