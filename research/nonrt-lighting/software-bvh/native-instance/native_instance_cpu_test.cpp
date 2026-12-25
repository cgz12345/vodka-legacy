// SPDX-License-Identifier: GPL-3.0-or-later
#include "native_instance_cases.hpp"
using namespace native_instance;
namespace native_node {
Result trace_budget(const Bytes& b,uint32_t root,Ray ray,size_t& visits,size_t maxEvents){
 Result best{Status::Miss,ray.tmax,NONE};auto invalid=[](){return Result{Status::Unknown,0,NONE};};
 if(!valid(ray))return invalid();
 std::vector<uint32_t> stack; if(root!=NONE)stack.push_back(root);
 while(!stack.empty()){
  if(++visits>maxEvents)return invalid();
  auto p=stack.back();stack.pop_back();if(p==NONE)continue;
  uint32_t kind=p&7u;uint64_t at64=uint64_t(p&~7u)<<3; if(at64>b.data.size())return invalid();size_t at=size_t(at64);
  if(kind==4||kind==5){
   size_t nodeSize=kind==4?64:128, scalar=kind==4?2:4;
   if(!b.fits(at,nodeSize))return invalid();
   for(int k=3;k>=0;k--){uint32_t child=b.word(at+k*4);if(child==NONE)continue;
    size_t v=at+16+size_t(k)*6*scalar;float a[6];for(int j=0;j<6;j++)a[j]=scalar==2?half(b.word16(v+j*2)):b.f32(v+j*4);
    V3 lo{a[0],a[1],a[2]},hi{a[3],a[4],a[5]};if(!finite(lo)||!finite(hi)||lo.x>hi.x||lo.y>hi.y||lo.z>hi.z)return invalid();
    // Fixture is deliberately conservative: validate each intersected node's byte range before traversal.
    if(box_hit({lo,0,hi,0},ray,best.t)){if(stack.size()>=64)return invalid();stack.push_back(child);}
   }
  } else if(kind<4){
   if(!b.fits(at,64))return invalid();
   auto vertex=[&](uint32_t n){return V3{b.f32(at+n*12),b.f32(at+n*12+4),b.f32(at+n*12+8)};};
   auto v=vertices[kind];Triangle t{vertex(v[0]),p,vertex(v[1]),0,vertex(v[2]),0};
   if(!finite(t.a)||!finite(t.b)||!finite(t.c))return invalid();
   float distance;
   if(tri_hit(t,ray,best.t,distance)&&(best.status!=Status::Hit||distance<best.t||(distance==best.t&&p<best.pointer))){
    best={Status::Hit,distance,p};
   }
  } else return invalid(); // instance/procedural nodes unsupported
 }
 return best;
}
}
Hit oracle(const Fixture& f,GpuRay q){
 Ray ray{q.o,q.d,q.tmin,q.tmax};
 auto unknown=[](){return Hit{0,INVALID};};
 if(!valid(ray)||f.params.coverage!=1||f.params.instances!=f.s.instances.size())return unknown();
 Hit best{ray.tmax,MISS};size_t visits=0,candidates=0;
 for(auto a:f.s.instances){
  if(!(a.flags&BOUNDS_VALID)||!finite(a.lo)||!finite(a.hi)||a.mask>255)return unknown();
  if(!(a.mask&q.mask)||!box_hit({a.lo,0,a.hi,0},ray,ray.tmax))continue;
  if(++candidates>f.params.candidates||a.flags!=7||a.baseWord>f.params.words||a.wordCount>f.params.words-a.baseWord)return unknown();
  V3 row0{a.inv[0],a.inv[1],a.inv[2]},row1{a.inv[4],a.inv[5],a.inv[6]},row2{a.inv[8],a.inv[9],a.inv[10]};
  float det=dot(row0,cross(row1,row2)),scale=std::sqrt(dot(row0,row0)*dot(row1,row1)*dot(row2,row2));
  if(!std::isfinite(det)||scale<=0||std::abs(det)<=1e-6*scale)return unknown();
  auto r=local(a,ray);
  auto it=f.s.native.data.begin()+a.baseWord*4;
  native_node::Bytes privateRange{{it,it+a.wordCount*4}};
  auto h=native_node::trace_budget(privateRange,a.root,r,visits,f.params.visits);
  if(h.status==native_node::Status::Unknown)return unknown();
  if(h.status==native_node::Status::Hit&&(best.id==MISS||h.t<best.t||(h.t==best.t&&a.id<best.id)))best={h.t,a.id};
 }
 return best;
}
int main(){
 size_t checks=0,unknowns=0;
 for(auto &f:fixtures())for(size_t j=0;j<f.rays.size();j++){
  auto h=oracle(f,f.rays[j]),e=f.expected[j];
  if(h.id!=e.id||std::abs(h.t-e.t)>1e-5f){
   std::cerr<<"case "<<checks<<" "<<h.t<<"/"<<h.id<<" expected "<<e.t<<"/"<<e.id<<"\n";return 1;
  }
  checks++;if(h.id==INVALID)unknowns++;
 }
 std::cout<<"PASS "<<checks<<" CPU expected vs native traversal results, "<<unknowns<<" unknowns\n";
}
