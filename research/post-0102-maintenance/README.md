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

### 23rd maintenance leaf, fully qualified

After the 22-leaf official-based package passed and the independent DRED
crash-time diagnostics passed all seven exact tests and app check, appended
only `research/dred-mismatch-1244/window.patch` (SHA-256
`9e08537e0ac8d68e5adf0ddfec2e9aada853345ec65ff7f9bf577ad06f40013f`), previously
independently replayed on tree `879b907e19f07ff872e457576b998805e3e6a134` to
`2dc84b91c6e58f88cc3da1b8c7a59ac75d06c056`. It records mismatch evidence
only at crash time, never guesses an executing shader. Includes 164 exact GPU
regressions (all previous plus seven DRED), [CI 53224683176](https://github.com/cgz12345/vodka-legacy/actions/runs/53224683176).
The previous 22-leaf candidate remains archived for rollback. No release or external distribution.


**Verified 23-leaf package:** run 53224683176 succeeded; artifact 18436214161
outer SHA-256 `4040f3d184e26ac5377d14c8209a512ee24e25e630414de5d53000c45e47ae7f`,
inner SHA-256 `a76c00a152480c9ed06660fed22e42d29904d7b2f8c3c61c792772b30d699718`,
matching SHA256SUMS. All 11 outer and 372 inner CRCs verified. Exact source
`706ec6a8c87160c3c63d479190f8e137408cd42d`, tree
`2dc84b91c6e58f88cc3da1b8c7a59ac75d06c056`; runtime and launcher embed
`706ec6a8c871-20270102010629`, matching BUILD-ID.txt. Runtime SHA-256
`5205cde01d4df61af0c506992d17245b563e7562be1dcc51b92237da7e39d523`,
launcher `af77624b8eead847bdb3989e6f8908d000d8830cb40fdb5d335d3c4b0abaa3b2`.
Actual five-profile manifest `d498d82f64163aa6`, 25,904 programs each;
164 exact GPU tests, 54 overlay, two app, eight HLE, 570 frontend, 36 launcher
save and mandatory backend checks passed. This is the latest fully verified
internal conservative candidate, not a hardware acceptance or public release.

### 24th and 25th maintenance leaves, qualification in progress

After both independent #347 opt-in diagnostics passed (see individual
research directories), appended only the exact thin-submission and
subrender-context patches. Ordered source trees:
`2dc84b91c6e58f88cc3da1b8c7a59ac75d06c056` →
`2ac7a509a814ab55caafaab35252ffecb2dc6dc4` →
`135400109e19bea78d32843ebce58a6160c29b0f`.
They add evidence, not new scheduling, synchronization, or performance
claims. [Integrated run 53229991682](https://github.com/cgz12345/vodka-legacy/actions/runs/53229991682)
requires 169 exact GPU tests, five app, three loader, all prior HLE/overlay
and launcher tests, complete ordinary build and full embedded manifest.
Do not publish, distribute, or substitute this in-progress candidate for the
verified 23-leaf package above before independent artifact verification.

### Verified 25-leaf package and next independent integration

[Run 53229991682](https://github.com/cgz12345/vodka-legacy/actions/runs/53229991682)
completed successfully. Artifact 18439131007 outer SHA-256
`0a653b0ac24a8cba84dfa1aa633f237315a598655ae9312914f8649c240be184` and
inner SHA-256 `a0d8b27675ec1d1dffff2c878141252524d00964832fa5a41f6553eee00bd2d8`
match actual bytes and SHA256SUMS. All 12 outer and 372 inner ZIP CRCs
passed. Commit `6dc6a0c8dc05b587d094158e10710d32d2ffd806`, tree
`135400109e19bea78d32843ebce58a6160c29b0f`. Runtime and launcher embed
`6dc6a0c8dc05-20270102014827`, matching BUILD-ID.txt. Runtime SHA-256
`e1c9133d5ebfcea11359f0cff0be395662efcbb7c5a8ae8a590aa4f5791f1775`, launcher
`e86a614430ec5d20c5b043c426411f689a26e5b376fb34a883badebf31fd3e23`.
169 exact GPU, 54 overlay, five app, three loader, eight HLE, 570 frontend,
36 launcher save and mandatory backend checks passed. Actual manifest
`d498d82f64163aa6`, all five profiles 25,904 programs. Latest independently
qualified internal conservative package; not real-hardware acceptance.

After separate exact [video receipt and mapped staging verification](../video-writeback-18/README.md),
replayed all 25 patches from exact archive with SHA and tree check at each step;
added video audit (tree `f43ba6f38389b6c4ffccae0dbf76753cece641ac`) and test-only
WARP patch (tree `964d0b43e29f04487b2e564a70189bb0c76c5db7`).
[27-leaf CI 53233414178](https://github.com/cgz12345/vodka-legacy/actions/runs/53233414178)
requires 174 exact GPU regressions (both audit counter tests, actual WARP
mapped repeated-set and both ordered drain tests added), ordinary complete
package, diagnostics app check and existing loader, app, HLE, launcher and
manifest verification. Pending. No external distribution or release.

### Verified 27-leaf package and prospective 30-leaf qualification

[Run 53233414178](https://github.com/cgz12345/vodka-legacy/actions/runs/53233414178)
completed successfully. Artifact 18439778467 outer SHA-256
`a1009cf670c6e88f9350e75c2fd4035a4219f22e7e978afcfa42eb3f6fc3067f`,
13 outer ZIP entries all CRC verified; inner SHA-256
`84e1893266216f7ccd8289c2ae34014a7c46538d3c7b8d0e8d879dc1501a6f5d`
matched SHA256SUMS, all 372 inner entries CRC verified. Exact source
commit `a8461b5b87ff1053aa63069b1ccae8235afe8d89`, tree
`964d0b43e29f04487b2e564a70189bb0c76c5db7`. Runtime and launcher embed
`a8461b5b87ff-20270102022057`, matching BUILD-ID.txt. Runtime SHA-256
`f3f2e1b7df264d54afa9b963d335d18ef07cef90ca164e22c9d917c889c6f6db`,
launcher `646d0dff68f65615e640eed3a5a4893eda874473022582765d9321cf32a3c580`.
Actual embedded manifest `d498d82f64163aa6` five profiles each 25,904
programs. 174 exact GPU tests, 54 overlay, diagnostics application check,
5 app, 3 loader, 8 HLE, 570 frontend, 36 launcher save and mandatory
backend checks passed. Latest qualified release-based candidate, not
real-hardware acceptance or release.

The next three isolated patches passed independent Windows tests:
[28th camera-related typed-format refusal receipt](../camera-om-refusal-391/README.md),
[29th missing game shaders.rpf launcher preflight](../shaders-rpf-1264/README.md),
[30th restart-only particle shadows and preset ownership](../particle-shadows-1263/README.md).
Replayed all 30 patches from the verified archive, exact SHA and tree at
every step, independently repeated clean replay. Ordered trees
`f66bb708d4a41ae69dad1df0b60d44662f9e1024` →
`6711b6a45a66f88ce697decb34a3f5582e574507` →
`7dafaab42f85857219a74a86f2d526352f815855`. Corrected particle leaf uses
SHA `c3bf52516a3cbdc3710d276d660764120fce4b4eae5289e31731df849475319c`;
original incorrect catalog fixture is superseded. Workflow commit
`316cd2e1687e2104a8ddc95e1087e57edec6a0c1` requires 180 exact GPU,
54 overlay, normal/diagnostics checks, all existing app/loader, 11 HLE,
both separate runtime catalogs, 571 expected frontend, preflight and all
mandatory launcher backend/save tests, complete ordinary package and
actual five-profile manifest. No external distribution. The manual camera
alternate PSO remains isolated (no real shader identity); new bounded
probe-colour experiment also remains isolated.

## 30-leaf qualified internal package (2027-01-02 03:13 UTC)

[Run 53236797392](https://github.com/cgz12345/vodka-legacy/actions/runs/53236797392), exact workflow 316cd2e1687e2104a8ddc95e1087e57edec6a0c1, artifact 18442281877. Outer SHA-256 `ab07f5d45bd9a482c331d6e4a4564abe3fbe3f1ee3a2f768b3eecd3a8949ec0e`, 15 CRC-valid files, inner package `679c9aad623cebb1037ca62fbef581936d097211d5d95af336c36a682b418087` matches SHA256SUMS, all 372 ZIP entries CRC-valid. Source commit `45dc55f12989b825d1a0c0524add48b02b9d4e83` tree `7dafaab42f85857219a74a86f2d526352f815855`; independently replayed all 30 leaves. Matching embedded BUILD-ID `45dc55f12989-20270102025751`, runtime SHA `dcc98bebc3ce8026bb84df797d06fce9c824227c73fe6abcbbb68cf596fa5f6f`, launcher SHA `126e65e4a6f2e2384f3319919a928e34313b6d7a680b3f24e3a95aac5a938e21`. Actual embedded five-profile manifest d498d82f64163aa6, 25,904 programs/profile. 180 exact GPU tests, 54 overlay, 5 application, 3 loader, 11 HLE, both setting catalogs, 571 frontend, 36 save-import and 41 other launcher source tests, diagnostics typecheck and ordinary full package succeeded. This is an unpublished engineering qualification, not physical GPU acceptance; official 0.10.2 unchanged.

## 35-leaf combined candidate, qualification underway

After the 30-leaf package, all five new leaves independently passed exact-source Windows checks. Ordered table in workflow 1bbd2362e0022d7a1ba43431b2f971f190a572a6, independently applied cleanly from the exact official 0.10.2 base: 31 bounded chromatic probe (explicit default-off), 32 conservative damaged-save quarantine (44 HLE + 37 launcher), 33 abort-before-scan driver-cache retry, 34 upstream map-only DualSense adaptive-trigger release, 35 terminal E_OUTOFMEMORY preload first-demand retry. Final tree `ce64d732ebe2773beee8a1e1547d321ad388b140`; no larp-shader source changes. The separately verified #392 mesh-origin diagnostic is excluded because it alters translator source identity and requires actual authorized corpus regeneration. No stale manifests; ordinary combined workflow requires 196 exact runtime tests, existing 54 overlay, two catalogs, app/loader/HLE, full HLE save/PS controller suites, 571 frontend/37 launcher saves, and all five actual profile manifests. No release or physical claim. 

## 39-leaf security-focused candidate (unpublished)

Four additional source-reviewed upstream protections #1272, #1273, #1274 and #1275 have all independently passed launcher/Node tests. From exact 35 tree `ce64d732ebe2773beee8a1e1547d321ad388b140`, apply 36 shareable launcher profile-name redaction tree `1d1fae1b003c1bf5f06d4eff89ad522a08634246`; 37 actual bounded metadata and iterative backup compare tree `86b2be0d1c3fbbe98908a64a19689a6ed8b784a5`; 38 local-only automatic save scan cumulative patch `research/upstream-1274-local-save-search/local-saves-cumulative.patch` SHA `aae65de3011fa2b1ec48621f4bfe2fb0a6926773e8b51f9e1017b7f620e94efc`, tree `255a69038cf0446bc17ceab5371d7b6878b81b6c`. The single merge conflict was resolved to retain BOTH local-entry predicate and bounded metadata reader; committed/damaged backup tests retained. Finally 39 rate-limit source patch tree `d8173dde3d3969ce3ee137106156c0104e21bfb3`. Ordered exact workflow 8cd1ef8d2a425aae6a700bddae68f6c56316554d. No translator source changes, no deploy, no real save or log touched. 196 GPU + existing full HLE and controller, 573 frontend expected, all 41 launcher save cases, path tests, report/output privacy tests and standalone mocked relay tests plus actual five-profile cache package. Previous 35 critical runtime/legacy/save/controller checks succeeded; its ordinary launcher/package still in progress at insertion. New 39 build qualification pending; official 0.10.2 unchanged. Do not distribute source-only packages.

### 35-leaf ordinary package complete; 39-leaf test selection correction

[Run 53241803619](https://github.com/cgz12345/vodka-legacy/actions/runs/53241803619) completed successfully. Independently fetched artifact 18445245414 SHA-256 `abbf04f21d5f31bd091afad94d6cd60b0a31babfa48d183fb59875d6734a8d45`, 17 outer entries CRC; inner package `ae27ed6ecaaf94e3adba130a2654fa5553fa2e720584a385c8a4d93c7cce245b` matches internal SHA256SUMS, all 372 entries CRC. Exact source commit `3b77f79755bf3d15a52f17b2598507627d371f4b`, tree `ce64d732ebe2773beee8a1e1547d321ad388b140`. Build ID `3b77f79755bf-20270102035140` embedded once in each binary and matches BUILD-ID.txt. Manifest `d498d82f64163aa6`, five named profiles 25,904 programs each. Runtime SHA `90fb77bd2830787e5a606fe6a459b0685fde13917c1989a1c97402b2e73d6de4` and launcher SHA `e8e779b263f94f5b68c69d97de66c6a26cda641b73ffffd1743d5699c114bb7e`. 196 exact GPU tests, 54 overlay, 5 owned-release, 3 loader, 12 retirement HLE, 44 full save, 55 controller (2 existing ignored), both catalogs, 571 frontend, 37 launcher save, 41 launcher source (1 existing ignored). No physical approval. This is an internal 0.10.2-derived build, not published.

[39-leaf run 53244087371](https://github.com/cgz12345/vodka-legacy/actions/runs/53244087371) passed runtime/HLE/controller/launcher frontend (573) and 38 `save_import::tests`; build stopped at a required test's absence because the three new backup tests are in sibling `save_import::backup::bounds_tests`, not the selected namespace. No failed Rust test, no claim that full package passed. Workflow correction `b3f58b986115ad01c6ee2132655d54dbca7c9fb5` explicitly runs the three additional backup tests and retains all exact name checks, plus checks both new relay frontend test names; no code or source tree changed. Rerun [53248464972](https://github.com/cgz12345/vodka-legacy/actions/runs/53248464972) pending. Full qualification required, official 0.10.2 unchanged.

### 39-leaf ordinary package complete

[Run 53248464972](https://github.com/cgz12345/vodka-legacy/actions/runs/53248464972) completed successfully. Independent artifact 18446162990 SHA-256 `a043757611ed4d0702f163f7381d4027fadba04b4a8359d5578abfd440790256`, all 19 outer members CRC-valid. Inner ordinary package SHA-256 `4cc26eb16595d09d69d41f2fb5955366c56d630065e6ed4735d8c62c3bba4283` matches SHA256SUMS, all 372 entries CRC-valid. Exact source commit `743a416186fe44457b5e4878b619403e924c541b`, tree `d8173dde3d3969ce3ee137106156c0104e21bfb3`. Exact BUILD-ID `743a416186fe-20270102044845` marker occurs once in both binaries and matches BUILD-ID.txt. Runtime SHA `0ee1328802e71a6cabbc643e2184f1ef3c7fb9f99e2f0a99b75a0932a1c6d790`, launcher SHA `6065af2e979e733b46f540bd91612b57ad2d21d5a5b8192b522891671dcb255e`. Actual manifest d498d82f64163aa6, five profiles each 25,904 programs. 196 exact GPU, 54 overlay, 573 frontend, 41 launcher save (38+3), 44 runtime save, 55 controller (2 prior ignored), privacy, relay, catalogs, diagnostic/application and loader checks passed. No physical test or public distribution.

### 41-leaf diagnostic extension

Independent replay of all 39 prior leaves plus #392 optional CPU arena replay extension (leaf 40 tree `dfc77d1752903b3bd78574cd27685277f62b222d`) and #393 actual synchronous startup receipts (leaf 41 tree `d9fae2596f9842155a277c3bf0a995998de987d4`) has verified every hash, intermediate tree and strict whitespace. Each independently passed exact Windows CI. No capacity/translator change, no hardware performance or startup fix claim; both preserve actual fallback and lifecycle. Cumulative qualification in progress, no release.

### 41-leaf ordinary package complete

[Run 53251760930](https://github.com/cgz12345/vodka-legacy/actions/runs/53251760930) passed every stage. Independent download artifact 18448309480 SHA-256 `1efe46a2948ae3a2a8fedd42e2e48906f846ce69839609eceb8dceb83a1919d4`, all 19 outer entries CRC-valid. Inner ordinary package SHA-256 `4a9ec5abaa42e8c1bb19c0c4b4d007465b488804c80e3f22bdbd3abeafec9894` matches SHA256SUMS, all 372 inner entries CRC-valid. Exact source commit `e867a63ef5e811cb11201d852a09f41293001ce6`, tree `d9fae2596f9842155a277c3bf0a995998de987d4`. BUILD-ID `e867a63ef5e8-20270102053024` matches the exact complete marker once in both binaries. Runtime SHA `a1e591cac4d0e04e47f9f3137ae16933f8502d9a8d938660698af33c3e9fbe34`, launcher SHA `98595f20edd06e4f68639038b14c4aeebdb76605527e40860d9dda62af560f71`. Actual five-profile shader-key equality d498d82f64163aa6, each 25,904 programs. 200 exact GPU tests, 4 exact loader tests including startup receipt, 573 frontend, 41 launcher save, all other mandatory application/runtime/catalog/controller/privacy/relay regressions succeeded. The additional two leaves are diagnostics, not physical geometry/performance or startup fixes. No public release or distribution.

### 43-leaf combined qualification

Both independently qualified upstream adaptations were replayed on the exact 41-leaf tree with strict whitespace and every intermediate SHA/tree checked. Leaf 42 [bicycle keyboard controls](../upstream-1283-bicycle/README.md), exact cumulative tree `0527f3c63215834e8c0ebc51c27716ec6a2c27b2`, then leaf 43 [retired implicit texture SRV dimension](../upstream-1285-retired-srv/README.md), exact cumulative tree `1514cdea4fc8c9d3297c6b59077d3dcadd4d93c2`. No conflict or shader translator source change. Workflow `ed7ca70865e3c67a6e54e0d48f303e3f12c630c0` retains all prior tests and five complete profile/cache package gates, adds five exact GPU tests (205 total), three exact bicycle tests and full keyboard and vehicle regressions. No physical acceptance; official release remains 0.10.2.


### 43-leaf ordinary package complete

[Run 53260618525](https://github.com/cgz12345/vodka-legacy/actions/runs/53260618525) passed every required step. Independent artifact 18451084211 SHA-256 `8a96085382a08fce3f1029aba0ca80cc4f65b37a05e400504e6fe14c5a939fba`, all 22 outer entries CRC-valid. Inner ordinary package SHA-256 `98eb59d1f7dc3d404af8a12f0b9296afc198edb3ff4a5e49570db36fe08c0880` matches SHA256SUMS, all 372 entries CRC-valid. Exact source commit `424f76db7d312080dc6d5132e02acea201611746`, tree `1514cdea4fc8c9d3297c6b59077d3dcadd4d93c2`, BUILD-ID `424f76db7d31-20270102065354` matches the complete marker once in both runtime and launcher. Runtime SHA `f21e630c80981666d125d06d938cbfd123c59903183096be487cf8dbee356b73`; launcher SHA `30c47e14df119d2f8cf873031930d69ba67228693d5e866fe2bbf6b5f1a27349`. Actual five profile manifest d498d82f64163aa6 with 25,904 programs each. 205 exact GPU tests, 573 frontend, 3 bicycle exact, 124 full keyboard and 12 vehicle tests; all other mandatory checks passed. No actual gameplay or GPU acceptance, no release.

### 44-leaf combined qualification

The independently qualified [default-off Wine hardware-RT placement experiment](../upstream-1288-wine-rt/README.md) is leaf 44 after exact 43 tree `1514cdea4fc8c9d3297c6b59077d3dcadd4d93c2`. All 44 remote patches SHA/tree checked in order from exact official source with strict whitespace; cumulative tree `f0e5be04c7a0a510dd6530efc06d3655707c6f28`. No conflict or shader translator change, no change by default to native/Wine/no-RT. Workflow `7edc3d30cc3d73ee52c31fb24b4cfd744c1c35cd` adds five exact GPU tests (210 total expected), rejects the dependency WARP skip, retains all prior regression and actual five-profile package requirements. Actual Wine leak/placement and ordinary gameplay acceptance are still outstanding. No release or distribution.

### 44-leaf ordinary package complete

[Run 53266691936](https://github.com/cgz12345/vodka-legacy/actions/runs/53266691936) passed every required step. Independent artifact 18453763841 SHA-256 `ac6ba915762859c7839de8563ee1d1efa097d44f418d0cd5c09769381e7e3976` matches GitHub digest; all 22 outer members CRC-valid. Inner ordinary package SHA-256 `6aca6a79b5f1ae74c180a7d0c6824b48244f40afbc775bda9a114a9a26ba4607` matches SHA256SUMS, all 372 inner entries CRC-valid. Exact source commit `7fa8b2ed29b2a3bcb4d0db06f3522f2f6296bfdb`, tree `f0e5be04c7a0a510dd6530efc06d3655707c6f28`. BUILD-ID `7fa8b2ed29b2-20270102075401` matches the complete marker once in both binaries and BUILD-ID.txt. Runtime SHA `7b0d2b097541a7e60f7fa28a1b76304ae67bee3e19cdb3897c8ef83185bb5c39`, launcher SHA `86d595252b74e1df290716d84c3651dac7adb63625c11806e8b5dbb6610dac72`. Actual shader-key equality manifest `d498d82f64163aa6` for all five profiles, 25,904 programs each. 210 exact GPU tests, 54 overlay, 573 frontend, 3 exact bicycle, 124 full keyboard and 12 vehicle tests, all other mandatory checks succeeded. No actual Wine memory-leak or gameplay acceptance; optional placement experiment remains off by default. No public release or distribution.

### 45-leaf ordinary package complete

Leaf 45 is the independently qualified [RT descriptor arithmetic guard](../upstream-83-rt-descriptor-span/README.md); it retains previous geometry and batch caps, guarded memory reads and default no-RT behavior for valid input. All 44 prior leaves re-fetched and verified, leaf 45 replayed with checked cumulative tree `c0c38b1be114f5d8cb60ab101e558cfa03aef628`. Workflow `32be23b9de345d044761e5e461323551b3b47e95` passed all required steps, [run 53288078782](https://github.com/cgz12345/vodka-legacy/actions/runs/53288078782).

Independent artifact 18463700521 SHA-256 `e801c5061b3c6cbe6f05cf7a52368f4168adb9961c0ddf14c447562c831df318` matches GitHub digest, 22 outer entries CRC-valid. Inner package `3e339394dc080a8b0bd69faba81f300771371f555a20f6a24cf9b80722ebbf27` matches SHA256SUMS, 372 CRC-valid entries. Exact source commit `3bb69a3a61cf9f575b2fe81cc133d036fb29b4a9` and tree as above; BUILD-ID `3bb69a3a61cf-20270102111857` matches both binaries exactly once, and BUILD-ID.txt. Runtime SHA `b1b278abd96238de213ea2722a43796b605d6370248d68c9a0196e5c2d0a71c1`, launcher SHA `c53f3cda14bd24462f8dcd59358d4c0ee873d180bcddc698f9435b046534667d`. Actual embedded manifest `d498d82f64163aa6` equality on all five profiles, each 25,904 programs. 213 exact GPU tests (including three new RT span/scratch regressions), 54 overlay, 573 frontend, 3 bicycle exact, 124 keyboard and 12 vehicle; all remaining mandatory checks passed. No physical gameplay acceptance; no claim of repaired GPU hang, lighting or FPS. Official 0.10.2 unchanged; internal package not distributed.
