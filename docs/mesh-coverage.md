# Diagnosing intermittent mesh loss

Set `LARP_MESH_INDIRECT_SPLIT=4` before launch to process up to four chunks
of an eligible single-record indirect mesh draw. Use `2` to reduce overhead.
Unset the variable or use `0` for normal rendering. The original `1` diagnostic
covers the entire legal range and may be very slow.

Each chunk costs work even when empty. Counts above the chosen capacity
are still truncated. Multi-record draws, unsafe shaders and shaders that
require an unavailable group offset retain the original path. Compact,
indexed and counted draws use immediate submission when splitting.

For a visual comparison, use the same camera and shader pack with the
variable set to 0 and 4. Check whether distant geometry disappears as
the camera turns. Record frame time separately.

## Offline check

From an x64 MSVC developer shell, replace SOURCE with the prepared Vodka tree.

```bat
cl /EHsc /std:c++17 tools\test-mesh-coverage.cpp d3d11.lib d3dcompiler.lib
test-mesh-coverage.exe SOURCE\crates\larp-gpu\src\mesh_emu.rs
```

The harness runs the embedded PREP_FAST shader on D3D11 WARP. It supplies
chunk offsets manually and checks single, four-chunk and full coverage.
It does not exercise D3D12 command recording or game rendering.
