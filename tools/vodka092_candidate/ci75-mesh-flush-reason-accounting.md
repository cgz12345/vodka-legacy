# CI75: identify real mesh flush pressure

The V100 local report's last twelve intervals per ordinary timed round have median flush counts 1264–1298 vs 1065–1103 in 0.8.11, average batches 21.8–22.5 vs 25.9–26.3; arena-only causes are lower (65–75 vs 97–125). The old counter cannot distinguish slot reuse, configured item limit or ordering-required flush. Splitting four ways instead produced median 7345 flushes and 6098 arena overflows, consistent with a major regression. Scoped barriers reduced global counts but did not give convincing FPS improvement. Do not enable these switches by default or infer a specific bottleneck from incomplete counters.

Classify the existing unchanged flush predicate with exclusive priority SlotReuse > ItemLimit > ArenaFull and explicit non-capacity ordering flush. Count on actual nonempty batch execution, not on empty no-op calls. Preserve all submission, barrier, batch/arena allocation and rendering behavior. Additional per-frame metrics identify which trigger dominates during the next ordinary V100 measurement; interval boundaries are sampled asynchronously, so sums can differ slightly.

Actual production pure test 1/1 all 16 boolean trigger combinations, scoped Windows normal 1m07s and diagnostics 1m13s typechecks passed, exact replay. No physical FPS claim. CI concurrency separated by commit SHA without cancellation to preserve CI73's running verification while this development candidate is independently checked.

Base 22fa2b1bae198dcbd3be8ddd055f8c151f1e17e8, output be48b3d2fdb3f4bc73703fc9635e1c273f430572.
