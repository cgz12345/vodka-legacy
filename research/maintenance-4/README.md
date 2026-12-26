# Isolated combined maintenance-4 candidate

This is a **future research candidate**, not a release and not a new instruction to the V100 tester. The current physical target remains wrapper `72fb6f46659201501929ec3da67f8ab2fed0f60b`, source `f33f7567695ea80bfdd2c21f546e53727767ab4d`, [artifact 17868885426](https://github.com/cgz12345/vodka-legacy/actions/runs/51834223990/artifacts/17868885426). The report `44bd6b92afdc` is for older wrapper 48781ba and contains no physical validation of the current target.

Reconstruct the pinned wrapper in a separate copy, retain the entire independently built maintenance-3 source, then append two independently verified patches in exact order:

| Step | Evidence | Resulting source tree |
|---|---|---|
| Maintenance-3 base (VIrage, storage floor, arena experiment, default-off traces, launcher diagnostics) | [Full CI 51851249667](https://github.com/cgz12345/vodka-legacy/actions/runs/51851249667) | `d19c803f83564302b541ce7de0c55944d8990308` |
| [Demand-allocated mesh feedback IDs](../hwm-id-lazy/README.md) | [Windows CI 51871511499](https://github.com/cgz12345/vodka-legacy/actions/runs/51871511499) normal/diagnostic typechecks and four exact tests | `42494ea00b52456dd4ac8f4af4a90e88f72a09b4` |
| [First-person mode ownership](../first-person-ownership/README.md) | [Actual module CI 51868159893](https://github.com/cgz12345/vodka-legacy/actions/runs/51868159893) four ownership tests; same patched blob inside combined tree | `3242b43582a894664b6a9c2136c5f2bf44baff45` |

The first patch preserves conservative fallback at true table exhaustion. Actual performance gain needs a same-scene hardware comparison. The second patch restores only an owned current live view at the forced value; does not touch a prior object, force scripted camera transitions, or unlock controls. It addresses a source-level invariant, not a proven cause of #18's cabinet softlock, and does not prove same-address ABA identity. The measured [#18 local shadow flash](../visual-flicker/README.md) remains a distinct unresolved graphics issue.

The new candidate has an independent copied-manifest staging script verifying each patch digest and expected intermediate tree. It keeps the physical test base and live manifest untouched. Local staging tests: three passed, including duplicate and tampered data refusal, and exact combined source tracked tree checked. Windows workflow requires all previous package, runtime, launcher, diagnostic, source/bundle and linked-symbol gates, plus lazy ID and first-person ownership tests inside the real runtime crates. A completed upload before the entire workflow succeeds is **not** a green build.
