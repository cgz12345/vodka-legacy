// Exercise PREP_FAST_SOURCE on CPU WARP with synthetic indirect counts.
#include <cmath>
#include <cstdio>
#include <d3d11.h>
#include <d3dcompiler.h>
#include <fstream>
#include <string>
#include <vector>
#include <wrl/client.h>
using Microsoft::WRL::ComPtr;
#define CHECK(x)                                                               \
  do {                                                                         \
    HRESULT hr = (x);                                                          \
    if (FAILED(hr)) {                                                          \
      printf("line %d HRESULT %08x\n", __LINE__, unsigned(hr));                \
      return 1;                                                                \
    }                                                                          \
  } while (0)
int main(int argc, char **argv) {
  bool counted = argc == 3 && std::string(argv[2]) == "--counted";
  if (argc != 2 && !counted)
    return 1;
  std::ifstream file(argv[1]);
  std::string s((std::istreambuf_iterator<char>(file)), {});
  auto pos = s.find(counted ? "const PREP_SOURCE:" : "const PREP_FAST_SOURCE:");
  if (pos == s.npos)
    return 2;
  pos = s.find('\n', pos);
  s = s.substr(pos, s.find("\n\"#;", pos) - pos);
  ComPtr<ID3D11Device> d;
  ComPtr<ID3D11DeviceContext> ctx;
  CHECK(D3D11CreateDevice(nullptr, D3D_DRIVER_TYPE_WARP, nullptr, 0, nullptr, 0,
                          D3D11_SDK_VERSION, &d, nullptr, &ctx));
  ComPtr<ID3DBlob> blob, err;
  CHECK(D3DCompile(s.data(), s.size(), nullptr, nullptr, nullptr, "main",
                   "cs_5_0", 0, 0, &blob, &err));
  ComPtr<ID3D11ComputeShader> cs;
  CHECK(d->CreateComputeShader(blob->GetBufferPointer(), blob->GetBufferSize(),
                               nullptr, &cs));
  ctx->CSSetShader(cs.Get(), nullptr, 0);
  ComPtr<ID3D11Buffer> cb, in, out, read;
  D3D11_BUFFER_DESC desc = {32, D3D11_USAGE_DEFAULT,
                            D3D11_BIND_CONSTANT_BUFFER};
  CHECK(d->CreateBuffer(&desc, nullptr, &cb));
  ctx->CSSetConstantBuffers(0, 1, cb.GetAddressOf());
  desc = {64, D3D11_USAGE_DEFAULT, D3D11_BIND_SHADER_RESOURCE, 0,
          D3D11_RESOURCE_MISC_BUFFER_ALLOW_RAW_VIEWS};
  CHECK(d->CreateBuffer(&desc, nullptr, &in));
  desc.BindFlags = D3D11_BIND_UNORDERED_ACCESS;
  CHECK(d->CreateBuffer(&desc, nullptr, &out));
  desc = {64, D3D11_USAGE_STAGING, 0, D3D11_CPU_ACCESS_READ};
  CHECK(d->CreateBuffer(&desc, nullptr, &read));
  D3D11_SHADER_RESOURCE_VIEW_DESC sd = {DXGI_FORMAT_R32_TYPELESS,
                                        D3D11_SRV_DIMENSION_BUFFEREX};
  sd.BufferEx = {0, 16, D3D11_BUFFEREX_SRV_FLAG_RAW};
  ComPtr<ID3D11ShaderResourceView> srv;
  CHECK(d->CreateShaderResourceView(in.Get(), &sd, &srv));
  ctx->CSSetShaderResources(0, 1, srv.GetAddressOf());
  D3D11_UNORDERED_ACCESS_VIEW_DESC ud = {DXGI_FORMAT_R32_TYPELESS,
                                         D3D11_UAV_DIMENSION_BUFFER};
  ud.Buffer = {0, 16, D3D11_BUFFER_UAV_FLAG_RAW};
  ComPtr<ID3D11UnorderedAccessView> uav;
  CHECK(d->CreateUnorderedAccessView(out.Get(), &ud, &uav));
  ctx->CSSetUnorderedAccessViews(0, 1, uav.GetAddressOf(), nullptr);
  if (counted) ctx->CSSetShaderResources(1, 1, srv.GetAddressOf());
  for (UINT cap : {1024u, 2047u, 4096u})
    for (UINT count : {0u, cap - 1, cap, cap + 128, 4 * cap, 4 * cap + 1, 65535u, 65536u}) {
      UINT args[16] = {count == 0 ? 0u : 1u, count == 0 && counted ? 123u : count};
      ctx->UpdateSubresource(in.Get(), 0, nullptr, args, 0, 0);
      UINT total = 0, initial = 0, bounded = 0;
      for (UINT base = 0; base < 65535; base += cap) {
        UINT constants[8] = {counted ? 1u : cap, counted ? 12u : 64u, counted ? cap : 4u, counted ? 64u : base, 4, 0, 1, base};
        ctx->UpdateSubresource(cb.Get(), 0, nullptr, constants, 0, 0);
        ctx->Dispatch(1, 1, 1);
        ctx->CopyResource(read.Get(), out.Get());
        D3D11_MAPPED_SUBRESOURCE m;
        CHECK(ctx->Map(read.Get(), 0, D3D11_MAP_READ, 0, &m));
        auto data = (UINT *)m.pData;
        UINT emitted = data[0], verts = data[4];
        ctx->Unmap(read.Get(), 0);
        if (emitted > cap || verts != emitted * 64 * 3 ||
            (emitted && base != total))
          return 3;
        if (!base)
          initial = emitted;
        if (base < 4 * cap)
          bounded += emitted;
        total += emitted;
      }
      for (UINT chunks : {1u, 2u, 8u}) {
        UINT merged = 0;
        for (UINT i = 0; i < chunks; ++i) {
          UINT base = i * (4 * cap) / chunks;
          UINT width = (i + 1) * (4 * cap) / chunks - base;
          UINT constants[8] = {counted ? 1u : width, counted ? 12u : 64u, counted ? width : 4u, counted ? 64u : base, 4, 0, 1, base};
          ctx->UpdateSubresource(cb.Get(), 0, nullptr, constants, 0, 0);
          ctx->Dispatch(1, 1, 1);
          ctx->CopyResource(read.Get(), out.Get());
          D3D11_MAPPED_SUBRESOURCE m;
          CHECK(ctx->Map(read.Get(), 0, D3D11_MAP_READ, 0, &m));
          auto data = (UINT *)m.pData;
          UINT emitted = data[0], verts = data[4];
          ctx->Unmap(read.Get(), 0);
          if (emitted > width || verts != emitted * 64 * 3 ||
              (emitted && base != merged))
            return 3;
          merged += emitted;
        }
        if (merged != bounded)
          return 5;
      }
      if (total != (count <= 65535 ? count : 0) || initial != min(total, cap) ||
          bounded != min(total, 4 * cap))
        return 4;
      if (count == cap + 128) {
        // Swap two equally sized clusters across the boundary, then restore.
        for (int frame : {0, 1, 2}) {
          UINT left = frame % 2 ? cap : cap - 128,
               right = frame % 2 ? cap - 128 : cap;
          printf("cap=%u frame=%d first=%u L/R=%d/%d split=%u L/R=%d/%d\n", cap,
                 frame, initial, left < initial, right < initial, bounded,
                 left < bounded, right < bounded);
        }
      }
    }
}
