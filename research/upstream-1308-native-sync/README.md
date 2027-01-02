# Native submission synchronization PR #1308: Legacy applicability

Reviewed 2027-01-02 15:00 UTC. [Upstream #1308](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1308), reported base `702fdf9f`, exact diff SHA-256 `41481fa0ea22cc34fc8b2c9c8d9d196e2b413b94b0e4d6801edf4fa402aae0a3`. All eight changed files belong to `native/crates/hustler-pc/src/render/`; a strict apply to exact official source tree `64254516e68f8eda12054fb2be9fb9eebf2bf8f0` failed for all eight. The official 0.10.2 archive SHA-256 is `8b237914d25aefcf44ef7c0eafc6e24d3936a750149442df442d6872a6827ea2`.

The Native author reports RTX 5070 warm-cache ABBA city +0.88% frame-time improvement, static +0.62%, night fog approximately neutral, and improved low-percentile throughput. These are Native, not the Legacy mesh path. The author states the final rewind invalidation guard was added after the timing runs. Tests on the final PR were reported, but not independent Legacy verification.

## Source-level decision

| Change | Ordinary Legacy equivalent and boundary |
|---|---|
| Remove trailing global barrier from Native Tracker::leave | Legacy `crates/larp-gpu/src/barriers.rs` translates actual title barriers in title order, with a separate legacy-barrier route. Native Tracker enter/leave, Late and Screen ordering are not this algorithm. Do not remove the actual title barrier, or assume another list has a matching lead barrier. |
| Reuse mapper wait ticket, skip waits for background retired unmaps | Legacy `host.rs:18520–18580` submits tile mappings on graphics under submission lock, with prior-copy ordering and compute-flight safety on unmap; copy queue already deduplicates monotonic tile-fence waits. Native separate mapping queue and deferred idle unmaps have different ownership. Preserve the mapping and release protocol, including message 1047 protection. |
| Deduplicate followed Order::Wait | Legacy `host.rs:18286–18321` already deduplicates the other *host* fence per queue under a lock. Those host fence values are monotonic, unlike title memory fence values, which can rewind. `fence.rs:300–365` deliberately latches completed waits across a rewind. No address-level cache substitution. |
| Move per-signal SetEventOnCompletion to landed thread | Legacy relay worker already calls SetEventOnCompletion for the first unresolved retirement flight, on the worker itself (`host.rs:14280–14345`). The Native Signals late queue is not the Legacy relay. Do not move or suppress the Legacy CPU wait; it contains device removal handling and first-unconfirmed diagnostics. |
| Batch contiguous pair locks and validate queue kind before mutations | Native command-list pairs/leases differ from Legacy submission ownership. Native 0.10.2's separate, earlier bundled code also casts the list after marking a pair sent; this is not evidence of a failure in ordinary NoMesh. No change without exact native ownership/retirement tests. |

Texture paging is a separate mechanism: `residency/async_paging.rs:150–234` already deduplicates successful queue waits *per pending fence*, with retry/fallback after failed submission. Completed-fence reuse from #5441 was separately reviewed and remains opt-in. Native Mapper counters cannot be equated with Legacy residency queue waits.

## Evidence from already supplied player logs

Verified same archived log digests as the prior rebase review:

| Report | Last recorded cumulative paged | Paging refusals | Views waited | Paging queue waits | Active report windows | Median draws/frame | Median card_barriers/frame |
|---|---:|---:|---:|---:|---:|---:|---:|
| [#388 RX570](https://github.com/user-attachments/files/37078400/Log1.txt) | 149 | 0 | 79 | 2 | 180 | 4540 | 0 |
| [#392 Radeon VII](https://github.com/user-attachments/files/37093374/launcher.log) | 1931 | 0 | 155 | 118 | 333 | 4487 | 0 |

SHA-256 respectively `ff58a77ecdf0d79cf59e5936adafca263b9ab8adca9f9b950903c42027486efe`, `8d14bd4c501485297b6f62d61ff150a8455c01cfb1cf0595a69fcdfae4e8e91d`. Counts use the final card-memory summary and median of host report lines with >=1000 draws/frame. These are not timing measurements, `card_barriers` is not all D3D12/global barriers, and `queue_waits` only measures async texture residency. They show little recorded paging-wait volume relative to resource/draw volume in these sessions, not absence of general queue or barrier cost. Full title/cross-queue debug counters were not in the logs. No estimate of FPS savings and no explanation of the device removal from these counters alone.

**Disposition:** retain the validated Legacy default synchronization and 45-leaf package identity. No runtime or cache changes, no speculative reduction in safety barriers. Focus on exact geometry batching source requested from #95, as its reported same-scene improvement is much larger but belongs to a different runtime. A future isolated sync experiment needs explicit fence-mapping lifetime and cross-queue use tests, failed-wait/removal and rewind regression coverage, and physical same-scene timings. No further player test or new distribution is requested by this review.
