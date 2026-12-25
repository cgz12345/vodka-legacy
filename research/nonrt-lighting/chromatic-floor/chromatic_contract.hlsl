// SPDX-License-Identifier: GPL-3.0-or-later
// Standalone synthetic GPU arithmetic contract. Not used by the game.
#define RS "RootConstants(num32BitConstants=4,b0), SRV(t0), UAV(u0)"
static const float3 LUMA=float3(.2126,.7152,.0722);
struct Case { float4 base_rgb, floor_rgb, title, room, recent; };
struct Result { float4 filled, probe, merged, specular; };
StructuredBuffer<Case> cases:register(t0);
RWStructuredBuffer<Result> results:register(u0);
cbuffer Params:register(b0) { uint count; float share; float most; uint reserved; };
bool finite3(float3 v){return all((asuint(v)&0x7f800000u)!=0x7f800000u);}
bool finite1(float v){return (asuint(v)&0x7f800000u)!=0x7f800000u;}
float3 radiance(float3 v){return finite3(v)?max(v,0.0):0.0;}
float3 luma_fill(float3 base_rgb,float3 floor_rgb){
    base_rgb=radiance(base_rgb);floor_rgb=radiance(floor_rgb);
    float target=dot(floor_rgb,LUMA),have=dot(base_rgb,LUMA);
    if(!finite1(target)||!finite1(have)||target<=0.0||have>=target)return base_rgb;
    return base_rgb+floor_rgb*saturate((target-have)/target);
}
float3 bounded_hue_limit(float3 title,float3 found,float ceiling){
    title=radiance(title);found=radiance(found);
    if(!finite1(ceiling)||ceiling<=0.0)return 0.0;
    float3 old=min(title,found*min(ceiling,1.5));
    float title_y=dot(title,LUMA),old_y=dot(old,LUMA);
    if(!finite1(title_y)||!finite1(old_y)||title_y<=0.0)return old;
    return lerp(old,title*saturate(old_y/title_y),.65);
}
float3 stable_tinted_miss(float4 room,float4 recent,float fraction){
    if(!finite1(fraction)||fraction<=0.0||!finite1(room.w)||!finite1(recent.w)
       ||room.w<=0.0||recent.w<=0.0||!finite3(room.rgb)||!finite3(recent.rgb))return 0.0;
    float3 r=max(room.rgb,0.0),t=max(recent.rgb,0.0);
    float yr=dot(r,LUMA),yt=dot(t,LUMA);
    if(!finite1(yr)||!finite1(yt))return 0.0;
    float base=max(min(yr,yt),0.0)*fraction;
    if(!finite1(base))return 0.0;
    if(yr<=1e-6||yt<=1e-6)return base;
    float3 a=r/yr,b=t/yt;
    float3 diff=abs(a-b),delta=.5*(a+b)-1.0;
    float agreement=saturate(1.0-max(diff.x,max(diff.y,diff.z))/.5);
    float3 abs_delta=abs(delta);
    float max_delta=max(abs_delta.x,max(abs_delta.y,abs_delta.z));
    float weight=min(.35*agreement,.25/max(max_delta,1e-10));
    return base*(1.0+weight*delta);
}
[RootSignature(RS)]
[numthreads(64,1,1)]
void main(uint3 id:SV_DispatchThreadID){
    if(id.x>=count)return;
    Case c=cases[id.x];Result r;
    r.filled=float4(luma_fill(c.base_rgb.rgb,c.floor_rgb.rgb),0);
    r.probe=float4(bounded_hue_limit(c.title.rgb,r.filled.rgb,most),0);
    r.merged=float4(luma_fill(r.probe.rgb,r.filled.rgb),0);
    r.specular=float4(stable_tinted_miss(c.room,c.recent,share),0);
    results[id.x]=r;
}
