# Intermediate SSGI sparse BVH request planner

Apply ssgi-bvh-request-planner.patch to the exact replay source
vodka-dlss-fixture-replay/crates/larp-gpu/src/ambient.rs.
No default changes; requires BOTH LARP_AMBIENT_SSGI_BITMASK=1 and
LARP_AMBIENT_SSGI_BVH_REQUESTS=1 and the existing no-RT hybrid path.
This produces world-space requests; it does not traverse any BVH, consume
hits, or enable any title ray-tracing structure.

## Layout and lifecycle

The 160x90-capable points buffer already allocates 43,201 float4 elements.
With hardware RT disabled, the existing gather writes 3 * 80 * 45 = 10,800
elements, from 0 to 10,799, or fewer in optional small-grid mode. Readiness
occupies index 43,200. The sparse planner reserves the high tail
[32,400, 43,200) without touching readiness or changing bindings/size:

* probe = y*80+x, records 0..3599
* i = 32,400+3*probe, byte offset 518,400+48*probe
* points[i] = world origin xyz, numeric validity w = 1
* points[i+1] = world unit direction xyz, radius w = 5m
* points[i+2] = frame_lo/hi bitcast uint -> float; numeric slice/sector z/w
* invalid record = three zero float4s

The existing per-dispatch UAV barrier is required before a future consumer
reads any record. Consumer must run only when this exact request-enabled
trace was recorded and completed, reject wrong frame tags with asuint, reject
invalid/nonfinite vectors or ranges, and verify same probe convention. Never
consume as a persistent cache. It is not enough that the parent frame number
matches if Resolve was skipped or replaced. Multiple unrelated resolves in
one frame overwrite the tail: consume only immediately after the corresponding
trace, with prior UAV writes ordered. A disabled flag can leave this region
unused/uninitialized; the consumer must also be disabled then.

There are 3,600 potential requests, no append counter or races. Each trace
invocation clears its own record before history/camera/depth invalidation.
When the camera is invalid, the opt-in path now still dispatches the trace to
clear, then immediately exits without depth access. This adds at most 3x16x3600
bytes of clear traffic (172,800 bytes/frame), plus writes for valid requests.
Current output is identical because the new variant does not feed requests
back into SSGI radiance. Potential maximum request count 3,600, not necessarily
an appropriate final traversal budget; future consumer may compact and cap.
No additional depth/radiance samples are made by planner.

First-ownership extent comes from existing 8 by 32 mask: even geometrically
covered samples with missing historical radiance mark occupied sectors. A
candidate is selected only from bitwise NOT of occupied. The slice with most
unfilled sectors wins; ties maintain traversal order. In this slice the first
unoccupied sector at/above sector 16 is preferred, otherwise highest below.
Screen azimuth is projected onto the local normal tangent plane; sector center
q=(sector+0.5)/32 determines cosine elevation sqrt(q). Degenerate projected
tangents are rejected. Validate actual view-direction elevation quantizes to
the chosen sector, rotate by camera basis, normalize; origin uses the existing
normal-offset bias and view-to-world transform. It is a conservative request
from the **existing approximate sector scheme**, not proof of world occlusion
or that projected azimuth corresponds exactly to every offscreen sample.

## Reproduce / validation

    python sparse_request_fixture.py
    patch --dry-run -p1 -d /path/to/exact/replay < ssgi-bvh-request-planner.patch

The CPU mirror completed 2,000 seeded random candidates, all-covered/full,
four edge-sector cases, degenerate tangent, zero-reset and 10,800 disjoint
float4 indices. This is a CPU algebra/layout fixture, not HLSL proof.
The patch adds Rust sparse_bvh_requests_fit_unused_non_rt_points and an extra
cs_5_1 variant to ambient tests the_passes_compile. Run on Windows in project
checkout (native compiler, no user title files needed for these tests):

    cargo test --manifest-path crates/larp-gpu/Cargo.toml --lib ambient::sparse_bvh_requests_fit_unused_non_rt_points -- --exact
    cargo test --manifest-path crates/larp-gpu/Cargo.toml --lib ambient::tests::the_passes_compile -- --exact

If the first name is module-qualified in the test list, use
ambient::sparse_bvh_requests_fit_unused_non_rt_points with --exact, or drop
--exact for that test only.

## WARP execution fixture guidance

Use an actual WARP device and graphics/compute command queue, no game's assets.
Extract SOURCE from ambient.rs and compile the TRACE_DIFFUSE + SSGI_VISIBILITY_BITMASK
+ SSGI_BVH_REQUESTS cs_5_1 variant with the same root constants and descriptors.
Allocate points and cells exactly as production; seed all point elements with
a sentinel e.g. 77, UAV state; initialize cells to zero, history metadata and
radiance as specified below. Use a small synthetic reversed-Z depth Texture2D
with finite positive projection and dimensions. Bind depth at t0, a dummy image
UAV at u0, cells u1 and points u2. Dispatch (10,6,1), barrier/fence/readback.

Required cases:
1. camera_valid=0 (and separately history tag not adjacent): all 3,600 request
   records become zero; outside tail exactly sentinel.
2. camera_valid=1, identity orthogonal view basis, current frame 2, historical
   frame 1, matching projection/tan/aspect, near/far, cells[CELLS].a=1,
   depth planar at z=2m. Verify finite normalized ray for every valid record,
   radius exactly five, current tags correct, no memory write outside regions.
3. Set all prior radiance cells to positive finite RGB, fill prior depth
   matching current; then intentionally invalidate history depth everywhere.
   The generated request plan must not change merely because history RGB
   cannot be read; geometry still occupies sectors. The SSGI confidence may.
4. Run same fixture with regular SSGI bitmask (no request define). Compare
   TRACE cells bitwise or tolerance (depending compiler scheduling), confirming
   no radiance path change; its high points tail stays untouched.
5. Render synthetic near foreground plane, lamppost-like depth strip, uncovered
   background, verify no request marks a sector occupied by direct mask
   instrumentation. For exact proof expose 8 mask uints per probe in a
   TEST-ONLY readback buffer, not the production points layout.
6. Dispatch valid frame 2 then invalid frame 3 without clearing buffers
   externally; case 1 must erase all valid previous requests.
7. Repeat frame tags across 32-bit rollover, verify asuint recovers original
   tags (not floating comparison). Flag and ray are checked independently.
8. D3D12 debug layer: no GPU validation or UAV memory errors. Record WARP
   outcome; real AMD/NVIDIA GPU tests remain required before actual integration.

GPU fixture described, NOT executed on this Linux worker. No native builder
or traversal result is claimed.
