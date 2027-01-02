# Post-0.10.2 integrated maintenance qualification

This is an internal candidate on the **official conservative v0.10.2** source
archive (SHA-256 `8b237914d25aefcf44ef7c0eafc6e24d3936a750149442df442d6872a6827ea2`,
initial tree `64254516e68f8eda12054fb2be9fb9eebf2bf8f0`). It is distinct from the
55-leaf experimental maintenance replay on the 0.10.1 archive.

Replayed the exact already-audited leaves 34 through 55, in order, with
whitespace errors fatal and every SHA and tree checked, then independently
replayed all 22 in a second clean checkout. Final prospective tree:
`879b907e19f07ff872e457576b998805e3e6a134` (52 changed files).
The source keeps 0.10.2 identity; it is **not** a new release.

Includes the Ditto diagnostics/launcher, FSR copy/extent and MI50 indirect
receipts, terminal buffer loss guard, accurate memory pressure warning,
shader-folder repair, ambient coverage, FG recording frame, focus target
diagnostics, Wine cache notice, budget cap policy, paired XeFG receipts,
fixed-page launcher popover, SR lifetime, alias-tag journal, release-note
formatting, default-off DS4 trigger mix, exact narrow RDNA1 SR-switch guard,
opt-in XeSS render-clock/provenance and opt-in FSR reset audit. See individual
research directories for evidence and boundaries.

Importantly, this does not replay any of leaves 1–33 over the released source.
The previously deferred owned texture release, paging fence reuse, sparse
geometry allocation and indexed upload-binding experiment are not added.
There is also no research-only translator refusal-site change, offline tool or
experimental LDS barrier optimization in the runtime candidate.

[Windows verification 53220539656](https://github.com/cgz12345/vodka-legacy/actions/runs/53220539656)
uses the exact verified replay, full overlay suite and 157 exact GPU tests,
two stock borrowed/loaded lifecycle tests, all eight exact HLE save/trigger
tests, launcher frontend/security/save and backend tests, release build and
the actual 25,904-program five-profile manifest.

Excluded tests from the separate 0.10.1 research replay are exactly the five
GPU tests whose functions do not exist in this released-based source (paging
burst reuse, completed-entry paging probe, far-edge multi-chunk reuse,
refused-far-edge mapping reuse, owned texture reference release) and the
owned-memory callback test for the unreplayed experimental owned-release
code. They remain covered by the **separate** 0.10.1 workflow; no matching
test is skipped or allowed to pass on zero executions in this candidate.

Pending actual independent Windows completion and artifact hash verification.
Physical correctness, FPS, bed/phone rendering, live-switch mitigation, and
community compatibility have not been established by this source replay.
No external candidate distribution, tag, stable branch change or release.

### Separate 55-leaf research baseline receipt

The older **0.10.1-based** research workflow [53218745808](https://github.com/cgz12345/vodka-legacy/actions/runs/53218745808) succeeded independently: 162 exact GPU regressions, three owned-release, eight HLE, 570/570 frontend and mandatory launcher checks; full five-profile manifest `d498d82f64163aa6`, 25,904 programs each. Artifact 18435300761 outer SHA-256 `abe0fcedfddbeb0d122d824119b6233d1155e60298a8b10888c9a5a4d7c22563`; inner SHA-256 `085f425a16d179a2472596c13222561042fe5a5dac100bf56586ea58ed0b0b46` matched checksum. Both ZIP CRCs passed (11 outer and 372 inner entries), source commit `631e1f154a9a7a14999576034a344db0f63e4717` tree `4426e5dbd42a1686a186afbd65ad620413efdcc1`. Exact matching runtime and launcher embedded BUILD-ID `631e1f154a9a-20270102001342`; runtime SHA-256 `ca3332e24ec46683d6413c1fb1cb88229e4aec8bb687fdaa5de29eeca32254e5`, launcher `a101c1522bfe2e7e4aee3236937cf2ae3d16b028a30525ecbcb6b2f80454fc0c`. This is not the released-based candidate above; it retains separately researched experiments, was not physically accepted, and is not a release.

### Verified conservative release-baseline package (January 2 UTC)

[Run 53220539656](https://github.com/cgz12345/vodka-legacy/actions/runs/53220539656) succeeded. Independent artifact 18435487793 download: outer SHA-256 `1b6de59e54a2920ed54d3a4714e01df01f6513901f49aad886672cf3b0d5f676`, inner SHA-256 `9229e2eec778749a3de423457d33649193bfcee5d1ab22b74a65e83919ac4c95` matching included SHA256SUMS; 11 outer and 372 inner entries independently CRC-verified. Exact source commit `a294dcf07302a9b15baf03b1e40cf8ccd48c38b3`, tree `879b907e19f07ff872e457576b998805e3e6a134`; both runtime and launcher embed `a294dcf07302-20270102002410` and match BUILD-ID.txt. Runtime SHA-256 `1055d89db1d23ff9d2bcdbc6f0734df3287278d3a21e46e7cbb032ec86e7e774`; launcher `b5e2292d31d466a3e885251d3c92f37ecd39619df4535ae53f6e281f1a131b89`. Actual five-profile manifest `d498d82f64163aa6`, NVIDIA, AMD, AMD-rdna2, AMD-rdna4, AMD-Wine 25,904 programs each. 157 exact GPU tests, two stock app tests, eight HLE, 54 overlay, 570/570 frontend, 36 launcher save tests and mandatory launcher backend checks passed. This is the preferred conservative internal candidate, not a release, actual hardware test or FPS/lighting claim. Deferred early research changes remain excluded.
