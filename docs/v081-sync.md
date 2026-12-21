# Legacy 0.8.11

Fixes the `0.8.10` wide-mode FPS regression while keeping wide anti-flicker mesh coverage active by default and lowering mesh scratch VRAM across all card tiers:

- **4-Arena unified output + indirect pool (`mesh-arena-adaptive-wide.patch`)**: replaces 64 fixed per-slot output buffers (and `0.8.10`'s 8-slot wide ring that caused 8x more batch flushes) with 4 rotating shared output+indirect arenas and full 64-slot batching (`2` resource barriers per batch instead of ~55).
- **GPU high-water mark adaptive wide coverage (default ON)**: `PREP_FAST` records each indirect mesh pipeline's real peak group count on the GPU and feeds it back asynchronously. Small pipelines reserve compact 128 KiB–2 MiB slices so batches stay full, while large/flickering pipelines automatically expand up to full 32 MiB (4x wide) single-dispatch coverage without shader cache recompilation.
- **Lower mesh scratch VRAM by GPU tier**:
  - `>= 12 GB` cards: `4 x 112 MiB = 448 MiB` (down from `524 MiB` in `0.8.9`).
  - `6–8 GB` cards (e.g. GTX 1060 6 GB, RX 5500 XT / 5700 XT, Vega 56/64): `4 x 64 MiB = 256 MiB` (half of `0.8.9`).
  - `<= 4 GB` cards & UMA iGPUs (e.g. GTX 1050 4 GB, Intel Arc 140T `#254`): `4 x 32 MiB = 128 MiB` while retaining full 32 MiB single-draw coverage.
- **Rollback / tuning switches**: set `LARP_MESH_ADAPTIVE=0` to revert to fixed 8 MiB per-draw sizing, or `LARP_MESH_ARENA_MB=<8..256>` to override individual arena size.
- **Ray tracing toggle on DXR hardware (`#255`)**: run `./Play-LARP-NoMesh.cmd -RayTracing off` (passes `LARP_RT=off`) to skip hardware BVH builds and trace against an empty TLAS on lower-end RTX 20/30 cards.
- **Counted indirect & UMA budget (`#254`)**: counted single-record indirect draws reuse wide coverage, and UMA iGPUs size scratch against DXGI local budget (capped at 2 GiB) rather than small firmware reservations.

# Legacy 0.8.10

Close the launcher first. For a non-RT GPU with missing or flickering objects, open
`Play-Vodka-Wide.cmd` and keep your normal launcher settings. This profile
enables the underwater guard, local shadow and material workarounds, stable
ambient lighting and tinted fill. It leaves frame rate and upscaling alone.
The default is a single wide dispatch. Use `Play-Vodka-Wide.cmd eight` for eight
smaller chunks covering the same groups. Four and eight use 8 MiB slots. Use `paired` for two chunks or `four` for four. Compare frame times
on the same route before choosing a mode.
Start `vodka-launcher.exe` directly for the standard profile.

- Eligible single-record mesh draws can now cover four original chunks in
  one dispatch. Eight 32 MiB output slots replace sixteen 16 MiB slots.
  Fewer slots can cause more flushes. Compare the same route after warm-up.
- Adapted the fence event wait from [lucabae #169](https://github.com/cgz12345/vodka-legacy/pull/169)
  with a polling fallback. This affects frame generation at queue capacity.
- Added the underwater tile mask for both heap layouts following
  [vinsent0loy #178](https://github.com/cgz12345/vodka-legacy/issues/178).
  It follows the non-RT underwater guard. Check submerged horizons and shorelines.
- Ported [OpusOfRivia upstream #3517](https://github.com/skuza-oss/vodka/pull/3517)
  for NVIDIA on Wine/Proton. Long runs of compute dispatches are separated
  by a barrier every 64 dispatches. Set `LARP_COMPUTE_RUN=0` to compare.
- Open reports include RX 570/580 command list failures (#235, #236, #240),
  GTX 1070 device loss (#216) and Radeon VII restart slowdown (#241).
  No hardware fix is confirmed for these reports.


Based on [Vodka v0.8.1](https://github.com/skuza-oss/vodka/tree/da4549a766325faecbd58d7c0b830b1614d2b44b). Replay with `python tools/prepare-vodka081.py --vodka vodka-base --out vodka-candidate --ledger candidate081.json` using an upstream checkout containing that commit and Git autocrlf disabled.

- #216 and #177. Compared the 0.8.5 backport with upstream 9010af4 (PR 2424). The Wine view lifetime and RTAS copy fixes are present. Hold workers constant before comparing Xid counts. Windows hangs remain separate.
- #208, #201 and #214. Adopted the shadow slab portion of lucabae's PR #169. The 8170 MiB adapter in #208 now qualifies. Compare the same warmed route with LARP_SHADOW_SLABS=0 and the default. No shader math or FG wait changes from that PR.
- #197, #188 and #101. Compare base frame times and memory budget over the same drive. LowSpec 1.1.1 changes its launcher recommendation for 6 GB cards. Its engine is 1.1.0. No bundled scheduling or allocator experiments.
- #159, #128 and #205. Upstream AMD terrain correction is included. Doorway exposure, moving shadows and rain artifacts need separate captures.
- #213. HCInitialize is still missing. Do not mask this by returning success. #210 needs a minigame-specific trace. #204 and #196 need Arc pipeline traces under Proton.
- PRs #144 and #163 already have adaptations in the base. #202 and #212 target older overlays and need fresh FG and library compatibility testing. #209 overlaps the native Linux launcher and is outside this Windows package.

## Upstream review and current development changes

The changes below are on vodka-dev only. Upstream Vodka main was da4549a (0.8.1). GitHub returned HTTP 451 for larpcity/larp. The LARP comparison uses local history, including the perspective interpolation fix in 5c5df05 and the RADV changes in 44b6a8d. Legacy already uses perspective mode for approximate float inputs. Do not assume a wide descriptor heap is safe on GCN.

| Reports | Change or remaining question |
| --- | --- |
| #101, #188, #197, #208, #214, #217 | Keep one dynamic SRV slot per range across L1 evictions within a list. A 4096-range test checks repeat access and reset. This addresses dynamic slot exhaustion, separate from the fixed title-slot ceiling. |
| #171, #175, #184, #191 | Count a reversed pressure reduction once. Reduce the recovery delay after a stable interval. Near the VRAM target a 128 MiB release burst within 16 frames temporarily halves automatic idle mip retention. Explicit limits stay intact. Check a warmed drive for pop-in and frame time. |
| #196, #204 | Intel adapters order the exposure histogram sum after prior compute UAV writes. LARP_EXPOSURE_WAIT=0 disables this for comparison. This targets white output on Arc, separately from the ANV compiler stall. |
| #131, [#219](https://github.com/cgz12345/vodka-legacy/issues/219) | The Vega 64 log reports the relay waiting on submission 22008. List 2 of 22011 shows 0/31 breadcrumbs. The report now distinguishes unconfirmed execution from partial completion. No shader was dropped. The cause of device loss remains open. |
| #6, #92, #177, #210 | DRED now includes work preceding consecutive barriers and names the stop even with long barrier sequences. Need evidence of the failing operation in the affected scene. |
| #213 | [Upstream #4231](https://github.com/skuza-oss/vodka/issues/4231) identifies a title DLL. The launcher now tells players to verify libHttpClient.GDK.dll beside the game executable. No DLL is distributed. |
| #79, #128, #159, #205 | Rain, room exposure and terrain require separate captures. [Upstream #3111](https://github.com/skuza-oss/vodka/issues/3111) involves optional four-way lighting split. Leave LARP_LIGHTING_SPLIT unset for baseline comparisons. |
| #130, #165, #215 | [Upstream #3854](https://github.com/skuza-oss/vodka/issues/3854) remains open. Idle texture trimming does not remove HDD latency. |

### Patch provenance and checks

- HombaGay420, [#3999](https://github.com/skuza-oss/vodka/pull/3999) and [#4370](https://github.com/skuza-oss/vodka/pull/4370), descriptor cache and DRED.
- hodenbaer, [#3688](https://github.com/skuza-oss/vodka/pull/3688), idle mip retention. Adapted the bounce timing from pitxyqq [#3040](https://github.com/skuza-oss/vodka/pull/3040) while keeping Legacy's pressure floor.
- Not4Eric, [#2872](https://github.com/skuza-oss/vodka/pull/2872), based on emil-011's LARP #1156. Adapted to the current vendor policy and Legacy barrier path.

Local checks passed for 59 GPU tests and four launcher import tests. Six tests requiring isolated D3D12 state were ignored. No hardware FPS or crash-resolution claim.

## Legacy GPU follow-up on vodka-dev

The [0.8.9 release](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.8.9) does not include this follow-up. The development patch touches shared D3D12 submission, mesh pipeline setup and shader translation. No hardware-specific FPS improvement has been measured.

### Hardware and open reports

- **Radeon Pro VII, Vega 20, 0x66A1 (#167)**. The reporter's D3D12 message 528 identifies a committed resource incorrectly receiving an aliasing barrier in 0.8.8. The 0.8.9 base already checks allocation origin. The barrier constructor now refuses unverified resources itself. The WARP test checks two committed textures and one placed texture directly, then closes and executes the list. Retest the account screen on the original board. Check for message 528 and Close returning 0x80070057.
- **Vega 56, 0x687F (#131)**. The reporter withdrew the earlier gameplay result. The four logs show 0x887A0006 with five to eight outstanding submissions. Three report no active pipeline creation. Compute 052a2316a03b9ba1 appears in each queue snapshot and also in a successful launch. It is insufficient evidence to skip that shader. For one diagnostic run set LARP_D3D12_DRED=hw before starting the launcher and save the last completed breadcrumb and fault information. [Upstream #2778](https://github.com/skuza-oss/vodka/issues/2778) is an unsupported adapter report, with no upstream Vega fix.
- **Polaris RX 580 and Vega**. For native Windows AMD adapters reporting only Wave64, try one process at a time with LARP_GCN_FLOAT=1 for min/max, 2 for FP32 fractional part, or 3 for both. Leave it unset for the baseline. Close the launcher fully between runs. Use the same save, fixed camera and warmed caches with FG off. Inspect vehicle edges, mirrors and indoor highlights. No med3, half-precision or legacy-product changes. This experiment follows the [RX 580 comparison by HeitorMinuzzo](https://github.com/HeitorMinuzzo/polaris-port/commit/c8c86fe). Other vendors, mixed-width devices and Wine retain their existing arithmetic.
- **RX 5700 XT (#159, #197), GTX 1070/1080 Ti (#18, #179)**. Terrain handling and the readback veto from [upstream #1048](https://github.com/skuza-oss/vodka/pull/1048) are already present. Keep the veto while reusing texture keys between calls. Whole-resource transitions avoid two temporary vectors. Compare identical doorway and driving sequences with FG off. [LowSpec 595bddcf](https://github.com/sazory28/vodka-nomesh-lowspec/commit/595bddcf) has overlapping mesh binding, pager backoff and XeSS budgeting work. Do not stack duplicate patches or assume the same speedup.
- **Pascal Proton (#216) and Arc A770 (#196, #204)**. Keep the Wine view lifetime and RTAS defaults. The Arc stall needs a matching pipeline hash and driver trace. No Pascal or Arc hang fix is claimed.

### Arc A770 under Proton (#196 and #204)

On the reported Mesa stack, native mesh shaders are available but fragment barycentrics are missing. Legacy handles these capabilities independently. Keep automatic GPU settings. Translation wrote 25,753 shader files in #196. In #204 four workers were inside ANV via vkCreateComputePipelines, memory kept growing and progress stopped at 62486/83490. This does not identify the offending hash or prove a register allocator defect.

The [A770 follow-up](https://github.com/cgz12345/vodka-legacy/issues/204#issuecomment-7876870327) reached gameplay with cold compute but reported a watchdog exit during the intro. Leave LARP_LAZY_COMPUTE unset to queue compute at creation, including when lazy graphics are enabled. Cold remains available as an explicit experiment. A full preload may take considerably longer. Stop if memory grows without progress.

After 30 seconds without progress, capture the driver field and compare shader labels on repeat runs. It samples up to four active calls without blocking, even with a large queue. Adapted from [HombaGay420's upstream PR 2792](https://github.com/skuza-oss/vodka/pull/2792) at 0fb9d2281c9c7f7f6c7a49bb26d19bab9e5c58d6. Seven targeted tests passed locally. No physical Arc validation yet.

### Local checks

Eight GPU tests including WARP, two shader policy tests and a shader cache integration test passed. The separate vendor source scanner still flags the diagnostic string at ambient.rs line 2202 on both the original 0.8.9 tree and this branch. The scanner was left enabled and unchanged.

## Issue snapshot on 2026-12-19

Status before this release. Open reports remain open pending hardware confirmation.

### Open (155)

- [#216](https://github.com/cgz12345/vodka-legacy/issues/216) Xid 13 / device removal on GTX 1070 (Linux/Proton) goes away with skuza-oss/vodka PR #2424 ported to 0.8.5
- [#215](https://github.com/cgz12345/vodka-legacy/issues/215) Are there any settings that can improve gameplay when running from an HDD?
- [#214](https://github.com/cgz12345/vodka-legacy/issues/214) [[Bug] RX 580 8gb VRAM Issue with lighting slow loading of objects game actions and cutscenes not functioning properly or very slow #79
- [#213](https://github.com/cgz12345/vodka-legacy/issues/213) Crash 0xC0000409 on v0.8.8: unimplemented import libHttpClient.GDK.dll!HCInitialize (GTX 1660)
- [#210](https://github.com/cgz12345/vodka-legacy/issues/210) [Bug] RX 580 2048SP: Crash when starting New Game in Tenebrae Lux
- [#208](https://github.com/cgz12345/vodka-legacy/issues/208) [Bug] &lt;GPU Model&gt;: 1fps and game stutter
- [#207](https://github.com/cgz12345/vodka-legacy/issues/207) Can we get a Fluxer server for this repo please.
- [#205](https://github.com/cgz12345/vodka-legacy/issues/205) Multiple issues in body text, along with specs.
- [#204](https://github.com/cgz12345/vodka-legacy/issues/204) ## Title: Pipeline compilation hangs in `vkCreateComputePipelines` (Mesa ANV) on Intel Arc — reproducible burst-then-stall pattern, unbounded memory growth, hard stop at ~75% of pipelines
- [#201](https://github.com/cgz12345/vodka-legacy/issues/201) [Bug] RX 580 8GB: Severe stuttering while driving, max 5 FPS (10 FPS with FG)
- [#200](https://github.com/cgz12345/vodka-legacy/issues/200) GTX 1060 6gb crashed after an hour or more..
- [#197](https://github.com/cgz12345/vodka-legacy/issues/197) [Bug / Report] RX 5700 XT (v0.8.8 vs v0.8.6–v0.8.7): beach/mud, interior flash, dock VRAM spike &amp; FPS
- [#196](https://github.com/cgz12345/vodka-legacy/issues/196) [Linux/Proton, Intel Arc A770] Pipeline compile grows past 40 GB RAM, then
- [#195](https://github.com/cgz12345/vodka-legacy/issues/195) GTX 970 4GB: Game doesn&#x27;t load police chase sequence
- [#194](https://github.com/cgz12345/vodka-legacy/issues/194) Finallyyyyyyyyy it workkk on Rx 580 yeahhhhhhh baby thank you so much
- [#192](https://github.com/cgz12345/vodka-legacy/issues/192) [Bug] GTX 1060 6GB: BSOD when playing
- [#191](https://github.com/cgz12345/vodka-legacy/issues/191) [Bug] VRAM ALMOST FULL V0.8.8
- [#190](https://github.com/cgz12345/vodka-legacy/issues/190) Low FPS on Intel Xeon E5-2620 v3 (~8 FPS) - optimization request
- [#189](https://github.com/cgz12345/vodka-legacy/issues/189) [Idea] Change game speed setting
- [#188](https://github.com/cgz12345/vodka-legacy/issues/188) [Performance Improvement] RX 5700 XT – Long-session memory pressure mitigation with source patch and 3h43 test results
- [#187](https://github.com/cgz12345/vodka-legacy/issues/187) [Test Report] RX 5600 OEM 6GB – Vodka Legacy v0.8.8
- [#186](https://github.com/cgz12345/vodka-legacy/issues/186) [Bug] &lt;GPU Model&gt;: AMD RX580 rendering issue/ 6fps
- [#185](https://github.com/cgz12345/vodka-legacy/issues/185) [Test Report] RX 5700 XT + Ryzen 5 5600 + 16 GB RAM - Vodka Legacy v0.8.8
- [#184](https://github.com/cgz12345/vodka-legacy/issues/184) RX 570 [0.8.8] Performance Logs
- [#183](https://github.com/cgz12345/vodka-legacy/issues/183) [Help] &lt;is it normal ?&gt;
- [#181](https://github.com/cgz12345/vodka-legacy/issues/181) Anti Aliasing Problem
- [#180](https://github.com/cgz12345/vodka-legacy/issues/180) GTX 1050 TI 4 VRAM Testing ran so badly it won an article
- [#179](https://github.com/cgz12345/vodka-legacy/issues/179) Gtx 1080ti 0.8.8 testing
- [#178](https://github.com/cgz12345/vodka-legacy/issues/178) [Bug] RX Vega 64 (8 GB, RADV): Underwater pitch-black void + blinding bloom flares, and glowing hair in cutscenes (v0.8.7)
- [#177](https://github.com/cgz12345/vodka-legacy/issues/177) [Bug] GTX 1060 6GB, v0.8.7: 2x DXGI_ERROR_DEVICE_HUNG (0x887A0006) in ~4.4 h of play, otherwise stable (90-min session without a crash)
- [#176](https://github.com/cgz12345/vodka-legacy/issues/176) [Bug] &lt;GPU Model&gt;: &lt;Short summary&gt;
- [#175](https://github.com/cgz12345/vodka-legacy/issues/175) [Bug / Report] RX 5700 XT (v0.8.7 vs v0.8.6): FPS drop, chrome &amp; neon flicker
- [#173](https://github.com/cgz12345/vodka-legacy/issues/173) [Bug] &lt;RX 5700 XT&gt;: &lt;Severe 1% Low FPS Drops, Frame-Time Spikes, and Visual Rendering Bugs&gt;
- [#172](https://github.com/cgz12345/vodka-legacy/issues/172) [Bug] &lt;RX 5700 XT 8gb&gt;: &lt;Decrease in FPS&gt;
- [#171](https://github.com/cgz12345/vodka-legacy/issues/171) [Bug] &lt;5700xt 8gb&gt;: &lt;FPS GRADUAL DECLINE&gt;
- [#170](https://github.com/cgz12345/vodka-legacy/issues/170) RX 5700 8GB RDNA1 data report: v0.8.5/v0.8.7 logs, terrain and doorway shiny evidence
- [#167](https://github.com/cgz12345/vodka-legacy/issues/167) [Bug] Radeon Pro VII (Vega 20, 0x66a1, Wave64-only) / `0x80070057` on host command list close ~2 s after launch during pipeline preparation (v0.8.5)
- [#166](https://github.com/cgz12345/vodka-legacy/issues/166) GTX 1080 (8 GB) : Lighting / Texture Quality Improved but FPS down
- [#165](https://github.com/cgz12345/vodka-legacy/issues/165) [Just an request] GTX 1050 TI 4 VRAM and HDD support. Is it possible?
- [#164](https://github.com/cgz12345/vodka-legacy/issues/164) [Bug] 5700 XT: Objects and Characters turn into Silver Surfer
- [#162](https://github.com/cgz12345/vodka-legacy/issues/162) [Bug] RX 5500XT 8gb: game slow rendering or not at all
- [#161](https://github.com/cgz12345/vodka-legacy/issues/161) [RX 5700 XT / RDNA 1] Severe foliage/edge shimmering (without FG) &amp; black close-range terrain near beach
- [#160](https://github.com/cgz12345/vodka-legacy/issues/160) GTX 1080TI 0.8.7 testing
- [#159](https://github.com/cgz12345/vodka-legacy/issues/159) Black terrain LOD near beach &amp; severe FG jitter on RX 5700 XT
- [#158](https://github.com/cgz12345/vodka-legacy/issues/158) [Bug] RX5700XT: flickering of light
- [#157](https://github.com/cgz12345/vodka-legacy/issues/157) no issues just a question.
- [#156](https://github.com/cgz12345/vodka-legacy/issues/156) what happened to the progress?
- [#155](https://github.com/cgz12345/vodka-legacy/issues/155) [Bug] &lt;5700xt&gt;: &lt;Another rendering bug&gt;
- [#154](https://github.com/cgz12345/vodka-legacy/issues/154) [Bug / Feature] RX 5700 XT (v0.8.6 NoMesh): QTE input, character shading &amp; 8 GB optimization
- [#153](https://github.com/cgz12345/vodka-legacy/issues/153) [Bug] &lt;rx5700xt&gt;: &lt;Shadows artifacts&gt;
- [#152](https://github.com/cgz12345/vodka-legacy/issues/152) VEGA 64 OC crash
- [#151](https://github.com/cgz12345/vodka-legacy/issues/151) [Amazing Rendering] &lt;RX 570&gt;: &lt;This is the best i have seen this game&gt;
- [#150](https://github.com/cgz12345/vodka-legacy/issues/150) [RDNA1] Progressive Performance Degradation, VRAM Residency and Resource Reclamation — Investigation &amp; Development Proposal
- [#149](https://github.com/cgz12345/vodka-legacy/issues/149) [Help] Stuck on launch
- [#148](https://github.com/cgz12345/vodka-legacy/issues/148) [Bug] &lt;GPU Model&gt;: &lt;Short summary&gt;
- [#147](https://github.com/cgz12345/vodka-legacy/issues/147) [Bug] GTX 1050 Ti 4GB: Low FPS (5–6 open world, 10–13 cutscene) and high VRAM (~4.8–5.1 GB) on Vodka v0.8.6
- [#146](https://github.com/cgz12345/vodka-legacy/issues/146) [Bug] RX 5700 XT (RDNA1): deep sand / liquid mud ground textures vanish or spike (Legacy 0.8.6)
- [#143](https://github.com/cgz12345/vodka-legacy/issues/143) [0.8.6] RDNA1: v0.8.6 playable but frame pacing feels less smooth than Larp-Fall at same FPS (RX 5700 XT + R5 4600G)
- [#142](https://github.com/cgz12345/vodka-legacy/issues/142) [Bug] &lt;GPU Model&gt;: &lt;Short summary&gt;
- [#141](https://github.com/cgz12345/vodka-legacy/issues/141) [Test Report / Bug] AMD Radeon RX 580 2048SP 8 GB (Polaris): v0.8.6 enters world without shadow-copy desync (FSR FG working), missing head/wall meshes from 0x80070057 PSO refusals
- [#137](https://github.com/cgz12345/vodka-legacy/issues/137) [0.8.6] GTX 1070 Mobile (Pascal) — every session ends in 0x116 VIDEO_TDR_FAILURE (13 bugchecks in 5 days, Arg3 always 0xC000009A)
- [#135](https://github.com/cgz12345/vodka-legacy/issues/135) RX 5700 XT:游玩约 2h27m 后卡屏→游戏无响应→设备移除 0x887A0006（v0.8.6）
- [#134](https://github.com/cgz12345/vodka-legacy/issues/134) Hi, I also do GTX series adaptation development. At the moment, my situation is a bit better than yours. Here are my pictures.
- [#133](https://github.com/cgz12345/vodka-legacy/issues/133) rx5700测试0.86
- [#132](https://github.com/cgz12345/vodka-legacy/issues/132) 【RDNA1 实机】v0.8.6 首测：帧数 / 卡顿 / 光影 / 分辨率四条实测（RX 5700 XT 8G + R5 3600 + 16G），附与 v0.8.5 对照
- [#131](https://github.com/cgz12345/vodka-legacy/issues/131) Vega 56 (0.8.6): gameplay at a locked 30 fps for 33 min, then a ~10 s GPU hang -&gt; device removed -&gt; untranscribed title branch 0x142e782a0
- [#130](https://github.com/cgz12345/vodka-legacy/issues/130) Please make HDD optimization
- [#128](https://github.com/cgz12345/vodka-legacy/issues/128) RDNA1 rendering investigation: indoor overexposure, white speckles, SSR, RayMiss and reflection filtering — NoMesh v0.8.5
- [#125](https://github.com/cgz12345/vodka-legacy/issues/125) [Bug] GTX 1660 Ti 6GB: textures flicker and take tens of seconds to settle; phone UI can hang
- [#124](https://github.com/cgz12345/vodka-legacy/issues/124) [Bug] RX 5700 XT | v0.8.5 | 4h 17m session without a crash, lower FPS over time and sudden indoor lighting changes
- [#121](https://github.com/cgz12345/vodka-legacy/issues/121) [Test Report] RX 5600 XT
- [#117](https://github.com/cgz12345/vodka-legacy/issues/117) RX 5700XT - Report &amp; Update Request (Indoor lighting issues, disable volumetrics query)
- [#116](https://github.com/cgz12345/vodka-legacy/issues/116) GTX 1060 6gb latest run again with same settings as before
- [#114](https://github.com/cgz12345/vodka-legacy/issues/114) VEGA 64
- [#113](https://github.com/cgz12345/vodka-legacy/issues/113) [Startup Crash] &lt;Vega56l&gt;: &lt;crash on first load 0.8.5&gt;
- [#109](https://github.com/cgz12345/vodka-legacy/issues/109) [Bug] RX 5700 XT: White glowing overexposure on character skin/hair near sunlight &amp; outdoor shadow artifacts
- [#108](https://github.com/cgz12345/vodka-legacy/issues/108) [Bug] Texture flickers 5700xt + gradually declining fps
- [#107](https://github.com/cgz12345/vodka-legacy/issues/107) [Help] GTX 1080 v0.8.5
- [#106](https://github.com/cgz12345/vodka-legacy/issues/106) [Bug] AMD RX 5700XT : Incorrect display of weapons in ammunition
- [#105](https://github.com/cgz12345/vodka-legacy/issues/105) [Bug] v0.8.5 GTX 1070 8 GB mobile: fps up 2x (6.5 -&gt; 13.8), but device removal in &lt;90 s; async compute off makes the GPU leave the bus and hangs the whole PC
- [#104](https://github.com/cgz12345/vodka-legacy/issues/104) [Help] v0.8.4 via Launcher VI exits with code 2 before launch — release manifest passes an unsupported --lang flag to `vodka run`
- [#103](https://github.com/cgz12345/vodka-legacy/issues/103) R5 5600 + GTX 1080TI performance
- [#101](https://github.com/cgz12345/vodka-legacy/issues/101) [Bug] RX 5700 XT — two distinct performance states and progressive FPS degradation during world traversal in v0.8.4
- [#100](https://github.com/cgz12345/vodka-legacy/issues/100) [Test report] &lt;5700XT&gt;: &lt;RX 5700 XT 8GB: v0.8.4版本试运行40min
- [#99](https://github.com/cgz12345/vodka-legacy/issues/99) [Bug] &lt;RX5600XT&gt;: &lt;Artifacts&gt;
- [#98](https://github.com/cgz12345/vodka-legacy/issues/98) [Bug] RX 5700 8GB (RDNA 1): Blocky/staircase shadow edges on sunlit surfaces in Vodka NoMesh v0.8.4 (overall lighting &amp; FPS otherwise working well)
- [#97](https://github.com/cgz12345/vodka-legacy/issues/97) [Bug] AMD Polaris (RX 570 8 GB): legacy barrier path creates a device and runs, but shadow-copy desync -&gt; 0x887A0006 at world entry
- [#96](https://github.com/cgz12345/vodka-legacy/issues/96) [Bug] Indefinite Control Lock and Backwards Walking
- [#95](https://github.com/cgz12345/vodka-legacy/issues/95) Vega 64
- [#94](https://github.com/cgz12345/vodka-legacy/issues/94) GTX 1060 6gb latest run and logs
- [#92](https://github.com/cgz12345/vodka-legacy/issues/92) [Bug] GTX 1070 8GB mobile (Pascal), v0.8.3: 5 of 5 runs end in 0x887A0006, in-world 6.7-10.9 fps, ~7.8k draws/frame
- [#91](https://github.com/cgz12345/vodka-legacy/issues/91) [Bug] &lt;rx5700xt&gt;: &lt;no light/no shadows&gt;
- [#89](https://github.com/cgz12345/vodka-legacy/issues/89) [Help] Failed Build
- [#88](https://github.com/cgz12345/vodka-legacy/issues/88) [Bug] 5600XT: rendering issue in first mission
- [#87](https://github.com/cgz12345/vodka-legacy/issues/87) [Bug] &lt;GTX 1050TI&gt;: &lt;FPS&gt;
- [#85](https://github.com/cgz12345/vodka-legacy/issues/85) [Bug] GTX 1060 6GB: v0.8.3 VRAM overflow fixed by LARP_SHADOW_SLABS=0; city textures and cars still stream in late
- [#82](https://github.com/cgz12345/vodka-legacy/issues/82) [Bug] 1070 ti, few in door and outdoor rendering glitches
- [#81](https://github.com/cgz12345/vodka-legacy/issues/81) [RDNA1 – RX 5700 XT] v0.8.3: Incorrect Lighting, Washed-Out Colors, White Blood Decals, Black Texture Artifacts and Purple Map Triangle
- [#79](https://github.com/cgz12345/vodka-legacy/issues/79) [Bug] GTX 1070 8gb VRAM Issue with lighting and slow loading of objects
- [#78](https://github.com/cgz12345/vodka-legacy/issues/78) [Bug] RX 5700 XT (RDNA1): lighting, texture artifacts and indoor phone-screen corruption in v0.8.3
- [#76](https://github.com/cgz12345/vodka-legacy/issues/76) GAME RUNS ON RX 5600 XT, BUT HAS LIGHTING ISSUE BLACK TEXTURES. FSR performance 1080p getting around 15 fps no frame gen. keep up great work
- [#75](https://github.com/cgz12345/vodka-legacy/issues/75) [Bug] GTX 1070 TI Black textures, stutters
- [#73](https://github.com/cgz12345/vodka-legacy/issues/73) [Bug] RX 5700: lighting issues, everything is black
- [#72](https://github.com/cgz12345/vodka-legacy/issues/72) [Bug] GTX 1070 crash prepare shaders
- [#71](https://github.com/cgz12345/vodka-legacy/issues/71) Black textures, black trees, and corrupted map
- [#70](https://github.com/cgz12345/vodka-legacy/issues/70) [Bug] GTX 1080
- [#69](https://github.com/cgz12345/vodka-legacy/issues/69) [Bug] RX 5600XT 6GB, the game keeps crashing and it doesnt start at all
- [#68](https://github.com/cgz12345/vodka-legacy/issues/68) [Bug] &lt;RX 5700XT 8 GB CRASH AT THE MOMENT OF GAMEPLAY
- [#67](https://github.com/cgz12345/vodka-legacy/issues/67) [Bug] &lt;rx5600xt&gt;: &lt;crash after vice city&gt;
- [#66](https://github.com/cgz12345/vodka-legacy/issues/66) [Bug] &lt;gtx 1080 8gb i74790K 24 gb ram 32gb pagefile&gt;: &lt;Log&gt;
- [#65](https://github.com/cgz12345/vodka-legacy/issues/65) [Bug] &lt;GPU Model&gt;: &lt;Short summary&gt;
- [#64](https://github.com/cgz12345/vodka-legacy/issues/64) [0.8.0–0.8.2] Two graphical issues: interior lighting/face shading artifact and diagonal purple overlay on the map
- [#63](https://github.com/cgz12345/vodka-legacy/issues/63) v0.8.0 (ce77f9d) GTX 1070 Mobile: 12m46s run ends in nvlddmkm 153 TDR; intermittent mouse-look lockout
- [#61](https://github.com/cgz12345/vodka-legacy/issues/61) [Bug] RX 5700 XT: v0.8.1 shader preparation crashes at 83.7%
- [#60](https://github.com/cgz12345/vodka-legacy/issues/60) [Bug] GTX 1080
- [#58](https://github.com/cgz12345/vodka-legacy/issues/58) 5700xt wont run the new vodka build
- [#57](https://github.com/cgz12345/vodka-legacy/issues/57) v0.7.1 (ad90d69): DispatchMesh recorded against a PSO with a Vertex Shader bound -&gt; command list Close() fails 0x80004005, process exits (GTX 1070 mobile, 3/3 runs)
- [#56](https://github.com/cgz12345/vodka-legacy/issues/56) [Help] Whats some good settings for a 1070 ti with 32gb ddr5 and a 9700x
- [#55](https://github.com/cgz12345/vodka-legacy/issues/55) [Bug] GTX 1080
- [#53](https://github.com/cgz12345/vodka-legacy/issues/53) 1070 8 GB RAM Improved Performance – Remaining Visual Artifacts (Light Flickering and RGB Reflections)
- [#52](https://github.com/cgz12345/vodka-legacy/issues/52) [Bug] &lt;GPU Model&gt;: &lt;Short summary&gt;AMD RDNA RX5700
- [#49](https://github.com/cgz12345/vodka-legacy/issues/49) GTX 970 4GB Ryzen 5 4600G: Textures stream too slowly then game crashes
- [#48](https://github.com/cgz12345/vodka-legacy/issues/48) GTX 1070 mobile (i7-6820HK, 4 cores): prison interior — flickering shadows, white light flashes, audio crackle, then 0x887A0006 after a 20 s stall
- [#47](https://github.com/cgz12345/vodka-legacy/issues/47) GTX 1060 6gb booted with boat mission 11fps
- [#46](https://github.com/cgz12345/vodka-legacy/issues/46) Booted the game on gtx 960
- [#45](https://github.com/cgz12345/vodka-legacy/issues/45) [Bug] GTX 1080
- [#44](https://github.com/cgz12345/vodka-legacy/issues/44) GTX 1080 Ryzen 5 9600X
- [#42](https://github.com/cgz12345/vodka-legacy/issues/42) [Test report] &lt;5700XT&gt;: &lt;RX 5700 XT 8GB: v0.6.2版本流畅运行60分钟无崩溃 (Default settings, no FG）&gt;
- [#39](https://github.com/cgz12345/vodka-legacy/issues/39) [Bug] &lt;GPU Model&gt;: &lt;Short summary&gt;
- [#38](https://github.com/cgz12345/vodka-legacy/issues/38) It work on Rx 580????
- [#37](https://github.com/cgz12345/vodka-legacy/issues/37) [Bug] AMD Radeon RX 590 8GB: No D3D12 Enhanced Barriers support (0x887A0004) / stops on WaterTarget
- [#36](https://github.com/cgz12345/vodka-legacy/issues/36) [Bug] Radeon Viii / Crash while the loading screen is running.
- [#35](https://github.com/cgz12345/vodka-legacy/issues/35) Test / Crash Log | GTX 1080, Ryzen 5 5700x, 16gb ram
- [#34](https://github.com/cgz12345/vodka-legacy/issues/34) [Bug] RX 5700 XT: feng shui mission crash
- [#32](https://github.com/cgz12345/vodka-legacy/issues/32) [Test report] RX 5700 XT 8GB: v0.6.0 no crash in 66 min (far shadows, FG 2x)
- [#31](https://github.com/cgz12345/vodka-legacy/issues/31) [Bug] GTX 1070: 0x887A0006 device removed en nvgpucomp64.dll, v0.6.1
- [#30](https://github.com/cgz12345/vodka-legacy/issues/30) It works fine on a EVGA GTX 960 4GB
- [#29](https://github.com/cgz12345/vodka-legacy/issues/29) larp-nomesh-patch: Failed
- [#25](https://github.com/cgz12345/vodka-legacy/issues/25) I hope I can help!
- [#24](https://github.com/cgz12345/vodka-legacy/issues/24) It work on rx580
- [#21](https://github.com/cgz12345/vodka-legacy/issues/21) [Bug] RX 5700 XT (gfx1010) on v0.4.0: 0x887A0006 in 70–107 s, preceded by recurring shadow.rs:3093 buffer-ownership mismatches; FSR FG 2x gives a different null-write in the FG module
- [#19](https://github.com/cgz12345/vodka-legacy/issues/19) [Bug] 5700 XT : 0x887A0006 on the first world frame of the prologue
- [#18](https://github.com/cgz12345/vodka-legacy/issues/18) [Bug] &lt;GTX 1070&gt;: &lt;Flickering textures and bugs&gt; 0.4.0 / 0.6.X / 0.7.X. / 0.8.X
- [#16](https://github.com/cgz12345/vodka-legacy/issues/16) [Bug] Nvidia 1080Ti: Artifacting after 30 minutes
- [#15](https://github.com/cgz12345/vodka-legacy/issues/15) [Bug] &lt;GPU Model&gt;: &lt;Short summary&gt;rx 5700 xt r75700x3d 32gb mem
- [#13](https://github.com/cgz12345/vodka-legacy/issues/13) [Bug] &lt;RX 5700 XT&gt;: &lt;Game crashes without any error messages&gt;
- [#12](https://github.com/cgz12345/vodka-legacy/issues/12) A bug and A question
- [#11](https://github.com/cgz12345/vodka-legacy/issues/11) [Bug] RX5600XT
- [#10](https://github.com/cgz12345/vodka-legacy/issues/10) [Bug] GTX 1070 some issue
- [#8](https://github.com/cgz12345/vodka-legacy/issues/8) [Bug] GTX 1070: Texture Flickering, Lighting and Rendering Artifacts
- [#7](https://github.com/cgz12345/vodka-legacy/issues/7) please help me
- [#6](https://github.com/cgz12345/vodka-legacy/issues/6) [Crash / Device Removed 0x887A0005 + 0x887A0006] RX 5700 XT (RDNA 1 / GFX10) crashes right at the first cinematic on v0.2.1
- [#5](https://github.com/cgz12345/vodka-legacy/issues/5) No saves / persistent settings / cache with new standalone version (v0.2.1)
- [#4](https://github.com/cgz12345/vodka-legacy/issues/4) Launch assistance
- [#3](https://github.com/cgz12345/vodka-legacy/issues/3) RDNA 1 (RX 5700 XT): DEVICE_HUNG within seconds of entering the world, caused by mesh emulation draws

### Closed (14)

- [#174](https://github.com/cgz12345/vodka-legacy/issues/174) [Help] Vodka cannot start due to game build not being recognzied
- [#168](https://github.com/cgz12345/vodka-legacy/issues/168) Cgz12345
- [#145](https://github.com/cgz12345/vodka-legacy/issues/145) [Bug] AMD RX 5700 8GB (RDNA1): FG 2x vegetation flicker (FSR &amp; XeSS) — world renders correctly in v0.8.6
- [#136](https://github.com/cgz12345/vodka-legacy/issues/136) [0.8.6] GTX 1070 Mobile (Pascal) — every session ends in 0x116 VIDEO_TDR_FAILURE; 15 bugchecks, Arg3 always 0xC000009A
- [#129](https://github.com/cgz12345/vodka-legacy/issues/129) RDNA1（RX 5700 XT）v0.8.5 三条补充实测：体积雾两项收益 / STREAM_PRESSURE_MARGIN_PCT 无效 / v0.8.0 崩溃对照
- [#120](https://github.com/cgz12345/vodka-legacy/issues/120) [Bug] GTX 1660 : Staters
- [#59](https://github.com/cgz12345/vodka-legacy/issues/59) [Bug] AMD RX 5700XT : Unable to compile the shaders v0.8.0
- [#51](https://github.com/cgz12345/vodka-legacy/issues/51) [Bug] GTX 1660: SLOWLY LOADING
- [#23](https://github.com/cgz12345/vodka-legacy/issues/23) RX 5700 XT (RDNA 1, 8 GB): DEVICE_HUNG (0x887A0006) after 2–5 min on v0.5.0
- [#20](https://github.com/cgz12345/vodka-legacy/issues/20) [Bug] RX 5700 XT (gfx1010) on v0.4.0: 0x887A0006 in 70–107 s, preceded by recurring shadow.rs:3093 buffer-ownership mismatches; FSR FG 2x gives a different null-write in the FG module
- [#17](https://github.com/cgz12345/vodka-legacy/issues/17) FULL SCREEN COMPATIBILITY
- [#14](https://github.com/cgz12345/vodka-legacy/issues/14) [崩溃已修复] &lt;5700XT&gt;:&lt;v0.6.0正式版进入大世界畅玩&gt;
- [#2](https://github.com/cgz12345/vodka-legacy/issues/2) larp crash on startup
- [#1](https://github.com/cgz12345/vodka-legacy/issues/1) Darner build files not applying

### Vega and other Wave64-only devices

Issue [#219](https://github.com/cgz12345/vodka-legacy/issues/219) reports a Vega 64 with both wave limits at 64. The Windows reports for [Old Wolf](https://github.com/cgz12345/vodka-legacy/issues/114#issuecomment-7684900171) and [Acontese AMD Legacy](https://github.com/cgz12345/vodka-legacy/issues/95#issuecomment-7812082625) motivated this comparison. The implementation reuses our existing no-ray sources.

Seven compute shaders launch one 32-thread group per logical wave. The eighth, 07c93bfb77fecebb, keeps one 64-thread group and its shared memory. Each half uses its own ballot, first active lane, lane reads, sum and minimum. Both heap layouts ship together. Look for no_ray64_pairs=8 in the shader folder log. This counts loaded pairs and does not confirm successful dispatch. [Vega 56 breadcrumbs](https://github.com/cgz12345/vodka-legacy/issues/232) and the [Vega 64 logs](https://github.com/cgz12345/vodka-legacy/issues/95#issuecomment-7880338638) do not identify a single faulting shader.

DXC compilation, runtime parsing and packaging passed locally. The GPU hang, lighting and performance still need a Vega 64 gameplay check.

### Intel startup and lighting comparisons

On Intel under Wine the default worker cap is two to reduce concurrent driver allocations. LARP_PIPELINE_WORKERS overrides that limit. Emulated shadow meshes default to skipped on that path based on the [A770 report](https://github.com/cgz12345/vodka-legacy/issues/204#issuecomment-7875845039). Set LARP_SKIP_SHADOW_MESH=0 to restore them. Native Windows defaults are unchanged. These mitigations cannot fix a driver stall inside a single compile.

For lighting flashes, compare the same fixed camera with frame generation off and LARP_AMBIENT_STABLE unset versus 1. The option limits short drops in the no-ray room estimate and prevents repeated mean updates within the same frame for a continuous camera. It defaults off. Compare separately with LARP_AMBIENT=0 to isolate the ambient pass. Record whether silhouettes vanish, textures change or only the brightness changes. The filter does not restore missing geometry.

### Offline flash regression

[Issue 197](https://github.com/cgz12345/vodka-legacy/issues/197) describes a blue-white flash at about 55 ms per base frame. The synthetic test uses that interval and injects one bright sample into a 5 by 5 cell. It runs the keep and mean kernels on D3D11 WARP with a procedural radiance input and without D3D12 root attributes. It reads linear cell luminance before gathering, material shading or exposure.

With LARP_AMBIENT_STABLE=1 the isolated peak fell from 0.7154 to 0.0688 against a baseline of 0.0300. The second consecutive bright frame recovered full brightness. Broad sources, camera cuts, missing camera data, stale history and ray tracing bypassed the limit. A real small lamp can also appear dimmer for its first frame. The option remains off by default pending gameplay evidence.

From a Visual Studio developer prompt with the prepared tree at vodka-candidate, run

~~~bat
cl /nologo /EHsc /std:c++17 tools\test-ambient-warp.cpp d3d11.lib d3dcompiler.lib
test-ambient-warp.exe vodka-candidate\crates\larp-gpu\src\ambient.rs
~~~

### Underwater visibility on Wave64-only devices

The [RenderDoc report in #178](https://github.com/cgz12345/vodka-legacy/issues/178#issuecomment-7879943770) shows a valid HDR scene before the underwater composite. Discarded transmission textures can remain unwritten on zero-group dispatches. On Wave64-only devices without ray tracing we skip the 68c114bb68fd1528 pixel pass to preserve the scene at the cost of volumetric attenuation and scattering. LARP_UNDERWATER_GUARD=0 restores the original pass. Set it to 1 to test the workaround on other adapters.

The shared water surface 2de553a08b3f5873 stays active. This workaround does not reconstruct the transmission textures, repair missing 16 by 16 depth tiles or correct horizon refraction. The original issue reporter verified a discard shader. Our draw guard has offline coverage only.

### Native Windows AMD Legacy: sparse geometry buffers and alias texture barriers

Hardware testing on RX Vega 56 ([#237](https://github.com/cgz12345/vodka-legacy/issues/237), related to [#131](https://github.com/cgz12345/vodka-legacy/issues/131) and [#232](https://github.com/cgz12345/vodka-legacy/issues/232)) isolated two legacy-barrier blockers at world entry:

1. **Copy-queue hang on sparse geometry buffers (`0x887A0006`)**: After selecting the account, a multi-chunk `sparse::send` tile update completed on the graphics queue (`tiles_fence` done) while the subsequent `D3D12_COMMAND_LIST_TYPE_COPY` `CopyBatch` writing streamed geometry pieces into the `CreateReservedResource` buffer stalled permanently, leaving the graphics queue blocked on `copy_fence`. Native Windows AMD devices using legacy D3D12 barriers now default to whole committed buffers (`tier = 0`); set `LARP_SPARSE_BUFFERS=1` to force reserved sparse buffers. Enhanced-barrier RDNA and Wine/Linux paths are unchanged.
2. **Enhanced barrier call in `texture::alias` (`0x80070057`)**: On the first 3D world command list, `texture::alias` unconditionally called `ID3D12GraphicsCommandList7::Barrier`, causing `Close()` to return `E_INVALIDARG` on legacy devices. Legacy mode now tracks host-internal alias target textures through `legacy::Buffers::use_resource` (`COMMON -> COPY_DEST -> shader_read`, omitting `PIXEL_SHADER_RESOURCE` on compute lists and restoring `COMMON` at close). Defensive legacy guards were also added to `Batch::record` and `direct_slab_buffer`, and repeated `spatial_fallback` endpoint failure logs are deduplicated until the endpoint/error changes or recovers.

### Independent flicker experiments

Both switches default to off. Set either to 1 before launch and restart to change it. Neither changes the frame cap, frame generation, ambient stabilization or the underwater mask.

- **LARP_NVIDIA_MATERIAL_FLICKER** adapts [obojeoboje's #2749](https://github.com/skuza-oss/vodka/pull/2749) at 56399dd6c311259124724effa13b3101d91c8fb0. On NVIDIA, a graphics stage matching the 948-entry profile selects Legacy's lean binding path for the pipeline. Compute shaders retain their existing policy. This changes the pipeline cache identity and may increase preparation time or reduce performance.
- **LARP_LOCAL_SHADOW_ISOLATION** adapts [rimu2222's #3392](https://github.com/skuza-oss/vodka/pull/3392) at 7671cbcba7a70d007dd98821e7d125ec3c28de9c. It redirects a qualifying auxiliary depth clear and subsequent depth draws to a private target. Both native and emulated mesh paths track the original shader pair. Check for the log message "local shadow isolation applied" to confirm activation in a scene.

Compare the same camera path with both off, each alone and then both on. The offline tests cover profile selection, cache identity, shadow history and depth view lifetime. Gameplay impact remains unconfirmed.
