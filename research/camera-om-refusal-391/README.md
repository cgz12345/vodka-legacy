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

## Independent cross-vendor corroboration

[GTX 1070 Ti #346](https://github.com/cgz12345/vodka-legacy/issues/346#issuecomment-8249277039)
existing launcher.zip downloaded and CRC checked, SHA-256
`6c3317ae16664f58a1fda88e47471be94ddf7bf9438304ca678c4a5cfce2533a`;
64,572 log lines. The 0.10.1 session associated with the filter-8-only
report also logs the **identical** typed OM rejection (26 bound, 24 PSO,
all other slots unset) at Dec 30 19:28:30.964 UTC. This independently
corroborates the exact failure on Pascal with XeSS FG 2x versus RDNA1 FG
off. In #391's earlier Jan 1 occurrence the refusal immediately follows
camera-look lock by 6 ms; in the final Jan 2 occurrence the F6 cursor
unlock follows 2.36 s later and the screenshot label follows ~7 s later.
This strengthens a camera-related lead, but a timestamp and a once-only
warning still do not prove the specific rejected shader is the camera.
No raw player logs or screenshots redistributed.

## Isolated manually selected matching PSO experiment

`packed-variant.patch` SHA-256
`702cc6d660d4bdbd65a7c3ab09f54961674cac64f4df5cd7c154887b3fdc770c`,
after the exact refusal-evidence tree `a5128dbc95b3d4f7c677bf0a6d8bea06d89f53c1`
→ `ef5ced0808ccb20cf288f010f4ae8e5a28ced4d4`. Verified strict whitespace,
reverse and remote byte equality. This is an **isolated experiment**,
not an integration or real game repair. The environment variable
`LARP_CAMERA_PACKED_OM_SHADERS` requires an explicit pair of exact lowercase
16-hex shader container BLAKE3 identifiers, vertex:pixel. No names or
wildcards auto-enable it, and no real pair has been established. Leave
unset until receipt and shader output/alpha/material semantics establish
that the exact pair is suitable. When unset, matching draws are unchanged
and original failures remain refused (no extra resource lookup).

It does not use one PSO with a conflicting RTV. Creates a separate
GraphicsState, with the same original state and shaders, changing only
the single declared R10G10B10A2 RTV to the positively proven native
R11G11B10_FLOAT target. The original PSO/key/state are immutable; new
state has fresh description cache and existing worker/cache infrastructure.
Strictly limited to direct nonindexed vertexless non-mesh triangle draws,
no quad mask, no raw path, no depth/stencil, one RTV, no blend/logic op,
single sample quality zero, explicit matching typed 2D mip-zero/plane-zero
RTV with positively pinned already-made native 26 resource. Bounds eight
candidate creations per process, uses exact selection and existing workers.
After the original bind+format refusal, independently bind alternative,
validate its actual format/sample/kind and repeat the normal input and OM
checks. Any missing/pending/failed, nonmatching or unproved condition
remains refused. No RT, mesh, indirect, indexed or other format guard
changes; potential first-use shader work and per-draw two-bind cost must
be measured. R11 lacks stored alpha: even this scope is **not** sufficient
to choose a real game shader without semantic review.

New state test verifies unchanged original description and distinct
native format identity, refusal of blend, DSV/depth, MSAA and MRT. Exact
manual pair parser test rejects empty, partial, wildcard, uppercase and
extra delimiters. Synthetic actual WARP test compiles one vertex and
one pixel shader, creates two distinct matching PSOs and typed 4x4
resources, submits valid draws, observes a completed fence and reads
actual pixel bytes for 0.25, 0.5, 1.0 in R10 and R11 storage. It never
submits an invalid mismatch and must fail, not skip, if WARP is unavailable.
This tests legal packed colour conversion by the hardware API, not the
actual title shader, runtime route or camera visual effect. New isolated
CI is pending; no candidate issued. Physical front/back/filter comparisons
and performance/compatibility remain mandatory before any ordinary default.

## Third matching refusal and separate late hang (Astinix #18)

[New log attachment at 02:01 UTC](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8296312301)
from the session in which the camera briefly recovered. Outer outputs.zip
SHA-256 `a408cc46173718d4b90eb4276c7c81f6831785e9e4e87647c34de9d127f3848a`, CRCs
passed. Full log 27,693 lines SHA-256
`7c76eb22e1b65087cdbd8461a7868916603cb6f5ec206c443f02ad6db6305bd8`;
focused 10,164-line excerpt 22:28:00–22:32:59 UTC SHA-256
`841c2b5b30068bf5330d843325f8ff40b288cc627a7c0bb8b6a82ed29436880e`.
Actual **modified** build `0102-source-clock-test1`, not official
0.10.2 artifact. GTX1070 driver 582.78; XeSS 960x544→1664x936,
actual XeSS 2x FG after initial FG-off configuration. Identical typed
OM refusal at 22:29:49.110, frame camera-lock toggles 22:31:22–46
and scene breaks 22:30:58 / 22:32:08. This demonstrates the same pair on
third session/card, not whether rejection stopped or persisted at actual
camera recovery (once-only warning, no exact scene timestamp or shader
attribution). Full log 16 world-minute FPS samples 8.5–16.7, median 12.35;
SR 21 reporting windows, 2,520 dispatches, 48 requested/invalid time,
1 initial, 11 large forward gaps, zero one-frame and backwards gaps;
FG 241 windows, 6,390 accepted, 71 resets, 19,059 no submission, no
explicit missing/SDK failure. Includes menus/scene breaks; not a
matched performance or physical clock/timing acceptance result.

At 22:43:44.993 first allocation observation CreatePlacedResource(buffer),
readbacks heap kind2, 256 bytes, HRESULT 0x887a0005; terminal
DEVICE_HUNG 0x887a0006, earliest pending graphics submission158370,
fence175848/completed175847, 26 historical list labels, no DRED/debug
messages. Last prior camera-format warning ~14 min before. 28 native
memory samples usage max 6,418/7,292 MiB budget, zero above target/budget;
system commit headroom min18,585 MiB, physical RAM free min690 MiB.
Does not identify faulting shader, prove readback caused device removal,
implicate camera or demonstrate an official-stock failure. Already
addressed via [maintainer reply](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8296544663).
No new repeated player tests, no forced crash; keep camera and terminal
hang investigations separate.

## Independent isolated Windows qualification

[Refusal receipt run 53233550992](https://github.com/cgz12345/vodka-legacy/actions/runs/53233550992)
completed; artifact 18440145846, SHA-256
`79cc19b2d711cca5574dd76405dff936df5acda2b2b7e193e66fcefb9e073c4c`;
all five ZIP members CRC verified. Source commit
`f38251adebe6dfc24ea6e7f97e23a7d0b2e3eaff`, tree
`a5128dbc95b3d4f7c677bf0a6d8bea06d89f53c1`; six exact GPU tests,
54 overlay, normal and diagnostics app checks succeeded.
[Packed variant run 53234193945](https://github.com/cgz12345/vodka-legacy/actions/runs/53234193945)
completed; artifact 18439706924, SHA-256
`7df6ec7f80772553c9e69655030b672eeddc5759cbabee806ebd32e2f5d07aba`;
all five ZIP members CRC verified. Source commit
`dc48d58706bb05b2de4a8c93f7562dae9808758f`, tree
`ef5ced0808ccb20cf288f010f4ae8e5a28ced4d4`. Nine exact GPU tests,
54 overlay and both application typechecks passed. In particular,
`pipeline::host::tests::warp_packed_colour_variant_draws_same_shader_into_both_native_formats`
ran one actual test, no skip, 0.18s; its typed PSO/fence/pixel readback
assertions passed. This proves the controlled alternate native formats
can render valid bytes without submitting an invalid PSO. It does **not**
prove actual title-shader identity or the camera gameplay route. No
external build issued. Integrate receipt only after exact combined
baseline qualification; keep manual variant separate until real shader
selection and alpha/material semantics are justified.
