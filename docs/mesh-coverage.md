# Diagnosing intermittent mesh loss

Development builds after v0.8.10 restore the v0.8.9 capacity by default. This can reintroduce flicker. Use Play-Vodka-Wide.cmd for the full coverage profile.

Set `LARP_MESH_INDIRECT_SPLIT=4` before launch to process up to four chunks
of an eligible single-record indirect mesh draw. Use `2` to halve coverage for diagnostics.
Use `0` for the old capacity. With both mesh switches unset, v0.8.10 uses one wide dispatch for eligible draws. The original `1` diagnostic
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

## Wide batches and ambient fill

The optional wide mode (`LARP_MESH_WIDE=2`) requests eight 32 MiB slots.
For four batches set `LARP_MESH_INDIRECT_SPLIT=4` and `LARP_MESH_WIDE=0`.
Add `LARP_MESH_HALF_CHUNKS=1` to split these into eight smaller ranges.
These options preserve total coverage on eligible draws.

With `LARP_MESH_INDIRECT_SPLIT=4`, set `LARP_MESH_WIDE=1` to request 16
slots of 16 MiB each. Eligible single-record batched draws use two double
chunks instead of four. Manual output size or group cap overrides disable
this mode. Smaller fallback allocations retain four chunks. Fewer slots
can increase batch flushes, so compare frame times on the same route.

Separately, `LARP_AMBIENT_TINTED_FILL=1` preserves more of the original
bounce color when applying the no-RT minimum light level. The Windows launcher enables tinted fill by default. Set it to `0` to compare.
