// SPDX-License-Identifier: GPL-3.0-or-later
// Independent synthetic test of documented console BLAS node layout.
// No captured game data. Not a TLAS/instance walker.
#include "../software_bvh.hpp"
#include <array>
#include <cstring>
#include <iostream>
#include <cassert>
using namespace swbvh;
namespace native_node {
constexpr uint32_t NONE=0xffffffffu;
constexpr std::array<std::array<uint32_t,3>,4> vertices{{{{0,1,2}},{{1,3,2}},{{2,3,4}},{{2,4,0}}}};
enum class Status { Miss, Hit, Unknown };
struct Result {Status status;float t;uint32_t pointer;};
struct Bytes {
 std::vector<uint8_t> data;
 bool fits(size_t at,size_t n) const {return at<=data.size()&&n<=data.size()-at;}
 uint32_t word(size_t at)const {return uint32_t(data[at])|uint32_t(data[at+1])<<8|uint32_t(data[at+2])<<16|uint32_t(data[at+3])<<24;}
 float f32(size_t at)const{uint32_t w=word(at);float f;std::memcpy(&f,&w,4);return f;}
 uint16_t word16(size_t at)const{return uint16_t(data[at])|uint16_t(data[at+1])<<8;}
 void set(size_t at,uint32_t w){for(int k=0;k<4;k++)data[at+k]=uint8_t(w>>(k*8));}
 void set16(size_t at,uint16_t w){data[at]=uint8_t(w);data[at+1]=uint8_t(w>>8);}
 void setf(size_t at,float f){uint32_t w;std::memcpy(&w,&f,4);set(at,w);}
};
float half(uint16_t h){
 int exp=(h>>10)&31,m=h&1023;float f;
 if(exp==31)f=m?std::numeric_limits<float>::quiet_NaN():std::numeric_limits<float>::infinity();
 else if(exp==0)f=std::ldexp(float(m),-24);
 else f=std::ldexp(float(1024+m),exp-25);
 return (h&0x8000)?-f:f;
}
Result trace(const Bytes& b,uint32_t root,Ray ray,bool any=false,size_t maxEvents=4096){
 Result best{Status::Miss,ray.tmax,NONE};auto invalid=[](){return Result{Status::Unknown,0,NONE};};
 if(!valid(ray))return invalid();
 std::vector<uint32_t> stack; if(root!=NONE)stack.push_back(root);size_t visits=0;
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
    if(box_hit({lo,0,hi,0},ray,best.t))stack.push_back(child);
   }
  } else if(kind<4){
   if(!b.fits(at,64))return invalid();
   auto vertex=[&](uint32_t n){return V3{b.f32(at+n*12),b.f32(at+n*12+4),b.f32(at+n*12+8)};};
   auto v=vertices[kind];Triangle t{vertex(v[0]),p,vertex(v[1]),0,vertex(v[2]),0};
   if(!finite(t.a)||!finite(t.b)||!finite(t.c))return invalid();
   float distance;
   if(tri_hit(t,ray,best.t,distance)&&(best.status!=Status::Hit||distance<best.t||(distance==best.t&&p<best.pointer))){
    best={Status::Hit,distance,p};if(any)return best;
   }
  } else return invalid(); // instance/procedural nodes unsupported
 }
 return best;
}
}
int main(){
 using namespace native_node;
 // Native layout node pointers: bits 0..2 kind, remaining bits encode byteOffset>>3.
 auto pointer=[](uint32_t at,uint32_t kind){assert(!(at&63));return (at>>3)|kind;};
 Bytes b{std::vector<uint8_t>(256)};
 auto set_tri=[&](size_t at,float z){
  float xyz[15]={0,0,z,1,0,z,0,1,z,1,1,z,2,1,z};
  for(int i=0;i<15;i++)b.setf(at+i*4,xyz[i]);
  b.set(at+60,0); // no use of triangle barycentric metadata here
 };
 set_tri(128,1);set_tri(192,2);
 for(int i=0;i<4;i++)b.set(i*4,i==0?pointer(128,0):i==1?pointer(192,0):NONE);
 for(int k=0;k<2;k++){float bb[]={0,0,float(k+1),1,1,float(k+1)};for(int i=0;i<6;i++)b.setf(16+k*24+i*4,bb[i]);}
 Ray r{{.25f,.25f,0},{0,0,1},.001f,10};
 auto h=trace(b,pointer(0,5),r);assert(h.status==Status::Hit&&h.pointer==pointer(128,0)&&h.t==1);
 assert(trace(b,pointer(0,5),r,true).status==Status::Hit);
 assert(trace(b,pointer(0,5),{{2,2,0},{0,0,1},0,10}).status==Status::Miss);
 assert(trace(b,pointer(0,5),{{.25f,.25f,0},{0,0,1},1.1f,10}).t==2);
 assert(trace(b,pointer(128,1),{{.75f,.75f,0},{0,0,1},0,10}).status==Status::Hit);
 // Same geometry with a 16-bit box node.
 for(int k=0;k<2;k++){uint16_t bb[]={0,0,uint16_t(k?0x4000:0x3c00),0x3c00,0x3c00,uint16_t(k?0x4000:0x3c00)};for(int i=0;i<6;i++)b.set16(16+k*12+i*2,bb[i]);}
 h=trace(b,pointer(0,4),r);assert(h.status==Status::Hit&&h.pointer==pointer(128,0)&&h.t==1);
 assert(half(1)==std::ldexp(1.0f,-24));assert(half(0xbc00)==-1);
 assert(trace(b,pointer(256,0),r).status==Status::Unknown);
 assert(trace(b,pointer(192,5),r).status==Status::Unknown); // 128 bytes unavailable
 assert(trace(b,pointer(128,6),r).status==Status::Unknown);
 b.set(0,pointer(0,4)); assert(trace(b,pointer(0,4),r,false,32).status==Status::Unknown); // cycle
 b.set(0,pointer(128,0));b.set16(16,0x7e00);assert(trace(b,pointer(0,4),r).status==Status::Unknown);
 assert(trace(b,NONE,r).status==Status::Miss);
 std::cout<<"Native-format BLAS fixture PASS (box16/box32, 4-triangle vertex map, hit/miss/bounds, cycle, unsupported node). No TLAS or game geometry.\n";
 return 0;
}
