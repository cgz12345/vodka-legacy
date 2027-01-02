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
