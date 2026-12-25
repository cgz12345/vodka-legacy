// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "native_instance_fixture.hpp"
#include <random>
namespace native_instance {
struct GpuRay {V3 o;float tmin;V3 d;float tmax;uint32_t skip,any,mask,pad;};
struct Params {uint32_t words,visits,rays,instances,coverage,candidates,pad0,pad1;};
static_assert(sizeof(GpuRay)==48&&sizeof(Params)==32);
inline GpuRay ray(V3 o={.25f,.25f,0},V3 d={0,0,1},uint32_t mask=3,bool any=false,float limit=8.f){
 return {o,.001f,d,limit,MISS,uint32_t(any),mask,0};
}
struct Fixture {Scene s;std::vector<GpuRay> rays;std::vector<Hit> expected;Params params;};
inline std::vector<Fixture> fixtures(){
 auto scene=make_scene();std::vector<Fixture> cases;
 auto add=[&](Scene s,std::vector<GpuRay> rr,std::vector<Hit> e,uint32_t coverage=1,uint32_t candidates=64,uint32_t visits=4096){
  if(rr.size()!=e.size())throw std::runtime_error("bad expectations");
  Params p{static_cast<uint32_t>(s.native.data.size()/4),visits,static_cast<uint32_t>(rr.size()),static_cast<uint32_t>(s.instances.size()),coverage,candidates,0,0};
  cases.push_back({std::move(s),std::move(rr),std::move(e),p});
 };
 std::vector<GpuRay> rr;std::vector<Hit> exp;
 // Independent analytic plane intersections of known world-space triangles:
 // A: z=2, x>=0,y>=0,x+y<=1; B: z=4,x>=0,y>=0,x+y<=2.
 std::mt19937 rng(20261225);std::uniform_real_distribution<float> xy(-.3f,2.3f);
 for(int j=0;j<600;j++){
  for(uint32_t mask:{1u,2u,3u}){
   V3 o{xy(rng),xy(rng),0};
   bool a=(mask&1)&&o.x>=0&&o.y>=0&&o.x+o.y<=1;
   bool b=(mask&2)&&o.x>=0&&o.y>=0&&o.x+o.y<=2;
   Hit e=a?Hit{2,17}:b?Hit{4,23}:Hit{8,MISS};
   for(bool any:{false,true}){rr.push_back(ray(o,{0,0,1},mask,any));exp.push_back(e);}
  }
 }
 add(scene,std::move(rr),std::move(exp));
 add(scene,{ray(),ray({.25f,.25f,0},{0,0,2}),ray({.25f,.25f,0},{0,0,1},2),ray({.25f,.25f,0},{0,0,1},2,false,3)},
      {{2,17},{1,17},{4,23},{3,MISS}});
 // Affine shear/rotation, off-axis translation, nonuniform scaling.
 TitleInstance c{{0,-2,1,4,3,.5f,0,-1,0,0,2,3},0xff000001,0,0x1110};
 auto trans=scene;
 if(!derive(c,{0,0,1},{1,1,1},0,48,5,31,true,trans.instances[0]))throw std::runtime_error("affine transform fixture");
 trans.instances.resize(1);
 add(trans,{ray({4.5f,-.125f,0},{0,0,1},255),ray({8,8,0},{0,0,1},255)},
      {{5,31},{8,MISS}});
 auto bad=scene;bad.instances[1].flags=BOUNDS_VALID; // unknown opacity/receipt
 add(bad,{ray(),ray({.25f,.25f,0},{0,0,1},3,true),ray({4,4,0}),ray({.25f,.25f,0},{0,0,1},1)},
      {{0,INVALID},{0,INVALID},{8,MISS},{2,17}});
 add(scene,{ray()},{{0,INVALID}},0); // missing global completeness
 add(scene,{ray()},{{0,INVALID}},1,1); // candidate cap
 add(scene,{ray()},{{0,INVALID}},1,64,3); // 4 visits needed
 bad=scene;bad.instances[1].flags=0;add(bad,{ray({4,4,0})},{{0,INVALID}}); // missing bounds even for apparent miss
 bad=scene;bad.instances[1].baseWord=95;add(bad,{ray()},{{0,INVALID}}); // out-of-range private snapshot
 bad=scene;bad.instances[1].root=128/8+5;add(bad,{ray()},{{0,INVALID}}); // box truncated at private end
 bad=scene;bad.instances[1].inv[0]=0;bad.instances[1].inv[1]=0;bad.instances[1].inv[2]=0;
 add(bad,{ray()},{{0,INVALID}}); // singular transform
 bad=scene;bad.native.set(192,5);add(bad,{ray()},{{0,INVALID}},1,64,32); // cyclic native child
 return cases;
}
}
