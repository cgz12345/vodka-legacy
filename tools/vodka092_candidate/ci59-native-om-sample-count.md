# CI59: actual native OM attachment sample count

- Cache the actual native sample count of live RTV and DSV attachments at OM binding, using already cached native resource geometry. A mixed physical attachment sample count or invalid zero count refuses the set before recording an incompatible OM command.
- Before native or emulated graphics use, require the actual live count to match the selected built pipeline's sample count. Null outputs are not native resources and no-live-target passes are not forced to one sample. No new GPU query in draws.
- Microsoft [VulkanOn12 D3D12 specification](https://microsoft.github.io/DirectX-Specs/d3d/VulkanOn12.html) describes the existing sample-count compatibility rule. This change checks only proved actual counts, not invented format/quality or attachment-count requirements.
- Extracted actual pure fixture 1/1 passed; fresh scoped Windows checks normal 26.70s and diagnostics 27.04s passed. Native GPU execution and measured performance pending. No specific report proven solved.
- Base 39086b2c0f992cb8bff809fafceaf89b903a2612, output 7813a973d177c204f0b7c4b32ab4e80baf66e50d.
