// SPDX-License-Identifier: GPL-3.0-or-later
// Independent experimental fallback-reflection temporal stability pass.
// Shader Model 5.1 compatible source; not wired into ambient.rs.
// Scene-linear exposure-normalized RGB, all depth metres, normals world space.
// Caller rejects invalid history serial/camera/view, dynamic resolution, cuts.
#define RS "RootConstants(num32BitConstants=4,b0), DescriptorTable(SRV(t0,numDescriptors=9),UAV(u0,numDescriptors=2))"
cbuffer Params : register(b0) {
    uint2 size;
    uint historyValid;
    uint padding;
};
Texture2D<float4> currentRGB : register(t0); // alpha>0 fallback provenance, never native SSR
Texture2D<float4> previousRGB : register(t1); // previous unfiltered fallback
Texture2D<float> currentDepth : register(t2);
Texture2D<float> previousDepth : register(t3);
Texture2D<float4> currentNormalRough : register(t4); // xyz world-space unit vector, w roughness
Texture2D<float4> previousNormalRough : register(t5);
Texture2D<float4> correspondence : register(t6); // previous pixel x,y, predicted previous linear depth, valid flag
Texture2D<uint> currentGeometryValid : register(t7);
Texture2D<uint> previousGeometryValid : register(t8);
RWTexture2D<float4> outputRGB : register(u0); // separate resource, do not read/write same texture
RWTexture2D<float> historyConfidence : register(u1);
static const float3 luminanceWeights=float3(.2126,.7152,.0722);
bool finite4(float4 x) { return all((asuint(x)&0x7f800000u)!=0x7f800000u); }
bool finite1(float x) { return (asuint(x)&0x7f800000u)!=0x7f800000u; }
bool sane(float4 rgb,float d,float4 nr,uint valid) {
    float nn=dot(nr.xyz,nr.xyz);
    return valid!=0 && rgb.w>0 && finite4(rgb) && all(rgb.rgb>=0) &&
           finite1(d) && d>0 && finite4(nr) && nn>=.9801 && nn<=1.0201 &&
           nr.w>=0 && nr.w<=1;
}
bool compatible(float d,float4 nr,float4 rgb,float z,float4 other,uint valid) {
    return sane(rgb,z,other,valid) && abs(z-d)<=max(.03,.025*d) &&
           dot(nr.xyz,other.xyz)>=.95 && abs(nr.w-other.w)<=.10;
}
[RootSignature(RS)]
[numthreads(8,8,1)]
void main(uint3 id:SV_DispatchThreadID) {
    if(any(id.xy>=size))return;
    int2 p=int2(id.xy);
    float4 here=currentRGB.Load(int3(p,0));
    outputRGB[p]=here;
    historyConfidence[p]=0;
    if(historyValid==0)return;
    float d=currentDepth.Load(int3(p,0));
    float4 nr=currentNormalRough.Load(int3(p,0));
    if(!sane(here,d,nr,currentGeometryValid.Load(int3(p,0))))return;
    float4 reproj=correspondence.Load(int3(p,0));
    if(!finite4(reproj)||reproj.w<=0 || reproj.z<=0 ||
       any(reproj.xy<0) || any(reproj.xy>float2(size-1)))return;
    int2 q0=int2(floor(reproj.xy)); float2 f=frac(reproj.xy);
    float3 old=0;
    [unroll] for(uint i=0;i<4;i++) {
        int2 delta=int2(i&1u,i>>1u);
        float weight=(delta.x!=0?f.x:1-f.x)*(delta.y!=0?f.y:1-f.y);
        if(weight<=0)continue;
        int2 q=q0+delta;
        if(any(q>=int2(size)))return;
        float4 c=previousRGB.Load(int3(q,0));
        if(!compatible(reproj.z,nr,c,previousDepth.Load(int3(q,0)),
              previousNormalRough.Load(int3(q,0)),previousGeometryValid.Load(int3(q,0))))return;
        old+=weight*c.rgb;
    }
    float3 low=here.rgb, high=here.rgb, sum=0, sum2=0;
    float lum[9];
    uint count=0;
    [loop] for(int dy=-1;dy<=1;dy++) {
        [loop] for(int dx=-1;dx<=1;dx++) {
            int2 q=p+int2(dx,dy);
            if(any(q<0)||any(q>=int2(size)))continue;
            float4 c=currentRGB.Load(int3(q,0));
            if(!compatible(d,nr,c,currentDepth.Load(int3(q,0)),
                  currentNormalRough.Load(int3(q,0)),currentGeometryValid.Load(int3(q,0))))continue;
            low=min(low,c.rgb); high=max(high,c.rgb);
            sum+=c.rgb; sum2+=c.rgb*c.rgb;
            // insertion-sort robust luminance median, variable count <=9
            float l=dot(c.rgb,luminanceWeights);
            int at=int(count);
            [loop] while(at>0) {
                if(lum[at-1]<=l)break;
                lum[at]=lum[at-1]; at--;
            }
            lum[at]=l; count++;
        }
    }
    if(count<3)return;
    float3 avg=sum/float(count);
    float3 sig=sqrt(max(sum2/float(count)-avg*avg,0.0));
    float3 hist=clamp(old,max(low,avg-1.5*sig),min(high,avg+1.5*sig));
    float med=0.5*(lum[(count-1)/2]+lum[count/2]);
    float top=max(med*1.25,1e-6), l=dot(hist,luminanceWeights);
    if(l>top)hist*=top/l;
    float alpha=(.15+.60*nr.w)*exp(-abs(dot(hist-here.rgb,luminanceWeights))/max(.03,.5*dot(here.rgb,luminanceWeights)));
    outputRGB[p]=float4(lerp(here.rgb,hist,alpha),here.w);
    historyConfidence[p]=alpha;
}
