# CI66: lazy inline raster state snapshots

- Previously even native or immediate draws cloned viewport/scissor arrays before the mesh defer accessor could reject them. Construct a deferred change only after the actual pending batch is known. Use single-element inline payloads and a single inline outer queue, spilling larger arrays/queues unchanged. Exact OM order, empty arrays, float bits, viewport/scissor values and flush replay are preserved. No calls coalesced, GPU scheduling and geometry unchanged.
- Actual extracted production container using ABI-equivalent native viewport/RECT types and matching smallvec 1.16.6: state test 1/1; counting allocator immediate viewport+scissor 2→0, single deferred change 2→0, two deferred changes 3→1, two viewports in one change 2→1 allocations. The outer payload grows 24→56 bytes in the fixture (32-byte per pending draw tradeoff). These isolated CPU allocations are not measured game FPS.
- Scoped Windows runtime/diagnostics typechecks 32.94s / 38.06s passed. Native execution and hardware performance still pending.
- Base 9ce6d2f958cf89b35d0b5c7260185d4af7008c2f, output 9bd0941921fdbd37022466ec3312870dd054063e.
