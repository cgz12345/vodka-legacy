# CI58: CPU RTV/DSV descriptor address lifetime

- CPU target heaps with layer-owned allocations are tracked separately from shader-visible heaps. The existing read takes a heap-lifetime guard, verifies exact relative descriptor stride and bounds and heap kind, and reads the actual owned record while destruction cannot free the allocation. No driver query or kernel read for that route.
- Externally placed or unknown CPU slots use the existing safe title-memory reader instead of blindly dereferencing their raw address; unreadable addresses, wrong record tags and overflow refuse. This does not create generation/ABA or concurrent-descriptor-write guarantees. Existing title synchronization still owns descriptor writes. External-read performance remains unmeasured.
- Native fixtures cover actual owned heap slot/kind/alignment and registry removal, inaccessible external address, end overflow and a valid external positive null record. Scoped Windows normal typecheck passed 1m07s and diagnostics 1m14s, native test execution pending CI; no real GPU stability or FPS claim.
- Base b25b489f416352f223c37af9811f81161bd66164, output 39086b2c0f992cb8bff809fafceaf89b903a2612.
