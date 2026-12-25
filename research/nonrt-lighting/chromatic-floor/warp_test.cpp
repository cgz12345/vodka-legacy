// SPDX-License-Identifier: GPL-3.0-or-later
// WARP test of isolated shader arithmetic, no game data/measurements.
#define NOMINMAX
#include <windows.h>
#include <d3d12.h>
#include <dxgi1_6.h>
#include <wrl/client.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <limits>
#include <random>
#include <sstream>
#include <stdexcept>
#include <vector>

using Microsoft::WRL::ComPtr;
struct V4 {float x,y,z,w;};
struct Case {V4 base,floor,title,room,recent;};
struct Result {V4 filled,probe,merged,specular;};
struct Params {uint32_t count;float share,most;uint32_t reserved;};
static_assert(sizeof(V4)==16 && sizeof(Case)==80 && sizeof(Result)==64 && sizeof(Params)==16);
void require(bool x,const char* msg){if(!x)throw std::runtime_error(msg);}
void check(HRESULT hr,const char* msg){if(FAILED(hr)){std::ostringstream s;s<<msg<<" HRESULT 0x"<<std::hex<<static_cast<unsigned long>(hr);throw std::runtime_error(s.str());}}
struct Event {HANDLE h=CreateEventW(nullptr,FALSE,FALSE,nullptr);Event(){require(h!=nullptr,"event");}~Event(){CloseHandle(h);}};
std::vector<char> read(const char* path){
    std::ifstream f(path,std::ios::binary|std::ios::ate);require(bool(f),"DXIL missing");auto len=f.tellg();
    require(len>0&&len<32*1024*1024,"DXIL length");
    std::vector<char> b(static_cast<size_t>(len));f.seekg(0);f.read(b.data(),static_cast<std::streamsize>(b.size()));require(bool(f),"DXIL read");return b;
}
using RGB=std::array<double,3>;
bool finite(V4 a){return std::isfinite(a.x)&&std::isfinite(a.y)&&std::isfinite(a.z);}
RGB rgb(V4 v){return finite(v)?RGB{std::max(0.,double(v.x)),std::max(0.,double(v.y)),std::max(0.,double(v.z))}:RGB{0,0,0};}
double luma(RGB v){return .2126*v[0]+.7152*v[1]+.0722*v[2];}
RGB mul(RGB a,double k){for(auto& x:a)x*=k;return a;}
RGB add(RGB a,RGB b){for(unsigned i=0;i<3;i++)a[i]+=b[i];return a;}
RGB fill(RGB base,RGB floor){
    double target=luma(floor),have=luma(base);
    if(target<=0||have>=target)return base;
    return add(base,mul(floor,(target-have)/target));
}
RGB legacy_cap(RGB title,RGB found,double most){
    for(unsigned i=0;i<3;i++)title[i]=std::min(title[i],found[i]*std::min(most,1.5));
    return title;
}
RGB probe(RGB title,RGB found,double most){
    auto old=legacy_cap(title,found,most);
    double orig=luma(title);return orig<=0?old:add(mul(old,.35),mul(title,.65*luma(old)/orig));
}
RGB tint(V4 room,V4 recent,double share){
    if(!finite(room)||!finite(recent)||!std::isfinite(room.w)||!std::isfinite(recent.w)||room.w<=0||recent.w<=0)return {};
    RGB a=rgb(room),b=rgb(recent);
    double ya=luma(a),yb=luma(b),base=std::min(ya,yb)*share;
    if(ya<=1e-6||yb<=1e-6)return {base,base,base};
    a=mul(a,1/ya);b=mul(b,1/yb);
    RGB delta{};double diff=0,spread=0;
    for(unsigned i=0;i<3;i++){
        diff=std::max(diff,std::abs(a[i]-b[i]));delta[i]=.5*(a[i]+b[i])-1.;
        spread=std::max(spread,std::abs(delta[i]));
    }
    double weight=std::min(.35*std::clamp(1-diff/.5,0.,1.),.25/std::max(spread,1e-10));
    for(auto& x:delta){x=base*(1+weight*x);}
    return delta;
}
void near_value(double a,double b,const char* label){
    if(!std::isfinite(a)||std::abs(a-b)>3e-5*std::max(1.,std::abs(b))){
        std::ostringstream s;s<<label<<": "<<a<<" != "<<b;throw std::runtime_error(s.str());
    }
}
void near_rgb(V4 v,RGB r,const char* label){
    near_value(v.x,r[0],label);near_value(v.y,r[1],label);near_value(v.z,r[2],label);near_value(v.w,0.,label);
}
struct Warp {
    ComPtr<ID3D12Device> dev;ComPtr<ID3D12CommandQueue> queue;
    ComPtr<ID3D12RootSignature> root;ComPtr<ID3D12PipelineState> pso;
    explicit Warp(const std::vector<char>& code){
        ComPtr<IDXGIFactory4> factory;ComPtr<IDXGIAdapter> adapter;
        check(CreateDXGIFactory1(IID_PPV_ARGS(&factory)),"CreateDXGIFactory1");
        check(factory->EnumWarpAdapter(IID_PPV_ARGS(&adapter)),"EnumWarpAdapter");
        DXGI_ADAPTER_DESC desc{};check(adapter->GetDesc(&desc),"adapter desc");
        std::wcout<<L"Adapter: "<<desc.Description<<L"\n";
        check(D3D12CreateDevice(adapter.Get(),D3D_FEATURE_LEVEL_11_0,IID_PPV_ARGS(&dev)),"CreateDevice");
        D3D12_FEATURE_DATA_SHADER_MODEL sm{D3D_SHADER_MODEL_6_0};
        check(dev->CheckFeatureSupport(D3D12_FEATURE_SHADER_MODEL,&sm,sizeof(sm)),"shader model");
        require(sm.HighestShaderModel>=D3D_SHADER_MODEL_6_0,"WARP lacks SM6.0");
        D3D12_COMMAND_QUEUE_DESC q{};q.Type=D3D12_COMMAND_LIST_TYPE_COMPUTE;
        check(dev->CreateCommandQueue(&q,IID_PPV_ARGS(&queue)),"queue");
        check(dev->CreateRootSignature(0,code.data(),code.size(),IID_PPV_ARGS(&root)),"embedded signature");
        D3D12_COMPUTE_PIPELINE_STATE_DESC cp{};cp.pRootSignature=root.Get();cp.CS={code.data(),code.size()};
        check(dev->CreateComputePipelineState(&cp,IID_PPV_ARGS(&pso)),"pso");
    }
    ComPtr<ID3D12Resource> buffer(UINT64 size,D3D12_HEAP_TYPE type,D3D12_RESOURCE_STATES state,D3D12_RESOURCE_FLAGS flags=D3D12_RESOURCE_FLAG_NONE){
        D3D12_HEAP_PROPERTIES hp{};hp.Type=type;hp.CreationNodeMask=hp.VisibleNodeMask=1;
        D3D12_RESOURCE_DESC d{};d.Dimension=D3D12_RESOURCE_DIMENSION_BUFFER;d.Width=size;d.Height=1;d.DepthOrArraySize=1;d.MipLevels=1;d.Format=DXGI_FORMAT_UNKNOWN;d.SampleDesc.Count=1;d.Layout=D3D12_TEXTURE_LAYOUT_ROW_MAJOR;d.Flags=flags;
        ComPtr<ID3D12Resource> r;check(dev->CreateCommittedResource(&hp,D3D12_HEAP_FLAG_NONE,&d,state,nullptr,IID_PPV_ARGS(&r)),"buffer");return r;
    }
    std::vector<Result> run(const std::vector<Case>& input){
        require(!input.empty(),"no cases");size_t inbytes=input.size()*sizeof(Case),outbytes=input.size()*sizeof(Result);
        auto src=buffer(inbytes,D3D12_HEAP_TYPE_UPLOAD,D3D12_RESOURCE_STATE_GENERIC_READ);
        auto dst=buffer(outbytes,D3D12_HEAP_TYPE_DEFAULT,D3D12_RESOURCE_STATE_UNORDERED_ACCESS,D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS);
        auto rb=buffer(outbytes,D3D12_HEAP_TYPE_READBACK,D3D12_RESOURCE_STATE_COPY_DEST);
        void* p=nullptr;D3D12_RANGE nothing{0,0},written{0,inbytes};
        check(src->Map(0,&nothing,&p),"input Map");std::memcpy(p,input.data(),inbytes);src->Unmap(0,&written);
        ComPtr<ID3D12CommandAllocator> alloc;ComPtr<ID3D12GraphicsCommandList> list;
        check(dev->CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_COMPUTE,IID_PPV_ARGS(&alloc)),"allocator");
        check(dev->CreateCommandList(0,D3D12_COMMAND_LIST_TYPE_COMPUTE,alloc.Get(),pso.Get(),IID_PPV_ARGS(&list)),"command list");
        Params params{static_cast<uint32_t>(input.size()),.75f,4.f,0};
        list->SetComputeRootSignature(root.Get());list->SetComputeRoot32BitConstants(0,4,&params,0);
        list->SetComputeRootShaderResourceView(1,src->GetGPUVirtualAddress());list->SetComputeRootUnorderedAccessView(2,dst->GetGPUVirtualAddress());
        list->Dispatch(static_cast<UINT>((input.size()+63)/64),1,1);
        D3D12_RESOURCE_BARRIER b{};b.Type=D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;b.Transition.pResource=dst.Get();
        b.Transition.Subresource=D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES;b.Transition.StateBefore=D3D12_RESOURCE_STATE_UNORDERED_ACCESS;b.Transition.StateAfter=D3D12_RESOURCE_STATE_COPY_SOURCE;
        list->ResourceBarrier(1,&b);list->CopyBufferRegion(rb.Get(),0,dst.Get(),0,outbytes);check(list->Close(),"list close");
        ComPtr<ID3D12Fence> fence;check(dev->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&fence)),"fence");Event ev;ID3D12CommandList* lists[]={list.Get()};
        queue->ExecuteCommandLists(1,lists);check(queue->Signal(fence.Get(),1),"signal");check(fence->SetEventOnCompletion(1,ev.h),"completion");
        if(WaitForSingleObject(ev.h,60000)!=WAIT_OBJECT_0){std::cerr<<"WARP timeout\n";ExitProcess(2);}
        check(dev->GetDeviceRemovedReason(),"device removed");require(fence->GetCompletedValue()>=1,"fence incomplete");
        std::vector<Result> output(input.size());D3D12_RANGE reading{0,outbytes};
        p=nullptr;check(rb->Map(0,&reading,&p),"output Map");std::memcpy(output.data(),p,outbytes);rb->Unmap(0,&nothing);return output;
    }
};
int main(int argc,char** argv){
    try{
        require(argc==2,"usage: chromatic_floor_warp.exe chromatic-floor.dxil");
        const V4 warm{.8f,.32f,.16f,1},cool{.06f,.18f,.5f,1},neutral{.4f,.4f,.4f,1},zero{0,0,0,1};
        const float nan=std::numeric_limits<float>::quiet_NaN(),inf=std::numeric_limits<float>::infinity();
        std::vector<Case> input{
            {warm,neutral,cool,warm,warm},{cool,neutral,warm,cool,cool},
            {warm,zero,neutral,neutral,neutral},{zero,neutral,zero,warm,cool},
            {zero,zero,zero,zero,neutral},{{nan,0,0,1},neutral,{inf,0,0,1},{nan,1,1,1},neutral},
            {warm,{0,0,0,0},cool,{1,1,1,0},neutral},
            {{2,1,1,1},{0,0,1,1},warm,{1,0,0,1},{0,0,1,1}}
        };
        std::mt19937 gen(20261226);std::uniform_real_distribution<float> unit(0,1),expo(-5,2);
        auto random=[&](){float x=std::exp(expo(gen));return V4{x*unit(gen),x*unit(gen),x*unit(gen),1};};
        for(int i=0;i<4096;i++)input.push_back({random(),random(),random(),random(),random()});
        Warp warp(read(argv[1]));const auto output=warp.run(input);
        for(size_t i=0;i<input.size();i++){
            auto c=input[i];auto r=output[i];RGB base=rgb(c.base),floor=rgb(c.floor),title=rgb(c.title);
            RGB filled=fill(base,floor),bounded=probe(title,filled,4.),merged=fill(bounded,filled),spec=tint(c.room,c.recent,.75);
            near_rgb(r.filled,filled,"filled");near_rgb(r.probe,bounded,"probe");near_rgb(r.merged,merged,"merged");near_rgb(r.specular,spec,"tint");
            near_value(luma(rgb(r.filled)),std::max(luma(base),luma(floor)),"floor energy");
            near_value(luma(rgb(r.probe)),luma(legacy_cap(title,filled,4.)),"probe energy");
            near_value(luma(rgb(r.merged)),std::max(luma(bounded),luma(filled)),"merge energy");
            if(finite(c.room)&&finite(c.recent)&&c.room.w>0&&c.recent.w>0){
                double energy=.75*std::min(luma(rgb(c.room)),luma(rgb(c.recent)));
                near_value(luma(rgb(r.specular)),energy,"reflection energy");
                if(energy>1e-6)for(double channel:rgb(r.specular))require(channel/energy>=.74999&&channel/energy<=1.25001,"reflection tint bound");
            }
        }
        require(output[0].specular.x>output[0].specular.z,"warm tint missing");
        require(output[1].specular.z>output[1].specular.x,"cool tint missing");
        near_value(output[2].specular.x,output[2].specular.z,"neutral tint");
        near_value(output[7].specular.x,output[7].specular.z,"disagreeing neutral");
        std::cout<<"Passed "<<input.size()<<" synthetic GPU arithmetic contracts\n";return 0;
    }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
