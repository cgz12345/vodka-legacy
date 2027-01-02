# Issue 18: video write-back timing audit (internal)

[Reporter, January 2 UTC](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8295412442):
stock 0.10.2 and a render-clock-patched 0.10.2 both have TV audio/video lag,
in-game console splash then return, and Snapmatic video lag at 1664x936
XeSS Balanced and 1920x1080 XeSS Quality; diagnostic build with a different
cache allegedly has lower lag. No matched video-session logs or prior
known-good release identity supplied. Separate camera report
[8295411610](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8295411610):
camera image froze 2–3 seconds, worked during a police chase, stopped after
character death. These are separate symptom groups, not proof of a shared cause.

## Source review

Compared downloaded release source archives 0.10.1 SHA-256
`66c1d8c1f9934eb0043c05d81e93bf8be7c6b5f165018e3c79580d7aa624a1ba` and
0.10.2 SHA-256
`8b237914d25aefcf44ef7c0eafc6e24d3936a750149442df442d6872a6827ea2`.
The video detour/wrapper in apps/larp/src/hooks.rs is unchanged (that file's
only change is opt-in near-texture prioritization), the exact build hook
table in larp-game/src/hooks.rs is byte-identical, and the Media Foundation
wrapper packages are byte-identical. The direct video-plane write-back and
feed implementations in larp-gpu/src/texevents.rs are identical; 0.10.2 added
opt-in texture-arena pressure handling in other sections and its periodic
sweep; do not infer that the arena change caused the video problem. No prior
known-good video source or matched trace exists.

The existing validated detour is after the title has waited for the decode.
It calls the original cache write-back, checks the existing player state and
plane-set fields, then synchronously reads/detiles the present video planes'
console layouts into upload memory and enqueues the resulting host texture
copies, before the next submission reads them. Same set is not evidence of
same decoded bytes (set reuse is legal); do not skip repeated sets, defer
reads into re-used decoder storage, discard pending copies or bypass the
existing state/lifetime checks. This stage can consume CPU/wall time and
could be measured; it does not prove the audio or console failure is due
to video write-back. Diagnostic versus ordinary build with different caches
is an uncontrolled comparison.

## Isolated opt-in receipt, no change to playback policy

`LARP_VIDEO_WRITEBACK_AUDIT=1` enables coarse aggregated timings in a
normal build. It initializes before the title workers enter the hook.
Only when enabled, take a clock before and after the original call; report
original cache-writeback wall time separately from post-original wrapper
wall time (state/metadata checks and plane feed included). Count completed
hooks and each skipped reason, same-set observations, requested planes,
planes with no matching texture, and immediate existing-host uploads
separately by plane and texture count. Zero immediate uploads is NOT a
lost video frame: deferred host copy creation may consume an already stated
event. The hook now returns these local outcomes from the existing feed
rather than reading any new title pointer. No contents or resource addresses
are added to the audit, no extra texture reads, no decode/audio/present
intercepts, no new waits or allocation on the playback path. Aggregation
uses a try-lock only after the hook's original work; dropped receipts are
explicit. Frame-statistics thread drains the bounded counters even after
playback stops; one aggregate line per nonempty reporting interval. If the
frame stats themselves stall, receipt delivery waits for them. Counts are
completed hooks, not decoded or presented FPS. The wrapper threshold
16,000 us is a diagnostic threshold only, not a playback deadline.
Default off: no additional clock reads, lock, per-plane counters or logging.
Ordinary and diagnostics-feature application typechecks are required.

Source patch SHA-256
`cbd8c993f8b77fa8c9cef16f6b9ab7d3c8b7b8a71fcee7cbc9394e3afda8852f`,
exact archived 0.10.2 baseline tree
`64254516e68f8eda12054fb2be9fb9eebf2bf8f0`, isolated tree
`475ed1b61a594ee916dc8f83b2d653f1fa2befb1`. Independently replayed with
strict whitespace and reverse-check. [Windows validation 53230395387](https://github.com/cgz12345/vodka-legacy/actions/runs/53230395387)
in progress: two exact new counter tests, existing texture arena and
ordered drain regressions (including real mapped WARP upload), overlay,
ordinary and diagnostics application typechecks.

No new candidate shared, no hardware playback acceptance, no claim of
repair. Next evidence: use existing ordinary/diagnostic log if supplied;
compare identical scene/cache/settings with audit on only when authorized.
Separate high wrapper time from missing/irregular hook calls, audio/present
cadence and actual video appearance before attempting behavior changes.
If the video hook is not placed or never entered, its receipts cannot
diagnose the decoder. Camera recovery after a state transition requires
separate temporal guide/resource ownership evidence.
