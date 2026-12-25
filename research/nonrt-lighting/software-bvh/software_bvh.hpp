// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <vector>
namespace swbvh {
struct V3 { float x,y,z; float operator[](int i) const {return i==0?x:i==1?y:z;} };
inline V3 operator-(V3 a,V3 b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
inline V3 cross(V3 a,V3 b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline float dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V3 mn(V3 a,V3 b){return {std::min(a.x,b.x),std::min(a.y,b.y),std::min(a.z,b.z)};}
inline V3 mx(V3 a,V3 b){return {std::max(a.x,b.x),std::max(a.y,b.y),std::max(a.z,b.z)};}
inline bool finite(V3 v){return std::isfinite(v.x)&&std::isfinite(v.y)&&std::isfinite(v.z);}
struct Triangle { V3 a; uint32_t id; V3 b; uint32_t pad0; V3 c; uint32_t pad1; };
struct Node {V3 lo; uint32_t payload; V3 hi; uint32_t escape; };
static_assert(sizeof(V3)==12 && sizeof(Triangle)==48 && sizeof(Node)==32);
struct Ray { V3 o,d; float tmin,tmax; };
struct Hit {float t; uint32_t id; };
constexpr uint32_t MISS=0xffffffffu, INVALID=0xfffffffeu, LEAF=0x80000000u, INDEX_MASK=0x1fffffffu;
inline bool valid(Ray r){return finite(r.o)&&finite(r.d)&&std::isfinite(r.tmin)&&std::isfinite(r.tmax)&&r.tmin>=0&&r.tmax>=r.tmin&&dot(r.d,r.d)>0;}
inline bool box_hit(Node n,Ray r,float limit){
 float lo=r.tmin,hi=limit;
 for(int k=0;k<3;k++){
  float d=r.d[k],o=r.o[k];
  if(d==0){if(o<n.lo[k]||o>n.hi[k])return false;continue;}
  float a=(n.lo[k]-o)/d,b=(n.hi[k]-o)/d;
  lo=std::max(lo,std::min(a,b));hi=std::min(hi,std::max(a,b));if(lo>hi)return false;
 }
 return true;
}
// Double-sided opaque intersection. No material/alpha/normal reconstruction.
inline bool tri_hit(Triangle t,Ray r,float limit,float& dist){
 V3 e1=t.b-t.a,e2=t.c-t.a,p=cross(r.d,e2);
 float det=dot(e1,p);
 // Relative threshold scales with edge lengths and ray direction.
 float scale=std::sqrt(dot(e1,e1)*dot(p,p));
 if(!std::isfinite(det)||!std::isfinite(scale)||scale==0||std::abs(det)<=1e-7f*scale)return false;
 float inv=1/det; V3 s=r.o-t.a,q=cross(s,e1);
 float u=dot(s,p)*inv,v=dot(r.d,q)*inv;
 dist=dot(e2,q)*inv;
 return u>=0&&v>=0&&u+v<=1&&std::isfinite(dist)&&dist>=r.tmin&&dist<=limit;
}
class BVH {
 std::vector<uint32_t> ordered;
 uint32_t build_node(const std::vector<Triangle>& input,size_t from,size_t to) {
  uint32_t index=static_cast<uint32_t>(nodes.size()); nodes.emplace_back();
  V3 lo=input[ordered[from]].a,hi=lo;
  for(size_t i=from;i<to;i++){auto t=input[ordered[i]];lo=mn(lo,mn(t.a,mn(t.b,t.c)));hi=mx(hi,mx(t.a,mx(t.b,t.c)));}
  if(to-from<=4){uint32_t n=uint32_t(to-from);nodes[index]={lo,LEAF|((n-1)<<29)|uint32_t(from),hi,index+1};return index;}
  V3 extent=hi-lo;int k=extent.x>=extent.y&&extent.x>=extent.z?0:extent.y>=extent.z?1:2;
  auto center=[&](uint32_t i){auto t=input[i];return (double(t.a[k])+t.b[k]+t.c[k])/3;};
  size_t mid=from+(to-from)/2;
  std::nth_element(ordered.begin()+from,ordered.begin()+mid,ordered.begin()+to,[&](auto a,auto b){auto ca=center(a),cb=center(b);return ca==cb?a<b:ca<cb;});
  build_node(input,from,mid);build_node(input,mid,to);
  nodes[index]={lo,0,hi,uint32_t(nodes.size())};
  return index;
 }
 static void validate_input(const std::vector<Triangle>& t){if(t.size()>INDEX_MASK)throw std::length_error("triangle limit");for(auto v:t)if(!finite(v.a)||!finite(v.b)||!finite(v.c)||v.id>=INVALID)throw std::invalid_argument("invalid triangle");}
public:
 std::vector<Node> nodes;
 std::vector<Triangle> triangles;
 explicit BVH(const std::vector<Triangle>& input) {
  validate_input(input);if(input.empty())return;
  ordered.resize(input.size());for(size_t i=0;i<input.size();i++)ordered[i]=uint32_t(i);
  nodes.reserve(input.size());build_node(input,0,input.size());
  for(auto i:ordered)triangles.push_back(input[i]);
 }
 // Same input slot topology only; updated positions, original ID retained/validated.
 void refit(const std::vector<Triangle>& updated){
  validate_input(updated);if(updated.size()!=ordered.size())throw std::invalid_argument("refit topology changed");
  for(size_t i=0;i<ordered.size();i++)if(updated[ordered[i]].id!=triangles[i].id)throw std::invalid_argument("refit ID/order changed");
  for(size_t i=0;i<ordered.size();i++)triangles[i]=updated[ordered[i]];
  for(size_t i=nodes.size();i-->0;){Node& n=nodes[i];if(n.payload&LEAF){
    uint32_t first=n.payload&INDEX_MASK,count=((n.payload>>29)&3)+1;V3 lo=triangles[first].a,hi=lo;
    for(uint32_t q=first;q<first+count;q++){auto t=triangles[q];lo=mn(lo,mn(t.a,mn(t.b,t.c)));hi=mx(hi,mx(t.a,mx(t.b,t.c)));}n.lo=lo;n.hi=hi;
   }else{auto l=nodes[i+1],r=nodes[l.escape];n.lo=mn(l.lo,r.lo);n.hi=mx(l.hi,r.hi);}
  }
 }
 Hit trace(Ray r,bool any=false,uint32_t skip=MISS)const{
  Hit h{r.tmax,MISS}; if(!valid(r))return {0,INVALID};
  for(uint32_t i=0;i<nodes.size();){auto n=nodes[i];if(!box_hit(n,r,h.t)){i=n.escape;continue;}
   if(n.payload&LEAF){uint32_t first=n.payload&INDEX_MASK,count=((n.payload>>29)&3)+1;
    for(uint32_t j=first;j<first+count;j++){float d;auto t=triangles[j];if(t.id!=skip&&tri_hit(t,r,h.t,d)&&(h.id==MISS||d<h.t||(d==h.t&&t.id<h.id))){h={d,t.id};if(any)return h;}}
    i=n.escape;
   }else ++i;
  }
  return h;
 }
};
}
