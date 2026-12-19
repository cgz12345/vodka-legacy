// Run the actual KEEP and mean kernels with a procedural input on the CPU.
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
struct Color {
  float r, g, b, a;
};
int main(int argc, char **argv) {
  if (argc != 2)
    return 1;
  std::ifstream f(argv[1]);
  std::string source((std::istreambuf_iterator<char>(f)), {});
  auto start = source.find("const SOURCE: &str = r#\"");
  if (start == std::string::npos)
    return 1;
  start = source.find('\n', start);
  source = source.substr(start, source.find("\n\"#;", start) - start);
  auto sub = [&](std::string a, std::string b) {
    source.replace(source.find(a), a.size(), b);
  };
  // WARP uses SM5.0. Only replace the input texture and D3D12 root attributes.
  sub("radiance.GetDimensions(w, h);", "w=320; h=180;");
  sub("radiance[p]",
      "((p.y==0 && p.x<width) ? float3(10,18,30) : float3(0.03,0.03,0.03))");
  while (source.find("[RootSignature(RS)]") != std::string::npos)
    sub("[RootSignature(RS)]", "");
  ComPtr<ID3D11Device> d;
  ComPtr<ID3D11DeviceContext> ctx;
  CHECK(D3D11CreateDevice(nullptr, D3D_DRIVER_TYPE_WARP, nullptr, 0, nullptr, 0,
                          D3D11_SDK_VERSION, &d, nullptr, &ctx));
  for (int stable = 0; stable < 2; stable++) {
    printf("stable=%d ", stable);
    auto code =
        std::string("#define KEEP\n#define HOLD 0.45\n#define FLOOR 0.01\n") +
        (stable ? "#define STABLE_AMBIENT\n" : "") + source;
    ComPtr<ID3D11ComputeShader> cs[2];
    for (int i = 0; i < 2; i++) {
      ComPtr<ID3DBlob> blob, err;
      HRESULT status =
          D3DCompile(code.data(), code.size(), nullptr, nullptr, nullptr,
                     i ? "mean" : "keep", "cs_5_0", 0, 0, &blob, &err);
      if (FAILED(status) && err)
        puts((char *)err->GetBufferPointer());
      CHECK(status);
      CHECK(d->CreateComputeShader(blob->GetBufferPointer(),
                                   blob->GetBufferSize(), nullptr, &cs[i]));
    }
    D3D11_BUFFER_DESC desc = {160, D3D11_USAGE_DEFAULT,
                              D3D11_BIND_CONSTANT_BUFFER};
    ComPtr<ID3D11Buffer> cb, buf, read;
    CHECK(d->CreateBuffer(&desc, nullptr, &cb));
    ctx->CSSetConstantBuffers(0, 1, cb.GetAddressOf());
    std::vector<Color> zero(220000);
    D3D11_SUBRESOURCE_DATA data = {zero.data()};
    desc = {UINT(zero.size() * 16),
            D3D11_USAGE_DEFAULT,
            D3D11_BIND_UNORDERED_ACCESS,
            0,
            D3D11_RESOURCE_MISC_BUFFER_STRUCTURED,
            16};
    CHECK(d->CreateBuffer(&desc, &data, &buf));
    ComPtr<ID3D11UnorderedAccessView> view;
    CHECK(d->CreateUnorderedAccessView(buf.Get(), nullptr, &view));
    ctx->CSSetUnorderedAccessViews(1, 1, view.GetAddressOf(), nullptr);
    desc = {16, D3D11_USAGE_STAGING, 0, D3D11_CPU_ACCESS_READ};
    CHECK(d->CreateBuffer(&desc, nullptr, &read));
    UINT words[40] = {};
    words[17] = 1;
    words[38] = 1;
    float follow = .04f, forward = 1;
    memcpy(words + 8, &follow, 4);
    memcpy(words + 30, &forward, 4);
    // Baseline, flash, steady lamp, broad source, missing camera, RT,
    // camera cut and a stale history sample. One step is 55 ms as in #197.
    int samples[] = {0, 1, 0, 1, 1, 0, 5, 0, 1, 0, 1, 0, 1, 0, 1};
    float y[15];
    for (int i = 0; i < 15; i++) {
      float pos = i == 12 ? 20.f : 0.f;
      memcpy(words + 32, &pos, 4);
      words[6] = samples[i];
      words[15] = i + 1;
      words[39] = 55 * (i + 1) + (i == 14 ? 200 : 0);
      words[38] = i == 10 ? 0 : 1;
      words[17] = i == 8 ? 0 : 1;
      ctx->UpdateSubresource(cb.Get(), 0, nullptr, words, 0, 0);
      for (int j = 0; j < 2; j++) {
        ctx->CSSetShader(cs[j].Get(), nullptr, 0);
        ctx->Dispatch(j ? 1 : 8, j ? 1 : 9, 1);
      }
      D3D11_BOX box{0, 0, 0, 16, 1, 1};
      ctx->CopySubresourceRegion(read.Get(), 0, 0, 0, 0, buf.Get(), 0, &box);
      D3D11_MAPPED_SUBRESOURCE m;
      CHECK(ctx->Map(read.Get(), 0, D3D11_MAP_READ, 0, &m));
      Color c = *(Color *)m.pData;
      ctx->Unmap(read.Get(), 0);
      y[i] = .2126f * c.r + .7152f * c.g + .0722f * c.b;
      printf("%.4f ", y[i]);
      if (!std::isfinite(y[i]))
        return 2;
    }
    puts("");
    if (y[0] < .029f || y[2] > .031f || y[4] < .65f || y[6] < 3 ||
        y[8] < .65f || y[10] < .65f || y[12] < .65f || y[14] < .65f)
      return 3;
    if (stable ? (y[1] > .09f || y[3] > .09f) : y[1] < .65f)
      return 4;
  }
}
