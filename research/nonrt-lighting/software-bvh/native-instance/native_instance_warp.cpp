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
#include "native_instance_cases.hpp"
using Microsoft::WRL::ComPtr;
using namespace swbvh;
using native_instance::GpuRay;
using native_instance::Params;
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
  require(sm.HighestShaderModel>=D3D_SHADER_MODEL_6_0,"Selected adapter lacks Shader Model 6.0");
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
  if(wait!=WAIT_OBJECT_0){std::cerr<<"Compute fence wait failed/timeout\n";ExitProcess(2);}
  check(device->GetDeviceRemovedReason(),"GetDeviceRemovedReason");require(fence->GetCompletedValue()>=1,"fence incomplete");
  std::vector<Hit> hits(rays.size());void* ptr=nullptr;D3D12_RANGE readable{0,bytes};check(readback->Map(0,&readable,&ptr),"Map readback");
  std::memcpy(hits.data(),ptr,bytes);D3D12_RANGE notWritten{0,0};readback->Unmap(0,&notWritten);return hits;
 }
};
int main(int argc,char** argv){
 try{
  require(argc==2||argc==3,"usage: native_instance_warp.exe native_instance_walk.dxil [V100]");
  std::wstring requested;
  if(argc==3){int n=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,argv[2],-1,nullptr,0);
   require(n>1,"adapter name required");requested.resize(static_cast<size_t>(n));
   require(MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,argv[2],-1,requested.data(),n)==n,"adapter name conversion");}
  Warp warp(read_shader(argv[1]),argc==3?requested.c_str():nullptr);
  size_t checks=0,unknowns=0;
  for(auto& f:native_instance::fixtures()){
   std::vector<uint32_t> words;
   for(size_t k=0;k<f.s.native.data.size();k+=4)words.push_back(f.s.native.word(k));
   auto hits=warp.run(words,f.s.instances,f.rays,f.params);
   for(size_t k=0;k<hits.size();k++){
    const auto h=hits[k],e=f.expected[k];
    if(h.id!=e.id||!std::isfinite(h.t)||std::abs(h.t-e.t)>1e-4f){
     std::ostringstream msg;msg<<"case "<<checks<<" GPU "<<h.id<<"/"<<h.t<<" expected "<<e.id<<"/"<<e.t;
     throw std::runtime_error(msg.str());
    }
    checks++;if(h.id==INVALID)unknowns++;
   }
  }
  std::cout<<"Native instance GPU synthetic PASS: "<<checks<<" results, "<<unknowns<<" unknown; affine world t, masks, bounded private BLAS ranges. No game geometry/TLAS node proof.\n";
  return 0;
 }catch(const std::exception& e){std::cerr<<"Native instance FAIL: "<<e.what()<<"\n";return 1;}
}
