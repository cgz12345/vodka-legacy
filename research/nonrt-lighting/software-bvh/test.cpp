// SPDX-License-Identifier: GPL-3.0-or-later
#include "software_bvh.hpp"
#include <cassert>
#include <chrono>
#include <iostream>
#include <random>
using namespace swbvh;
struct D { double x,y,z; D(V3 v):x(v.x),y(v.y),z(v.z){} D(double x,double y,double z):x(x),y(y),z(z){} };
D operator-(D a,D b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
D operator+(D a,D b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
D operator*(D a,double b){return {a.x*b,a.y*b,a.z*b};}
D crossd(D a,D b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
double dotd(D a,D b){return a.x*b.x+a.y*b.y+a.z*b.z;}
// Independent plane solve + dot-product barycentric (double precision).
Hit brute(const std::vector<Triangle>& ts,Ray r,uint32_t skip=MISS){
 double nearest=r.tmax;uint32_t id=MISS;
 if(!valid(r))return {0,INVALID};
 for(auto t:ts){if(t.id==skip)continue;D e=D(t.b)-D(t.a),f=D(t.c)-D(t.a),n=crossd(e,f);double den=dotd(n,D(r.d));
 if(std::abs(den)<1e-14)continue;
 double d=dotd(n,D(t.a)-D(r.o))/den;if(d<r.tmin||d>nearest)continue;
 D p=D(r.o)+D(r.d)*d-D(t.a);double a=dotd(e,e),b=dotd(e,f),c=dotd(f,f),u=dotd(p,e),v=dotd(p,f),div=a*c-b*b;
 if(div<=0)continue;
 double x=(c*u-b*v)/div,y=(a*v-b*u)/div;
 if(x>=0&&y>=0&&x+y<=1&&(id==MISS||d<nearest||t.id<id)){nearest=d;id=t.id;}
 }return {float(nearest),id};
}
int main(){
 auto tri=[](float z,uint32_t id){return Triangle{{0,0,z},id,{1,0,z},0,{0,1,z},0};};
 std::vector<Triangle> analytic{tri(1,9),tri(2,5),tri(1,3),{{0,0,4},7,{0,0,4},0,{0,0,4},0}};
 BVH b(analytic);Ray ray{{.25f,.25f,0},{0,0,1},.001f,10};
 assert(b.trace(ray).id==3&&b.trace(ray).t==1);
 assert(b.trace(ray,true).id!=MISS);
 assert(b.trace(ray,false,3).id==9);
 ray.o={.25f,.25f,1};assert(b.trace(ray).id==5); // self-hit excluded
 ray.tmax=.9f;assert(b.trace(ray).id==MISS);
 assert(b.trace({{2,2,0},{0,0,1},0,10}).id==MISS);
 assert(b.trace({{0,0,0},{0,0,0},0,10}).id==INVALID);
 assert(b.trace({{.25f,.25f,0},{0,0,1},1,1}).id==3);
 assert(BVH({}).trace(ray).id==MISS);
 std::mt19937 gen(20261225);std::uniform_real_distribution<float> pos(-10,10),unit(0,1);
 std::vector<Triangle> scene;for(uint32_t i=0;i<768;i++){float x=pos(gen),y=pos(gen),z=pos(gen),w=.4f+unit(gen)*2;
 scene.push_back({{x,y,z},i,{x+w,y,z+.1f},0,{x,y+w,z-.1f},0});}
 auto clock=[](){return std::chrono::steady_clock::now();};auto us=[](auto a,auto b){return std::chrono::duration_cast<std::chrono::microseconds>(b-a).count();};
 auto start=clock();BVH tree(scene);auto built=clock();auto initial_us=us(start,built);
 size_t hits=0,checks=0;auto compare=[&](const BVH&t,const auto& ts,int count){
 for(int i=0;i<count;i++){
 Ray r{{pos(gen),pos(gen),-15},{pos(gen)*.01f,pos(gen)*.01f,1},.0001f,30};
 auto a=t.trace(r),c=brute(ts,r);
 if(a.id!=c.id){std::cerr<<"mismatch id "<<a.id<<" "<<c.id<<" t "<<a.t<<" "<<c.t<<std::endl;return false;}
 if(a.id!=MISS){assert(std::abs(a.t-c.t)<1e-4f);hits++;}
 assert((t.trace(r,true).id==MISS)==(c.id==MISS));checks++;
 }return true;};
 assert(compare(tree,scene,15000));
 for(auto& t:scene){float delta=pos(gen)*.07f;t.a.z+=delta;t.b.z+=delta;t.c.z+=delta;}
 start=clock();tree.refit(scene);auto refitted=clock();BVH rebuilt(scene);auto end=clock();
 assert(compare(tree,scene,15000));assert(compare(rebuilt,scene,15000));
 auto invalid=scene;invalid.pop_back();try{tree.refit(invalid);assert(false);}catch(const std::invalid_argument&){}
 invalid=scene;invalid[0].id=777777;try{tree.refit(invalid);assert(false);}catch(const std::invalid_argument&){}
 std::cout<<"checks="<<checks<<" closest/occlusion hits="<<hits<<" triangles="<<tree.triangles.size()<<" nodes="<<tree.nodes.size()<<" node+triangle_bytes="<<tree.nodes.size()*sizeof(Node)+tree.triangles.size()*sizeof(Triangle)<<" initial_us="<<initial_us<<" refit_us="<<us(start,refitted)<<" rebuild_us="<<us(refitted,end)<<"\n";
}
