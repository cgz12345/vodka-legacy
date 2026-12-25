// SPDX-License-Identifier: GPL-3.0-or-later
// Windows SDK / D3D12 WARP end-to-end test for software_bvh.hlsl.
#define NOMINMAX
#include <windows.h>
#include <d3d12.h>
#include <dxgi1_6.h>
#include <wrl/client.h>
#include <cstddef>
#include <cstring>
#include <fstream>
#include <iostream>
#include <random>
#include <sstream>
#include <string>
#include "../software_bvh.hpp"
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
 explicit Warp(const std::vector<char>& shader){
  ComPtr<IDXGIFactory4> factory;ComPtr<IDXGIAdapter> adapter;
  check(CreateDXGIFactory1(IID_PPV_ARGS(&factory)),"CreateDXGIFactory1");
  check(factory->EnumWarpAdapter(IID_PPV_ARGS(&adapter)),"EnumWarpAdapter");
  check(D3D12CreateDevice(adapter.Get(),D3D_FEATURE_LEVEL_11_0,IID_PPV_ARGS(&device)),"WARP CreateDevice");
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
 template<class NodeT,class TriT> std::vector<Hit> run(const std::vector<NodeT>& nodes,const std::vector<TriT>& tris,const std::vector<GpuRay>& rays,Params counts){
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
  srv(nb.Get(),static_cast<UINT>(nodes.size()),sizeof(NodeT));srv(tb.Get(),static_cast<UINT>(tris.size()),sizeof(TriT));srv(rb.Get(),static_cast<UINT>(rays.size()),sizeof(GpuRay));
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

// Test native-format bytes with independently documented node pointer layout.
#define main native_node_cpu_fixture_main
#include "native_node_fixture.cpp"
#undef main
int main(int argc,char** argv){
 try{
  require(argc==2,"usage: native_node_warp.exe native_node_walk.dxil");
  Warp warp(read_shader(argv[1])); using namespace native_node;
  auto pointer=[](uint32_t at,uint32_t kind){require(!(at&63),"unaligned fixture");return (at>>3)|kind;};
  Bytes b{std::vector<uint8_t>(256)};
  auto set_tri=[&](size_t at,float z){
   float xyz[15]={0,0,z,1,0,z,0,1,z,1,1,z,2,1,z};
   for(int i=0;i<15;i++)b.setf(at+i*4,xyz[i]);
   b.set(at+60,0);
  };
  set_tri(128,1);set_tri(192,2);
  for(int i=0;i<4;i++)b.set(i*4,i==0?pointer(128,0):i==1?pointer(192,0):NONE);
  for(int k=0;k<2;k++){float bb[]={0,0,float(k+1),1,1,float(k+1)};for(int i=0;i<6;i++)b.setf(16+k*24+i*4,bb[i]);}
  Ray r{{.25f,.25f,0},{0,0,1},.001f,10};
  std::vector<GpuRay> rs{gpu(r),gpu(r,true),gpu({{2,2,0},{0,0,1},0,10}),gpu({{.25f,.25f,0},{0,0,1},1.1f,10}),gpu({{.25f,.25f,0},{0,0,1},0,.9f}),gpu({{0,0,0},{0,0,0},0,10})};
  size_t checks=0;
  auto run=[&](const Bytes& data,uint32_t root,const std::vector<GpuRay>& input,uint32_t visits=4096,uint32_t declared=0){
   std::vector<uint32_t> words;
   require(data.data.size()%4==0,"word fixture size");
   for(size_t k=0;k<data.data.size();k+=4)words.push_back(data.word(k));
   // t1 is an unused table member, keep fixture binding layout identical.
   std::vector<uint32_t> dummy{0};
   return warp.run(words,dummy,input,{declared?declared:static_cast<uint32_t>(words.size()),visits,static_cast<uint32_t>(input.size()),root});
  };
  auto test=[&](uint32_t root,const std::vector<GpuRay>& input,uint32_t visits=4096){
   auto hits=run(b,root,input,visits);
   for(size_t i=0;i<input.size();i++){
    auto c=input[i];
    auto e=trace(b,root,cpu(c),c.any!=0,visits);
    Hit expected{e.t,e.status==Status::Unknown?INVALID:e.status==Status::Miss?MISS:e.pointer};
    compare(hits[i],expected,"native raw node CPU/GPU");checks++;
   }
  };
  test(pointer(0,5),rs);
  auto h=run(b,pointer(0,5),{gpu(r)})[0];compare(h,{1,pointer(128,0)},"box32 closest expected");checks++;
  std::vector<GpuRay> edge{gpu({{.75f,.75f,0},{0,0,1},0,10})};
  test(pointer(128,1),edge);
  for(int k=0;k<2;k++){uint16_t bb[]={0,0,uint16_t(k?0x4000:0x3c00),0x3c00,0x3c00,uint16_t(k?0x4000:0x3c00)};for(int i=0;i<6;i++)b.set16(16+k*12+i*2,bb[i]);}
  test(pointer(0,4),rs);
  // Seeded rays on both layers; refit/moving native fixtures require new byte snapshot.
  std::mt19937 gen(20261225);std::uniform_real_distribution<float> pos(-.5f,1.5f);
  std::vector<GpuRay> many;for(int i=0;i<512;i++){Ray q{{pos(gen),pos(gen),0},{0,0,1},.001f,10};many.push_back(gpu(q));many.push_back(gpu(q,true));}
  test(pointer(0,4),many);
  test(pointer(256,0),{gpu(r)});test(pointer(192,5),{gpu(r)});test(pointer(128,6),{gpu(r)});test(pointer(128,7),{gpu(r)});
  b.set(0,pointer(0,4));test(pointer(0,4),{gpu(r)},32); // self cycle
  b.set(0,pointer(128,0));b.set16(16,0x7e00);test(pointer(0,4),{gpu(r)}); // NaN bound
  test(NONE,{gpu(r)});
  compare(run(b,pointer(0,4),{gpu(r)},4096,static_cast<uint32_t>(b.data.size()/4+1))[0],{0,INVALID},"descriptor size mismatch");checks++;
  compare(run(b,0xfffffffdu,{gpu(r)})[0],{0,INVALID},"overflowing pointer");checks++;
  std::cout<<"WARP native-format BLAS fixture PASS: "<<checks<<" GPU results; compressed/full boxes, bounds, cycle, malformed metadata; no TLAS or title data.\n";
  return 0;
 }catch(const std::exception& e){std::cerr<<"WARP native BVH FAIL: "<<e.what()<<"\n";return 1;}
}
