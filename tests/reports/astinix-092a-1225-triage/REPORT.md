# 0.9.2-a GTX 1070 report triage (Astinix, public Issue #18)

Public source [comment and attached launcher log](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8069051078), with the matching [rain vegetation](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8068951616) and [other shimmering objects](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8069037554) reports. Original external log is not copied into this repository. Run `python analyze_log.py launcher.0.9.2a.log` to reproduce the aggregate measurements; see `aggregate.json`.

## Observations (not a controlled benchmark)

- GTX 1070 (8060 MiB), NVIDIA 582.78, 16 GB DDR4-2400; issue hardware also lists i7-7700HQ. Build ID `65a06186a950-20261225110622` (release 0.9.2-a). Mesh emulation and NoRT miss profile active. XeSS Balanced and 2× XeSS FG were requested; fixed output 1664×936, maximum render 960×544, sharp secondary mip bias. Actual world phase from first ambient fallback 14:09:50 UTC until last log 14:45:16 UTC; no crash/device-loss/error seen in this phase. This is not a statement that the user played continuously from process launch.
- Of 246 periodic engine FPS samples with >1000 draws/frame, median 10.1 FPS (range 5.3–30). Displayed FG FPS is a separate measure. These are observed samples across varying scenes/settings, not a benchmark or all-frame average.
- 11987 logged hitches with >1000 draws. Median interval 96.9 ms, p95 136.3 ms; median thin-list wait 79.9 ms, p95 113.2 ms. Thin wait was largest of the selected logged wait fields in 11956/11987 such hitches. Source `list/thin.rs` measures caller time handling translated/awaited lists excluding early sends; this implicates recording/translation and related worker waits, not proven GPU underutilization. GPU wait median logged as 0 ms is **not** GPU active time. Two deferred-list translators were used (normal physical-core policy for the old laptop CPU).
- At 14:44:31, mesh arena full caused ~1170/1464 batch flushes/frame. Pool 4×64 MiB arenas, adaptive wide enabled; native GPU mesh unavailable. Fast vertex recomputation and scoped barriers were off. The log also showed low physical RAM and streaming pressure; enlarging arenas or increasing worker count by default is not justified and could make the old hardware worse.
- Ambient diffuse fallback 0.72, `once=0`; specular fallback 0.75 with stable depth-free fill, sky share 0. Later ambient coverage logs show both radiance and diffuse recording without view/pipeline rejection. Rain fix was active in reported sessions. This establishes the old fallback was used, not which shader causes a given bright pixel. Rain vegetation shimmer can also involve upscaling/mip bias, wet-material/specular temporal sampling, or FG; no sole cause is established by this log.

## Development consequences

1. The optional depth-compatible neutral reflection pass is a targeted bounded attenuation for verified opaque half-depth, not a claim to fix alpha/water or full game trajectory. It does not add brightness; unknown depth falls back. Test `LARP_AMBIENT_REFLECTION_CONFIDENCE=1` on the exact later verified package only. Existing `LARP_AMBIENT_ONCE=1` may independently reduce feedback; compare singly only if needed.
2. Speed work should focus on thin-list/mesh-recording and arena pressure. The existing experimental mesh fast path (e.g. `LARP_MESH_FAST=1`) and scoped UAV policy are not demonstrated safe/faster on this GTX 1070; keep existing NVIDIA defaults until a controlled comparable performance+coverage test. Readback transition batching reduces API calls but the data indicate it is unlikely to fix the dominant bottleneck alone.
3. Do not ask ordinary players for repetitive tests on this report. The log gives a useful basis; separate developer-controlled tests should compare identical save, render settings, warmed pipeline cache, FG off for base FPS, and then visual change/FG separately.

## Cold shader preparation follow-up

