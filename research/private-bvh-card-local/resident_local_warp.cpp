// SPDX-License-Identifier: GPL-3.0-or-later
// Exact production freeze, GPU join and native SSGI shaders through D3D12 WARP.
#include "../nonrt-lighting/software-bvh/native-instance/native_instance_cases.hpp"
#define main old_native_query_main
#include "../nonrt-lighting/software-bvh/runtime-native-query/runtime_native_warp.cpp"
#undef main
using native_instance::TitleInstance;
struct BlasKey{uint32_t loKey,hiKey,baseWord,wordCount;float lo[3];uint32_t root;float hi[3];uint32_t reserved;};
static_assert(sizeof(BlasKey)==48);
struct Pipeline{
 ComPtr<ID3D12RootSignature> root;ComPtr<ID3D12PipelineState> pso;
 Pipeline(ID3D12Device* d,const char* path){
  auto code=compile_runtime(path);
  check(d->CreateRootSignature(0,code.data(),code.size(),IID_PPV_ARGS(&root)),"resident root signature");
  D3D12_COMPUTE_PIPELINE_STATE_DESC cp{};cp.pRootSignature=root.Get();cp.CS={code.data(),code.size()};
  check(d->CreateComputePipelineState(&cp,IID_PPV_ARGS(&pso)),"resident PSO");
 }
};
void transition(ID3D12GraphicsCommandList* l,ID3D12Resource* r,D3D12_RESOURCE_STATES from,D3D12_RESOURCE_STATES to){
 D3D12_RESOURCE_BARRIER b{};b.Type=D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;
 b.Transition={r,D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES,from,to};l->ResourceBarrier(1,&b);
}
void uav(ID3D12GraphicsCommandList* l,ID3D12Resource* r){
 D3D12_RESOURCE_BARRIER b{};b.Type=D3D12_RESOURCE_BARRIER_TYPE_UAV;b.UAV.pResource=r;l->ResourceBarrier(1,&b);
}
template<class T> std::vector<T> read(ID3D12Resource* r,size_t count){
 std::vector<T> out(count);D3D12_RANGE range{0,count*sizeof(T)};void* ptr=nullptr;
 check(r->Map(0,&range,&ptr),"Map resident fixture");std::memcpy(out.data(),ptr,range.End);
 D3D12_RANGE none{0,0};r->Unmap(0,&none);return out;
}
struct Result{std::vector<Float4> result;std::vector<Instance> joined;std::vector<Float4> repeated;};
Result run(Warp& w,Pipeline& freeze,Pipeline& join,const native_instance::Scene& geom,
 const std::vector<BlasKey>& keys,const std::vector<TitleInstance>& title,const std::vector<TitleInstance>& replay,
 const std::vector<Float4>& p,uint32_t f,uint32_t h,bool corruptHeader=false,bool denySource=false,bool denyScene=false){
 uint32_t n=uint32_t(title.size()),nodes=uint32_t(geom.native.data.size()/4);
 require(n>0&&n<=4096&&replay.size()==n&&keys.size()>0,"resident test dimensions");
 auto a=w.upload(title),b=w.upload(replay),tableUp=w.upload(keys),wordsUp=w.upload(geom.native.data),pointsUp=w.upload(p);
 auto table=w.buffer(keys.size()*sizeof(BlasKey),D3D12_HEAP_TYPE_DEFAULT,D3D12_RESOURCE_STATE_COMMON);
 auto words=w.buffer(geom.native.data.size(),D3D12_HEAP_TYPE_DEFAULT,D3D12_RESOURCE_STATE_COMMON);
 const auto titleBytes=uint64_t(n)*64;
 uint32_t sourceWord=denySource?0:1,sceneWord=denyScene?0:1;
 auto sourceAuth=w.upload(&sourceWord,4),sceneAuth=w.upload(&sceneWord,4);
 auto gpu=w.buffer(titleBytes,D3D12_HEAP_TYPE_DEFAULT,D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS);
 auto frozen=w.buffer(titleBytes+16,D3D12_HEAP_TYPE_DEFAULT,D3D12_RESOURCE_STATE_UNORDERED_ACCESS,D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS);
 auto instances=w.buffer(128*96,D3D12_HEAP_TYPE_DEFAULT,D3D12_RESOURCE_STATE_UNORDERED_ACCESS,D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS);
 auto ob=w.buffer(p.size()*16,D3D12_HEAP_TYPE_DEFAULT,D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS);
 auto ir=w.buffer(128*96,D3D12_HEAP_TYPE_READBACK,D3D12_RESOURCE_STATE_COPY_DEST);
 auto rb=w.buffer(p.size()*16,D3D12_HEAP_TYPE_READBACK,D3D12_RESOURCE_STATE_COPY_DEST);
 auto repeated=w.buffer(p.size()*16,D3D12_HEAP_TYPE_READBACK,D3D12_RESOURCE_STATE_COPY_DEST);
 ComPtr<ID3D12CommandAllocator> alloc;ComPtr<ID3D12GraphicsCommandList> cl;
 check(w.device->CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_COMPUTE,IID_PPV_ARGS(&alloc)),"resident allocator");
 check(w.device->CreateCommandList(0,D3D12_COMMAND_LIST_TYPE_COMPUTE,alloc.Get(),freeze.pso.Get(),IID_PPV_ARGS(&cl)),"resident list");
 transition(cl.Get(),table.Get(),D3D12_RESOURCE_STATE_COMMON,D3D12_RESOURCE_STATE_COPY_DEST);
 transition(cl.Get(),words.Get(),D3D12_RESOURCE_STATE_COMMON,D3D12_RESOURCE_STATE_COPY_DEST);
 cl->CopyBufferRegion(table.Get(),0,tableUp.Get(),0,keys.size()*sizeof(BlasKey));
 cl->CopyBufferRegion(words.Get(),0,wordsUp.Get(),0,geom.native.data.size());
 transition(cl.Get(),table.Get(),D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_STATE_COMMON);
 transition(cl.Get(),words.Get(),D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_STATE_COMMON);
 cl->CopyBufferRegion(gpu.Get(),0,a.Get(),0,titleBytes);
 transition(cl.Get(),gpu.Get(),D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE);
 auto freezeNow=[&](){
  cl->SetComputeRootSignature(freeze.root.Get());cl->SetPipelineState(freeze.pso.Get());
  cl->SetComputeRoot32BitConstants(0,1,&n,0);cl->SetComputeRootShaderResourceView(1,gpu->GetGPUVirtualAddress());
  cl->SetComputeRootShaderResourceView(2,sourceAuth->GetGPUVirtualAddress());
  cl->SetComputeRootUnorderedAccessView(3,frozen->GetGPUVirtualAddress());cl->Dispatch(1,1,1);uav(cl.Get(),frozen.Get());
 };
 freezeNow();
 // Explicitly different live source contents, same immutable output. An
 // unguarded replay would produce different ray intersections.
 transition(cl.Get(),gpu.Get(),D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE,D3D12_RESOURCE_STATE_COPY_DEST);
 cl->CopyBufferRegion(gpu.Get(),0,b.Get(),0,titleBytes);
 transition(cl.Get(),gpu.Get(),D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE);
 freezeNow();
 cl->CopyBufferRegion(ob.Get(),0,pointsUp.Get(),0,p.size()*16);
 transition(cl.Get(),ob.Get(),D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
 uint32_t params[3]={corruptHeader?n-1:n,uint32_t(keys.size()),nodes};
 auto queryNow=[&](){
  transition(cl.Get(),table.Get(),D3D12_RESOURCE_STATE_COMMON,D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE);
  transition(cl.Get(),words.Get(),D3D12_RESOURCE_STATE_COMMON,D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE);
  cl->SetComputeRootSignature(join.root.Get());cl->SetPipelineState(join.pso.Get());
  cl->SetComputeRoot32BitConstants(0,3,params,0);cl->SetComputeRootShaderResourceView(1,table->GetGPUVirtualAddress());
  cl->SetComputeRootShaderResourceView(2,sceneAuth->GetGPUVirtualAddress());
  cl->SetComputeRootUnorderedAccessView(3,frozen->GetGPUVirtualAddress());
  cl->SetComputeRootUnorderedAccessView(4,instances->GetGPUVirtualAddress());cl->Dispatch(1,1,1);
  uav(cl.Get(),frozen.Get());
  transition(cl.Get(),instances.Get(),D3D12_RESOURCE_STATE_UNORDERED_ACCESS,D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE);
  Params query{nodes,256,PROBES,128,0,32,f,h};
  cl->SetComputeRootSignature(w.root.Get());cl->SetPipelineState(w.pso.Get());
  cl->SetComputeRoot32BitConstants(0,8,&query,0);cl->SetComputeRootShaderResourceView(1,words->GetGPUVirtualAddress());
  cl->SetComputeRootShaderResourceView(2,instances->GetGPUVirtualAddress());cl->SetComputeRootUnorderedAccessView(3,ob->GetGPUVirtualAddress());
  cl->Dispatch(57,1,1);
  transition(cl.Get(),table.Get(),D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE,D3D12_RESOURCE_STATE_COMMON);
  transition(cl.Get(),words.Get(),D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE,D3D12_RESOURCE_STATE_COMMON);
 };
 queryNow();
 transition(cl.Get(),instances.Get(),D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE,D3D12_RESOURCE_STATE_COPY_SOURCE);
 transition(cl.Get(),ob.Get(),D3D12_RESOURCE_STATE_UNORDERED_ACCESS,D3D12_RESOURCE_STATE_COPY_SOURCE);
 cl->CopyBufferRegion(ir.Get(),0,instances.Get(),0,128*96);
 cl->CopyBufferRegion(rb.Get(),0,ob.Get(),0,p.size()*16);
 // Re-execute the same join/query, without refreshing captured title data.
 // The GPU one-shot consume flag must force UNKNOWN even after a real hit.
 transition(cl.Get(),instances.Get(),D3D12_RESOURCE_STATE_COPY_SOURCE,D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
 transition(cl.Get(),ob.Get(),D3D12_RESOURCE_STATE_COPY_SOURCE,D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
 queryNow();
 transition(cl.Get(),ob.Get(),D3D12_RESOURCE_STATE_UNORDERED_ACCESS,D3D12_RESOURCE_STATE_COPY_SOURCE);
 cl->CopyBufferRegion(repeated.Get(),0,ob.Get(),0,p.size()*16);
 check(cl->Close(),"resident close");
 ComPtr<ID3D12Fence> fence;check(w.device->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&fence)),"resident fence");
 Event ev;ID3D12CommandList* lists[]{cl.Get()};w.queue->ExecuteCommandLists(1,lists);check(w.queue->Signal(fence.Get(),1),"resident signal");
 check(fence->SetEventOnCompletion(1,ev.h),"resident event");require(WaitForSingleObject(ev.h,60000)==WAIT_OBJECT_0,"resident GPU timeout");
 check(w.device->GetDeviceRemovedReason(),"resident device status");
 return {read<Float4>(rb.Get(),p.size()),read<Instance>(ir.Get(),128),read<Float4>(repeated.Get(),p.size())};
}
TitleInstance title(uint64_t key,float x=0,float z=0,uint32_t mask=0xda,uint32_t flags=0,float zz=1){
 return {{1,0,0,x,0,1,0,0,0,0,zz,z},mask<<24,flags<<24,key};
}
int main(int argc,char** argv){
 try{
  require(argc==5,"usage: resident_warp query.hlsl freeze.hlsl join.hlsl private-fixture.bin");
  Warp warp(compile_runtime(argv[1]));Pipeline freeze(warp.device.Get(),argv[2]),join(warp.device.Get(),argv[3]);
  auto geom=private_fixture(argv[4]);const auto& g=geom.instances.front();
  BlasKey key{0x1000,2,0,g.wordCount,{g.lo.x,g.lo.y,g.lo.z},g.root,{g.hi.x,g.hi.y,g.hi.z},0};
  auto other=key;other.hiKey=1; // same low word, different live key
  std::vector<BlasKey> keys{other,key};
  uint64_t addr=(2ull<<32)|0x1000ull;
  constexpr uint32_t lo=24,hi=123;
  auto p=points();std::vector<float> expected(PROBES,0);
  for(uint32_t i=0;i<PROBES;i++){
   Float4 o{.25f,.25f,0,1};uint32_t tag=lo;float hit=1;
   switch((i/4)%5){case 0:break;case 1:o.x=2.25f;hit=3;break;case 2:o.x=-1.75f;hit=2;break;
   case 3:o.x=4.25f;hit=0;break;case 4:tag=lo-4;hit=0;break;}
   request(p,i,o,{0,0,1,5},tag,hi);if((i&3)==0)expected[i]=hit;
  }
  std::vector<TitleInstance> input(4096);
  input[0]=title(addr,0,0,1); // excluded mask
  input[1]=title(addr,0,0,0xda,8); // forced nonopaque
  input[2]=title((3ull<<32)|0x1000ull); // missing exact key
  input[3]=title(addr,0,0,0xda,0,0); // singular
  input[4]=title(addr+1); // misaligned
  input[5]=title(addr);input[5].rows[0]=std::numeric_limits<float>::quiet_NaN();
  input[4095]=title(addr); // ensure last lane can contribute
  auto replay=input;replay[4095]=title(addr,0,100);
  auto result=run(warp,freeze,join,geom,keys,input,replay,p,lo,hi);
  require(result.joined[0].flags==7&&result.joined[0].mask==0xda&&result.joined[0].inv[11]==0,"exact valid live transform");
  for(size_t i=1;i<result.joined.size();i++)require(result.joined[i].mask==0,"invalid source became candidate");
  require(compare_all(p,result.result,expected,lo,hi)==540,"resident GPU exact hit count");
  require(compare_all(p,result.repeated,std::vector<float>(PROBES,0),lo,hi)==0,"repeated query reused old instance snapshot");
  auto sourceDenied=run(warp,freeze,join,geom,keys,input,replay,p,lo,hi,false,true,false);
  auto sceneDenied=run(warp,freeze,join,geom,keys,input,replay,p,lo,hi,false,false,true);
  require(compare_all(p,sourceDenied.result,std::vector<float>(PROBES,0),lo,hi)==0,"denied source token used");
  require(compare_all(p,sceneDenied.result,std::vector<float>(PROBES,0),lo,hi)==0,"denied scene token used");
  // Header mismatch must overwrite every output with an inert slot.
  auto refused=run(warp,freeze,join,geom,keys,input,replay,p,lo,hi,true);
  require(compare_all(p,refused.result,std::vector<float>(PROBES,0),lo,hi)==0,"header mismatch produced hits");
  for(auto& i:refused.joined)require(i.mask==0,"header mismatch kept an instance");
  // Deterministic first-128 selection across lane boundaries, with
  // independently distinguishable transforms and exact cap.
  input.assign(4096,{});
  for(uint32_t i=0;i<160;i++)input[30+i]=title(addr,float(i)*16);
  replay=input;replay[30]=title(addr,0,100);
  auto capped=run(warp,freeze,join,geom,keys,input,replay,p,lo,hi);
  for(uint32_t i=0;i<128;i++)require(capped.joined[i].mask==0xda&&capped.joined[i].id==i&&std::abs(capped.joined[i].inv[3]+float(i)*16)<1e-4,"deterministic join prefix");
  require(compare_all(p,capped.result,expected,lo,hi)==540,"capped join hit count");
  // Actual nonuniform affine inverse on valid geometry, no false hits from
  // missing world coverage. Only the z=1 local plane at distance 2 is visible.
  input.assign(1,title(addr,0,0,0xda,0,2));
  replay=input;replay[0]=title(addr,0,100);
  auto scaled=points();std::vector<float> scaledExpected(PROBES,0);
  for(uint32_t i=0;i<PROBES;i++){request(scaled,i,{.25f,.25f,0,1},{0,0,1,5},lo,hi);if((i&3)==0)scaledExpected[i]=2;}
  auto affine=run(warp,freeze,join,geom,keys,input,replay,scaled,lo,hi);
  require(std::abs(affine.joined[0].inv[10]-.5f)<1e-5&&compare_all(scaled,affine.result,scaledExpected,lo,hi)==900,"resident affine transform");
  std::cout<<"Production card-local BVH nodes + GPU-resident TLAS SSGI WARP PASS: 1980 known hits; stale/invalid/unknown rejected. No game scene claim.\n";
  return 0;
 }catch(const std::exception& e){std::cerr<<"GPU resident WARP FAIL: "<<e.what()<<"\n";return 1;}
}
