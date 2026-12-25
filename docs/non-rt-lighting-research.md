# Non-RT indirect lighting research

This is an experimental branch of the lighting investigation, not a new default or a claim of game-side correctness. It uses independent box-scene geometry and CPU one-bounce cosine-weighted ray tracing as a reference. No original game assets are used.

## References and scope

- [AMD FidelityFX SSSR](https://github.com/GPUOpen-Effects/FidelityFX-SSSR): MIT library and sample, hierarchical depth traversal and spatiotemporal reflection denoising. Study its traversal and confidence, not a drop-in replacement for the title's existing SSR.
- [UnitySSGIURP](https://github.com/jiaozi158/UnitySSGIURP): MIT implementation for Unity URP; a useful integration reference, but its renderer and resources differ from LARP.
- [Godot SSIL](https://docs.godotengine.org/en/stable/tutorials/3d/global_illumination/introduction_to_global_illumination.html): a secondary screen-space GI technique; it uses previous-frame radiance and is limited by visibility.
- [Screen Space Indirect Lighting with Visibility Bitmask](https://arxiv.org/abs/2301.11376): a horizon-based alternative that models thin-surface visibility, worth a separate implementation/comparison.
- [Microsoft D3D12 Raytracing Fallback](https://github.com/microsoft/DirectX-Graphics-Samples/tree/master/Libraries/D3D12RaytracingFallback) and [AMD Radeon Rays](https://gpuopen.com/radeon-rays/): compute-oriented ray intersection references for a future world-space software tracer. The former is no longer actively maintained by Microsoft and neither is a direct replacement for DXR 1.1 inline ray queries.

No third-party source was copied into this prototype.

## Current problem

LARP's RGB directional probe gather considers every pair of a 64x36 radiance grid and 160x90 receiver grid (33,177,600 pair weights each invocation). Distance and projected area affect the weights, but there is no visibility test along the connecting segment. Separate depth AO and a room-average term soften the resulting light, but the room mean can still leak across a wall. The diffuse and reflection passes can each perform a gather.

The existing radiance grid uses the last frame's screen-space radiance. Current depth and stale radiance need not be geometrically aligned. The current adapter also does not expose matching prior depth and camera transforms to the ambient pass; its Radiance role supplies the radiance view as a placeholder for depth. Finding the exact appropriate depth and camera data at the right stage is a required integration step. FSR/DLSS capture motion and depth later; those resources must not be assumed to belong to the resolve being recorded.

## Prototype

`tools/lighting-visibility-fixture.py` compares the production-like baseline with reduced grids, soft visibility tests, a cosine-hemisphere screen tracer, a tracer restricted to the existing 64x36 RGB cache, and a history-reprojected tracer. Each probe emits up to 24 rays with up to 20 depth evaluations. A crossing of the visible depth layer is accepted only inside a finite thickness band after a prior sample in front of that layer. The result is depth-aware upsampled and combined with the existing estimate by its hit fraction; unresolved rays retain the fallback, and the existing safety floor is retained. The reprojection experiment rotates a visible hit into the previous camera, validates the corresponding previous depth, and samples the old cache there.

`tests/d3d12-repro/lighting_screen_ray.hlsl` is a standalone shader kernel, with and without `USE_HISTORY`. It reads reverse-Z depth and the existing cache, and writes weighted RGB and valid-hit fraction per 80x45 probe. Its history variant accepts prior depth, a row-vector current-to-previous view transform, and prior projection parameters. The Python implementation additionally performs bilateral upsampling and fallback blending. The HLSL kernel is intentionally not attached to production rendering, and scheduled compilation in the Windows workflow is not proof it has passed. The host-side resource ownership, barriers, exposure domain, correct camera matrices, dynamic-object motion vectors, and output integration still require verification.

## Results

The error is the existing fixture's combined log-luminance and chromaticity error (lower is better). The static standard suite has ten scene/view pairs, 96x54 pixels, 128 reference rays per pixel, six development cases and four holdouts. The higher-resolution suite uses six distinct views at 192x108 and 96 reference rays per pixel. Motion uses five camera angle changes with previous-frame radiance, current depth and 96 reference rays per pixel.

| Profile | Development 6 | Holdout 4 | 192x108 6 | Motion 5 |
| --- | ---: | ---: | ---: | ---: |
| Current | 0.96875 | 1.48844 | 1.13543 | 1.31166 |
| Half receiver grid (80x45) | 0.96854 | 1.48865 | 1.13743 | 1.31072 |
| Coarse 32x18 sources and 80x45 receivers | 0.96942 | 1.49795 | 1.13844 | — |
| Coarse 16x9 sources, 4 visibility samples, 25% attenuation | 0.96368 | 1.50474 | 1.14055 | — |
| Hybrid 50%, full-resolution radiance (ideal input) | 0.94277 | 1.47756 | 1.12822 | — |
| Hybrid 50%, simulated 64x36 RGB cache | 0.94206 | 1.47817 | — | 1.31755 |
| Hybrid 50%, previous RGB cache with camera reprojection | — | — | — | 1.27910 |

The half-grid gather performs 8,294,400 pair weights, a 75% reduction in that kernel's pair count (not GPU-time or FPS reduction). The proposed tracer adds at most 1,728,000 depth samples plus normal reconstruction, upsampling and, for history, depth validation and reprojection. This does not measure GPU occupancy or memory bandwidth.

Simple attenuation regressed on alley and colored-room holdouts; it is rejected as a default. The hybrid improves mean static errors but also regresses the alley at yaw -48. The unaligned previous-radiance version increases average motion error; the reprojected variant improves average motion error by 2.48% and substantially improves the violet-room transition, but the alley remains 1.45% worse. No variant is approved for production from this synthetic evidence alone. The reflection probe resolution, actual title material-response and temporal flicker are not tested by these diffuse measurements.

## Reproduce

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/lighting-visibility-fixture.py --output lighting-calibration/visibility --samples 128
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/lighting-visibility-fixture.py --output lighting-calibration/visibility-hires --samples 96 --width 192 --height 108 --high-resolution
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/lighting-visibility-fixture.py --output lighting-calibration/visibility-motion --samples 96 --motion
python tests/d3d12-repro/lighting_visibility_test.py
```

Next integration gates: confirm static and moving camera matrices, cache exposure and resource lifetimes; reproduce the HLSL kernel on WARP/real D3D12 against the CPU output; measure moving-object disocclusion and thin walls; evaluate reflection misses independently; measure real GPU timings and title captures before enabling the method by default. Hi-Z traversal or visibility-bitmask sampling should be compared against the simple geometric depth steps rather than asserted to be faster without measurements. No exposure or phone shader changes are made.

## Production integration (follow-up)

The research prototype above has now been integrated into the default non-RT diffuse pass in `larp-gpu/src/ambient.rs`. This supersedes the earlier statement that the algorithm is a research-only kernel. It retains the old estimate only as the fallback for missing rays and missing or rejected history. No new player-facing setting is required.

- The diffuse gather uses 80x45 receivers. Reflection misses continue to use 160x90; the shared points readiness record carries the current grid dimensions so every consumer indexes the correct layout.
- The existing viewport hook is now registered independently of FSR/DLSS, including native TAA. Only a finite, orthonormal camera with a matching aspect ratio and a recognizable single-sample depth image can record valid history.
- The resolve records a separate 320x180 linear-depth snapshot and camera record. The radiance pass associates it with the RGB cache only when the recorded frame token, projection and camera agree. The next resolve accepts that history only on the adjacent frame, with bounded camera motion and projection changes. Missing, mismatched, out-of-frame, invalid and disoccluded hits contribute zero confidence; they do not erase the previous diffuse fallback.
- Each accepted ray hit is transformed from current view space into world space and then into the previous camera's view space. The previous depth is checked before reading the old radiance cache. A depth-aware four-probe interpolation mixes at most 50% of the valid-ray fraction into the current GI. The scene-adaptive minimum floor and original sky-light cap still run after the blend.
- Extra state remains inside the existing layer-owned UAV buffer (approximately 2.9 MB total versus 1.0 MB before). Layer uses are marked on each command list; the late-submission path waits on the other queue's last ambient-use fence, including depth-free reflection and air passes. Per-dispatch UAV barriers order the history snapshot, link, trace and resolve.
- Failure to create the optional history PSOs selects the full legacy gather; unsupported cameras still receive the 80x45 fallback when the PSOs exist. Native hardware ray tracing and explicit constant GI retain their former behavior.

The updated CPU fixture uses the same dithered, depth-aware four-probe sampling and applies the ray blend before the safety floor and sky cap. Results on synthetic geometry:

| Test | Legacy | New |
| --- | ---: | ---: |
| Six static development scenes (cached radiance) | 0.968746 | 0.942926 |
| Four static holdouts (cached radiance) | 1.488445 | 1.476522 |
| Five camera turns (reprojected cached radiance) | 1.311662 | 1.277621 |

The motion error improves 2.60% on average; one alley case remains about 1.19% worse, so this is not a universal physical correction. Transforming all of the fallback gather's source positions into the current camera was tested separately and rejected for production because it regressed the narrow-alley case by about 6.6% despite better mean error. The fallback can therefore still exhibit some screen-space leakage. Dynamic-object reprojection is limited to depth validation, not a full motion-vector field.

The production Windows tests now include the history camera validation, compilation of all actual ambient shaders, and a WARP test that extracts and dispatches the actual snapshot/link/gather/trace/raise source with a stepped depth image. The WARP test checks linked depth, probe-grid readiness, nonzero valid traced hits, radiance/confidence bounds, a nonblack diffuse output, stale-frame invalidation and debug-layer errors. These new GPU tests are wired into CI but have not been executed on this Linux research machine. The CPU unit tests, synthetic cases and clean upstream patch application were executed locally. The exact game-side shader ordering, camera record availability, actual GPU performance, and handset daylight behavior remain to be verified on Windows hardware.

### Independent reflection-miss audit

Run `python tools/lighting-reflection-fixture.py` to compare the production-style directional moment estimate (160x90 probing, default 0.75 strength and 0.45 mean hold) against exact mirror-ray intersections of independent synthetic geometry. Only ideal screen-space misses are evaluated: hits outside the camera, occluded by its depth buffer, or on the sky. The model reconstructs normals from depth; it does not simulate the title's actual reflection ray masks, roughness, exposure or HDR output. The uniform comparator uses 0.75 times the scene mean, while the zero comparator provides no added radiance.

| Scene | Screen-visible fraction | Directional RMSE | Uniform RMSE | Zero RMSE |
| --- | ---: | ---: | ---: | ---: |
| Warm room | 71.8% | 0.41384 | 0.43649 | 0.45610 |
| Occluded lamp | 67.7% | 0.10400 | 0.10609 | 0.10731 |
| Dark room | 71.8% | 0.00018 | 0.00019 | 0.00020 |
| Day outdoors | 25.8% | 0.33282 | 0.31266 | 0.46487 |
| Cool room | 71.8% | 0.85109 | 0.89583 | 0.92456 |
| Night outdoors | 25.9% | 0.00515 | 0.00457 | 0.00778 |
| Alley | 57.9% | 0.49470 | 0.48723 | 0.56172 |
| Violet partitioned room | 77.0% | 0.07046 | 0.05740 | 0.04332 |
| Black room | 71.8% | 0 | 0 | 0 |

The direction estimate helps several rooms, but neither it nor the uniform estimate is consistently better than zero in the partitioned holdout. The reflection fallback therefore remains unchanged. Missing off-screen content cannot in general be restored by a screen-space algorithm; world-space geometry and material data would be needed for a reliable approximation.

### Native SSGI scene packet cache follow-up

A validated native BLAS snapshot is immutable. Previously every ambient query
reassembled and hashed up to 8 MiB of BLAS bytes under the structure-ledger
mutex, even when the GPU upload key was unchanged. The experimental native
BVH path now retains shared immutable snapshot segments and digests the bytes
once at publication; the query recomputes its small scene identity and copies
the segments only on a GPU upload cache miss. Size, live receipt, frame-age,
opacity and partial-scene gates are unchanged. The identity now includes every
instance's BLAS span/root, including repeated references: otherwise a third
instance changing from BLAS A to already included BLAS B while retaining its
transform could reuse a wrong cached packet.

Nine isolated production ledger/BLAS/instance CPU tests passed with the pinned
BLAKE3 1.8.7 dependency, including a two-BLAS/three-instance cache-key
regression and shared snapshot ownership checks. This avoids a concrete
redundant CPU copy/hash operation but does not establish a measured game FPS
or quality improvement. Windows and real supported game checks remain pending.

### Bind the native scene to the real near diffuse trace

The previous experimental packet combined all recently validated top-level
snapshots. A live TLAS is not necessarily the one the title uses for diffuse
screen probes: the title also has far-cascade, leak-plug and unrelated ray
views. Combining them could treat wrong geometry as a known occluder.

The new capture records the exact near/opaque AS descriptor of eight
individually matched screen-probe trace shaders, verified against their
checked-in .compute.views and query-site notes (mask 0xda). It inspects the
bound shader-visible descriptor heap on the title pipeline, including the
no-RT path where the host skips the original walker; it does not claim that
the GPU's indirect count was nonzero. The native-original builder has its
own import hook, so the descriptor decoder does not require the host-DXR
hook to be active. Direct and deferred calls carry the title frame even
when the trace's viewport is unavailable. The spatial fallback's implicit
worker frame is not a valid binding receipt.

Only the exact current generation of the near descriptor observed for that
title frame can supply opaque BLAS data. Unrelated, stale, missing or
conflicting receipts fall back to screen-only instead of unioning TLASs.
If parallel list translation has not yet recorded the relevant binding
when the resolve is recorded, that query deliberately falls back; a
120-attempt meter distinguishes missing/conflicting binding from a bound
scene without a valid snapshot. This remains partial, bounded non-RT
occlusion, not complete ray-traced GI or guaranteed visibility.

Local checks: ten isolated production ledger/BLAS/instance tests (pinned
BLAKE3 1.8.7), four actual frame-receipt module tests with stubbed title
clock/camera, and all eight checked-in .compute.views bindings verified.
Regression fixtures cover two simultaneous TLASs, stale generation, missing
and conflicting same-frame observations, bounded history, and a valid
frame-only receipt versus a fabricated worker frame. The actual Windows
integration and rendering performance/quality still need validation.

### Verify TLAS input before the original call and at submission

A live typed AS binding and a valid readback header are insufficient if
the instance data is sampled after the original builder call from a
reused CPU pointer. The experimental path now records a bounded preflight
at the title's build/rehydrate entry (at most two TLAS candidates and
512 KiB total per title frame). The exact destination, original six-word
header, frame, materialized-buffer identity, CPU source/piece generation
and data digest must match after original recording. GPU-owned, fed,
pending-written, invalid/padding/replaced piece or local GPU-written
inputs do not supply CPU geometry. Read-only existing-shadow lookup never
materializes another buffer during verification. The submission-side
read checks the same source and digest again without interpreting a later
worker frame as the title frame.

Previously identical input digests may reuse a previously checked header,
but their scene receipt remains pending until this submission's read
matches; a failed check is sticky and never supplies opacity evidence.
Native builder/copy capture limits now use entry-frame stamps. Bounded
event logs identify why a CPU input could not be proved. This is still an
opt-in partial native BVH path: absent proof means screen-only, not a
forced ray-tracing path or a claim all GPU-consumed geometry is known.
The hardware performance and successful receipt rate need the real
candidate run.

Local verification: eleven isolated actual ledger/BLAS/instance/receipt
tests with pinned BLAKE3, three source-module CPU header/budget/piece
range tests, and six host-stub runtime tests (including an end-to-end
preflight/post/submission sequence with changed bytes, replaced shadow,
advanced frame, local GPU writer and refused submission). These tests
exercise the production pure code and mocked host APIs, not the original
DLL or game GPU. The Windows integration gate remains separate.
