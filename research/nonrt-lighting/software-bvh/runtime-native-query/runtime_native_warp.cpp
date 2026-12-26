// SPDX-License-Identifier: GPL-3.0-or-later
// Windows SDK / D3D12 compute end-to-end native-format BLAS fixture.
#define NOMINMAX
#include <windows.h>
#include <d3d12.h>
#include <dxgi1_6.h>
#include <wrl/client.h>
#include <cstddef>
#include <cstring>
#include <cwchar>
#include <fstream>
#include <iostream>
#include <random>
#include <sstream>
#include <string>
#include "../native-instance/native_instance_cases.hpp"
#include <d3dcompiler.h>
using Microsoft::WRL::ComPtr;
using namespace swbvh;
using native_instance::Instance;
struct Params {uint32_t words,visits,rays,instances,coverage,candidates,frameLo,frameHi;};
struct Float4 {float x,y,z,w;};
static_assert(sizeof(Float4)==16&&sizeof(Params)==32);
constexpr uint32_t PROBES=3600,REQUEST_BASE=32400,RESULT_BASE=10800,POINT_COUNT=43200;
void check(HRESULT hr,const char* what){if(FAILED(hr)){std::ostringstream s;s<<what<<" HRESULT 0x"<<std::hex<<static_cast<unsigned long>(hr);throw std::runtime_error(s.str());}}
void require(bool yes,const char* what){if(!yes)throw std::runtime_error(what);}
struct Event {
 HANDLE h=CreateEventW(nullptr,FALSE,FALSE,nullptr);
 Event(){if(!h)throw std::runtime_error("CreateEventW");}
 ~Event(){CloseHandle(h);}
};
std::vector<char> read_shader(const char* path){
 std::ifstream f(path,std::ios::binary|std::ios::ate);
 require(bool(f),"cannot open DXIL");
 auto n=f.tellg();require(n>0&&n<32*1024*1024,"invalid DXIL length");
 std::vector<char> bytes(static_cast<size_t>(n));f.seekg(0);f.read(bytes.data(),static_cast<std::streamsize>(bytes.size()));require(bool(f),"cannot read DXIL");return bytes;
}
struct Warp {
 ComPtr<ID3D12Device> device;
 ComPtr<ID3D12CommandQueue> queue;
 ComPtr<ID3D12RootSignature> root;
 ComPtr<ID3D12PipelineState> pso;
 explicit Warp(const std::vector<char>& shader,const wchar_t* requested=nullptr){
  ComPtr<IDXGIFactory4> factory;ComPtr<IDXGIAdapter> adapter;
  check(CreateDXGIFactory1(IID_PPV_ARGS(&factory)),"CreateDXGIFactory1");
  if(!requested)check(factory->EnumWarpAdapter(IID_PPV_ARGS(&adapter)),"EnumWarpAdapter");
  else {
   for(UINT i=0;;++i){
    ComPtr<IDXGIAdapter1> cand;HRESULT hr=factory->EnumAdapters1(i,&cand);
    if(hr==DXGI_ERROR_NOT_FOUND)break;check(hr,"EnumAdapters1");
    DXGI_ADAPTER_DESC1 desc{};check(cand->GetDesc1(&desc),"GetDesc1");
    if(!(desc.Flags&DXGI_ADAPTER_FLAG_SOFTWARE)&&std::wcsstr(desc.Description,requested)){
     check(cand.As(&adapter),"Adapter interface");break;
    }
   }
   require(adapter.Get()!=nullptr,"requested hardware adapter not found (no WARP fallback)");
  }
  DXGI_ADAPTER_DESC desc{};check(adapter->GetDesc(&desc),"GetDesc");
  std::wcout<<L"Adapter: "<<desc.Description<<L"\n";
  check(D3D12CreateDevice(adapter.Get(),D3D_FEATURE_LEVEL_11_0,IID_PPV_ARGS(&device)),"CreateDevice");
  D3D12_COMMAND_QUEUE_DESC q{};q.Type=D3D12_COMMAND_LIST_TYPE_COMPUTE;
  check(device->CreateCommandQueue(&q,IID_PPV_ARGS(&queue)),"CreateCommandQueue");
  // The title runtime creates its root signature from the compiled shader blob itself.
  // Use the exact embedded signature, not an independently serialized approximation.
  check(device->CreateRootSignature(0,shader.data(),shader.size(),IID_PPV_ARGS(&root)),"CreateRootSignature from production shader");
  D3D12_COMPUTE_PIPELINE_STATE_DESC cp{};cp.pRootSignature=root.Get();cp.CS={shader.data(),shader.size()};
  check(device->CreateComputePipelineState(&cp,IID_PPV_ARGS(&pso)),"CreateComputePipelineState");
 }
 ComPtr<ID3D12Resource> buffer(UINT64 size,D3D12_HEAP_TYPE type,D3D12_RESOURCE_STATES state,D3D12_RESOURCE_FLAGS flags=D3D12_RESOURCE_FLAG_NONE){
  D3D12_HEAP_PROPERTIES hp{};hp.Type=type;hp.CreationNodeMask=hp.VisibleNodeMask=1;
  D3D12_RESOURCE_DESC desc{};desc.Dimension=D3D12_RESOURCE_DIMENSION_BUFFER;desc.Width=size;desc.Height=1;desc.DepthOrArraySize=1;desc.MipLevels=1;desc.Format=DXGI_FORMAT_UNKNOWN;desc.SampleDesc.Count=1;desc.Layout=D3D12_TEXTURE_LAYOUT_ROW_MAJOR;desc.Flags=flags;
  ComPtr<ID3D12Resource> out;
  check(device->CreateCommittedResource(&hp,D3D12_HEAP_FLAG_NONE,&desc,state,nullptr,IID_PPV_ARGS(&out)),"CreateCommittedResource");return out;
 }
 ComPtr<ID3D12Resource> upload(const void* data,size_t bytes,size_t allocation=0){
  auto out=buffer(std::max(bytes,allocation),D3D12_HEAP_TYPE_UPLOAD,D3D12_RESOURCE_STATE_GENERIC_READ);
  void* ptr=nullptr;D3D12_RANGE noRead{0,0};
  check(out->Map(0,&noRead,&ptr),"Map upload");std::memset(ptr,0,std::max(bytes,allocation));std::memcpy(ptr,data,bytes);
  D3D12_RANGE written{0,std::max(bytes,allocation)};out->Unmap(0,&written);return out;
 }
 template<class T> ComPtr<ID3D12Resource> upload(const std::vector<T>& v){require(!v.empty(),"empty buffer fixture");return upload(v.data(),v.size()*sizeof(T));}
 std::vector<Float4> run(const native_instance::Scene& scene,const std::vector<Float4>& points,Params counts){
  require(points.size()==POINT_COUNT,"exact points allocation");
  require(scene.native.data.size()%4==0&&!scene.instances.empty(),"exact native allocations");
  auto nb=upload(scene.native.data),ib=upload(scene.instances),pb=upload(points);
  auto bytes=points.size()*sizeof(Float4);
  auto ob=buffer(bytes,D3D12_HEAP_TYPE_DEFAULT,D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS);
  auto readback=buffer(bytes,D3D12_HEAP_TYPE_READBACK,D3D12_RESOURCE_STATE_COPY_DEST);
  ComPtr<ID3D12CommandAllocator> alloc;ComPtr<ID3D12GraphicsCommandList> cl;
  check(device->CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_COMPUTE,IID_PPV_ARGS(&alloc)),"CreateCommandAllocator");
  check(device->CreateCommandList(0,D3D12_COMMAND_LIST_TYPE_COMPUTE,alloc.Get(),pso.Get(),IID_PPV_ARGS(&cl)),"CreateCommandList");
  cl->CopyBufferRegion(ob.Get(),0,pb.Get(),0,bytes);
  D3D12_RESOURCE_BARRIER b{};b.Type=D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;
  b.Transition.pResource=ob.Get();b.Transition.Subresource=D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES;
  b.Transition.StateBefore=D3D12_RESOURCE_STATE_COPY_DEST;b.Transition.StateAfter=D3D12_RESOURCE_STATE_UNORDERED_ACCESS;
  cl->ResourceBarrier(1,&b);
  cl->SetComputeRootSignature(root.Get());
  cl->SetComputeRoot32BitConstants(0,8,&counts,0);
  cl->SetComputeRootShaderResourceView(1,nb->GetGPUVirtualAddress());
  cl->SetComputeRootShaderResourceView(2,ib->GetGPUVirtualAddress());
  cl->SetComputeRootUnorderedAccessView(3,ob->GetGPUVirtualAddress());
  cl->Dispatch((PROBES+63)/64,1,1);
  b.Transition.StateBefore=D3D12_RESOURCE_STATE_UNORDERED_ACCESS;b.Transition.StateAfter=D3D12_RESOURCE_STATE_COPY_SOURCE;
  cl->ResourceBarrier(1,&b);cl->CopyBufferRegion(readback.Get(),0,ob.Get(),0,bytes);
  check(cl->Close(),"Close");
  ComPtr<ID3D12Fence> fence;check(device->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&fence)),"CreateFence");Event ev;
  ID3D12CommandList* lists[]={cl.Get()};queue->ExecuteCommandLists(1,lists);check(queue->Signal(fence.Get(),1),"Signal");
  check(fence->SetEventOnCompletion(1,ev.h),"SetEventOnCompletion");
  if(WaitForSingleObject(ev.h,60000)!=WAIT_OBJECT_0){std::cerr<<"GPU timeout\n";ExitProcess(2);}
  check(device->GetDeviceRemovedReason(),"GetDeviceRemovedReason");require(fence->GetCompletedValue()>=1,"fence incomplete");
  std::vector<Float4> result(points.size());void* ptr=nullptr;D3D12_RANGE read{0,bytes};
  check(readback->Map(0,&read,&ptr),"Map readback");std::memcpy(result.data(),ptr,bytes);
  D3D12_RANGE none{0,0};readback->Unmap(0,&none);return result;
 }
};
std::wstring wide(const char* str){
 int n=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,str,-1,nullptr,0);require(n>1,"name required");
 std::wstring w(static_cast<size_t>(n),L'\0');require(MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,str,-1,w.data(),n)==n,"wide conversion");return w;
}
std::vector<char> compile_runtime(const char* path){
 ComPtr<ID3DBlob> blob,err;
 HRESULT hr=D3DCompileFromFile(wide(path).c_str(),nullptr,D3D_COMPILE_STANDARD_FILE_INCLUDE,"main","cs_5_1",D3DCOMPILE_ENABLE_STRICTNESS|D3DCOMPILE_OPTIMIZATION_LEVEL3,0,&blob,&err);
 if(err)std::cerr.write(static_cast<const char*>(err->GetBufferPointer()),err->GetBufferSize());
 check(hr,"D3DCompile exact production cs_5_1");
 return std::vector<char>(static_cast<const char*>(blob->GetBufferPointer()),static_cast<const char*>(blob->GetBufferPointer())+blob->GetBufferSize());
}
float bits(uint32_t v){float f;std::memcpy(&f,&v,4);return f;}
uint32_t bits(float f){uint32_t v;std::memcpy(&v,&f,4);return v;}
void request(std::vector<Float4>& p,uint32_t i,Float4 o,Float4 d,uint32_t lo,uint32_t hi){
 p[REQUEST_BASE+3*i]=o;p[REQUEST_BASE+3*i+1]=d;p[REQUEST_BASE+3*i+2]={bits(lo),bits(hi),4.f,16.f};
}
std::vector<Float4> points(){
 std::vector<Float4> p(POINT_COUNT,{.125f,.25f,.5f,1.f});
 for(uint32_t i=0;i<PROBES;i++){
  p[RESULT_BASE+i]={99,99,99,99};
  request(p,i,{0,0,0,0},{0,0,0,0},0,0);
 }return p;
}
size_t compare_all(const std::vector<Float4>& before,const std::vector<Float4>& after,const std::vector<float>& expected,uint32_t lo,uint32_t hi){
 size_t positive=0;
 for(uint32_t i=0;i<POINT_COUNT;i++){
  if(i<RESULT_BASE||i>=RESULT_BASE+PROBES){
   require(std::memcmp(&before[i],&after[i],sizeof(Float4))==0,"outside-result point changed");continue;
  }
  auto r=after[i];float e=expected[i-RESULT_BASE];
  if(e==0)require(bits(r.x)==0&&bits(r.y)==0&&bits(r.z)==0&&bits(r.w)==0,"unknown/stale/unselected not cleared");
  else{
   require(std::isfinite(r.x)&&std::abs(r.x-e)<1e-4f&&r.y==1.f&&bits(r.z)==lo&&bits(r.w)==hi,"hit/status/frame tag mismatch");
   require(r.x>=.005f&&r.x<=5.f,"hit range");positive++;
  }
 }return positive;
}
Params counts(const native_instance::Scene& s,uint32_t lo,uint32_t hi){return {uint32_t(s.native.data.size()/4),4096,PROBES,uint32_t(s.instances.size()),0,64,lo,hi};}
native_instance::Scene plane(){
 native_instance::Scene scene{{std::vector<uint8_t>(192)},{}};
 constexpr float S=1024.f;const float xyz[15]={-S,-S,0,3*S,-S,0,-S,3*S,0,0,0,0,0,0,0};
 for(int j=0;j<15;j++)scene.native.setf(128+j*4,xyz[j]);
 for(int j=0;j<4;j++)scene.native.set(j*4,j==0?16u:MISS);
 const float box[6]={-S,-S,0,3*S,3*S,0};for(int j=0;j<6;j++)scene.native.setf(16+j*4,box[j]);
 native_instance::TitleInstance title{{1,0,0,0,0,1,0,0,0,0,1,0},0xff000001u,0,0x1110};
 Instance a{};require(native_instance::derive(title,{-S,-S,0},{3*S,3*S,0},0,48,5,1,true,a),"derive planner plane");
 scene.instances.push_back(a);return scene;
}
struct Planner {Float4 o,d,tag;};
static_assert(sizeof(Planner)==48);
std::vector<Planner> read_requests(const char* path){
 std::ifstream f(path,std::ios::binary|std::ios::ate);require(bool(f),"cannot open planner export");
 const auto n=f.tellg();require(n>0&&n<=PROBES*48&&static_cast<std::streamoff>(n)%48==0,"planner export length");
 std::vector<Planner> v(static_cast<size_t>(n)/48);
 f.seekg(0);f.read(reinterpret_cast<char*>(v.data()),static_cast<std::streamsize>(n));require(bool(f),"planner read");
 for(auto q:v){
  require(finite({q.o.x,q.o.y,q.o.z})&&q.o.w==1&&finite({q.d.x,q.d.y,q.d.z})&&q.d.w==5,"bad planner origin/direction");
  require(std::abs(dot({q.d.x,q.d.y,q.d.z},{q.d.x,q.d.y,q.d.z})-1.f)<=.003f,"bad planner unit direction");
  require(bits(q.tag.x)==bits(v.front().tag.x)&&bits(q.tag.y)==bits(v.front().tag.y),"mixed planner frame");
  require(std::isfinite(q.tag.z)&&q.tag.z>=0&&q.tag.z<=7&&std::floor(q.tag.z)==q.tag.z,"bad slice");
  require(std::isfinite(q.tag.w)&&q.tag.w>=0&&q.tag.w<=31&&std::floor(q.tag.w)==q.tag.w,"bad sector");
 }
 return v;
}
native_instance::Scene private_fixture(const char* path){
 std::ifstream f(path,std::ios::binary|std::ios::ate);
 require(bool(f),"private builder fixture file");
 auto n=f.tellg();require(n>=96&&n<=1024*1024+32,"private builder fixture length");
 f.seekg(0);
 uint32_t root=0,triangles=0;float box[6]={};
 f.read(reinterpret_cast<char*>(&root),4);f.read(reinterpret_cast<char*>(&triangles),4);
 f.read(reinterpret_cast<char*>(box),sizeof(box));
 native_instance::Scene scene{{std::vector<uint8_t>(static_cast<size_t>(n)-32)},{}};
 f.read(reinterpret_cast<char*>(scene.native.data.data()),static_cast<std::streamsize>(scene.native.data.size()));
 require(bool(f)&&triangles==5&&scene.native.data.size()%64==0,"private bytes/count contract");
 native_instance::TitleInstance title{{1,0,0,0,0,1,0,0,0,0,1,0},0xff000001u,0,0x1110};
 Instance a{};require(native_instance::derive(title,{box[0],box[1],box[2]},{box[3],box[4],box[5]},0,
  static_cast<uint32_t>(scene.native.data.size()/4),root,1,true,a),"private tree derived instance");
 scene.instances.push_back(a);return scene;
}
int main(int argc,char** argv){
 try{
  require(argc>=2,"usage: runtime_native_warp.exe ambient_native_bvh.hlsl [--requests export.bin] [--adapter V100] [--dxil]");
  const char* file=nullptr;const char* adapter=nullptr;const char* privateFile=nullptr;bool dxil=false;
  for(int i=2;i<argc;i++){
   std::string a=argv[i];
   if(a=="--requests"){require(!file&&i+1<argc,"requests requires path");file=argv[++i];}
   else if(a=="--adapter"){require(!adapter&&i+1<argc,"adapter requires name");adapter=argv[++i];}
   else if(a=="--private-fixture"){require(!privateFile&&i+1<argc,"private fixture requires path");privateFile=argv[++i];}
   else if(a=="--dxil"){require(!dxil,"duplicate dxil");dxil=true;}
   else require(false,"unknown option");
  }
  std::wstring name;if(adapter)name=wide(adapter);
  auto shader=dxil?read_shader(argv[1]):compile_runtime(argv[1]);Warp warp(shader,adapter?name.c_str():nullptr);
  auto scene=native_instance::make_scene();
  size_t total=0,positives=0;
  for(uint32_t quadrant=0;quadrant<4;quadrant++){
   // Raw tags deliberately include an opaque NaN bit pattern in frame high.
   uint32_t lo=16+quadrant,hi=0x7fc01234u;
   auto p=points();std::vector<float> exp(PROBES,0);
   for(uint32_t i=0;i<PROBES;i++){
    Float4 o{.25f,.25f,0,1},d{0,0,1,5};uint32_t tag=lo,tagHi=hi;
    switch((i/4)%8){
     case 0:break; // mask 0xda excludes A(mask=1); includes B(mask=2) at t=4.
     case 1:o.x=3;break; // miss
     case 2:tag=lo-4;break; // stale frame
     case 3:d.z=-1;break; // ray points away
     case 4:o.w=0;break; // invalid
     case 5:d.w=4;break; // invalid radius
     case 6:d.z=.5f;break; // not normalized
     case 7:tagHi^=1;break; // stale frame high
    }
    request(p,i,o,d,tag,tagHi);
    if((i&3)==quadrant&&(i/4)%8==0)exp[i]=4;
   }
   auto param=counts(scene,lo,hi);
   auto out=warp.run(scene,p,param);
   auto hit=compare_all(p,out,exp,lo,hi);require(hit>0,"quadrant produced no hit");
   positives+=hit;total+=PROBES;
   // Re-dispatch using earlier output, with every valid request still tagged to old frame.
   // This demonstrates clearing a prior real hit rather than a synthetic sentinel only.
   param.frameLo+=1;
   compare_all(out,warp.run(scene,out,param),std::vector<float>(PROBES,0),param.frameLo,hi);total+=PROBES;
   param.frameLo=lo;
   // Explicitly incomplete/invalid relevant instance, uncovered miss remains zero.
   auto bad=scene;bad.instances[1].flags=native_instance::BOUNDS_VALID;
   compare_all(p,warp.run(bad,p,param),std::vector<float>(PROBES,0),lo,hi);total+=PROBES;
   // Contract only supports conservative partial opaque coverage; complete bit must be 0.
   param.coverage=1;
   compare_all(p,warp.run(scene,p,param),std::vector<float>(PROBES,0),lo,hi);total+=PROBES;
   param.coverage=0;param.visits=1;
   compare_all(p,warp.run(scene,p,param),std::vector<float>(PROBES,0),lo,hi);total+=PROBES;
   param.visits=4096;param.rays=PROBES-1;
   compare_all(p,warp.run(scene,p,param),std::vector<float>(PROBES,0),lo,hi);total+=PROBES;
  }
  if(file){
   auto v=read_requests(file);auto p=points();
   const uint32_t lo=bits(v.front().tag.x),hi=bits(v.front().tag.y);
   std::vector<float> exp(PROBES,0);auto geom=plane();
   for(size_t i=0;i<v.size();i++){
    auto q=v[i];p[REQUEST_BASE+3*i]=q.o;p[REQUEST_BASE+3*i+1]=q.d;p[REQUEST_BASE+3*i+2]=q.tag;
    if((i&3)!=(lo&3))continue;
    double t=q.d.z==0?6:-double(q.o.z)/q.d.z;
    double x=q.o.x+t*q.d.x,y=q.o.y+t*q.d.y;
    if(t>=.005f&&t<=5.f&&x>=-1024&&y>=-1024&&x+y<=2048)exp[i]=static_cast<float>(t);
   }
   auto n=compare_all(p,warp.run(geom,p,counts(geom,lo,hi)),exp,lo,hi);
   require(n>0,"real planner export has no accepted selected hit against synthetic plane");
   positives+=n;total+=PROBES;
   std::cout<<"Production request-file kernel PASS: "<<v.size()<<" serialized requests; "<<n<<" selected synthetic plane hits.\n";
  }
  if(privateFile){
   auto geom=private_fixture(privateFile);auto p=points();
   constexpr uint32_t lo=24,hi=123;
   std::vector<float> exp(PROBES,0);
   for(uint32_t i=0;i<PROBES;i++){
    Float4 o{.25f,.25f,0,1},d{0,0,1,5};uint32_t tag=lo;float hit=1;
    switch((i/4)%5){
     case 0:break;case 1:o.x=2.25f;hit=3;break;
     case 2:o.x=-1.75f;hit=2;break;case 3:o.x=4.25f;hit=0;break;
     case 4:tag=lo-4;hit=0;break;
    }
    request(p,i,o,d,tag,hi);if((i&3)==0)exp[i]=hit;
   }
   auto n=compare_all(p,warp.run(geom,p,counts(geom,lo,hi)),exp,lo,hi);
   require(n==540,"exact private tree hit count");
   positives+=n;total+=PROBES;
   std::cout<<"Production private CPU-built BVH -> runtime SSGI WARP PASS: "<<n<<" positive hits; miss/stale/unselected UNKNOWN.\n";
  }
  std::cout<<"Production native SSGI root-view kernel PASS: "<<total<<" result slots, "<<positives<<" positive known hits; all other points bitwise unchanged. No title geometry/gameplay claim.\n";
  return 0;
 }catch(const std::exception& e){std::cerr<<"Production native SSGI FAIL: "<<e.what()<<"\n";return 1;}
}
