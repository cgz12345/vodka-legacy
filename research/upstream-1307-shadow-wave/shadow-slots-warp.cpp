// The compute fixture executes the extracted helper from both patched source variants.
// Readback is compared with the original atomic and an independent CPU slot calculation.
// This does not exercise the complete title shader or establish GPU frame-time gains.
#define NOMINMAX
#include <windows.h>
#include <d3d12.h>
#include <d3d12sdklayers.h>
#include <d3dcompiler.h>
#include <dxgi1_4.h>
#include <wrl/client.h>
#include <cstdio>
#include <cstdint>
#include <fstream>
#include <iterator>
#include <stdexcept>
#include <vector>
using Microsoft::WRL::ComPtr;
static void ck(HRESULT hr,const char* s){if(FAILED(hr)){std::fprintf(stderr,"%s: %08lx\n",s,(unsigned long)hr);throw std::runtime_error(s);}}
static ComPtr<ID3D12Resource> buf(ID3D12Device* d,UINT64 bytes,bool readback){
 D3D12_HEAP_PROPERTIES h{};h.Type=readback?D3D12_HEAP_TYPE_READBACK:D3D12_HEAP_TYPE_DEFAULT;h.CreationNodeMask=h.VisibleNodeMask=1;
 D3D12_RESOURCE_DESC desc{};desc.Dimension=D3D12_RESOURCE_DIMENSION_BUFFER;desc.Width=bytes;desc.Height=desc.DepthOrArraySize=desc.MipLevels=1;desc.SampleDesc.Count=1;desc.Layout=D3D12_TEXTURE_LAYOUT_ROW_MAJOR;
 if(!readback)desc.Flags=D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS;
 ComPtr<ID3D12Resource> r;ck(d->CreateCommittedResource(&h,D3D12_HEAP_FLAG_NONE,&desc,readback?D3D12_RESOURCE_STATE_COPY_DEST:D3D12_RESOURCE_STATE_UNORDERED_ACCESS,nullptr,IID_PPV_ARGS(&r)),"buffer");return r;
}
int main(int argc,char**argv){try{
 if(argc!=2)throw std::runtime_error("expected DXIL fixture");
 std::ifstream f(argv[1],std::ios::binary);if(!f)throw std::runtime_error("fixture input");
 std::vector<char> code((std::istreambuf_iterator<char>(f)),std::istreambuf_iterator<char>());if(code.empty())throw std::runtime_error("empty DXIL");
 ComPtr<ID3D12Debug> debug;if(SUCCEEDED(D3D12GetDebugInterface(IID_PPV_ARGS(&debug))))debug->EnableDebugLayer();
 ComPtr<IDXGIFactory4> factory;ck(CreateDXGIFactory2(0,IID_PPV_ARGS(&factory)),"factory");ComPtr<IDXGIAdapter> warp;ck(factory->EnumWarpAdapter(IID_PPV_ARGS(&warp)),"WARP");
 ComPtr<ID3D12Device> dev;ck(D3D12CreateDevice(warp.Get(),D3D_FEATURE_LEVEL_11_0,IID_PPV_ARGS(&dev)),"device");
 D3D12_FEATURE_DATA_D3D12_OPTIONS1 caps{};ck(dev->CheckFeatureSupport(D3D12_FEATURE_D3D12_OPTIONS1,&caps,sizeof(caps)),"wave caps");if(!caps.WaveOps)throw std::runtime_error("WARP lacks wave operations; no result");
 ComPtr<ID3D12InfoQueue> info;if(debug)ck(dev.As(&info),"info queue");
 D3D12_ROOT_PARAMETER param{};param.ParameterType=D3D12_ROOT_PARAMETER_TYPE_UAV;param.ShaderVisibility=D3D12_SHADER_VISIBILITY_ALL;
 D3D12_ROOT_SIGNATURE_DESC desc{};desc.NumParameters=1;desc.pParameters=&param;
 ComPtr<ID3DBlob> sig,err;ck(D3D12SerializeRootSignature(&desc,D3D_ROOT_SIGNATURE_VERSION_1,&sig,&err),"serialize");
 ComPtr<ID3D12RootSignature> root;ck(dev->CreateRootSignature(0,sig->GetBufferPointer(),sig->GetBufferSize(),IID_PPV_ARGS(&root)),"root");
 D3D12_COMPUTE_PIPELINE_STATE_DESC ps{};ps.pRootSignature=root.Get();ps.CS={code.data(),code.size()};
 ComPtr<ID3D12PipelineState> pso;ck(dev->CreateComputePipelineState(&ps,IID_PPV_ARGS(&pso)),"PSO");
 constexpr uint32_t cases=16, lanes=256;constexpr UINT64 bytes=cases*lanes*sizeof(uint32_t)*4;
 auto out=buf(dev.Get(),bytes,false),rb=buf(dev.Get(),bytes,true);
 D3D12_COMMAND_QUEUE_DESC qd{};qd.Type=D3D12_COMMAND_LIST_TYPE_DIRECT;ComPtr<ID3D12CommandQueue> q;ck(dev->CreateCommandQueue(&qd,IID_PPV_ARGS(&q)),"queue");
 ComPtr<ID3D12CommandAllocator> a;ck(dev->CreateCommandAllocator(qd.Type,IID_PPV_ARGS(&a)),"alloc");ComPtr<ID3D12GraphicsCommandList> l;ck(dev->CreateCommandList(0,qd.Type,a.Get(),pso.Get(),IID_PPV_ARGS(&l)),"list");
 l->SetComputeRootSignature(root.Get());l->SetComputeRootUnorderedAccessView(0,out->GetGPUVirtualAddress());l->Dispatch(cases,1,1);
 D3D12_RESOURCE_BARRIER b{};b.Type=D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;b.Transition={out.Get(),D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES,D3D12_RESOURCE_STATE_UNORDERED_ACCESS,D3D12_RESOURCE_STATE_COPY_SOURCE};l->ResourceBarrier(1,&b);l->CopyBufferRegion(rb.Get(),0,out.Get(),0,bytes);
 ck(l->Close(),"close");ID3D12CommandList* lists[]={l.Get()};q->ExecuteCommandLists(1,lists);
 ComPtr<ID3D12Fence> fence;ck(dev->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&fence)),"fence");ck(q->Signal(fence.Get(),1),"signal");HANDLE ev=CreateEvent(nullptr,FALSE,FALSE,nullptr);if(!ev)throw std::runtime_error("event");ck(fence->SetEventOnCompletion(1,ev),"event fence");DWORD done=WaitForSingleObject(ev,30000);CloseHandle(ev);if(done!=WAIT_OBJECT_0)throw std::runtime_error("GPU timeout");ck(dev->GetDeviceRemovedReason(),"device removed");
 void* raw=nullptr;D3D12_RANGE range{0,bytes};ck(rb->Map(0,&range,&raw),"map");auto v=static_cast<const uint32_t*>(raw);uint32_t wave=v[3], positives=0, negatives=0;
 for(uint32_t c=0;c<cases;c++){uint32_t expected[8]{};
  for(uint32_t i=0;i<lanes;i++){uint32_t slot=(i>>6)+(((i+c)&1)*4);bool enabled=c==0||c==1||(i+c)%5!=0;bool ask=c==1||(c>=2&&(i*17+c*13)%(c+3)==0);if(enabled&&ask)expected[slot]=1;}
  for(uint32_t i=0;i<lanes;i++){uint32_t slot=(i>>6)+(((i+c)&1)*4);auto p=v+(c*lanes+i)*4;if(p[0]!=expected[slot]||p[1]!=expected[slot]||p[2]!=slot||p[3]!=wave||wave<caps.WaveLaneCountMin||wave>caps.WaveLaneCountMax)throw std::runtime_error("slot readback mismatch");if(expected[slot])positives++;else negatives++;}
 }
 D3D12_RANGE none{0,0};rb->Unmap(0,&none);if(!positives||!negatives)throw std::runtime_error("missing positive/negative control");
 if(info){for(UINT64 i=0;i<info->GetNumStoredMessages();i++){SIZE_T len=0;ck(info->GetMessage(i,nullptr,&len),"message size");std::vector<char> storage(len);auto m=reinterpret_cast<D3D12_MESSAGE*>(storage.data());ck(info->GetMessage(i,m,&len),"message");if(m->Severity==D3D12_MESSAGE_SEVERITY_CORRUPTION||m->Severity==D3D12_MESSAGE_SEVERITY_ERROR){std::fprintf(stderr,"%s\n",m->pDescription);throw std::runtime_error("D3D12 validation error");}}}
 std::printf("WARP exact shadow slot reduction: %u lane-results, %u positive %u negative, observed wave width %u, debug layer %s\n",cases*lanes,positives,negatives,wave,info?"enabled":"unavailable");return 0;
 }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
