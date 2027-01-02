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


## Further comparison and related reports

The published 0.9.2-a source archive (SHA-256
`e89ff4acd5aa9f2ef1ec01fa97a94baba40411dbb10c20211395bb3898006fc4`,
verified against the release asset digest) also has byte-identical
Bink wrapper block (`895ecee4d86f792a493c865b0864d1b4de798c98649f99b21d27739000d29b7a`),
feed/video block (`d8c8b5a87baca804de7663c883575f8b8ecdbde4f2eda4b8f14837ef389481f7`),
foreground upload reservation/wait implementation
(`41fd572da77ab18fd2d66005b71f3e237b589291a8b16f9e26dbf2cdc5f130f0`),
and Media Foundation wrapper compared to unmodified archived 0.10.2.
The existing shared arena can wait in 100 ms intervals for an in-progress
allocation up to 2 s, then make alongside it. This is an existing path,
not proof of a new 0.10.2 regression; do not shorten waits or increase
allocation churn without evidence. The 0.10.2 opt-in arena-pressure
function only gates speculative reserve work; its disabled-path pressure
reads are relaxed atomics, not an additional blocking lock.

Reviewed Astinix's prior render-clock A/B archive (same SHA-256 as in
`research/xess-render-clock-18`; CRC verified). Control/patch contain
13,802 / 17,742 lines respectively, Bink DLL binding receipts
(11 HLE, 49 host, 0 missing) but no diagnostic video-plane lines, no split
timeouts, no video-specific timeline. Cannot use these unrelated sessions
to infer current playback cause.

An external [Antigravity report](https://github.com/Kuda-Gara25/larp-antigravity/issues/1)
describes a similar stationary smartphone symptom and claims a previous
Bink fix by invalidating loose-window descriptor stages on idle removal.
The issue closed without logs. Its current `shadow.rs` blob
`db361d6d64d6e53ab6bdb093c3f1d5bd7f515294` does contain
`stage::changed` under its old loose-window mutex, citing weak cross-frame
`CopyMemo` caches. Our exact released Legacy draw Memo instead owns
strong Arc references in its range and exact-span entries and invalidates
on frame/sequence changes. Kept staged views retain strong resolved copies
and D3D12 buffers; idle removal explicitly requires sole Arc, buffer
and alias ownership, and *new* loose-window insertion already invalidates
the address range under its write lock. The external patch is therefore
not a verified transferable fix to our current code, and adding a global
buffer sequence invalidation to every idle eviction risks unnecessary
descriptor rebuilds and hitches. No import without a failing current
source test or matched hardware evidence.

[#345 camera report](https://github.com/cgz12345/vodka-legacy/issues/345#issuecomment-8208961646)
also describes an unrelated stale/random camera image rather than ordinary
TV playback. Together with the new death-transition report, this keeps
camera-state/resource ownership as a separate lead; it does not identify
a specific unsafe reset or shader fix.


## Real mapped WARP staging regression (test-only follow-up)

An additional test-only patch, `warp-test.patch` SHA-256
`68075775131158f6c0ab9d1e15325af22fd77b1a433ac141759f0f5861a518a1`,
applies after the isolated audit tree to independently replayed
`637ca4651c072b43d24f5638699ff1767459cccc`. It invokes
the actual video write-back implementation with a synthetic 4x4 RGBA
title-style memory object and a separately created placed view, using
a real WARP device and real mapped upload buffers. The controlled title
window maps one actual texture plane and one missing plane, writes three
distinct contents to the same legal set number, and checks each host
texture's actual staging bytes including the held earlier events after
later writes. The third event disables receipt collection to verify it
does not disable/coalesce the uploads. No game assets, title execution,
GPU submission, decoder/audio or display proof in this test.
[Independent exact WARP run 53231109198](https://github.com/cgz12345/vodka-legacy/actions/runs/53231109198)
is in progress; do not imply passage until the real output is confirmed.

## Independent isolated results (January 2 UTC)

Both exact runs succeeded and artifacts were downloaded independently.
[53230395387](https://github.com/cgz12345/vodka-legacy/actions/runs/53230395387),
artifact 18437229818, SHA-256
`41cbd500b09be61bcb0b1e6907acc4edd1b8470b212e7e56d658ebb4388f2009`, all five
members CRC verified, source commit `69dad98934cd50ef12353a360ecbf270ddea9b07`
/tree `475ed1b61a594ee916dc8f83b2d653f1fa2befb1`; seven exact GPU tests,
54 overlay, ordinary and diagnostics application checks passed.
[53231109198](https://github.com/cgz12345/vodka-legacy/actions/runs/53231109198),
artifact 18437952649, SHA-256
`b72337ff9adc8d4e61f7ed9df8a925dc5505e5bb7bcacac307c1d300844f25a4`, both
members CRC verified, commit `9403ddbf8630adc77abe69fec00ee81d4c7d4ede`
/tree `637ca4651c072b43d24f5638699ff1767459cccc`. Exact repeated-set mapped
WARP upload test and both counter tests ran one each, all passed. The
WARP test verifies mapped staging bytes and not actual decoder, GPU
execution or gameplay. No distribution or repair claim.
