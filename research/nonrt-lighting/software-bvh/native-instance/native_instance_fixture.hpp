// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#define main native_node_cpu_fixture_main
#include "../native-node/native_node_fixture.cpp"
#undef main
#include <cstddef>
namespace native_instance {
using namespace swbvh;
// 64-byte title build input convention (rt.rs instance diagnostic, d[0..15]).
// Address is an opaque BLAS receipt key, never dereferenced by this fixture.
struct TitleInstance {float rows[12];uint32_t idMask,contributionFlags;uint64_t address;};
static_assert(sizeof(TitleInstance)==64 && offsetof(TitleInstance,address)==56);
enum : uint32_t{BOUNDS_VALID=1,OPAQUE_COMPLETE=2,INSTANCE_VALID=4};
struct Instance {
 float inv[12];V3 lo;uint32_t mask;V3 hi;uint32_t flags;
 uint32_t baseWord,wordCount,root,id;
};
static_assert(sizeof(Instance)==96 && offsetof(Instance,lo)==48 && offsetof(Instance,baseWord)==80);
inline bool derive(const TitleInstance& t,V3 lo,V3 hi, uint32_t baseWord,uint32_t wordCount,uint32_t root,
                   uint32_t stableSlot,bool provenOpaque,Instance& out){
 out={};out.mask=t.idMask>>24;out.id=stableSlot;out.baseWord=baseWord;out.wordCount=wordCount;out.root=root;
 if(!finite(lo)||!finite(hi)||lo.x>hi.x||lo.y>hi.y||lo.z>hi.z)return false;
 for(float v:t.rows)if(!std::isfinite(v))return false;
 double a=t.rows[0],b=t.rows[1],c=t.rows[2],d=t.rows[4],e=t.rows[5],f=t.rows[6],g=t.rows[8],h=t.rows[9],i=t.rows[10];
 double adj[9]={e*i-f*h,c*h-b*i,b*f-c*e,f*g-d*i,a*i-c*g,c*d-a*f,d*h-e*g,b*g-a*h,a*e-b*d};
 double det=a*adj[0]+b*adj[3]+c*adj[6];
 double scale=std::sqrt(a*a+b*b+c*c)*std::sqrt(d*d+e*e+f*f)*std::sqrt(g*g+h*h+i*i);
 if(!std::isfinite(det)||!std::isfinite(scale)||scale<=0||std::abs(det)<=1e-6*scale)return false;
 for(int r=0;r<3;r++){
  double trans=0;
  for(int k=0;k<3;k++){double v=adj[3*r+k]/det;out.inv[4*r+k]=static_cast<float>(v);trans-=v*t.rows[4*k+3];}
  out.inv[4*r+3]=static_cast<float>(trans);
 }
 for(float v:out.inv)if(!std::isfinite(v))return false;
 // Transform all eight local AABB corners conservatively. Outward-rounded float bounds.
 float mnv[3],mxv[3];
 for(int j=0;j<3;j++){
  double l=std::numeric_limits<double>::infinity(),u=-l;
  for(unsigned k=0;k<8;k++){
   double p=t.rows[4*j+3];for(int ax=0;ax<3;ax++)p+=double(t.rows[4*j+ax])*((k&(1u<<ax))?hi[ax]:lo[ax]);
   l=std::min(l,p);u=std::max(u,p);
  }
  mnv[j]=std::nextafter(static_cast<float>(l),-std::numeric_limits<float>::infinity());
  mxv[j]=std::nextafter(static_cast<float>(u),std::numeric_limits<float>::infinity());
 }
 out.lo={mnv[0],mnv[1],mnv[2]};out.hi={mxv[0],mxv[1],mxv[2]};if(!finite(out.lo)||!finite(out.hi))return false;
 out.flags=BOUNDS_VALID;
 // Caller must prove address/range, generation, visibility, and opaque coverage. Raw flags alone do not prove it.
 if(provenOpaque&&t.address&&wordCount&&root!=MISS&&stableSlot<INVALID)out.flags|=OPAQUE_COMPLETE|INSTANCE_VALID;
 return true;
}
inline Ray local(const Instance& a,Ray r){
 auto transform=[&](V3 p,float w){
  float v[3];for(int j=0;j<3;j++)v[j]=a.inv[4*j]*p.x+a.inv[4*j+1]*p.y+a.inv[4*j+2]*p.z+a.inv[4*j+3]*w;
  return V3{v[0],v[1],v[2]};
 };return {transform(r.o,1),transform(r.d,0),r.tmin,r.tmax};
}
struct Scene {
 native_node::Bytes native;std::vector<Instance> instances;
};
inline Scene make_scene(){
 using namespace native_node;
 Scene s{{std::vector<uint8_t>(384)},{}};
 auto pointer=[](uint32_t at,uint32_t kind){return (at>>3)|kind;};
 // Both BLAS snapshots have the same local root and local geometry, but private ranges.
 for(size_t base:{size_t(0),size_t(192)}){
  const float xyz[15]={0,0,1,1,0,1,0,1,1,0,0,1,0,0,1};
  for(int j=0;j<15;j++)s.native.setf(base+128+j*4,xyz[j]);
  for(int j=0;j<4;j++)s.native.set(base+j*4,j==0?pointer(128,0):NONE);
  const float box[6]={0,0,1,1,1,1};for(int j=0;j<6;j++)s.native.setf(base+16+j*4,box[j]);
 }
 TitleInstance a{{1,0,0,0,0,1,0,0,0,0,1,1},0x01000009u,0,0x1110};
 TitleInstance b{{2,0,0,0,0,2,0,0,0,0,3,1},0x02000009u,0,0x2220};
 Instance x{},y{};
 if(!derive(a,{0,0,1},{1,1,1},0,48,pointer(0,5),17,true,x)||
    !derive(b,{0,0,1},{1,1,1},48,48,pointer(0,5),23,true,y))throw std::runtime_error("derive test scene");
 s.instances={x,y};return s;
}
}
