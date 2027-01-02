# RX 5700 XT black camera preview — #391

[Issue #391](https://github.com/cgz12345/vodka-legacy/issues/391), report at
2027-01-02 01:57 UTC. Screenshot SHA-256
`9f0fdaaa66224abf4c629460c709e2795c12b53097b8db0afd807029859fba5e`,
1900x1069. Viewed: central camera preview completely black, reticle and right
side shutter, flash, grids, selfie, zoom, filter (1/17) and gallery intact;
overlay says 0.10.2, 33 FPS, 1120x624 -> 1920x1080. Reporter says both front
and rear cameras black. This is not merely the previously reported 15/16
selfie filters, and not a whole screen black/frozen or FG-only issue.

Original launcher.log SHA-256
`eadaddfb69c3f74b0dfbb4e20462b8624f1dc307315fee7057e9619f59507258`,
4,168,832 B / 13,304 lines. Seven starts/preparations report official build
`31f52fbb7c9f-20261231212525`; six actual title starts have FG off at startup
and normal title TerminateProcess lines, no ERROR or DEVICE_HUNG. Final
XeSS context 1120x624 -> 1920x1080; foreground mesh runtime grouped, mixed,
fast and wide_fast all false, consistent with conservative RDNA1 path. 77
world session-watch samples 19.8–31.0 FPS, median 24.2; final minute 29.2.
These are not a matched performance A/B. 203 native memory summary rows,
no evidence of OOM causing the screenshot. A separate loading freeze in
an earlier session was 2,008 ms with pipelines still waiting; it is not a
camera capture timeout.

## Concrete refusal lead

Three sessions show **actual bound format 26 (R11G11B10_FLOAT), graphics PSO
format 24 (R10G10B10A2_UNORM)**, all other RTV and DSV slots zero, native
OM/PSO format mismatch warning. Times: Jan 1 12:27:02.958 UTC, Jan 2
01:45:33.526 and 01:48:21.157. Screenshot file label is 09:48:28 local,
about seven seconds after the last observed refusal if clocks match.
Last session also contains genuine XeSS dispatch/reset receipts; no FG.
The original warning is emitted just once per process at this site, so
we do not know its frequency or which draws failed. Eight earlier
copy warnings at 12:54:24–25 have identical source and destination,
1280x736 format 19; they are not evidence of an actual mismatched extent
or of this camera event. Twelve indirect safety refusal warnings across
sessions also lack the necessary pipeline attribution; don't bypass them.

Archived exact 0.9.2-a and 0.10.2 source ZIPs compared. The complete entry
of `State::targets_used` through the format rejection is byte-identical
(SHA-256 `40b1bc417bbe5fb8d8094e4a63a2c28cace564306b72063e87942b367b1b6ab5`).
Therefore the check is not new in 0.10.2. It explicitly rejects a draw
if both formats are known and differ. Both PC formats are already
native: `resource::pc_format` / `target_format` do not map 24 to 26 or
vice versa. `targets_viewed` validates typed RTV/DSV against the native
resource and captures the actual typed view; `GraphicsState::read`
converts title PSO declarations and includes target formats in the PSO
cache key. These different 32-bit layouts cannot be reinterpreted as
one another or globally accepted. The observed refusal may be the
missing camera pass; timestamp proximity alone cannot establish this.

## Bounded source adaptation

`refusal.patch` SHA-256
`4a5caadb88b34d50a2246e6cd44fddfd4afc8e17755771c87ee6e0314fa0e2f3`,
exact archived 0.10.2 base tree `64254516e68f8eda12054fb2be9fb9eebf2bf8f0`
→ `a5128dbc95b3d4f7c677bf0a6d8bea06d89f53c1`. Strict whitespace, reverse
check and remote patch byte equality passed. It preserves the original
warning, refusal, format comparison, sample admission and rendering path.
On an otherwise already rejected typed mismatch only, a try-lock bounded
to sixteen distinct shader-name/format-array keys for the 26/24 color
pair and sixteen other keys records the first mismatching slot; no
matching-path work is added. No per-frame spam; lock contention or a
full table drops optional evidence. Logged frame is the current process
frame counter (not exact game scene/recording identity). Shader stage/hash
list, mesh flag, both format arrays, recorded explicit title view format
if present and immutable host copy geometry of that slot if already
made and positively pinned. No raw pointer output, pointer traversal of
an unpinned record, resource construction or driver query added. Unknown
views stay unknown. No change to rendering, cache manifest or performance
policy. Exact receipt test distinguishes inactive and matching slots,
repeat and distinct failures and class saturation. Existing OM format,
sample/slot and typed view tests remain mandatory.
[Isolated Windows CI 53233550992](https://github.com/cgz12345/vodka-legacy/actions/runs/53233550992)
pending. Only after evidence ties a specific shader and target to the
camera should we attempt a separately validated PSO output variant,
format/copy correction or fix upstream state. Never weaken the native
format check. Need matching good/bad front/back and filter screenshots
with no FG and exact shader receipts to claim a fix. No candidate
shared, no additional player tests requested. [Maintainer reply](https://github.com/cgz12345/vodka-legacy/issues/391#issuecomment-8296354917).

## CNF 2.0 public upstream check

[CNF mirror release v2027.01.01.10.14](https://git.gtahub.st/recklessfish/CNF-Larp/releases/tag/v2027.01.01.10.14),
Jan 1 12:44 UTC, advertises build ee424ca0e9 in a single binary archive;
there is no matching source archive in that release. Its documented GPU
requirements remain SM6.7, mesh shaders, RT tier 1.1, VRS tier 2, and its
CPU requirements include AVX2. [Separate public source mirror](https://git.gtahub.st/ajcorrea/CNF-larp)
is still Dec 5 67a25de, not 2.0. Do not execute or import the binary or
infer source availability, performance on NoMesh/NoRT, or portability.
Evaluate exact published source/license once verified; retain Continued
1.1.3 as current Legacy baseline. No switch or public release authorized.
