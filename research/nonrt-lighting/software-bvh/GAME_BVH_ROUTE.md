# Native title-BVH route for hybrid SSGI (Dec 25)
 
Reference: [gleb4456/LARP-no-rtx-fix PATCH-soft-rt.txt](https://github.com/gleb4456/LARP-no-rtx-fix/blob/main/PATCH-soft-rt.txt), GPL-3.0-or-later. Inspected source ZIP at commit 98e1e6f9ea656d064002103481ab87e53d761d2e. Its software-RT switch bypasses host-RayQuery substitution in `emit/sites.rs`, preserving the console shader's own traversal and the existing `emit/intersect.rs` ALU node test. AURA's own README instead describes clean miss-all, so it is not evidence of real software hits.

Our pinned source already has the equivalent low-level title BVH implementation: 4-way fp16/fp32 box tests, sorting network, triangle test, title-memory address translation. Do not duplicate it blindly. Crucially, the reference ZIP still hooks the four build/rehydrate/copy/prebuild functions; build and rehydrate return early if ready() is unavailable. Our intentional RT-miss mode also returns minimal OFF_SIZE. The switch alone therefore does not establish that current TLAS/BLAS data exists, is in native format, or is up to date. Reference claims about real-game lighting are unverified. No binaries downloaded or run.

## Integration sequence

1. Separate diagnostic metadata opt-in: LARP_SOFTWARE_BVH_CAPTURE_STATS=1, no title-world buffer writes. Count sampled title build/rehydrate and instance descriptors, packed-format incidence, static opaque candidates. Two pure Rust fixtures verify diagnostic sampling and basic metadata gates.
2. Establish actual title BVH memory provenance: verify existing builder/rehydrate/compaction hooks, original DLL's ability to operate in the current layer, exact raw node address translation, live TLAS instance transforms/masks, allocation epochs, GPU copy/fence coverage. Do **not** unhook the builder or switch off safe miss mode before this.
3. Native-format node/ray fixture against the existing `larp-shader/src/bvh.rs` CPU reference and translated `emit/intersect.rs`. Test invalid pointers, both box precisions, leaf indices, transform/instance/closest hit and conservative unknown. A missing or malformed node is unknown, never a light-visible miss.
4. Integrate bounded low-resolution SSGI fallback: first run screen-space finite-thickness/previous-depth validated estimator; only request sparse visibility when screen information is unknown and a complete, current scene subset is proved. Track coverage and report per-pass times. Never use partial-geometry misses as complete visibility; suppress double counting. Keep default OFF, preserve ordinary ray-miss and native DXR.
5. Keep our independent original software-BVH implementation as a fallback/benchmark when the title BVH cannot be recovered; no forced full-frame BVH. WARP native independent GPU traversal passed 4,109 checks in run 51787720606 (not a gameplay test).

## Native builder capture probe implementation

Separate developer-only `LARP_TITLE_BVH_BUILD_PROBE=1`, requiring explicit `LARP_RT=off` and `LARP_RT_MISS=1`, keeps the original title four DLL calls and exact title allocator/free behavior; startup refuses if original imports or verified detours are missing. A bounded allocation-lifetime ledger tracks outer ranges without claiming inner arena leases; builder spill stages are now queued only in this mode and lookup readiness is reported. GPU completion and correctness remain unproved. Clean-miss rendering is deliberately preserved; this is **not** the requested final hybrid and not a game-play package. An independent native-format 4-way box/triangle WARP fixture and standalone reflection confidence test now exercise intermediate compute data, not actual title BVH availability.

## Header / sparse request interface

`LARP_TITLE_BVH_HEADER_PROBE=1` is an additional diagnostic atop the native builder probe. At most 16 exact 128-byte readbacks are recorded behind a same-list GPU write receipt in live tracked allocator storage, using the existing D3D12 readback/fence and lifetime mechanisms. No raw game bytes are persisted; only nonzero word counts and tentative pointer kind/coverage are logged; stale allocation generation and abandoned lists reject. This does not prove TLAS reachability.

`LARP_AMBIENT_SSGI_BITMASK=1` plus `LARP_AMBIENT_SSGI_BVH_REQUESTS=1` writes at most one five-meter world-space query per 80x45 probe from an unoccupied angular sector. Requests (origin/valid, direction/range, exact frame tags and sector/slice) use the unused high part of the existing probe buffer and are invalidated on stale or bad camera/history. Selection cannot double-count an occupied SSGI sector. No traversal or addition to lighting yet; consumable only by a subsequent coherent native-BVH query with complete coverage.

The title's actual TLAS **build input** consists of 64-byte instances (see rt::job and INSTANCES), distinct from opaque native TLAS node layout. Added strict inverse-affine decoder and sampled 16 instance descriptors per native metadata census, count-only diagnostics. Preserves the ray parameter through nonuniform scale; rejects zero/unaligned address, nonfinite/singular transform, nonopaque/unknown flags, and does not assume BLAS opacity or scene completeness. A useful route is to preserve native BLAS nodes and the game's own instance list with validated generation/fence, avoiding reconstruction of the opaque TLAS node format. The independent synthetic native-format GPU fixture now also accepts the actual output request file from the WARP SSGI planner, but still does not prove game-scene traversal.

## Integrated experimental runtime (real game data gated)

`LARP_TITLE_BVH_SSGI=1` with explicit `LARP_RT=off` and `LARP_RT_MISS=1` selects the original title builder and enables SSGI request planning plus actual partial native BLAS/instance occlusion inside Ambient Resolve. Original ray sites otherwise remain clean misses. The title's allocator provides exact suballocation size; verified GPU readbacks retain bounded in-process BLAS snapshots (max 1 MiB per, 16 MiB total). Exact opaque input triangle count and bounds/tree validation are required; ambiguous/corrupt candidate native root is rejected. Current original instance table must have matching generation and verified input/readback (identical confirmed input hash may be reused across a rebuild), and live BLAS generation. Instance transforms use verified inverse-affine matrices, mask 0xda, conservative world AABB, and exact private ranges; scene uploads cap 128 instances/8 MiB. The actual runtime compute shader reads SSGI unknown-sector requests after its UAV barrier, rotates 1/4 probes per frame, bounded 5m/256 visited nodes/32 candidate instances, produces only confirmed opaque hit or UNKNOWN; incomplete scene never claims clear visibility. Normal raise uses exact frame-tag and depth-compatible bilinear weighting, reduces only its own estimated diffuse contribution by at most 12%, preserving original title light bound. If actual title builder, scene receipts, or GPU query unavailable, the existing SSGI estimate is preserved. No automatic DXR path, no real-game result yet. `LARP_TITLE_BVH_QUERY_STATS=1` bounded optional GPU result readback counts actual known hits, unknown and invalid. The independent native-instance and exact runtime HLSL WARP fixtures verify the math/ABI, not original game scene proof. Keep experimental flag OFF for public users.

### V100 builder-probe follow-up (2026-12-25)

The exact f7db682 V100 probe report under
`tests/reports/vodka-092-v100-1225-bvh-builder-probe/` confirms builder PSOs
were ready and original CPU calls returned, not that the GPU generated valid
structures. The progress sampler logs at powers of two; the last ready
lookup reached 8192, not merely 18 actual lookups. The second world frame
took 29.67 s and the title raised CPU 0xC0000005; there was no GPU-device-loss
report. `LineWait at 0x8` is WHY_MOST (in-flight list/Present backpressure),
not PSO compilation. Shadow warnings kind 5 mean copyback could not merge
bytes into title memory which no longer existed. A zero-length raw UAV is
intentionally represented as null; the report alone does not prove it
should be extended to the resource's remaining memory.

The follow-up candidate makes only original builder submissions strict:
mark their actual direct/indirect compute and original calls (including
copies) with native-list and RT-write receipts; settle older flights before
that submission and its writes after it. Other submissions retain their
normal late/async path. The original builder's opted-in shader translation
now defaults to global-coherent UAVs and its existing device atomic fence
on every vendor. Direct dispatch and landing counters distinguish a PSO
lookup from actual recorded compute work. The compile-time switch and
runtime marker are isolated from the stable/default path. This is a
hypothesis-driven safety change, not a verified fix for the access
violation; real V100 entry, frame time, and valid native scene receipts
remain necessary. Do not interpret an unknown fallback as scene coverage.

### Copy/compact producer provenance and packet reuse

This follow-up does not replace the already downloadable d588c88 test
artifact. It addresses scene coverage and safety while that exact build
awaits a V100 gameplay check. Clone/compact of a live, disjoint opaque static
BLAS may create a fresh destination receipt with the source's verified
triangle-count claim, but never reuses the source's CPU bytes or root
offsets. A copied destination has to pass its own tracked allocation,
same-recording GPU write declaration and post-completion graph check.
Unsupported modes, overlapping ranges, TLAS copies and unproved write
regions stay unknown. GPU-owned native builder resources now record producer
ranges without asking for title-memory copyback.

The old overlap predicate was only an intersection test, not complete
coverage. The new capture clips and retains the producer range union:
the root field, each traversed pointer and referenced bounding box, and
every referenced triangle vertex must be covered. This still denotes
declared writes, rather than a claim each byte was actually stored.
Malformed candidates cannot evict good snapshots. Top-level header evidence
must have a plausible nonzero node field and a current receipt; unrelated
outer-arena changes no longer invalidate a current exact receipt.
Builds and copies share a small per-frame cap (max four BLAS snapshots /
2 MiB, plus two TLAS headers), and an identical verified TLAS rebuild keeps
the same immutable upload cache key.

The extracted, unchanged pure production code (ledger, node and instance
decoders, packet and capture budget) passed 10 Rust CPU tests, including
overlapping/stale copies, uncovered root and vertex bytes, bounded admission,
and reuse across identical TLAS generations. Windows build and actual
title integration remain to be verified.
