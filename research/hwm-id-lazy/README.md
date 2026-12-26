# Demand-allocated mesh feedback IDs: real saturation evidence, isolated fix

[#320](https://github.com/cgz12345/vodka-legacy/issues/320#issuecomment-8074188683) GTX 1080 Ti / driver 582.66 reported persistent full GPU utilization. The linked launcher log was obtained (5,741,058 bytes, SHA-256 `d388b4fb682e9b462d220b3563309404be62f358109b619769dc7c96379652a6`), official runtime build `65a06186a950-20261225110622`. Two hardware sessions have identical mesh initial policy: four 64 MiB arenas, 32 MiB per-draw output maximum, ring 64, 268 MiB pool, adaptive wide enabled; no experimental fast path. The second session changed multiple settings including FSR/XeSS, FG type, upscaler mode and quality, so this is not a controlled benchmark.

At 18:46:47.629927 UTC in the second session, the actual runtime warned: mesh high-water table exhausted; untracked pipelines retain full adaptive scratch capacity. Using the repository interval analyzer, select >=5000 draws and mutually unique host/mesh samples:

| Second session UTC window | n | native FPS median | draws | avg batch | flushes | arena overflow | global barriers |
|---|---:|---:|---:|---:|---:|---:|---:|
| 18:42:45–18:46:47 | 42 | 15.5 | 7066 | 20.1 | 1400.5 | 144.5 | 1469.5 |
| 18:46:48–18:51:00 | 23 | 14.5 | 6582 | 4.8 | 5472 | 4717 | 5642 |
| 18:56:00–19:06:50 | 91 | 14.4 | 6606 | 5.2 | 4784 | 4167 | 4853 |

The timing, warning, and source implementation jointly establish an observed table-exhaustion fallback associated with excessive batching overhead. They do not establish an exclusive FPS cause or a controlled settings/scene comparison. Actual settings and scene changed. The end-of-session HWM counter plateaued at 1146 observed nonzero peaks, not necessarily the number of live or eligible pipelines. The warning alone is enough to prove the ID allocator reached capacity.

Current source allocates an ID during every emulated pipeline creation, regardless of whether it is ever used in an eligible one-record indirect draw. IDs are never reused, total table 16384 words (0 reserved, 16384 sentinel). After saturation, the existing safety policy returns a conservative full adaptive budget, never a smaller shared/guessed budget. **Do not remove that policy.**

The exact isolated change replaces the eagerly assigned integer with a per-native-pipeline OnceLock. Only a validated indirect invocation with one record, no counter and adaptive mode enabled claims an ID. All direct pending draws use the sentinel (their recording paths already skip HWM prep), as do counted/adaptive-disabled records; the indirect path captures a single ID and passes it to capacity, fast-coverage, pending draw and immediate PREP. Once initialized, repeated and concurrent recordings of that pipeline use the same permanent ID; no recycling, no cross-pipeline alias, no shader buffer/table growth, no changed geometry budget or queue ownership. Existing untracked fallback remains intact. Cold pipeline creation no longer consumes slots, and CPU scans are bounded by allocated IDs as before. If the workload really uses >=16383 distinct eligible native pipelines, the warning/fallback can still occur; this is not an unlimited solution.

Base source tree `d19c803f83564302b541ce7de0c55944d8990308` (verified maintenance-3) to patched tree `42494ea00b52456dd4ac8f4af4a90e88f72a09b4`, patch SHA-256 `55ac803f1b4ba351086456461627a21c9b935e40ae81144d22718617e8053100`. New concurrency test exercises 32768 cold pipelines, direct/counted/disabled no-claim, 32 simultaneous first users sharing one ID, distinct pipeline ID, permanent saturation. CI additionally checks normal and diagnostics typechecking, conservative overflow/floor and native WARP queue feedback ownership. No production manifest, release or current V100 test package change. Actual hardware validation must measure future warning and same-scene batch/overflow/FPS; do not claim quantified performance gain from this patch yet.

Water is a separate issue: this log has actual temporal resolve receipts at 560x312 -> 1120x624 and 640x360 -> 1280x720; half-resolution ray IDs and full-resolution packed output extents agree. The report's later dark-water follow-up has no timestamp-matched water capture. No water-rendering cause is inferred from mesh exhaustion or these extent receipts.

## Verification receipt

[Windows CI 51871511499](https://github.com/cgz12345/vodka-legacy/actions/runs/51871511499) completed successfully: exact maintenance-3 source reconstruction and patch application, normal and diagnostic runtime typechecking, lazy ID identity/concurrency, overflow/floor and native WARP feedback regressions. Hardware and gameplay remain unverified; no package or live manifest changed.
