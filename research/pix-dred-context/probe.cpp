// Isolated WARP-only DRED fixture; never opens a physical adapter or a game.
#include <windows.h>
#include <d3d12.h>
#include <dxgi1_6.h>
#include <wrl/client.h>
#include <cstdio>
#include <cwchar>
#include <stdexcept>
using Microsoft::WRL::ComPtr;
void check(HRESULT hr, const char* what) {
    if (FAILED(hr)) { std::fprintf(stderr,"%s failed: %08lx\n",what,(unsigned long)hr); throw std::runtime_error(what); }
}
using Marker = void(WINAPI*)(ID3D12GraphicsCommandList*, UINT64, PCSTR);
int wmain(int argc, wchar_t** argv) {
    if(argc != 2) return 2;
    try {
        // CI supplies a verified absolute path to Microsoft's exact x64 DLL.
        auto module = LoadLibraryExW(argv[1], nullptr, LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32);
        if (!module) throw std::runtime_error("pinned PIX runtime not loaded");
        auto mark = reinterpret_cast<Marker>(GetProcAddress(module,"PIXSetMarkerOnCommandList"));
        if (!mark) throw std::runtime_error("PIX marker ABI missing");
        ComPtr<ID3D12DeviceRemovedExtendedDataSettings1> settings;
        check(D3D12GetDebugInterface(IID_PPV_ARGS(&settings)), "DRED settings1");
        settings->SetAutoBreadcrumbsEnablement(D3D12_DRED_ENABLEMENT_FORCED_ON);
        settings->SetBreadcrumbContextEnablement(D3D12_DRED_ENABLEMENT_FORCED_ON);
        ComPtr<IDXGIFactory4> factory;
        check(CreateDXGIFactory1(IID_PPV_ARGS(&factory)), "DXGI factory");
        ComPtr<IDXGIAdapter> adapter;
        check(factory->EnumWarpAdapter(IID_PPV_ARGS(&adapter)), "WARP adapter");
        DXGI_ADAPTER_DESC desc{};
        check(adapter->GetDesc(&desc),"WARP description");
        if(desc.VendorId != 0x1414 || desc.DeviceId != 0x008c) throw std::runtime_error("not WARP; refusing removal");
        std::printf("Software adapter %ls\n",desc.Description);
        ComPtr<ID3D12Device5> device;
        check(D3D12CreateDevice(adapter.Get(),D3D_FEATURE_LEVEL_11_0,IID_PPV_ARGS(&device)), "WARP device");
        ComPtr<ID3D12CommandAllocator> allocator;
        check(device->CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_DIRECT,IID_PPV_ARGS(&allocator)), "allocator");
        ComPtr<ID3D12GraphicsCommandList> list;
        check(device->CreateCommandList(0,D3D12_COMMAND_LIST_TYPE_DIRECT,allocator.Get(),nullptr,IID_PPV_ARGS(&list)), "list");
        D3D12_COMMAND_QUEUE_DESC qdesc{}; qdesc.Type=D3D12_COMMAND_LIST_TYPE_DIRECT;
        ComPtr<ID3D12CommandQueue> queue;
        check(device->CreateCommandQueue(&qdesc,IID_PPV_ARGS(&queue)),"queue");
        ComPtr<ID3D12Fence> blocked;
        check(device->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&blocked)),"private fence");
        auto resource=[&](D3D12_HEAP_TYPE heap,D3D12_RESOURCE_STATES state) {
            D3D12_HEAP_PROPERTIES props{}; props.Type=heap; props.CreationNodeMask=1; props.VisibleNodeMask=1;
            D3D12_RESOURCE_DESC rd{}; rd.Dimension=D3D12_RESOURCE_DIMENSION_BUFFER; rd.Width=256;
            rd.Height=1; rd.DepthOrArraySize=1; rd.MipLevels=1; rd.SampleDesc.Count=1; rd.Layout=D3D12_TEXTURE_LAYOUT_ROW_MAJOR;
            ComPtr<ID3D12Resource> ret;
            check(device->CreateCommittedResource(&props,D3D12_HEAP_FLAG_NONE,&rd,state,nullptr,IID_PPV_ARGS(&ret)),"buffer");
            return ret;
        };
        auto source=resource(D3D12_HEAP_TYPE_UPLOAD,D3D12_RESOURCE_STATE_GENERIC_READ);
        auto dest=resource(D3D12_HEAP_TYPE_READBACK,D3D12_RESOURCE_STATE_COPY_DEST);
        const wchar_t raw[]=L"raw-unicode-legacy";
        const char pix[]="native-list direct dispatch [compute fixture] group_base=0 groups=1x1x1 builder=true [recording=71]";
        list->SetMarker(0,raw,sizeof(raw));
        list->CopyBufferRegion(dest.Get(),0,source.Get(),0,128);
        mark(list.Get(),0xff33aa44,pix);
        list->CopyBufferRegion(dest.Get(),128,source.Get(),128,128);
        check(list->Close(),"close");
        // Hold this private WARP queue rather than generating an actual hang.
        // Explicit removal is limited to this newly created software device.
        check(queue->Wait(blocked.Get(),1),"queue wait");
        ID3D12CommandList* lists[]={list.Get()};
        queue->ExecuteCommandLists(1,lists);
        device->RemoveDevice();
        if(SUCCEEDED(device->GetDeviceRemovedReason())) throw std::runtime_error("WARP removal not confirmed");
        ComPtr<ID3D12DeviceRemovedExtendedData1> dred;
        check(device.As(&dred),"DRED output1");
        D3D12_DRED_AUTO_BREADCRUMBS_OUTPUT1 output{};
        check(dred->GetAutoBreadcrumbsOutput1(&output),"indexed breadcrumbs");
        int raw_matches=0, pix_matches=0, nodes=0;
        for(auto p=output.pHeadAutoBreadcrumbNode;p && nodes++<128;p=p->pNext) {
            if(p->pCommandList!=list.Get() || p->pCommandQueue!=queue.Get()) continue;
            if(p->BreadcrumbCount>65536 || p->BreadcrumbContextsCount>p->BreadcrumbCount) throw std::runtime_error("invalid context counts");
            std::printf("Exact list context count=%u history=%u\n",p->BreadcrumbContextsCount,p->BreadcrumbCount);
            for(UINT i=0;i<p->BreadcrumbContextsCount;++i){
                const auto& c=p->pBreadcrumbContexts[i];
                if(!c.pContextString || c.BreadcrumbIndex>=p->BreadcrumbCount) continue;
                std::printf("index=%u op=%u context=%ls\n",c.BreadcrumbIndex,(unsigned)p->pCommandHistory[c.BreadcrumbIndex],c.pContextString);
                if(p->pCommandHistory[c.BreadcrumbIndex]!=D3D12_AUTO_BREADCRUMB_OP_SETMARKER) continue;
                if(!wcscmp(c.pContextString,raw)) ++raw_matches;
                if(!wcscmp(c.pContextString,L"native-list direct dispatch [compute fixture] group_base=0 groups=1x1x1 builder=true [recording=71]")) ++pix_matches;
            }
        }
        std::printf("raw_exact=%d pix_exact=%d\n",raw_matches,pix_matches);
        if(pix_matches!=1) throw std::runtime_error("exact PIX context not demonstrated; do not infer attribution");
        std::puts("Exact PIX marker context demonstrated on WARP.");
        return 0;
    } catch(const std::exception& e) { std::fprintf(stderr,"%s\n",e.what()); return 1; }
}