The same public log shows Full preparation took 2,090,830 ms (34.8 min):
25,752 newly translated shaders, 0 cached, 16,993 generic pipeline checks
created, 8,765 native mesh checks unsupported. Aggregate worker time was
2,762,006 ms in translation and 9,561,309 ms in pipeline checks (over 77%
of summed worker time; not wall-clock fractions). Preparation and gameplay
reported identical translation signature `09a75681af6b92ef858f3e9b1368a16a`,
so this was not a detected shader-cache profile mismatch. The gameplay
startup checkpoint still reported 8,568 shader hits, 3,100 shader misses,
3,312 loaded PSO blobs and 58,146 created without entries, then finished its
initial queue at 13:46:13 UTC (~25 min after Play). No cache store failures
in that checkpoint. This demonstrates preparation warms some real work,
not the whole game pipeline combinations; no claim is made for actual
Balanced speedup without a matched cold-cache run.

We recommend Balanced for fresh NoMesh Windows installations: it still
translates shader containers, checks compute and previously drawn graphics
pipelines, and avoids generic checks of every other graphics stage.
Existing user-selected modes are preserved. Fast is translate-only;
Full remains available for diagnostic or longer pre-warm sessions.

## Follow-up: daylight and wet-material artifacts

At 15:30 UTC Astinix reported that evening and dry conditions appear normal
([Issue #18](https://github.com/cgz12345/vodka-legacy/issues/18)). The new
[#320](https://github.com/cgz12345/vodka-legacy/issues/320) from a GTX 1080 Ti
11 GB user (582.66, reported 0.9.2) has two daytime screenshots and reports
unusual lighting. Overlays show 1120x624 to 1920x1080, MVFG 2x, 18-20 real
FPS. The executable build identity is not known; the log upload failed.
The screenshots are different views, not a controlled before/after test.
Rain is therefore not a necessary condition for all reported lighting
symptoms, but neither report alone identifies a shader or causal change.

Audit found a concrete weakness in optional `LARP_AMBIENT_ONCE=1`: its
source-radiance feedback mask formerly had no frame, camera, or extent
identity and could suppress an unrelated/stale pixel, including emissive
surfaces. The revised optional non-RT path requires validated same-frame
camera/extent and per-sample receipts, uniquely addressable samples,
and at most 50% attenuation. Unproven depth, camera, skipped/depth-free
resolve, stale receipts and small dimensions fall back to unmodified
radiance. DXR and the default non-RT profile remain unchanged. The
default-off switch is still experimental: the ratio estimates indirect
feedback, not actual material emissivity, and the change is not proof
that #320 or rain shimmer is fixed. No player retest is requested.

The CPU mapping fixture and native WARP test are developer-only:
`python research/nonrt-lighting/feedback-receipt/receipt_grid.py`, and
the research CI's exact RAISE/KEEP test for matching vs stale camera,
two-part frame token, extent, age, missing individual receipt, disabled
switch and depth-free invalidation. Windows and hardware results are
tracked separately.

The feedback receipt CPU and actual WARP checks passed on the exact
development wrapper `5f2ec85` ([research CI 51808503184](https://github.com/cgz12345/vodka-legacy/actions/runs/51808503184)).
This includes 5,500 unique FP32 sample-axis mappings and the 69,120
channel checks across ten production RAISE/KEEP cases. A hardware image
comparison remains necessary.

### Deferred title camera identity

Further source audit found that the optional lighting passes used the
viewport source while translating compute command lists. That source uses
title-thread TLS and mutable viewport records, but thin-list translation
can happen on another thread after the title has advanced. The old
worker-side camera was therefore not reliable. This is a concrete
integration defect, not proof that it caused a given screenshot.

The follow-up records immutable camera/frame/time words only on title
DISPATCH, DispatchX and ExecuteIndirect calls with a recognized ambient
resolve, radiance or reflection-miss pipeline. Other commands keep the
existing deferred path and RR epoch layout. The receipt is replayed in a
scoped context, with missing/invalid data selecting the spatial fallback.
The title viewport source is now also registered for optional lighting
without depending on FSR/DLSS/XeSS startup success. Failed optional
feedback PSO creation retries the ordinary spatial pipeline instead of
removing ambient compensation. Actual shader selection still requires
verified resource views and camera geometry. The runtime logs a first
validated title camera receipt or an unavailable receipt; this is useful
for a developer's next hardware test.

The source-level unit tests cover frame advancement during capture, full
64-bit frame/time identity, explicit missing camera, replay-scope
restoration and legacy/new thin stream layout. A local isolated Rust
receipt test passed on 1.98.1; the full Windows typecheck and game run
remain separate gates.

### Intermittent image breakup, continued session

Astinix's [15:31 UTC continued log](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8069963977)
and [15:35 description](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8070036289)
separate the intermittent pixel breakup from the earlier rain/daylight
complaint. The 16,953,127-byte log begins with the exact SHA256-verified
7,997,191-byte earlier log. Only the new suffix, 14:45:16.903 to
15:30:45.582 UTC (45m29s), is counted here; no duplicate samples.

- 334 logged dense-scene FPS samples: median 11.6, range 5.6–30.0.
  14,787 logged dense hitches: median 89.9 ms, p95 133.0 ms; median
  thin-list wait 72.9 ms, p95 108.8 ms. Thin wait is the largest of the
  selected timing fields in 14,511/14,787. No logged error/device loss.
- 542 periodic XeSS FG meter windows: 347 reported some displayed output
  uplift (median 11.9 real presents/s, 23.2 shown/s). In those 347
  windows, 39 report missing inputs and 22 report a pause; there are
  4,207 present intervals over 100 ms. No SDK interpolation-failure
  warning is logged. These are selected meter windows, not a frame-accurate
  measure of the video artifact, and non-generating windows can include
  menus or idle scenes.
- The symptoms may involve interpolation at uneven/low real frame rates,
  input discontinuities, temporal upscaling, or rendering/texture detail.
  None is proven from the text or meter alone. XeSS input history is
  already reset on missing inputs and signature changes; the log does
  not expose the exact reason for each gap. Preserve the thin-list
  worker path rather than applying PR #202's global deferral disable.
  Developer-only matched FG-off/FG-on captures and per-reason input
  telemetry can distinguish the source; do not burden this player with
  repeated tests.

Reproduce only the new portion using `python analyze_continuation.py
launcher.0.9.2a.2.log`. See `continuation-aggregate.json`.

### Earlier observations and clearer clip (15:53–15:56 UTC)

In his [follow-up](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8070390896)
Astinix points to [0.8.5](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-7671912304)
and [December 21](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-7905308427):
the artifact also occurs with frame generation disabled, including FSR
and XeSS; native TAAU seemed better but could not be combined with FG.
This predates 0.9.2-a and motivates a separate TAAU + XeSS FG experiment.
The [clearer clip](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8070463370)
is 8.899s, 1920×1080, 60fps capture (not game FPS).
At 4.5s/5.0s the jacket exhibits strong rippling bands and the overlay
shows 10/9 FPS with no active FG multiplier, 105.2/105.4ms real frame
time. Before/after frames recover to roughly 18–20 shown FPS. This is
visual evidence of a coincident presentation change, not a causal
diagnosis, and the user reports it independently of FG. The raw
attachment is not copied into the repository.

See [native TAAU + XeSS FG](../../../docs/NATIVE_TAAU_XESS_FG.md) for
the adapted PR #202 path and developer-only A/B plan.

At 16:07 UTC [Astinix clarified](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8070648088)
that distant buildings and vegetation sparkle even in the evening, at
04:48 in-game time. This refines the prior dry-evening observation; it
does not establish that the distant shimmer and clothing breakup are
the same rendering fault.

To distinguish intermittent plain presents from SDK failures without
requiring repeated player experiments, the development XeSS meter now
also aggregates **actual consumed-input receipts**: no submission,
explicitly missing guides, stale temporal epoch, native-output mismatch,
input flag/camera/geometry refusal, enable/tag errors, accepted inputs,
history resets and SDK present errors. The older global capture-stage
hint may describe a different frame. The new counters appear on the
existing five-second log line, and do not alter generation or image
quality. A no-submission event may be normal UI or loading, not proof
of a bug. Two isolated source-contract tests passed; exact Windows
runtime CI remains to be checked.

### Follow-up: temporal upscaler history at title-recording frame

Source review found FSR and XeSS previously sampled the global title frame only
after host-list translation/resource synchronization. The history policy treats
an advancing gap greater than one (or a reversal) as a reset. A deferred or
slow host-list drain can therefore make consecutive title dispatches appear
discontinuous. This is a plausible additional source of history instability,
not a proven explanation of the reported flashing.

The development patch stamps the title frame before dispatch hand-off and
preserves that stamp through both direct and deferred evaluation, FSR and XeSS
history, and XeSS consecutive-failure accounting. Real title-frame gaps,
explicit resets, invalid FSR timing, resolution changes and invalidated
history still reset as before. The existing epoch handling is unchanged.
A bounded 120-dispatch counter reports actual reset reasons (when any occur),
rather than inferring them from FPS. Five standalone production-module CPU
tests passed, including delayed worker-frame simulation and counter rollover;
Windows validation and real GPU evidence are still required.

### 16:45 UTC dry-day grey/white screenshots

[Issue #18 follow-up](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8071440196):
Astinix reports a grey/white image on 0.9.2-a even in the daytime with no
rain and supplies two 1920x1080 screenshots (not a matched comparison).
The first shows an 08:20 shaded alley with 22 shown / 11 real FPS,
88.8 ms real frame time, 1% low 6; the second shows Escalera St, warm
direct sun beside grey shadow, 20 shown / 10 real FPS, 101.9 ms,
1% low 5. Both overlays show 960x544 to 1664x936, XeSS 2x.
The car still has red paint and some foliage/direct sunlight retains
warm color. This is not evidence that the complete output is globally
desaturated. Dry shading, indirect light and fallback reflection are
plausible additional targets, not just wet surfaces or frame generation.

Purely descriptive pixel measurements in the original 8-bit screenshots:
in screenshot 2, sunlit asphalt ROI (x240..419,y650..799) has median RGB
(164,139,105) and median HSV saturation 0.353; shadowed asphalt
(x1500..1769,y730..839) has median RGB (36,36,39) and saturation 0.068.
In screenshot 1, the grey shaded wall ROI (1190..1459,150..269) has
median RGB (122,126,128), saturation 0.047; foliage at
(933..1079,30..147) retains saturation 0.351. These are different
surfaces or spatial regions, display-encoded data, not a calibrated
estimate of shader radiance or the correct art direction. No matching
stable/upstream screenshot at the same camera/exposure is available.
Original attachment SHA256 b75a93e2df9a5eea825f2f7107314229cfcc91396e4f2f573aee9fe6afdb4069
and ef98c0bf7bb1e6dfd1ce5364c36e4a2db9b67e3c8a1d0b41ee6a44b6c3ef562e;
raw images are not copied to the repository.

Source audit: the Windows launcher enables TINTED_FILL/STABLE_AMBIENT
by default. The old tinted floor still mixes 35% of a componentwise
maximum even when enough luminance is already present, and the final
diffuse merge also takes a componentwise maximum. Both can add neutral
channels and change chromaticity/brightness. The default stable
specular miss is deliberately scalar neutral, another possible source
of washed-out shaded appearance. None of these observations proves the
cause of the screenshots. The current exact 48781ba candidate is already
in the maintainer's real V100 test, so do not perturb its defaults.

A separate reproducible CPU arithmetic study is at
`research/nonrt-lighting/chromatic-floor/energy_contract.py`.
It tests bounded luminance floor and conservative reflection tint ideas
without changing the tested candidate or increasing the old reflection
luminance. Compare same-camera sunlit/shadowed surfaces, native TAAU vs
external upscale, and FG off/on; read the current SSGI and BVH receipts
before attributing any picture change to them.

At 17:00:29 UTC [three further screenshots](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8071738239)
show dense-city driving at 17/8 and 16/8 displayed/real FPS
(122.1 and 123.3 ms, 1% lows 6/4), and a narrow shaded alley at
25/12 (80.9 ms, 1% low 6). The first explicitly shows 6.3 of 7.1 GB
with the VRAM-nearly-full warning. All use XeSS 2x, 960x544 to 1664x936.
The yellow-green vehicle roof and blue tail strip retain chroma, while
metal duct surfaces and shadowed walls have strong grey/white response.
This reinforces the localized shaded/reflective-surface hypothesis and
the separate performance/memory limitation; it is not a matched scene
or proof of a specific shader fault. SHA256 of the three original PNGs:
c403be6a474c3e8dfacb19a0e3a3556232e296846a0e3e13a862044fa843e67c,
78376f2b7d56d766893201087c21ee5f3a4a3c8706d741a17ef9170f251b35a9,
6ce87dcd03b6d7183a2b008e9f1ceb21818b1700d5568e54913310124c7ceabb.

### Bridge shade and same-alley camera turn, 17:13–17:19 UTC

[Sunlit view](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8072005878),
[under the bridge](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8072048363),
and [same alley, camera turned](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8072116842).
The reporter says certain lighting looks fine, then that passing beneath
the bridge into shade makes it grey, and that only the camera was turned
between the last two alley screenshots.

The bridge pair has 16/8 then 18/9 displayed/real FPS, 121.2 and 107.1 ms,
both 6.5 of 7.1 GB VRAM and 1% low 6. Median display RGB for the same
vehicle's approximately corresponding roof patches is (91,92,72)
at ROI (930,624,1110,659) on the sunlit street versus (182,189,149) at
(830,603,1010,640) beneath the bridge; luminance proxy 0.354→0.723.
The blue rear trim likewise brightens, while the dark tail panel is
similar. This makes a uniform global saturation correction particularly
inappropriate. The alley pair shows 29/15 and 28/14 FPS, 67.6 and
72.8 ms, 1% low 6. The visible sunlit wall changes to a shaded wall,
and the same characters' clothes look brighter from the back; the camera
angles expose different material surfaces. These are not aligned HDR
samples. Auto-exposure, different surface orientation, title lighting
and the screen-dependent indirect estimate could all contribute.
The screenshots alone cannot distinguish them.

SHA256 of the four original PNGs:
4b793d82ccc9f9aa16150983897c9fd233797d4cf90e3048b35c5b8daaab64a9,
130dd1118f4a4426b9252ca41c290458ee632a2bc2e3120f5c9bb0c2d2e2a9e3,
5d5bda63bfc1c94c9f74607a7d6d3d25b36d9ae28b5fc333017b612c20a39f12,
c10079a5fe620388078a0fe985afb911aa36b4f6bde8323f64619332e9420e41.

The independent chromatic research kernel passed 4,104 WARP cases.
Actual-source opt-in prototype WARP fixture also passed
([CI 51820593269](https://github.com/cgz12345/vodka-legacy/actions/runs/51820593269)):
offscreen red retention 0→0.003719, red offscreen RMSE
0.411500→0.410732, mean RGB RMSE 0.015007→0.015015. This is a tiny
difference in that synthetic scene, not an offscreen lighting solution
or justification for a default change. Prototype remains unapplied.
Existing world anchor visibility in the same run has offscreen red
retention 0.175856, but neutral world diffuse showed 0 gain in its
own fixture.

The fixed candidate already includes screen-space history/visibility
and partial BVH occlusion. For larger view turns, rays and depth do not
recover radiance from the surfaces that leave the screen. The source
uses a camera-dependent radiance grid and room mean; its stable
100 ms filter also cannot cover all 107–123 ms real-frame intervals.
Do not turn this observation into a chosen root cause until the
matched hardware test, because the title can legitimately adapt
exposure to camera orientation. A longer-term world-position/normal
surfel cache with explicit age, material/scene generation and
exposure-domain receipts is a possible direction. See
`world-surfel/view_turn_fixture.py` for static/full, partial/short,
and offscreen light-change failure controls. No current source change.
