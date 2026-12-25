// SPDX-License-Identifier: GPL-3.0-or-later
// Windows SDK / D3D12 WARP end-to-end test for software_bvh.hlsl.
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
#include "software_bvh.hpp"
using Microsoft::WRL::ComPtr;
using namespace swbvh;
struct GpuRay { V3 o; float tmin; V3 d; float tmax; uint32_t skip,any,pad0,pad1; };
static_assert(sizeof(GpuRay)==48 && offsetof(GpuRay,d)==16 && offsetof(GpuRay,skip)==32);
static_assert(sizeof(Hit)==8 && offsetof(Node,escape)==28 && offsetof(Triangle,c)==32);
struct Params {uint32_t nodes,tris,rays,reserved;};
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
  D3D12_FEATURE_DATA_SHADER_MODEL sm{D3D_SHADER_MODEL_6_0};
  check(device->CheckFeatureSupport(D3D12_FEATURE_SHADER_MODEL,&sm,sizeof(sm)),"CheckFeatureSupport SM6");
  require(sm.HighestShaderModel>=D3D_SHADER_MODEL_6_0,"WARP lacks Shader Model 6.0");
  D3D12_COMMAND_QUEUE_DESC q{};q.Type=D3D12_COMMAND_LIST_TYPE_COMPUTE;
  check(device->CreateCommandQueue(&q,IID_PPV_ARGS(&queue)),"CreateCommandQueue");
  // GetDimensions needs real view dimensions/strides, unavailable in root SRVs/UAVs.
  D3D12_DESCRIPTOR_RANGE ranges[2]{};
  ranges[0].RangeType=D3D12_DESCRIPTOR_RANGE_TYPE_SRV;ranges[0].NumDescriptors=3;ranges[0].BaseShaderRegister=0;
  ranges[1].RangeType=D3D12_DESCRIPTOR_RANGE_TYPE_UAV;ranges[1].NumDescriptors=1;ranges[1].BaseShaderRegister=0;ranges[1].OffsetInDescriptorsFromTableStart=3;
  D3D12_ROOT_PARAMETER p[2]{};
  p[0].ParameterType=D3D12_ROOT_PARAMETER_TYPE_DESCRIPTOR_TABLE;p[0].DescriptorTable.NumDescriptorRanges=2;p[0].DescriptorTable.pDescriptorRanges=ranges;p[0].ShaderVisibility=D3D12_SHADER_VISIBILITY_ALL;
  p[1].ParameterType=D3D12_ROOT_PARAMETER_TYPE_CBV;p[1].Descriptor.ShaderRegister=0;p[1].ShaderVisibility=D3D12_SHADER_VISIBILITY_ALL;
  D3D12_ROOT_SIGNATURE_DESC r{};r.NumParameters=2;r.pParameters=p;
  ComPtr<ID3DBlob> blob,err;
  HRESULT hr=D3D12SerializeRootSignature(&r,D3D_ROOT_SIGNATURE_VERSION_1,&blob,&err);
  if(FAILED(hr)&&err)std::cerr.write(static_cast<const char*>(err->GetBufferPointer()),err->GetBufferSize());
  check(hr,"SerializeRootSignature");
  check(device->CreateRootSignature(0,blob->GetBufferPointer(),blob->GetBufferSize(),IID_PPV_ARGS(&root)),"CreateRootSignature");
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
 std::vector<Hit> run(const std::vector<Node>& nodes,const std::vector<Triangle>& tris,const std::vector<GpuRay>& rays,Params counts){
  require(!rays.empty()&&rays.size()<=65535u*64,"ray dispatch limit");
  auto nb=upload(nodes),tb=upload(tris),rb=upload(rays),cb=upload(&counts,sizeof(counts),256);
  auto bytes=rays.size()*sizeof(Hit);
  auto ob=buffer(bytes,D3D12_HEAP_TYPE_DEFAULT,D3D12_RESOURCE_STATE_UNORDERED_ACCESS,D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS);
  auto readback=buffer(bytes,D3D12_HEAP_TYPE_READBACK,D3D12_RESOURCE_STATE_COPY_DEST);
  D3D12_DESCRIPTOR_HEAP_DESC hd{};hd.Type=D3D12_DESCRIPTOR_HEAP_TYPE_CBV_SRV_UAV;hd.NumDescriptors=4;hd.Flags=D3D12_DESCRIPTOR_HEAP_FLAG_SHADER_VISIBLE;
  ComPtr<ID3D12DescriptorHeap> heap;check(device->CreateDescriptorHeap(&hd,IID_PPV_ARGS(&heap)),"CreateDescriptorHeap");
  auto cpu=heap->GetCPUDescriptorHandleForHeapStart();auto inc=device->GetDescriptorHandleIncrementSize(hd.Type);
  auto srv=[&](ID3D12Resource* res,UINT count,UINT stride){
   D3D12_SHADER_RESOURCE_VIEW_DESC v{};v.Format=DXGI_FORMAT_UNKNOWN;v.ViewDimension=D3D12_SRV_DIMENSION_BUFFER;v.Shader4ComponentMapping=D3D12_DEFAULT_SHADER_4_COMPONENT_MAPPING;
   v.Buffer.NumElements=count;v.Buffer.StructureByteStride=stride;device->CreateShaderResourceView(res,&v,cpu);cpu.ptr+=inc;
  };
  srv(nb.Get(),static_cast<UINT>(nodes.size()),sizeof(Node));srv(tb.Get(),static_cast<UINT>(tris.size()),sizeof(Triangle));srv(rb.Get(),static_cast<UINT>(rays.size()),sizeof(GpuRay));
  D3D12_UNORDERED_ACCESS_VIEW_DESC uv{};uv.Format=DXGI_FORMAT_UNKNOWN;uv.ViewDimension=D3D12_UAV_DIMENSION_BUFFER;uv.Buffer.NumElements=static_cast<UINT>(rays.size());uv.Buffer.StructureByteStride=sizeof(Hit);
  device->CreateUnorderedAccessView(ob.Get(),nullptr,&uv,cpu);
  ComPtr<ID3D12CommandAllocator> allocator;ComPtr<ID3D12GraphicsCommandList> cl;
  check(device->CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_COMPUTE,IID_PPV_ARGS(&allocator)),"CreateCommandAllocator");
  check(device->CreateCommandList(0,D3D12_COMMAND_LIST_TYPE_COMPUTE,allocator.Get(),pso.Get(),IID_PPV_ARGS(&cl)),"CreateCommandList");
  ID3D12DescriptorHeap* heaps[]={heap.Get()};cl->SetDescriptorHeaps(1,heaps);cl->SetComputeRootSignature(root.Get());
  cl->SetComputeRootDescriptorTable(0,heap->GetGPUDescriptorHandleForHeapStart());cl->SetComputeRootConstantBufferView(1,cb->GetGPUVirtualAddress());
  cl->Dispatch(static_cast<UINT>((rays.size()+63)/64),1,1);
  D3D12_RESOURCE_BARRIER b{};b.Type=D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;b.Transition.pResource=ob.Get();b.Transition.Subresource=D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES;b.Transition.StateBefore=D3D12_RESOURCE_STATE_UNORDERED_ACCESS;b.Transition.StateAfter=D3D12_RESOURCE_STATE_COPY_SOURCE;
  cl->ResourceBarrier(1,&b);cl->CopyBufferRegion(readback.Get(),0,ob.Get(),0,bytes);
  check(cl->Close(),"Close command list");
  ComPtr<ID3D12Fence> fence;check(device->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&fence)),"CreateFence");Event ev;
  ID3D12CommandList* lists[]={cl.Get()};queue->ExecuteCommandLists(1,lists);check(queue->Signal(fence.Get(),1),"Signal");
  check(fence->SetEventOnCompletion(1,ev.h),"SetEventOnCompletion");
  auto wait=WaitForSingleObject(ev.h,60000);
  // Do not reuse resources after a timeout; fail the fixture process instead.
  if(wait!=WAIT_OBJECT_0){std::cerr<<"WARP fence wait failed/timeout\n";ExitProcess(2);}
  check(device->GetDeviceRemovedReason(),"GetDeviceRemovedReason");require(fence->GetCompletedValue()>=1,"fence incomplete");
  std::vector<Hit> hits(rays.size());void* ptr=nullptr;D3D12_RANGE readable{0,bytes};check(readback->Map(0,&readable,&ptr),"Map readback");
  std::memcpy(hits.data(),ptr,bytes);D3D12_RANGE notWritten{0,0};readback->Unmap(0,&notWritten);return hits;
 }
};
GpuRay gpu(Ray r,bool any=false,uint32_t skip=MISS){return {r.o,r.tmin,r.d,r.tmax,skip,static_cast<uint32_t>(any),0,0};}
Ray cpu(GpuRay r){return {r.o,r.d,r.tmin,r.tmax};}
void compare(Hit a,Hit e,const char* label){
 if(a.id!=e.id||!std::isfinite(a.t)||std::abs(a.t-e.t)>1e-4f){
  std::ostringstream s;s<<label<<" GPU id/t="<<a.id<<"/"<<a.t<<" expected "<<e.id<<"/"<<e.t;throw std::runtime_error(s.str());
 }
}
Hit exhaustive(const std::vector<Triangle>& ts,Ray r,uint32_t skip){
 if(!valid(r))return {0,INVALID};
 Hit h{r.tmax,MISS};for(auto t:ts){float f;if(t.id!=skip&&tri_hit(t,r,h.t,f)&&(h.id==MISS||f<h.t||(f==h.t&&t.id<h.id)))h={f,t.id};}return h;
}
int main(int argc,char** argv){
 try{
  require(argc==2||argc==3,"usage: software_bvh_warp.exe software-bvh.dxil [adapter-name substring]");
  std::wstring requested;
  if(argc==3){
   int n=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,argv[2],-1,nullptr,0);
   require(n>1,"adapter name required");requested.resize(static_cast<size_t>(n));
   require(MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,argv[2],-1,requested.data(),n)==n,"adapter name conversion");
  }
  Warp warp(read_shader(argv[1]),argc==3?requested.c_str():nullptr);
  auto tri=[](float z,uint32_t id){return Triangle{{0,0,z},id,{1,0,z},0,{0,1,z},0};};
  // Force internal nodes, tie-break closest, self-hit, skip and bounded interval.
  std::vector<Triangle> scene{tri(1,9),tri(2,5),tri(1,3),tri(4,6),tri(5,7),tri(6,8),{{0,0,8},10,{0,0,8},0,{0,0,8},0}};
  BVH tree(scene);Ray hit{{.25f,.25f,0},{0,0,1},.001f,10};
  std::vector<GpuRay> analytic{gpu(hit),gpu(hit,true),gpu(hit,false,3),gpu({{.25f,.25f,1},{0,0,1},.001f,10}),gpu({{2,2,0},{0,0,1},0,10}),gpu({{.25f,.25f,0},{0,0,1},0,.9f}),gpu({{0,0,0},{0,0,0},0,10}),gpu({{.25f,.25f,0},{0,0,1},1,1}),gpu({{0,0,0},{1,0,0},2,1})};
  auto count=[](const BVH& b,const std::vector<GpuRay>& r){return Params{static_cast<uint32_t>(b.nodes.size()),static_cast<uint32_t>(b.triangles.size()),static_cast<uint32_t>(r.size()),0};};
  auto out=warp.run(tree.nodes,tree.triangles,analytic,count(tree,analytic));
  compare(out[0],{1,3},"closest/tie");require(out[1].id!=MISS&&out[1].id!=INVALID,"any-hit");compare(out[2],{1,9},"exclude");compare(out[3],{1,5},"self-hit lower bound");compare(out[4],{10,MISS},"box miss");compare(out[5],{.9f,MISS},"ray bound");compare(out[6],{0,INVALID},"zero ray");compare(out[7],{1,3},"inclusive interval");compare(out[8],{0,INVALID},"inverted interval");
  size_t checks=analytic.size();
  // 1024 closest + any rays over a seeded synthetic scene, CPU refit then repeat.
  std::mt19937 gen(20261225);std::uniform_real_distribution<float> pos(-5,5),unit(0,1);
  scene.clear();for(uint32_t i=0;i<128;i++){float x=pos(gen),y=pos(gen),z=pos(gen),w=.4f+unit(gen)*2;scene.push_back({{x,y,z},i,{x+w,y,z+.1f},0,{x,y+w,z-.1f},0});}
  BVH randomTree(scene);std::vector<GpuRay> randomRays;
  for(int i=0;i<1024;i++){Ray r{{pos(gen),pos(gen),-10},{pos(gen)*.01f,pos(gen)*.01f,1},.0001f,20};randomRays.push_back(gpu(r));randomRays.push_back(gpu(r,true));}
  auto test_scene=[&]{
   auto hits=warp.run(randomTree.nodes,randomTree.triangles,randomRays,count(randomTree,randomRays));
   for(size_t i=0;i<hits.size();i++){
    auto r=randomRays[i];auto expected=exhaustive(scene,cpu(r),r.skip);
    if(!r.any){compare(hits[i],expected,"random closest vs brute");compare(randomTree.trace(cpu(r)),expected,"CPU tree vs brute");}
    else {require(hits[i].id!=INVALID&&(hits[i].id==MISS)==(expected.id==MISS),"random occlusion vs brute");if(hits[i].id!=MISS){require(hits[i].id<scene.size(),"any hit ID bounds");float t;require(tri_hit(scene[hits[i].id],cpu(r),r.tmax,t)&&std::abs(t-hits[i].t)<1e-4f,"any-hit actual triangle");}}
    checks++;
   }
  };
  test_scene();for(auto& t:scene){float delta=pos(gen)*.1f;t.a.z+=delta;t.b.z+=delta;t.c.z+=delta;}randomTree.refit(scene);test_scene();
  // Explicit malformed metadata, bounds checks, and valid empty hierarchy.
  auto one=std::vector<GpuRay>{gpu(hit)};
  auto malformed=tree.nodes;malformed[0].escape=0;
  compare(warp.run(malformed,tree.triangles,one,count(tree,one))[0],{0,INVALID},"nonprogressing escape");checks++;
  malformed=tree.nodes;malformed[0].payload=LEAF|INDEX_MASK;
  compare(warp.run(malformed,tree.triangles,one,count(tree,one))[0],{0,INVALID},"leaf index out of bounds");checks++;
  auto oversized=count(tree,one);oversized.nodes++;
  compare(warp.run(tree.nodes,tree.triangles,one,oversized)[0],{0,INVALID},"descriptor count exceeded");checks++;
  auto empty=count(tree,one);empty.nodes=0;empty.tris=0;
  compare(warp.run(tree.nodes,tree.triangles,one,empty)[0],{10,MISS},"empty valid BVH");checks++;
  std::cout<<"WARP software BVH E2E PASS: "<<checks<<" GPU results, analytic + random closest/occlusion + refit + invalid metadata; SM6.0 compute only.\n";
  return 0;
 }catch(const std::exception& e){std::cerr<<"WARP BVH FAIL: "<<e.what()<<"\n";return 1;}
}
