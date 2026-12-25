# CPU title descriptor overflow telemetry (candidate only)

Issue #308 reported an allocated title heap of 1,245,184 and a portable directly mirrored range of 606,782. Its recorded log had no prior "title slot past its end" events. Allocation demand is not observed descriptor usage, nor evidence that a specific shader sampled a high slot. The prior warning inferred too much.

- Record whether the existing large heap probe was skipped by compact mode or adapter policy, succeeded, or returned a concrete HRESULT. Same allocation and fallback decisions; no additional probe.
- Report per host heap, per CPU mirror phase (write, draw, heap-pass, drain) attempt counts and highest observed index. First and then power-of-two attempt counts generate a bounded warning. These are CPU attempts, not unique slots, GPU samples, or proof of a live texture.
- No change to shader clamp, descriptor layout, resource lifetimes, native mesh behavior, or normal in-range mirror path.
- Regression: exact source-extracted pure counter test, distinct phases, duplicate count, high index and bounded warning. Actual native runtime suite remains required.
- Candidate not published; no real gameplay claim.
