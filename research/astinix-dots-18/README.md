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
