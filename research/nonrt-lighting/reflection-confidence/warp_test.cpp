// SPDX-License-Identifier: GPL-3.0-or-later
// End-to-end synthetic D3D12 fixture for reflection_confidence.hlsl.
// Uses texture SRVs/UAVs, real descriptor table and explicit readback. Never loads game data.
#define NOMINMAX
#include <windows.h>
#include <d3d12.h>
#include <dxgi1_6.h>
#include <wrl/client.h>
#include <array>
#include <vector>
#include <algorithm>
#include <cmath>
#include <cstring>
#include <cwchar>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <utility>
using Microsoft::WRL::ComPtr;
constexpr UINT W=11,H=9,N=W*H;
struct Vec4 { float x,y,z,w; };
static_assert(sizeof(Vec4)==16);
struct Params {UINT width,height,history,padding;};
void check(HRESULT hr,const char* where){
    if(FAILED(hr)){std::ostringstream s;s<<where<<" HRESULT 0x"<<std::hex<<static_cast<unsigned long>(hr);throw std::runtime_error(s.str());}
}
void require(bool b,const char* what){if(!b)throw std::runtime_error(what);}
struct Event {
    HANDLE h=CreateEventW(nullptr,FALSE,FALSE,nullptr);
    Event(){require(h!=nullptr,"CreateEventW");}
    ~Event(){CloseHandle(h);}
};
std::vector<char> read_shader(const char* path){
    std::ifstream f(path,std::ios::binary|std::ios::ate);require(bool(f),"cannot open shader");
    auto len=f.tellg();require(len>0&&len<32*1024*1024,"invalid shader size");
    std::vector<char> shader(static_cast<size_t>(len));f.seekg(0);f.read(shader.data(),static_cast<std::streamsize>(shader.size()));
    require(bool(f),"shader read failed");return shader;
}
constexpr UINT center=4*W+5;
struct Scene {
    std::array<Vec4,N> current{},previous{},current_nr{},previous_nr{},reprojection{};
    std::array<float,N> current_depth{},previous_depth{};
    std::array<UINT,N> current_valid{},previous_valid{};
    bool history=true;
    Scene(){
        current.fill({.2f,.2f,.2f,1});previous.fill({.25f,.25f,.25f,1});
        current_nr.fill({0,0,1,.8f});previous_nr=current_nr;
        current_depth.fill(4);previous_depth.fill(4);
        current_valid.fill(1);previous_valid.fill(1);
        for(UINT y=0;y<H;y++)for(UINT x=0;x<W;x++)reprojection[y*W+x]={float(x),float(y),4,1};
        // Center neighborhood has 4 values 0.1, center 0.2, 4 values 0.3.
        UINT index=0;
        for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){
            if(dx==0&&dy==0)continue;
            float value=(index++<4)?.1f:.3f;
            current[static_cast<int>(center)+dy*static_cast<int>(W)+dx]={value,value,value,1};
        }
    }
};
struct Results { std::array<Vec4,N> color{}; std::array<float,N> confidence{}; };
struct GPU {
    ComPtr<ID3D12Device> device;
    ComPtr<ID3D12CommandQueue> queue;
    ComPtr<ID3D12RootSignature> root;
    ComPtr<ID3D12PipelineState> pso;
    GPU(const std::vector<char>& shader,const wchar_t* match){
        ComPtr<IDXGIFactory4> factory;ComPtr<IDXGIAdapter> adapter;
        check(CreateDXGIFactory1(IID_PPV_ARGS(&factory)),"CreateDXGIFactory1");
        if(!match)check(factory->EnumWarpAdapter(IID_PPV_ARGS(&adapter)),"EnumWarpAdapter");
        else {
            for(UINT i=0;;i++){
                ComPtr<IDXGIAdapter1> cand;HRESULT hr=factory->EnumAdapters1(i,&cand);
                if(hr==DXGI_ERROR_NOT_FOUND)break;check(hr,"EnumAdapters1");
                DXGI_ADAPTER_DESC1 desc{};check(cand->GetDesc1(&desc),"GetDesc1");
                if(!(desc.Flags&DXGI_ADAPTER_FLAG_SOFTWARE)&&std::wcsstr(desc.Description,match)){
                    check(cand.As(&adapter),"Adapter interface");break;
                }
            }
            require(adapter.Get()!=nullptr,"requested hardware adapter not found (no WARP fallback)");
        }
        DXGI_ADAPTER_DESC desc{};check(adapter->GetDesc(&desc),"GetDesc");std::wcout<<L"Adapter: "<<desc.Description<<L"\n";
        check(D3D12CreateDevice(adapter.Get(),D3D_FEATURE_LEVEL_11_0,IID_PPV_ARGS(&device)),"CreateDevice");
        D3D12_FEATURE_DATA_SHADER_MODEL sm{D3D_SHADER_MODEL_6_0};
        check(device->CheckFeatureSupport(D3D12_FEATURE_SHADER_MODEL,&sm,sizeof(sm)),"CheckFeatureSupport SM6");
        require(sm.HighestShaderModel>=D3D_SHADER_MODEL_6_0,"adapter lacks SM 6.0");
        D3D12_COMMAND_QUEUE_DESC q{};q.Type=D3D12_COMMAND_LIST_TYPE_DIRECT;
        check(device->CreateCommandQueue(&q,IID_PPV_ARGS(&queue)),"CreateCommandQueue");
        // Embedded signature matches shader RootConstants(4,b0), DescriptorTable(SRV(t0,9),UAV(u0,2)).
        check(device->CreateRootSignature(0,shader.data(),shader.size(),IID_PPV_ARGS(&root)),"CreateRootSignature (embedded)");
        D3D12_COMPUTE_PIPELINE_STATE_DESC cp{};cp.pRootSignature=root.Get();cp.CS={shader.data(),shader.size()};
        check(device->CreateComputePipelineState(&cp,IID_PPV_ARGS(&pso)),"CreateComputePipelineState");
    }
    ComPtr<ID3D12Resource> resource(D3D12_RESOURCE_DESC d,D3D12_HEAP_TYPE heap,D3D12_RESOURCE_STATES state){
        D3D12_HEAP_PROPERTIES hp{};hp.Type=heap;hp.CreationNodeMask=hp.VisibleNodeMask=1;
        ComPtr<ID3D12Resource> out;
        check(device->CreateCommittedResource(&hp,D3D12_HEAP_FLAG_NONE,&d,state,nullptr,IID_PPV_ARGS(&out)),"CreateCommittedResource");
        return out;
    }
    ComPtr<ID3D12Resource> buffer(UINT64 bytes,D3D12_HEAP_TYPE heap,D3D12_RESOURCE_STATES state){
        D3D12_RESOURCE_DESC d{};d.Dimension=D3D12_RESOURCE_DIMENSION_BUFFER;d.Width=bytes;d.Height=1;d.DepthOrArraySize=1;d.MipLevels=1;
        d.SampleDesc.Count=1;d.Layout=D3D12_TEXTURE_LAYOUT_ROW_MAJOR;return resource(d,heap,state);
    }
    ComPtr<ID3D12Resource> texture(DXGI_FORMAT fmt,bool output){
        D3D12_RESOURCE_DESC d{};d.Dimension=D3D12_RESOURCE_DIMENSION_TEXTURE2D;d.Width=W;d.Height=H;
        d.DepthOrArraySize=1;d.MipLevels=1;d.Format=fmt;d.SampleDesc.Count=1;d.Layout=D3D12_TEXTURE_LAYOUT_UNKNOWN;
        d.Flags=output?D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS:D3D12_RESOURCE_FLAG_NONE;
        return resource(d,D3D12_HEAP_TYPE_DEFAULT,output?D3D12_RESOURCE_STATE_UNORDERED_ACCESS:D3D12_RESOURCE_STATE_COPY_DEST);
    }
    struct Layout { D3D12_PLACED_SUBRESOURCE_FOOTPRINT placed{};UINT rows=0;UINT64 rowbytes=0,total=0; };
    Layout layout(ID3D12Resource* t){
        Layout l;auto d=t->GetDesc();device->GetCopyableFootprints(&d,0,1,0,&l.placed,&l.rows,&l.rowbytes,&l.total);
        require(l.rows==H&&l.total>0,"unexpected copy footprint");return l;
    }
    static D3D12_TEXTURE_COPY_LOCATION texloc(ID3D12Resource* r){
        D3D12_TEXTURE_COPY_LOCATION l{};l.pResource=r;l.Type=D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX;l.SubresourceIndex=0;return l;
    }
    static D3D12_TEXTURE_COPY_LOCATION bufloc(ID3D12Resource* r,const Layout& f){
        D3D12_TEXTURE_COPY_LOCATION l{};l.pResource=r;l.Type=D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT;l.PlacedFootprint=f.placed;return l;
    }
    static void transition(ID3D12GraphicsCommandList* cl,ID3D12Resource* r,D3D12_RESOURCE_STATES before,D3D12_RESOURCE_STATES after){
        D3D12_RESOURCE_BARRIER b{};b.Type=D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;b.Transition={r,D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES,before,after};
        cl->ResourceBarrier(1,&b);
    }
    template<class T>
    void upload(ID3D12GraphicsCommandList* cl,ID3D12Resource* t,const std::array<T,N>& data,
                std::vector<ComPtr<ID3D12Resource>>& keep){
        auto l=layout(t);require(l.rowbytes==W*sizeof(T),"upload format/element mismatch");
        auto b=buffer(l.total,D3D12_HEAP_TYPE_UPLOAD,D3D12_RESOURCE_STATE_GENERIC_READ);
        void* ptr=nullptr;D3D12_RANGE no_read{0,0};check(b->Map(0,&no_read,&ptr),"Map upload");
        for(UINT y=0;y<H;y++)std::memcpy(static_cast<char*>(ptr)+y*l.placed.Footprint.RowPitch,data.data()+y*W,W*sizeof(T));
        D3D12_RANGE written{0,static_cast<SIZE_T>(l.total)};b->Unmap(0,&written);
        auto dst=texloc(t),src=bufloc(b.Get(),l);cl->CopyTextureRegion(&dst,0,0,0,&src,nullptr);
        transition(cl,t,D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_STATE_NON_PIXEL_SHADER_RESOURCE);
        keep.push_back(std::move(b));
    }
    struct Readback{ComPtr<ID3D12Resource> buffer;Layout layout;};
    Readback read(ID3D12GraphicsCommandList* cl,ID3D12Resource* t){
        auto l=layout(t);auto b=buffer(l.total,D3D12_HEAP_TYPE_READBACK,D3D12_RESOURCE_STATE_COPY_DEST);
        transition(cl,t,D3D12_RESOURCE_STATE_UNORDERED_ACCESS,D3D12_RESOURCE_STATE_COPY_SOURCE);
        auto src=texloc(t),dst=bufloc(b.Get(),l);cl->CopyTextureRegion(&dst,0,0,0,&src,nullptr);
        return {b,l};
    }
    template<class T>
    static void download(const Readback& read,std::array<T,N>& data){
        auto& l=read.layout;require(l.rowbytes==W*sizeof(T),"download format/element mismatch");
        void* ptr=nullptr;D3D12_RANGE readable{0,static_cast<SIZE_T>(l.total)};
        check(read.buffer->Map(0,&readable,&ptr),"Map readback");
        for(UINT y=0;y<H;y++)std::memcpy(data.data()+y*W,static_cast<const char*>(ptr)+y*l.placed.Footprint.RowPitch,W*sizeof(T));
        D3D12_RANGE none{0,0};read.buffer->Unmap(0,&none);
    }
    Results run(const Scene& s){
        constexpr auto F4=DXGI_FORMAT_R32G32B32A32_FLOAT;constexpr auto F=DXGI_FORMAT_R32_FLOAT;
        constexpr std::array<DXGI_FORMAT,11> formats={F4,F4,F,F,F4,F4,F4,DXGI_FORMAT_R32_UINT,DXGI_FORMAT_R32_UINT,F4,F};
        std::array<ComPtr<ID3D12Resource>,11> tex;
        for(UINT i=0;i<tex.size();i++)tex[i]=texture(formats[i],i>=9);
        ComPtr<ID3D12CommandAllocator> alloc;ComPtr<ID3D12GraphicsCommandList> cl;
        check(device->CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_DIRECT,IID_PPV_ARGS(&alloc)),"CreateCommandAllocator");
        check(device->CreateCommandList(0,D3D12_COMMAND_LIST_TYPE_DIRECT,alloc.Get(),pso.Get(),IID_PPV_ARGS(&cl)),"CreateCommandList");
        std::vector<ComPtr<ID3D12Resource>> uploads;
        upload(cl.Get(),tex[0].Get(),s.current,uploads);upload(cl.Get(),tex[1].Get(),s.previous,uploads);
        upload(cl.Get(),tex[2].Get(),s.current_depth,uploads);upload(cl.Get(),tex[3].Get(),s.previous_depth,uploads);
        upload(cl.Get(),tex[4].Get(),s.current_nr,uploads);upload(cl.Get(),tex[5].Get(),s.previous_nr,uploads);
        upload(cl.Get(),tex[6].Get(),s.reprojection,uploads);upload(cl.Get(),tex[7].Get(),s.current_valid,uploads);
        upload(cl.Get(),tex[8].Get(),s.previous_valid,uploads);
        D3D12_DESCRIPTOR_HEAP_DESC hd{};hd.Type=D3D12_DESCRIPTOR_HEAP_TYPE_CBV_SRV_UAV;
        hd.NumDescriptors=11;hd.Flags=D3D12_DESCRIPTOR_HEAP_FLAG_SHADER_VISIBLE;
        ComPtr<ID3D12DescriptorHeap> heap;check(device->CreateDescriptorHeap(&hd,IID_PPV_ARGS(&heap)),"CreateDescriptorHeap");
        auto cpu=heap->GetCPUDescriptorHandleForHeapStart();auto inc=device->GetDescriptorHandleIncrementSize(hd.Type);
        for(UINT i=0;i<9;i++){
            D3D12_SHADER_RESOURCE_VIEW_DESC v{};v.Format=formats[i];v.ViewDimension=D3D12_SRV_DIMENSION_TEXTURE2D;
            v.Shader4ComponentMapping=D3D12_DEFAULT_SHADER_4_COMPONENT_MAPPING;v.Texture2D.MipLevels=1;
            device->CreateShaderResourceView(tex[i].Get(),&v,cpu);cpu.ptr+=inc;
        }
        for(UINT i=9;i<11;i++){
            D3D12_UNORDERED_ACCESS_VIEW_DESC uv{};uv.Format=formats[i];uv.ViewDimension=D3D12_UAV_DIMENSION_TEXTURE2D;
            device->CreateUnorderedAccessView(tex[i].Get(),nullptr,&uv,cpu);cpu.ptr+=inc;
        }
        ID3D12DescriptorHeap* heaps[]={heap.Get()};cl->SetDescriptorHeaps(1,heaps);cl->SetComputeRootSignature(root.Get());
        Params params{W,H,static_cast<UINT>(s.history),0};
        cl->SetComputeRoot32BitConstants(0,4,&params,0);
        cl->SetComputeRootDescriptorTable(1,heap->GetGPUDescriptorHandleForHeapStart());
        cl->Dispatch((W+7)/8,(H+7)/8,1);
        auto color=read(cl.Get(),tex[9].Get());auto confidence=read(cl.Get(),tex[10].Get());
        check(cl->Close(),"Close");
        ComPtr<ID3D12Fence> fence;check(device->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&fence)),"CreateFence");
        Event ev;ID3D12CommandList* lists[]={cl.Get()};queue->ExecuteCommandLists(1,lists);
        check(queue->Signal(fence.Get(),1),"Signal");check(fence->SetEventOnCompletion(1,ev.h),"SetEventOnCompletion");
        if(WaitForSingleObject(ev.h,60000)!=WAIT_OBJECT_0){std::cerr<<"GPU fence timeout\n";ExitProcess(2);}
        check(device->GetDeviceRemovedReason(),"GetDeviceRemovedReason");require(fence->GetCompletedValue()>=1,"fence incomplete");
        Results out;download(color,out.color);download(confidence,out.confidence);return out;
    }
};
void require_close(float got,float expected,const char* label){
    if(!std::isfinite(got)||std::abs(got-expected)>2e-4f){
        std::ostringstream msg;msg<<label<<" got "<<got<<" expected "<<expected;throw std::runtime_error(msg.str());
    }
}
void compare_center(const Results& results,const Scene& scene,float expected,float weight,const char* label){
    auto got=results.color[center];require_close(got.x,expected,label);require_close(got.y,expected,label);require_close(got.z,expected,label);
    require_close(got.w,scene.current[center].w,label);require_close(results.confidence[center],weight,label);
    for(UINT i=0;i<N;i++){
        auto c=results.color[i];require(std::isfinite(c.x)&&std::isfinite(c.y)&&std::isfinite(c.z),"non-finite GPU output");
        require_close(c.w,scene.current[i].w,"provenance preserved");
        require(std::isfinite(results.confidence[i])&&results.confidence[i]>=0&&results.confidence[i]<=1,"confidence range");
    }
    std::cout<<"PASS "<<label<<" center="<<got.x<<" confidence="<<results.confidence[center]<<"\n";
}
int main(int argc,char** argv){
    try{
        require(argc==2||argc==3,"usage: reflection_confidence_warp.exe reflection-confidence.dxil [adapter-name substring]");
        std::wstring requested;
        if(argc==3){
            int n=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,argv[2],-1,nullptr,0);require(n>1,"adapter name required");
            requested.resize(static_cast<size_t>(n));require(MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,argv[2],-1,requested.data(),n)==n,"adapter conversion");
        }
        GPU gpu(read_shader(argv[1]),argc==3?requested.c_str():nullptr);
        unsigned count=0;
        // Median=.2, sigma=.09428: .25 passes neighborhood clipping and median cap.
        // alpha=(.15+.60*.8)*exp(-.05/.1); exact analytic blend, not a copied shader.
        float alpha=.63f*std::exp(-.5f),expected=.2f+.05f*alpha;
        auto valid=[&](Scene s,const char* label){compare_center(gpu.run(s),s,expected,alpha,label);count++;};
        auto reject=[&](Scene s,const char* label){compare_center(gpu.run(s),s,.2f,0,label);count++;};
        valid(Scene{},"valid history");
        Scene s;s.reprojection[center].x+=.5f;s.previous[center]={.24f,.24f,.24f,1};s.previous[center+1]={.26f,.26f,.26f,1};
        valid(s,"fractional motion valid");s.previous_depth[center+1]=20;reject(s,"fractional tap disocclusion");
        s=Scene{};s.previous_depth[center]=20;reject(s,"disocclusion");
        s=Scene{};s.previous_nr[center]={1,0,0,.8f};reject(s,"normal rejection");
        s=Scene{};s.previous_nr[center].w=.1f;reject(s,"roughness rejection");
        s=Scene{};s.previous_valid[center]=0;reject(s,"invalid prior geometry");
        s=Scene{};s.current_valid[center]=0;reject(s,"invalid current geometry");
        s=Scene{};s.reprojection[center].w=0;reject(s,"missing verified correspondence");
        s=Scene{};s.reprojection[center].x=-1;reject(s,"off-screen correspondence");
        s=Scene{};s.history=false;reject(s,"camera/frame reset");
        s=Scene{};s.previous[center].w=0;reject(s,"non-fallback history");
        s=Scene{};s.current[center].w=0;reject(s,"native SSR untouched");
        s=Scene{};s.previous_depth[center]=6;s.reprojection[center].z=6;valid(s,"predicted previous camera depth");
        s=Scene{};s.previous[center]={50,50,50,1};valid(s,"bright history robust luminance clipping");
        std::cout<<"Reflection confidence GPU E2E PASS: "<<count<<" analytic scenarios, "<<(count*N)<<" pixel invariants\n";return 0;
    }catch(const std::exception& e){std::cerr<<"Reflection confidence FAIL: "<<e.what()<<"\n";return 1;}
}
