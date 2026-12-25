# CI69: apply only rising HWM feedback

- Readback samples mostly repeat already-known high-water values. Use a relaxed load and issue atomic max only on a valid rising sample, preserving correctness under races and skipping reserved ID 0. Report actual consumed samples, count of new maxima, historical peak exceeding the selected adaptive capacity and its largest observed gap. These last two metrics indicate a possible geometry capacity limitation, not a count of clipped current-frame draws. No dispatch, GPU state or scratch-size policy changes.
- Actual production sample merge and gap test 1/1 passed, including invalid values, repeated maxima, concurrent arrivals and excluded untracked/disabled IDs. Scoped Windows normal 25.28s / diagnostics 25.75s typechecks passed. Native and physical GPU performance remain unverified.
- Base c5c4ea9f36d9b5bdef47aa3244c3bc523d59fd6c, output f0d3707b9001e7c303f82dbf8ec1421dfdbff4fe.
