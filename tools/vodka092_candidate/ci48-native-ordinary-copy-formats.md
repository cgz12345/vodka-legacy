# CI48: ordinary DXGI copy format compatibility

The texture CopyResource, texture region, upload-footprint and readback-footprint routes now refuse known incompatible ordinary uncompressed colour type families before recording. Preserve the documented R9G9B9E5 shared-exponent copies to/from R32 integer and check their equal texel geometry. BC/planar/depth and unfamiliar reinterpretation cases deliberately retain their prior handling rather than infer an incomplete rule; this is not an exhaustive DXGI compatibility predicate. No driver query is added.

Reference: [Microsoft D3D12 CopyResource restrictions and reinterpret copies](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/nf-d3d12-id3d12graphicscommandlist-copyresource), [CopyTextureRegion](https://learn.microsoft.com/en-us/windows/win32/api/d3d12/nf-d3d12-id3d12graphicscommandlist-copytextureregion).

Exact extracted native geometry fixture passed (same family, mismatched plain colour, shared exponent, and unchanged BC/planar cases); Windows CI and real GPU tests remain separate.
