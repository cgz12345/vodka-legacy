# XeSS actual present receipt consistency (#373)
 
The player reported bundled frame generation stutter on a GTX 1080 Ti; no backend, route, or timing logs for this symptom are available yet. Existing FSR interval drop partition and XeSS five-second input/SDK/timing receipts are retained. Do not attribute the reported stutter to the change below or claim a performance improvement.

Exact 32-leaf source tree: `9a1433f5f3cb1922390c850ca5799dbb799cbcb0`. In `crates/larp-gpu/src/xefg.rs`, `record_present` already clears the last generated multiplier for a failed SDK query, negative generation result, disabled FG or 0/1 picture. The separate shared `OBSERVED` can remain stale when the negative-result recovery attempts to disable FG but that SDK call also fails. Its update previously occurred after the XeLL wait and used a separate predicate. This is an independently observable state-consistency defect, not an established cause of stuttering. The XeSS swap-chain ownership of flip pacing is unchanged.

The patch publishes the same validated receipt to `OBSERVED` immediately when recording it, before XeLL waits, including the zero observation on failure. No SDK call, pacing interval, timing policy, generated count, input tag, capability/default or rendering change. Extend the existing exact plain/disabled/failed/status recovery test to check the observer receives the same 2, 0, 4 sequence across all five failure/ordinary cases. Windows runtime/package CI and physical measurements remain pending. Keep the player's working OptiScaler/HelixSR setup unchanged.

Patch SHA-256 `f34c793f372e41dc8d42c01b4102c1fa942cfac431b8ef0316b6ad53d233faf2`, resulting tree `23aad1d963bacc478c11e927a6e00e3dd2f655b8`. Unpublished maintenance only.


## Reporter log follow-up (2026-12-31)
 
[Attachment](https://github.com/cgz12345/vodka-legacy/issues/373#issuecomment-8255518264), SHA-256 `36076f5a29f18ca0471af9814ea59dabcb4cce74b42d8c99ebbd7646bd06ea24`, 3,068,854 bytes; no raw log copied here. All three launches are official 0.10.1 build `e8fc10ccf9fd-20261229215241`, GTX 1080 Ti 11106 MiB, driver 582.78, HelixSR 2.3.1/OptiScaler v10.0.0-dev loaded as a DXGI proxy. First two launches log `input=Upscaler, output=XeFG, provider=Nukems, enabled=true` in that external proxy, not native XeSS integration. The third logs `input=NvngxFG, output=NoFG, provider=Custom, enabled=false` for external FG but the proxy remains loaded. Streamline DLSS-G starts at 2x, reports changing picture counts in SDK status and three scheduled re-enables after 1x. No FSR interval records or native XeSS FG swap-chain startup records in any of these launches.

| Evidence | First launch | Third launch |
| --- | ---: | ---: |
| World-minute native FPS samples | 2 (19.0, 17.8) | 10 (12.4–21.8) |
| Median native FPS, world-minute samples | 18.4 | 16.0 |
| World hitch warnings (draws >=500) | 243 | 4089 |
| Median dt among those warnings only | 74.8 ms | 72.4 ms |
| Median prep / thin / Reflex among those warnings only | 14.9 / 30.5 / 0.2 ms | 11.7 / 15.5 / 28.3 ms |
| Median GPU wait among those warnings | 0.0 ms | 0.0 ms |
| World-minute VRAM usage vs 10338 MiB budget | 6378–6614 MiB | 6467–6871 MiB |
| Exit | title shutdown | title shutdown |

The first run includes a 2208 ms freeze; the second was short, without world samples; the third records zero freezes or ERROR entries. The third has 123 application-present intervals, 12846 native application presents, zero private-generated application presents, median native present FPS 15.7. These counters expressly exclude compositor/display output and do not count Streamline's internal generated pictures. DLSS-G reports `presented_each` 1 (8 log samples), 2 (16), 3 (9), 4 (20), 6 (5); these are sparse SDK snapshots, not a frame-by-frame measured rate or physical display proof. The 90-present re-enable attempts are actual recovery events, but changing settings, menus, third-party interception, host queue/Reflex waits and the low base frame rate cannot be separated from these non-matched sessions. Do not infer that GPU core utilization is low merely because recorded GPU wait is 0.

[Replied](https://github.com/cgz12345/vodka-legacy/issues/373#issuecomment-8256024199): ask which option was observed, without repeat testing. Current evidence is about a mixed external proxy/Streamline route, not a bundled FSR or native XeSS regression. The 33rd-leaf XeSS observer correction is separate and should not be marketed as a fix for this physical report.

The saved launcher settings identify `frame_generator=dlss` in all three sessions, with `frame_generation=off` in session 1 and `2x` in sessions 2/3; all have `reflex=boost`. The last session later shows Streamline configuration transitions with requested generated counts 1, 3, 1, 2, so it is not a constant-multiplier comparison. The release `dlssfg.rs` recovery state has a deliberate 90-present streak, three immediate attempts, 15-second cooldown and focus/resume handling (#67/#205). The three log warnings match that existing recovery policy, not a newly identified scheduler bug. Preserve it and the normal Reflex policy until a matched backend-specific trace supports a change.
