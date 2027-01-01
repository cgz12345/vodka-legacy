# DittoSR readiness error receipt (#384)

The [reporter's screenshot](https://github.com/cgz12345/vodka-legacy/issues/384#issuecomment-8271507981) confirms that DittoSR is selected but unavailable; TAAU remains active and FG is unavailable. See [full evidence](../ditto-fg-hint-384/README.md). Exact runtime load failure is unknown.

The existing lazy `dlss::ready(DITTO)` path discards the result's actual error. Startup `dlss::missing` only receives DLSS, FSR and XeSS errors. Consequently `dlss::status` may report "not readied" instead of the already cached reason. This patch preserves the first real DittoSR preparation refusal in its existing `MISSING` slot. It does not change the readiness boolean, when or how the runtime is loaded, runtime discovery, Auto selection, explicit TAAU, default fallback, frame generation, shaders, render targets or cache keys. No host means no load and no permanent refusal is stored. No new runtime path or file is accessed.

- Exact base tree: `967148948c2bf89a77372d65bd4b6dc359b353ef` (34-leaf replay reconstructed from the official 0.10.1 archive, all SHA/tree checks passed).
- [Source patch](ditto-readiness.patch) SHA256 `7ca5d0d3f6970c8e1f17887a27682dba1adb64527d366c93e86ec20bb797f9a1`.
- Result tree `bf50928e400836f46026325cb811bf057375a20b`. Independent second clean worktree apply check, index replay and tree identity passed; diff --check passed.
- New Rust test `dlss::ditto_readiness_preserves_first_error_and_never_loads_without_host` injects a no-host panic closure, successful preparation, first error and second error into local slots. No real runtime DLL or GPU is involved. Rust toolchain not available on this offline cloud; Windows CI test not yet run. This patch is staged before the existing 34-leaf package completes; do not claim compilation or integrate the ordered workflow until the current package has been verified.

This is a diagnostic correction, not proof that DittoSR will load correctly, a FG fix, or a Focus-mode fix. No physical test or public package distribution. The separate conservative qualification candidate remains untouched.

**Windows CI is now running:** [run 53082680228](https://github.com/cgz12345/vodka-legacy/actions/runs/53082680228), wrapper `9fb9a7f90a54bbd4416f5dcf5dadd3d157f785bd`. The previous 34-leaf package and full manifest were independently verified before integrating this 35th leaf. The workflow requires the exact new Rust test and its nonzero passing count. No Windows result yet.
