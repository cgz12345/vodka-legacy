# #18 cross-upscaler dot breakup

[Astinix's new report](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8278910328), 2027-01-01 UTC, states the image breaks into dots with both FSR and XeSS super-resolution. [Existing log](https://github.com/user-attachments/files/37074960/launcher.log), independently downloaded 2,555,561 bytes / 6,996 lines, SHA-256 `a534e854abf8edfe02ecaad8301fd00200de06381e24b1fa4b5f0f8822773973`. No exact affected-frame timestamp or screenshot in this report; do not equate it automatically to the earlier slow-motion stuck patch.

Both gameplay launches use official 0.10.2 BUILD-ID `31f52fbb7c9f-20261231212525`, native PCI 10de:1ba1 GTX1070 8060 MiB, NVIDIA 582.78, 16 GB system RAM; both end in orderly title shutdown and Game stopped. Earlier entries were preparation, not gameplay.

| Actual receipt | FSR | XeSS |
| --- | --- | --- |
| UTC game session | 09:58:04 – 10:19:49 | 10:20:55 – 10:26:05 |
| Title FidelityFX context | FSR 3.1.6 | XeSS 2.0.2, successful init |
| Max render / output | 1280×720 / 1920×1080 | 1280×720 / 1920×1080 |
| Sharpening / actual FG | off / XeSS 2x | off / XeSS 2x |
| Accepted XeFG inputs / history resets | 2497 / 572 (22.9%) | 1030 / 268 (26.0%) |
| Accepted-input 5s windows, median application presents/s and SDK pictures/s | 51, 10.5 / 18.6 | 21, 10.6 / 18.2 |
| Aggregate explicit-missing, stale-epoch, output/flag mismatch, camera/guide/enable/tag/SDK-present failures | all 0 | all 0 |
| World-wait-expired warnings | 370 (first entry into world, substantial cold activity) | 0 |
| Logged copy geometry warnings | 8, all exact native self-copy | 8, all exact native self-copy |

The display rates are aggregate present/SDK receipt values, not a controlled native performance comparison or physical scanout. There are long periods with plain presents/no accepted inputs (FSR no_submission 54,871, XeSS 11,349); do not count them as interpolation errors. No ERROR/PSO refusal/translation failure lines in the gameplay launches. FSR compile throttling at available physical RAM 1930 MiB but commit 28,132 MiB; a warm XeSS manifest replaced eight entry/blob mismatches. No blanket cold-cache claim: dots reported on both, the second with no world-wait warnings. World scene samples within 7292 MiB budget (FSR max 6533 MiB, XeSS sample 6664 MiB). Copy warnings report equal 1280×736 format19 backing resources and same native identity, exact rejection already separated by internal 36th diagnostic; this is not evidence of mismatch between context capacity and padded backing texture. Do not remove the copy guard.

Both launches indicate the driver profile setting was applied (0x001abc0f=0x80000000), yet actual 2,097,152-slot heap probe failed (E_INVALIDARG), using 1,000,000 host views. Only 606,782 direct title view slots are mirrored of requested 1,245,184; higher shader indices map to null rather than out-of-bounds. No actual high-slot use established by allocation, and no 'title slot past its end, not made' CPU-write warning in these logs. The [older #18 0.10.1 session](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8261093971) (archive CRC verified, 10,589,852-byte log SHA `7e1ee9e246d34620525035a0ff29694492efa67dc154207e816e478bc7c31ffe`) already had identical profile value, failed probe, clamp and title count. It used actual TAAU selection plus XeSS 2x; therefore the capacity behavior is not newly introduced by 0.10.2 or proof of the dots. Do not bypass portable capacity or urge another driver profile change.

Both super-resolution backends exercised actual shared XeSS FG. Thus the fault is not reported only on one upscaler, but common FG, renderer, scene/overlay ownership, descriptor usage or output path remain unisolated. The absence of aggregate failed receipts does not guarantee visual output is correct. A previously observed FG-off state during the ordinary scene would be useful, but no additional test demanded. [Reply](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8278994716). No source patch from this log alone; physical comparison should use matched scene and actual FG off versus on, distinguish scene-only from composed output and pinpoint corruption at the affected frame rather than force new shader/heap/pacing policies.

## 12:59 UTC paired FG evidence, actual 0.10.2

[Astinix’s paired report and videos](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8281469633) closes the previous common-FG confound. Both logs show exact public BUILD-ID `31f52fbb7c9f-20261231212525`, same native GTX1070 PCI 10de:1ba1 / 8060 MiB driver 582.78, XeSS Quality, sharpening off, same 1280×720 → 1920×1080, NoRT. Both logs end normal title shutdown, zero ERROR lines. SHA and sizes: FG on log `3b41866038500a76a96edfd040c986287a0923648536a3e32463581688f4b2a8` (458,821 B, 1,354 lines); off `a27a1fd47b26ca7ea164b1e4dbdc8ababd70b7c6e3b23e680b8315a64134e423` (986 lines). Both MP4 videos 1280×720 30 fps encoding: on 31.633 s SHA `98b7410025b69036e0a8fa8463e57b437e2b7726f7e3e413006669fcb0f3ac94`, off 32.966 s SHA `d5aee10dc6f3afd88929c27d060e34c5f0e47aad636e69263c3dd7982fb9f9df`. Only visual frames were decoded. Inspected contact sheets and full-resolution 4 s on / 21 s off crops of the same outdoor storefront and character; numerous fine bright speckles on arms and hair/beard are visible in both; background/geometry largely present. Cloth has patterned texture, do not label every dot an artifact. Off clip includes initial loading/fade, not proof of black screen. The clips aren't exactly pose/time matched; no numerical FPS or temporal noise equivalence claim. On overlay approximately 9–10 real / 18–21 shown FPS, off approximately 9–10 FPS in comparable gameplay, not benchmark.

| Receipt | ON | OFF |
|---|---|---|
| Actual FG swap chain / termination | XeSS 1.3.1 2× / true | none / false |
| XeFG accepted / history resets | 475 / 117, other validation/SDK failure fields zero | no receipts |
| World-wait-expired | 174 | 0 |
| Reported SR history 120-dispatch windows | 3, forward gaps 16/26/26 | 2, forward gaps 28/34 |
| World dedicated usage/budget MiB | 6668/7292 | 6396 and 6404/7292 |
| Minimum logged system commit headroom MiB (RAM samples) | 16983 | 19809 |
| Selected shader folder receipt | 100 usable, 64 with views, 16 no-ray, 15 no-ray64, 0 refused | same |

Both still use the portable 1M-view heap, title slots beyond 606782 clamped null, no proof of bad material binding. Both have the same active mesh grouping/mixed prep, no PSO or translation error proven. Generic indirect dropped warnings persist (4 ON vs 1 OFF; not tied to pixels). Crucially **actual FG and cold pending pipeline drops are not necessary**: the off clip still shows speckles with zero world-wait-expired. Both activate automatic specular stand-in 0.75, sky 0, stable depth-free fill; one recorded half-size 640×360 fallback message each, both record repeated diffuse/radiance coverage with zero view rejection, failed pipeline and prerequisite unavailable after initialization. The current `note_diffuse` ignores Role::Miss, and old `note_miss` is never called; the log cannot give the default specular dispatch coverage or discriminate opaque/alpha. Experimental confidence route remains off. This is a credible shared renderer/lighting lead, not proof of specular or descriptor cause; don't turn off all reflections, expand heap, or enable BVH/experimental switches blindly. A bounded ordinary-path coverage receipt is a concrete diagnostic improvement; eventual matched developer captures at the real affected pixels need pre/post specular and temporal stages, not another broad player test. [Maintainer response](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8281611113) thanks and closes the repeat-test request.

## 13:07/13:29 UTC: opt-in single-gap experiment and FG interruptions

[First follow-up](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8281674076) and [second paired follow-up](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8282054632) report that `LARP_TEST_XESS_SINGLE_FORWARD_GAP=1` changes screen breakup to visible held frames/hitching, with FG still intermittently disappearing. All three logs verify stock 0.10.2 build `31f52fbb7c9f-20261231212525`, GTX1070 8060 MiB PCI 10de:1ba1, driver582.78, actual XeSS Quality 1280×720→1920×1080 sharpen off, and explicit environment variable. Exact files and hashes:

| Session | Log bytes/lines, SHA-256 | Video 1280×720 30fps, duration / SHA-256 |
|---|---|---|
| 12:59:53 FG on | 774083 /1972, `0b305ae071bfd4e121cf9d789e557280faf79856546c7b760d9fe15e27659e8a` | 26.233s `a3e197d1a4ac753436f59659707ccd9e0373b14d75d77fc1658ca3569fc6c60a` |
| 13:16:38 FG off | 416273 /1211, `f24ab54ebb39d3a1d8bde875b5bbe6926b2d87d04d17812122200bae258bdcd7` | 32.999s `1c2509f535dba52705399d4680ed7643f00f755a48c61c5eca7370b6b0075351` |
| 13:25:12 FG on | 395849 /1113, `82327ecb5481dbcdbccb0e202ee6210a1d1edc56ee063f6c753f4ae59ab4657b` | 32.099s `389273d02e5f4821a8d66e581112d11fb50df905b9884a9406c166e381068c5d` |

| Actual receipts | First ON | OFF | Second ON |
|---|---:|---:|---:|
| Complete SR 120-dispatch windows | 8 | 3 | 3 |
| Single forward-gap resets suppressed (experimental) | 211 | 89 | 73 |
| Remaining large forward gaps in these windows | 5 | 1 | 1 |
| FG accepted / reset | 990/231 | none | 444/104 |
| Explicit missing, stale/validation/SDK failures | 0 | N/A | 0 |
| World-wait-expired | 0 | 0 | 0 |
| Long freeze event | 2313ms | 2240ms | none in provided log |
| Logged physical RAM minimum MiB | 562 (freeze minimum260) | 525 (freeze minimum505) | 375 |
| Commit headroom min MiB | 16302 | 18059 | 17701 |

First log ends mid-play, no ERROR or shutdown evidence; later ON/OFF logs terminate normally, zero ERROR. FG-on logs actually initialize XeSS FG 1.3.1, FG-off does not. The 89/360 and 73/360 receipts demonstrate the experimental switch is active, not actual generated-frame loss causality. Both FG-on accepted-input reset shares ~23%, despite suppressing single skipped frame resets in SR. The first ON stall lists ListsLeft905ms, CardWait101ms, ThinWait101ms with no storage or pipeline requests waiting; the OFF stall ListsLeft1132ms, several DiskRead101–117ms with ≥16 waiting and oldest542ms, no pipeline waiting. Competing waits and low physical RAM, not GPU OOM. Logged GPU usage below 7292MiB, internal streaming pressure warning possible. Individual captures are not route-matched to earlier switch-off and there is no common frame-level timestamp between recording and log. Direct sampled visual review showed same outdoor route, geometry largely intact; FG overlay changes from 15–19 shown to 8 on and back; FG-off 7–10. ffmpeg near-identical-frame detection at -50dB and 0.25s sees repeated/near-static intervals on both (e.g. ON 0.3s at 1.3s and OFF 0.367s at 14.4s); encoding, actual low native FPS, static camera/scene and overlay can affect measurement. Do not treat these as exact display scanout measurements or confirmation pixel artifacts were replaced one-to-one. Distinguish earlier skin/hair speckles from reported screen breakup; not all visible dot patterns established same cause.

Exact shipped `fsr/history.rs::observe_reset_with_policy` opts only XeSS/SR out of delta==2 reset in same known epoch and exact render/output extents; explicit requested, larger/backward gap, initial and resolution changes remain; no frame-hold action. FSR and XeFG use their existing rules. `dlss.rs::dispatch` captures the frame counter at title-call entry and feeds it to FSR/XeSS history. `frame::current` counts origin wait tokens, not necessarily displayed or upscaled images. This makes true versus apparent skipped pictures distinct. In contrast `dlssfg::dispatched` computes FG's independent `kept_reset` and `copied_reset_causes` from **worker-time** `frame::current()` after recording GPU guide copies, rather than the originating call's `record_frame`. A worker can have crossed a frame boundary, thus spuriously indicate a forward gap even for consecutive title calls. Native TAAU already validates its recording stamp; no admission changes warranted. Even correcting this cannot bypass real title gaps, explicit resets, camera cuts, missing submissions or low frame rate. Next targeted source leaf should propagate the original frame stamp to the FG/warp shared reset decision, preserve all existing causes and safely handle unknown stamp; add bounded receipts comparing title and copy-time stamp, plus unit fixture for delayed workers. Do not set the single-gap experiment as default or reuse stale motion/camera/history. [Maintainer reply](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8282143055) thanks reporter and asks no further repeat tests.

## 13:49 UTC: TAAU/FG and render-scale observation

[Reporter follow-up](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8282432102): frequent resets reportedly persist at lower display resolution and different scaling modes. Native TAAU alone has no visible screen breakup; TAAU plus XeSS 2x FG at fixed 1664×936 reportedly still drops FG and hitches. XeSS Performance reportedly amplifies the breakup/dots relative to higher rendering quality. This separates ordinary native TAAU presentation from the FG problem and suggests that lower-resolution SR amplifies instability rather than solving it. No new logs or videos attached; exact reset frequency, frame-time differences, source cause and whether the earlier experimental option was active for each setting are not independently established. The source fix in `research/fg-record-frame-18/` is staged, and addresses the shared worker-versus-title frame stamp inconsistency without suppressing valid resets. Do not conclude that this fixes the reported breakup or request repeated player experiments while its CI is pending.


## 14:02/14:08 UTC, slow motion and native TAAU

[New screenshot/log and missing interaction highlights](../focus-1664-18/README.md) show FG overlay active on screenshot; latest actual native TAAU 1664×936 plus XeSS 2x FG has 2823 accepted, 729 reset, 69 explicit misses due to frame crossings and no epoch crosses. No FG-off session in this log, no exact screenshot timestamp; evidence supports investigating separate Focus highlighter/aliasing behavior without disabling recording safety. CI42 passed complete package with actual new tests (see [record-time report](../fg-record-frame-18/README.md)).
