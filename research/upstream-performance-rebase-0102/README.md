# Upstream performance rebase review (2027-01-02 10:00 UTC)

Reviewed the newly updated open upstream PRs [#680](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/680), [#711](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/711), [#602](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/602) against the exact official 0.10.2 source archive (SHA-256 `8b237914d25aefcf44ef7c0eafc6e24d3936a750149442df442d6872a6827ea2`). None is a substitute for the geometry batching source requested in #95. No runtime changes or release.

## #680: relay prefix ending at first signal

Diff SHA-256 `1e93967df6dcf58cbe17890818d321491b91ba803ed7d406a74434e309843bce`. The proposed cap operates after `landable` identifies a completed prefix and before `take_landed`. It does not bypass a fence or reorder pending writes, but its unit test only shows FIFO segmentation. Legacy `relay_land` currently merges shadow declarations across all landed flights and `relay_card_back` coalesces card pieces with a per-landing `seen` set. Splitting a prefix can repeat the copy/merge/wait work of overlapping pieces and rebuild the outstanding-range list more often. Depending on inflight-fetch availability, the CPU may also wait for the separate readback submission before even the first signal. It may improve a waiting thread's latency, but not necessarily throughput.

Source: `host.rs:14254–14345` (relay worker), `17707–17849` (card copies), `18025–18165` (landing and outstanding ranges). The current contiguous-prefix algorithm and exact failure-snapshot ownership are preserved.

Existing public logs (not matched scenes; filter host FPS lines with >=1000 draws/frame; median and empirical p95 via sorted index floor(0.95*(n-1))):

| Report | Windows | median frame ms | median GPU ms | median copying-back ms | p95 copying-back ms | median copied MB |
|---|---:|---:|---:|---:|---:|---:|
| [#388 RX570](https://github.com/user-attachments/files/37078400/Log1.txt) | 180 | 179.1 | 20.3 | 23.0 | 38.8 | 0.1 |
| [#392 Radeon VII](https://github.com/user-attachments/files/37093374/launcher.log) | 333 | 124.6 | 104.1 | 22.6 | 43.3 | 0.2 |

Log SHA-256s respectively `ff58a77ecdf0d79cf59e5936adafca263b9ab8adca9f9b950903c42027486efe`, `8d14bd4c501485297b6f62d61ff150a8455c01cfb1cf0595a69fcdfae4e8e91d`. The relay time is asynchronous worker time divided by frame count, not additive critical-path latency. Neither file has the debug “the relay per frame” flight/landing statistics or inflight piece-fetch counters. #392's final device removal was reported at relay retirement; splitting does not resolve that invalid GPU command. A candidate would need same-route evidence of completed-prefix lengths, signal-specific title wait, copy-back duplication/readback waits and native frame latency. No basis to turn on by default or request new player tests now.

## #711: redundant split-stencil copies

Diff SHA-256 `daa2e7ff124342f649a621e9d057ef7f0a60546a72709abc02c3929dccd9123e`. Original Legacy `TwinSync::for_copy` deliberately does not record a proof when a depth-plane pass exists. The upstream patch extends the proof to stencil-only equality and correctly distinguishes skipping all work from preserving a materialized depth-plane pass. A native proof fixture of range arithmetic does not prove actual pixels or every invalidation route.

Crucial Legacy-specific difference: `list.rs::clear_dsv` first pins/validates the texture, then calls `local_shadow.clear` and can clear a **private** native depth resource instead of the original title copy. Upstream only calls `note_twin_write(original_texture)`. Preserve the Legacy path and audit both private and original resource ownership and alias invalidations before narrowing global `note_gpu_work`. No direct replacement of clear_dsv. Source `list.rs:2911–2972`, `host.rs:21777–21864,28555–28647`. Neither log records a twin-sync attribution. A proper validation would exercise actual depth/stencil-plane writes, partial ranges, alternating directions, unrelated clears and private shadow redirection. Do not present this as a light, camera or bed fix.

## #602: 16 GiB tiled alias-pool sharing

Diff SHA-256 `eed98dec07f6f79d1ce424ec2daaba9ab563e9adca20116f6d0b8dc5622f2453`. Upstream raises the sharing threshold from 12 to 16 GiB **only for tiled layouts**, not ordinary placed-layout sharing. On Legacy, `poolheap.rs:1202` additionally disables tiled aliases when `barriers::legacy::enabled()`. Its native vendor policy disables automatic tiled aliases on AMD and Wine. Capability alone is therefore not an acceptance condition, and the threshold must not be raised for a V100/NoMesh legacy-barrier path or Vega merely because the card has 16 GiB. The threshold is frozen from the first valid budget sample and deciding layout via host initialization must not recurse (`cardmem.rs:1321–1359`, `poolheap.rs:668,1991,2008`). Preserve explicit overrides and both existing placed/tiled gates. Current reports do not establish a tiled 16 GiB memory-pressure issue. No default changes.

Priority remains exact contributor batching patch #95, and geometry/camera correctness before broad queue, alias or stencil changes. These open rebased PRs are source review candidates, not verified compatible backports.

## 11:00 UTC follow-up: #1299 and rebased #715 residency

[Upstream #1299](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1299), diff SHA-256 `1591895dba6743559517402dded8fc508ceb8a56ef2710bb383996fce9788716`, is Native-only. It sets HIGH residency on committed Native build-work buffers; its test asserts the observed priority request, not reduced paging/hitches on an actual title run. Do not import Native allocation code into Legacy or claim non-RT performance.

[Upstream #715](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/715), diff SHA-256 `03f3a6d8d3bf201f3f91cba70bb0eedd6db8dcab3e81c2ee3dc84062a8874d4b`, proposes a separate sparse positions heap class, HIGH for fixed structure heaps and committed acceleration structures, with transient buffers left ordinary. Important Legacy difference: exact 0.10.2 `heaps.rs:833–843,921–922` already calls `residency::set_heap` for all normal card-local heaps, including `CardTilesFixed`, using `Priority::Critical` which is exactly D3D12 HIGH (`residency.rs:70–74`). Its separately explicit RDNA1 balanced policy instead uses Elevated for general card/fixed heaps and leaves geometry at driver default. Neither policy is compatible with simply copying a fresh new HIGH call after heap creation. It would be a no-op or override the earlier deliberate balanced policy. The real differences are the committed structure fallback and separating positions allocations, not a missing ordinary HIGH hint. This also requires preserving Wine's committed-resource guard, accounting and reaper behavior, not calling residency on a placed resource. No measured evidence of evicted structure/page residency as the primary cause of #368, nor of a non-RT benefit. Separate sparse pools may increase heap fragmentation under memory pressure. Keep existing behavior and do not add the Native BVH experiment back.
