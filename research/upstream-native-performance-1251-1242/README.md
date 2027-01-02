# Native performance changes: source-level applicability review

The target remains released Legacy / Continued 1.1.3 on old GPUs. The
review uses the exact official v0.10.2 archive SHA-256
`8b237914d25aefcf44ef7c0eafc6e24d3936a750149442df442d6872a6827ea2`.

## [Native PR #1251: layout/entry/barrier scope](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1251)

Head `96efdc6ebd2ef5d90ca02b11c94c3cf7b9b3d3af`, diff SHA-256
`b62ce74f6525bf2af82a8b26fb191720a73223b401373790aac9eaa4a8de72a8`.
Native narrows Home layout access to shaders/copy, defers layout entry,
avoids redundant global barriers when all affected subresources have a
specific Written-to-Home transition, and removes redundant ray barriers.
Author reports RTX 3090 Ti benchmark changes across several simultaneous
optimizations (including Twins and compute) with hardware RT enabled.
That does not isolate an FPS gain for Legacy NoMesh.

Legacy does not have this Native `Tracker` layout state machine. Its emulated
mesh batch uses old-style ResourceBarrier UAV ordering, a shared output
arena, explicit indirect-argument transitions and an independent immediate
split path. It already supports `LARP_MESH_SCOPED_BARRIERS=1` (Vega-J1
default only), collecting explicit known argument resources, with global
fallback for unknown resources/capacity. The first immediate group
deliberately retains broad ordering of earlier title UAV writes; only later
read-only split chunks may narrow. This protects RDNA1, including args
produced by compute. #388 recorded very high global barrier counts, but
also no actual fast path and many refused vertex translations; neither a
Native ray barrier removal nor flipping the existing scoped-barriers default
proves a safe performance fix on 67df. Do not remove a Legacy first/prep
barrier or change the AMD defaults on this evidence.

## [Native PR #1242: retained-texture cap and sharded live map](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1242)

Head `8dc89bed671edf4c8257aa76c30847c1ed8e9ac3`, diff SHA-256
`dbcd551ecc1e4e6c69e8bae07901eb788f3e135924581d5ff580b3d96d95a1ca`.
Adapts Tequila v1.1.0 retention on cards whose budget exceeds 12 GiB: the
old Native cap is 128 MiB, the new 320–1536 MiB cap uses 2.5 GiB free room
after subtracting already-kept bytes; existing idle-room admission still
limits it. The Native live map can shard into 32 cache-line-padded locks.

Legacy already has a dynamic kept-mip ceiling derived from the effective
target (128–512 MiB), an exact checked explicit `LARP_KEPT_MIPS_MB` cap,
FG headroom/deficit and burst pressure controls plus separate texture-read
shards. The Native change preserves the 128 MiB limit for <=12 GiB, so
it does not directly solve the common 4–8 GiB Legacy geometry/VRAM failures.
Larger retention would be a higher-memory optional experiment, not a
default: #389 documents a separate severe live-SR alias OOM, and cached
object accounting is not equivalent to GPU residency. The Native lock map
also differs from Legacy's lifetime/mip and ordered texture events.
No direct port to default paths without a matched hardware benchmark
demonstrating retained-cache benefit and memory/ordering safety.

No code, version, cache, or release changes from these two reviews.
