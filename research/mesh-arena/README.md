# Issue #320: memory-aware Mesh arena experiment

This is an isolated performance experiment, not the current V100 crash-retest candidate or a release. It preserves the rendering group cap, resource bounds, draw order, barriers, and the existing default allocation policy.

## Evidence

[Issue #320](https://github.com/cgz12345/vodka-legacy/issues/320), public launcher log from December 25: GTX 1080 Ti, 11,107 MiB reported dedicated capacity, driver 582.66; official build `65a06186a950-20261225110622`. `summarize.py` joins FPS/Mesh/flush records no more than 0.5 seconds apart; skips the zero-flush sample (314 aligned intervals, 229 with >5,000 reported draws/frame). It saves only structured aggregate numbers and trace digest, not full logs, personal paths, or game data.

| Dense intervals | Median FPS | Median Mesh batches/frame | Median arena-full/frame | Median items/batch | Weighted arena-full share |
|---|---:|---:|---:|---:|---:|
| First session (39) | 17.9 | 1,408 | 125.85 | 20.1 | 9.36% |
| Second earlier (147) | 15.0 | 4,150 | 3,627.80 | 5.4 | 79.11% |
| Second >=19:03 UTC (43) | 13.8 | 6,975 | 6,261.21 | 5.1 | 89.63% |

Both sessions reported four 64 MiB arenas, 32 MiB maximum per draw, 64 slots and 268 MiB total. Late two memory samples were 6,584 and 6,654 MiB used of 10,339 MiB effective budget, pressure level 0, target 9,631 MiB. Existing pipeline high-water maximum was 914 (not proof of per-draw size). The second run changed upscaler settings and both runs had MVFG 3x configured; the scenes and workload are not controlled. A busy GPU does not itself prove an emulator problem or imply a leak. A larger arena may reduce submissions without improving GPU time. Do not infer FPS from the table alone.

## Isolated implementation

- `LARP_MESH_ARENA_PROBE=1`: CPU-only shadow replay of actual queued item byte sizes, ring-slot reuse, item limit, and explicit ordering boundaries. It logs per-frame predicted counts for actual capacity and at least 96/112 MiB (never less than actual). Neither a native GPU buffer nor a real batch is changed. Completed segments are counted at the recording boundary, not confirmed GPU completion. Compare predicted actual-case counts with real `mesh flush reasons/frame`; interval boundaries/recording timing can differ. It is a diagnostic, not a FPS benchmark.
- `LARP_MESH_ARENA_BALANCED=1`: optional automatic 96 MiB preferred tier for discrete cards with 10–<12 GiB dedicated, actual architecture known, live local budget >=9 GiB and >=2 GiB free at creation, no explicit valid `LARP_MESH_ARENA_MB`. Default is off; low-VRAM/UMA/unknown and pressure-sensitive cases unchanged. Normal allocation/retry and budget checks continue. Four 96 MiB arenas nominally require 128 MiB more than four 64 MiB arenas; actual allocated pool and tier receipt are logged. Explicit manual size still takes precedence. This doesn't change the 32 MiB per-draw output policy and is **not** a geometry coverage fix.
- Patch pinned to source tree `f5e7036d9f7408aa820262cb3779b3109368f17c` (wrapper `72fb6f46659201501929ec3da67f8ab2fed0f60b`). After application tree is `945fd106bed1448c154b95239ed2dd91ffb78f8f`, SHA256 `80e081ae1c56d34017e23de2015bba97bcdcf3b865dbfdd62927b06dc760fba9`. Source and actual Windows tests are checked independently; no claim of V100/GTX1080Ti improvement yet.

## Validation sequence (maintainer/internal volunteers only)

1. Use the same build, saved scene, camera route, graphics settings, upscaler, warm caches. Disable FG first. Run short diagnostic with probe on and Balanced off. Check exact baseline reason counts, 96/112 counterfactuals, no scene/fence changes; if the actual-case model does not match the real logs, do not use predictions.
2. Disable probe; compare default versus Balanced (or explicit 96 MiB on the exact hardware). Confirm actual `arena_mb=96`, `balanced_arena_requested=true`, output still 32 MiB and memory stays below budget. Compare alternated 3x60-second warm runs: native FPS, P95/P99, arena-full count, VRAM, GPU wait, and same-scene geometry/flicker. Check memory-pressure regressions with streaming-heavy drive. Stop if device removed, hangs, or visible changes.
3. 112 MiB is a separate manual diagnostic (not the automatic experiment), only where safe memory headroom remains. No requirement for the reporting player to run these tests. No default promotion without hardware evidence.
