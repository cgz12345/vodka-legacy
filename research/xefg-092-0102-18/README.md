# XeFG comparison of 0.9.2-a and 0.10.2 (#18)

Source: [Astinix at 15:32 UTC](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8284425410), nine attached logs in Vodka-092a-vs-0102-XeFG-Pacing.zip, SHA-256 `1008a75473c1b4fdd94c76bee06dfc727c5c76de9b8dd44d9629c2bdb7828af9`, all ten ZIP members CRC clean; analyzed as text only, no third-party scripts. Three old builds `65a06186a950-20261225110622`, six current `31f52fbb7c9f-20261231212525`. Exact 0.10.2 public source SHA `8b237914d25aefcf44ef7c0eafc6e24d3936a750149442df442d6872a6827ea2`; downloaded old release source SHA `e89ff4acd5aa9f2ef1ec01fa97a94baba40411dbb10c20211395bb3898006fc4`. Same GTX 1070 per reporter; unlike routes, sharpening overrides and cap (B6 explicitly 30), durations. Not controlled gameplay and not a measurement of physical scanout.

## Independent reparse

Five-ish second XeSS meter lines with zero without-inputs/pauses and positive base rate. Sum shown / sum base rates. The two archives don't have common receipt definitions: no receipt count on 0.9.2-a is unknown, not zero. Last two columns are accepted/reset only in those exact uninterrupted windows, not full session.

| Run | Windows | Base | Shown | Ratio | Below 1.9 | >200ms peak windows | Accepted / reset |
|---|---:|---:|---:|---:|---:|---:|---:|
| A1 Balanced 936p | 157 | 10.213 | 20.204 | 1.9782 | 4 | 0 | n/a |
| A2 TAAU 936p | 0 | n/a | n/a | n/a | n/a | n/a | n/a |
| A3 Quality 1080p | 155 | 9.753 | 19.206 | 1.9692 | 13 | 7 | n/a |
| B1 Quality 1080p opt-in | 8 | 8.275 | 14.662 | 1.7719 | 8 | 3 | 335 / 77 |
| B2 Balanced 936p opt-in | 44 | 11.211 | 19.882 | 1.7734 | 44 | 0 | 2487 / 564 |
| B3 Balanced 936p | 10 | 9.880 | 17.760 | 1.7976 | 9 | 4 | 498 / 102 |
| B4 TAAU 936p | 33 | 11.670 | 20.624 | 1.7673 | 32 | 4 | 1938 / 444 |
| B5 Quality 936p | 47 | 10.526 | 18.387 | 1.7469 | 46 | 0 | 2494 / 629 |
| B6 Quality 1080p | 127 | 11.931 | 20.791 | 1.7427 | 126 | 14 | 7637 / 1962 |

Narrow 6000–8500 last host draws/frame: A3 73 windows 1.9605, B6 45 windows 1.7555. A3/B6 same render 1280×720 and output 1920×1080. B6 has higher actual base and shown FPS but lower ratio and more long intervals. All six new runs: window-level Pearson correlation between `2 - shown/presents` and `history_reset/accepted` = 0.993–0.997, absolute mean difference 0.004–0.005 (0.4–0.5 percentage points rounded); B6 0.996, ratio shortfall 0.2573 vs 1962/7637=0.2569. This is strong quantitative association, consistent with an accepted reset suppressing one interpolation opportunity, not proof of per-frame association, reset origin, actual display timing or causal route. Old reports do not have these receipts. Full B4: 13,195 accepted, 3,551 reset, 520 explicit missing = 520 native recording-frame-crossed, SDK present failures 0. B6 8102 accepted, 2088 reset, zero explicit missing/SDK present failures. B1/B2 opt-in single forward-gap SR suppression still shows nearly the same FG penalty; SR quality and FG are separate.

## Exact source comparison

- 0.9.2-a dlssfg.rs uses `reset: d.reset` in copied inputs. 0.10.2 adds `kept_reset(d.reset, before, frame, pose)` detecting frame gaps and camera cuts; it obtains `crate::frame::current()` on a deferred worker, not original recording stamp. XeFG tags `reset_history: u32::from(input.reset || !r.enabled)` in BOTH, so it also includes re-enable warm-up. Correction [42-leaf](../fg-record-frame-18/README.md) changes the accepted history frame origin only, retains explicit reset/cut/gap and stale-resource safety. Full CI42/43 passed but no physical gameplay verification. Do not revert all new reset safeguards or refresh a stale native stamp.
- Both source archives' frame.rs `generation_owns_flip(layer_effective, xess_presents, observed)` includes active XeSS proxy chain even if the last observed output is 1x. Both `flip_pacer` explicitly discard adaptive controller when generating, even on poll; both suppress the native adaptive/vblank hold for generation ownership. `xefg::presents()` is active startup in both. Therefore `adaptive blocking flip on=true` is configuration, not proof adaptive controller is holding while XeFG owns pacing. The newer recovery_limit/next_hold changes affect the unheld/base path when generation is not owning flip; they are not an explanation for continuous XeFG windows alone. Keep separate direct gate/base interval and SDK interpolation receipts; do not force two pacing owners. 
- Meter shown uses SDK-reported frames_presented and max(1) on successful status queries; rates are rounded; counts not physical display timestamps. Exact per-tag present-id joining can further distinguish requested-reset, warm-up, no-tag, and actual 1x/2x result; no additional player testing requested. Future physical comparison exact stock vs eligible internal candidate, same scene/camera, cap/sharpening/cache, opt-in shared reset receipts, actual SDK counts and base timing; do not distribute development build or claim fixed.

Astinix also mentioned CNF release and possible future source at 15:39 UTC. Reported promise is not an available verified source release; no external binary execution or migration until a compatible licensed source exists.
