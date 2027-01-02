# Bounded diagnostic receipts when DRED marker tables do not match

Upstream [Continued Native PR #1244](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1244)
head `913065473a22c14e1f10c325472d72696dfa2a81`, base
`180d6c2a7e8df7051b4088494b3265021efcb397`, diff SHA-256
`709818f839617d1a468c598385d702a1592798b40bc510eae579010e633461dd`.
Author reports that a 3090 Ti unstable-overclock incident yielded adjacent
markers and a next-op code. Do not repeat an unstable OC or intentionally
cause a GPU hang. A mismatched marker table cannot prove the shader that ran.

Official Legacy v0.10.2 source (archive SHA
`8b237914d25aefcf44ef7c0eafc6e24d3936a750149442df442d6872a6827ea2`)
already refuses a marker count mismatch in `host::pair_dred_markers`.
The crash path previously collapsed an unavailable recording-table snapshot
(lock held or over cap) into a legitimate empty table, then printed only
the mismatch count and no linked marker. This matters for reports of device
loss with no matching marker; it does not repair the GPU fault itself.

The independently adapted crash-time-only receipt retains unavailable vs
known empty, and prints the bounded raw op window for at most eight stopped
lists with mismatch/unavailable metadata (eight before, stopped op and five
after, clipped to copied history; report number of omitted windows).
A mismatched note table excerpt contains at most six independently indexed
recording ordinals, each at most 96 Unicode characters plus truncation
indicator, controls replaced. Zero completed breadcrumbs never prints those
notes as evidence of execution. The note excerpt is explicitly unpaired,
not attached to any runtime op. No inferred "HERE", no candidate GPU fault
address calculation on unpaired ranges, no change to strict pair function,
current success matching, history copy bounds, or GPU command recording.
No new tracing/allocations on normal rendering path, no shader/cache changes.

Patch SHA-256 `9e08537e0ac8d68e5adf0ddfec2e9aada853345ec65ff7f9bf577ad06f40013f`,
official source tree `64254516e68f8eda12054fb2be9fb9eebf2bf8f0` to
`b2b1207cf58337edfe3816d51954e6dfe36ddcb4`. Independent replay and reverse
checks matched, whitespace clean. Seven exact tests and app check in
`.github/workflows/0102-dred-mismatch-1244.yml`, pending completion.
No GPU stress test, hardware diagnosis or release.

[Exact isolated CI 53223553070](https://github.com/cgz12345/vodka-legacy/actions/runs/53223553070).
The same patch also applies with exact whitespace checks to the reverified
22-leaf official-based integrated candidate (previous tree
`879b907e19f07ff872e457576b998805e3e6a134`, prospective 23rd tree
`2dc84b91c6e58f88cc3da1b8c7a59ac75d06c056`). It is **not** integrated there
until its own CI has succeeded and the current 22-leaf package is verified.

Isolated [Windows CI 53223553070](https://github.com/cgz12345/vodka-legacy/actions/runs/53223553070) succeeded, including all seven exact runtime tests, overlay suite and ordinary title application typecheck. Artifact 18435018021 SHA-256 `6ecf1e36191c107c43abdc047c0c92ba6b6860cfeaf266ffd6fa68b78dbbebb6`; all four ZIP entries CRC valid; exact source `665313378052deaad01d88a75ecbea70561e8aa4`, tree `b2b1207cf58337edfe3816d51954e6dfe36ddcb4`. Log-only qualification, no physical fault induction. The official-based 22-leaf package has independently passed all gates, so integrating this crash-only leaf for a subsequent development build is now reasonable.
