# 49-leaf internal candidate qualification

Extends [45-leaf scope](scope-45.md) without changing the published 0.10.2 release. Principal purpose counts: 19 ordinary behavior, 7 UI/advice, 16 evidence/diagnostic, 5 opt-in, 1 test-only, 1 separate service-source leaf. A leaf is not a confirmed gameplay fix.

| Leaf | Scope | Additional change |
|---:|---|---|
|46|UI|[Empty notification layout and spacing](../upstream-1305-notice-layout/notice-layout.patch)|
|47|UI|[Accurate anisotropic filtering scope in all locales](../upstream-1310-aniso-help/aniso-copy.patch); sampler behavior unchanged|
|48|Evidence|[48/64 MiB counterfactual arena diagnostics](../pascal-low-vram-342/small-arena.patch); no physical allocation changed|
|49|Behavior|[Direct stream-budget CLI lower bound and overflow validation](../stream-budget-cli-1269/stream-budget.patch); zero automatic and valid explicit budgets preserved|

## Independently checked package

- [Windows CI 53347046496](https://github.com/cgz12345/vodka-legacy/actions/runs/53347046496) passed all steps, including 214 exact GPU tests, 54 overlay tests, 574 frontend tests, both application/catalog checks, loader/save/controller/keyboard/vehicle regressions, and ordinary package build.
- Wrapper `242eaabe102aecfd69f67cfd9edfa06725f2f7c3`; source `1f04ec71ef7265e6f1f8cb6de726306bfc52b0ba`; tree `d6e8336038f09f15c05d18fda28cd4a8a7524751`.
- Artifact 18486993274 downloaded independently; outer SHA-256 `c5af92c7d11b7577c4ffe4f76e57f64708f15bcb7e4435017dd1deacceb156e9`, all 22 ZIP entries valid. Inner ordinary ZIP SHA-256 `c237b50d8952bf6aaa238278da83002d23e6dbe3973ac2d4d11bc38613325130` matches its SHA256SUMS, all 372 entries valid.
- BUILD-ID `1f04ec71ef72-20270102200015`; runtime SHA-256 `d79cbf2a25f205fde7e15a023c537cdb341dc84189cf4e37c874751d7bd21616`; launcher SHA-256 `2116262a57fb395b164e4291743cb143f9b9389ea7b32bcb1b8ec03909d58093`. Manifest receipt key `d498d82f64163aa6`, nvidia, amd, amd-rdna2, amd-rdna4, amd-wine, 25,904 programs each.

No physical gameplay, FPS, stability, geometry, phone, or Jason bedroom lighting acceptance. Existing exact 45-leaf WorkBuddy test remains unchanged; do not mix its future evidence with this build. Do not distribute this internal package or deploy the separate relay source automatically. The 50th copy-order correction remains separately qualified, not included here. Official v0.10.2 is unchanged.
