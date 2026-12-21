# Experimental mesh vertex fast path

Based on Carl Llewellyn's GPL-3.0 LARP fork: [compiler prototype](https://github.com/Carl-Llewellyn/larp/commit/78956db), [indexed variant](https://github.com/Carl-Llewellyn/larp/commit/1d60aae). The original NoMesh compute/unpack path remains the default.

- The compute shader writes packed primitive records and native index triples; vertex exports are recomputed in a vertex shader instead of written to the intermediate UAV.
- Indexed draws reuse vertices when the pixel signature permits. Per-primitive/corner weights require the corner-based variant; cross-corner attributes use the existing fallback.
- Shared memory, wave communication not proven local, side effects, resource interface changes, unavailable DXIL validation, and rejected root signatures or PSOs prevent selection. Wine, debug record clearing, and insufficient index capacity retain the baseline path. Counted and multi-record indirect draws require a validated slot-map interface. When the whole-triangle position guard is enabled (Windows AMD by default), fast selection requires a validated generated geometry shader with supported raster signatures.
- Uses output and compact buffers, bounds dispatches against both allocations, and transitions both resources explicitly. Single-record indirect preparation writes both compatible draw-argument layouts with a zero final word; fast selection cannot shrink the baseline group capacity.
- On guarded hosts the geometry shader checks all 12 position components before rasterization and emits a finite offscreen degenerate triangle on failure. Unsupported system semantics or unknown pixel interpolation fall back. Indexed mode reserves vertex ID zero for culled primitives on both vendors. The experimental fast paths are not batched. Recomputed vertex work and additional synchronization may offset bandwidth savings.

## Local validation

The shader unit suite passed on Linux; Windows-target Rust type checking is possible with the D3D12MA C++ build temporarily omitted and BLAKE3's pure feature. Neither verifies Windows linking, DXIL signing on a real driver, GPU output, nor performance.

## Windows A/B test

Use identical game scene, stream budget and settings, the D3D12 debug layer, GPU-based validation, and DRED; measure frame times, GPU time, selected pipeline count, and visual differences.

```powershell
$env:LARP_MESH_FAST = '0'
# Run the existing launcher and record baseline.
$env:LARP_MESH_FAST = '1'
# Repeat; search the log for "mesh fast pipeline accepted" and "mesh fast direct executed" or "mesh fast indirect executed".
Remove-Item Env:LARP_MESH_FAST
```

Keep the opt-in until GPU validation, image comparison and measured performance show the selected path is safe and beneficial. Promote automatic selection only after those gates; otherwise remove the experiment.

See [cross-project audit and switch regression matrix](nomesh-cross-project-audit.md) for the complete source audit, measured CPU microbenchmark, scratch-pool sizing, and Windows release gates.

Physical AMD compatibility and performance are not confirmed. On AMD, test the default-on position guard and both experimental switches independently; do not turn off the guard just to force a fast pipeline. The offscreen WARP fixture compares the generated guard geometry stage against the reference for finite and nonfinite triangles.

## Vodka 0.8.10 development: compare the single-wide path

[Old Wolf's mesh as vertex shader change](https://github.com/bymsec/victory-rx580/commit/84b3f22a89535d6eab09f2cdc632f886029e07a2)
suggested testing our existing index-only vertex recomputation on indirect
draws using the default single-wide coverage. No Old Wolf code is imported.

Wide recomputation now follows fast mesh eligibility. Compare with `LARP_MESH_FAST_WIDE=0` on the
same warmed save, at the same resolution, with frame generation off. Both
runs should keep the ordinary single-wide launch settings and the same
`LARP_MESH_FAST` value. The existing pipeline validation, AMD triangle
position guard, and read-only/batch-safe checks still apply. Counted draws,
multiple chunks, and draws that do not fit the index or output buffer stay
on the baseline. No geometry groups are skipped to fit the faster path.

For confirmation, collect DRED only in a separate diagnostic run: look
for `mesh fast indirect prep ... wide=true`. The first-use log
`mesh fast indirect executed` also carries the wide field. Record
same-scene native frame times and compare silhouettes, shadow boundaries
and moving objects. There is no
Polaris frame-rate result yet.

### Wide dispatch capacity and flicker regression check

The previous wide experiment fed the narrow 8 MiB / 4096-group cap to an
already merged draw. This rejected legal calls before testing the real
scratch allocation; the 2 MiB index slot could reject additional calls.
With `LARP_MESH_FAST=1` and `LARP_MESH_FAST_WIDE=1`, a 32 MiB output slot
can now use its full bounds, and requests an 8 MiB index slot instead of
2 MiB (48 MiB additional at eight slots). If memory is tight, it retries
the normal index allocation before changing the ring. No geometry cap is
increased: an eligible fast draw must match the baseline's entire range.
The ordinary fast path's capacity, small dispatch modes, and validators
are unchanged. Paired/four/eight/unsafe or too-large calls stay on the
ordinary path.

Compare both runs on this same dev build, using the ordinary launcher,
`LARP_MESH_FAST=1`, `LARP_MESH_INDIRECT_SPLIT=4`,
`LARP_MESH_WIDE=2`, `LARP_MESH_HALF_CHUNKS=0`,
`LARP_AMBIENT_STABLE=1`, and `LARP_AMBIENT_TINTED_FILL=1`.
Run A with `LARP_MESH_FAST_WIDE=0`, B with it set to `1`.
Leave custom scratch size/group cap/compact overrides unset. Keep FG
off and use the same warmed save and cache workflow. In B, verify
`mesh wide fast path active` and track `fast_wide` and
`fast_wide_cap_miss` in `mesh_emu/frame` output. No hits means the fast
path was not measured. Check output, index and ring sizes in the launch
log; physical GPU performance and flicker are not validated by CI.

Separately, with fast-wide off, compare `LARP_MESH_WIDE=2` versus
`LARP_MESH_WIDE=0` (otherwise identical). This checks the one-wide vs
four-chunk profiles, including their scratch layout changes; confirm
coverage before attributing differences to dispatch overhead. Compare
the exact flicker-prone objects as well as native frame times. Do not use
a one-chunk rollback as a production optimization.

## Coverage regression checks

Wide recomputation follows the existing fast-mesh eligibility policy.
The switch alone does not enable fast mesh on unsupported configurations.
Use the same fast setting in every run. Compare the following cases
after warming the same scene, with frame generation disabled.

| Case | LARP_MESH_INDIRECT_SPLIT | LARP_MESH_WIDE | LARP_MESH_FAST_WIDE |
| --- | --- | --- | --- |
| Coverage control | 4 | 2 | 0 |
| Vertex recomputation | 4 | 2 | 1 |
| Narrow diagnostic | 0 | 2 | 0 |

The narrow diagnostic can drop groups and bring back flicker. A speed
gain there may reflect less visible geometry. The narrow mode also changes
the scratch ring. Record both the frame time and whether objects vanish.

For counted single-record draws, run the mesh coverage harness with
`--counted` after the source path. It tests PREP_SOURCE including an empty
counter with a nonzero argument. For UMA devices (#254), the scratch
allowance now uses up to a quarter of the local DXGI budget, capped at
512 MiB. Verify the chosen slot size in the runtime log.
## Ray tracing comparison on DXR hardware (#255)

From the extracted Windows package run `./Play-LARP-NoMesh.cmd -RayTracing off`
or `./Play-LARP-NoMesh.cmd -RayTracing hardware` in PowerShell. The option
applies to the command-line launcher. The graphical launcher still chooses
hardware tracing on supported cards. Off keeps DXR bindings valid with an
empty acceleration structure. Check reflections and lighting before using
this mode for play. No FPS gain is guaranteed.
