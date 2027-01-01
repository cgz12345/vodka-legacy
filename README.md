# Vodka Legacy

Vodka Legacy is an independent compatibility fork for older Direct3D 12 GPUs without native mesh shaders, hardware ray tracing or barycentrics support.

## Current release: v0.10.2

[**Download v0.10.2 (Windows x64)**](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.10.2) · [Direct ZIP](https://github.com/cgz12345/vodka-legacy/releases/download/v0.10.2/vodka-continued-win64.zip) · [v0.10.1 fallback](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.10.1) | [v0.10.0 fallback](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.10.0) · [v0.9.2-a fallback](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.9.2-a)

The new compatibility line is based on Vodka Continued **1.1.3**, not the 1.1.4 beta. It retains previous Legacy compatibility changes and verified community work; the experimental software BVH implementation was removed. The included runtime and launcher share the exact build identity. All five shader-cache digest profiles contain 25,904 program keys each and were verified against independent generation; per-machine compiled caches are still prepared on first use.

- Extract the new ZIP into its own directory. Use the included `vodka-continued-launcher.exe`, not an older launcher. Keep saves and a working previous installation; do not combine runtime, launcher or shader files from different releases.
- The exact v0.10.2 package passed [CI](https://github.com/cgz12345/vodka-legacy/actions/runs/53038460691), including runtime and launcher regressions, 564 frontend tests, exact source and package coherence, and all five shader-cache profile checks. Experimental paging-fence reuse, sparse geometry allocation changes and indexed upload binding remain deferred. Community fixes target specific AMD geometry cases, save migration, memory budget and upload behavior, resource handling, and frame-generation diagnostics. Physical hardware validation remains limited; this is not a universal speedup or stability claim.
- NVIDIA users who do not want driver profile changes can select **Leave driver settings unchanged** under the shader heap request in Settings. Existing 1 GiB and 2 GiB options remain available.
- Bed overbrightness, local lighting/reflection artifacts, phone/camera, streaming and adapter-specific compatibility problems remain open. See [release notes](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.10.2) and the [verification ledger](https://github.com/cgz12345/vodka-legacy/blob/vodka-continued-dev/docs/continued-0100-readiness.md).
- If performance drops after a GPU failure, check Settings → Advanced for automatic GPU crash details. A GTX 1070 user on 0.9.2-a reported that turning off automatically enabled hardware DRED (`hw`) improved FPS ([#18](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8159174897)). Full DRED intentionally disables carrier consolidation; `hw` does not use those per-command markers but may still cost performance. Disabling crash details reduces diagnostic evidence and is only an optional comparison, not a universal performance fix.

### Current AMD compatibility notice

- v0.10.2 extends narrowly targeted mesh preparation defaults for the reported Vega 20, RX 590 GME and RX 580 8 GB device profiles. The broader AMD compatibility issues are not all resolved; retain a working fallback.
- Radeon RX 5700 / 5700 XT and RX 570 users have reported severe geometry corruption after moving to 0.10.0 ([#348](https://github.com/cgz12345/vodka-legacy/issues/348), [#349](https://github.com/cgz12345/vodka-legacy/issues/349)). v0.10.1 introduced a targeted compatibility policy for the reported PCI device IDs 1002:731f and 1002:7340; it is not a universal RDNA1 or Polaris fix. Keep a known-good older installation; roll back if the new release is unplayable on your card. Do not mix files between releases.
- An RX 5700 XT user reported corrupt FSR 2× generated frames and separately a `DEVICE_HUNG` ([#351](https://github.com/cgz12345/vodka-legacy/issues/351)). Turning frame generation off removed that user's corrupted generated frames; it is not a confirmed solution for geometry corruption or hangs. The version comparison used different render scales and upscaler presets.
- Legacy's maintainer has a Tesla V100, not an AMD test card. Community logs and voluntary source contributions are welcome; Community A/B reports on the affected RDNA1 devices support the narrow workaround; the exact new package still needs broader hardware validation.

## Historical release: v0.9.2-a

Legacy **v0.9.2-a** is based on the last original Vodka **0.9.2** source available before the Continued migration. It remains available as a fallback.

[**Download v0.9.2-a (Windows x64)**](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.9.2-a) · [Direct ZIP download](https://github.com/cgz12345/vodka-legacy/releases/download/v0.9.2-a/vodka-win64.zip) · [v0.8.11 rollback](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.8.11) · [All releases](https://github.com/cgz12345/vodka-legacy/releases)

| Choose | When to use it |
| --- | --- |
| **v0.9.2-a** — historical fallback | Upstream 0.9.2 integration with the matching new launcher and shader pack. Tested in gameplay on a Tesla V100. |
| [v0.8.11](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.8.11) — rollback | Earlier community-tested Vodka 0.8.1-based release if the new build is worse on your GPU. |
| [v0.8.10](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.8.10) / [v0.8.5](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.8.5) | Older compatibility and performance comparisons. |

## What's new in v0.9.2-a

- Integrated upstream Vodka 0.9.2 with Legacy NoMesh, NoRT and older D3D12 compatibility paths.
- Corrected the mismatched launcher, runtime and shader package in v0.9.0. **Use the included new 0.9.2 launcher**; it matches the runtime and 342 shader replacement files. Upstream automatic updates cannot replace the Legacy runtime.
- Restored the Ambient Resolve binding contract. The maintainer no longer observed the black ground issue during V100 gameplay; confirmation on other GPUs is pending.
- Added synchronization, GPU indirect argument, resource lifetime, readback, memory budget and shader-binding safeguards.
- Adapted reviewed community Vega Wave64 GI, shader and scheduling changes. Experimental AMD refresh, fast mesh, scoped barriers and water tuning remain opt-in.

Windows CI passed runtime and launcher regression tests, shader validation and package coherence. The maintainer played the released normal build on a Tesla V100 and reported no gameplay problems. An earlier controlled V100 retest measured about 22 FPS at 1080p with FG off, essentially matching v0.8.11. This is **not** a claim of universal performance or stability improvements. AMD/Intel, Pascal, Linux/Proton, long-session stability, close-water rendering and other known issues remain under investigation.

### Install v0.9.2-a

1. Download `vodka-win64.zip` from the [release assets](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.9.2-a) and extract everything into a fresh writable directory.
2. Use the **included** `vodka-launcher.exe` and select your existing game directory. Do not mix the runtime, launcher, DLLs or shader replacements with older releases. Game/title files are not included.
3. Start with default settings and frame generation off. Preserve your saves and a working older installation. If the new release is worse on your GPU, returning to v0.8.11 is fine.

The internal build ID is `65a06186a950-20261225110622`. The release page includes the matching source archive, source ledger, SHA-256 checksums and detailed release notes.

### Community thanks

Thank you to **@meoxjdn** (PR #238 and reviewed portions of PR #315 / issue #303), **@vinsent0loy** (water/Wave64 research), **@Astinix**, **@lucabae**, **@rafabots**, **@wienernoob**, **@Fabrizio-Franco1405**, **@nestseravalizaveta-ops**, **@Abilzzx**, **@Someone7272**, and everyone contributing fixes, reports, logs, screenshots and voluntary hardware tests. Not all open PRs or issues are resolved by this release.

I only have a Tesla V100 16 GB for testing. AMD and older NVIDIA/Intel compatibility work especially benefits from community help, but no player is expected to perform repeated tests. Source contributions are welcome.

## Development branches

- [`vodka-patch`](https://github.com/cgz12345/vodka-legacy/tree/vodka-patch) — public/default branch for release documentation and historical replay.
- [`vodka-continued-dev`](https://github.com/cgz12345/vodka-legacy/tree/vodka-continued-dev) — active Continued 1.1.3 compatibility maintenance and internal candidate tests.
- [`vodka-dev`](https://github.com/cgz12345/vodka-legacy/tree/vodka-dev) — historical original Vodka 0.9.2 development line; see the [developer workflow](https://github.com/cgz12345/vodka-legacy/blob/vodka-dev/docs/DEVELOPING_VODKA_092.md).
- [`lmb-dev`](https://github.com/cgz12345/vodka-legacy/tree/lmb-dev) — independent experimental LMB migration; **not yet a playable release**.
- [`larp-patch`](https://github.com/cgz12345/vodka-legacy/tree/larp-patch) — preserved LARP-based source.

[Archived branches and history](https://github.com/cgz12345/vodka-legacy/blob/vodka-dev/docs/branch-archive-20261216.md). Use exact release tags and source ledgers for reproducible builds.

## Historical release — Vodka Legacy v0.8.11 for Windows x64

This release directly fixes the **FPS regression introduced in v0.8.10** (#227, #248, #253, #257, #260) while keeping v0.8.10's wide anti-flicker mesh coverage, underwater tile-mask fix, and stable ambient lighting active by default — with **lower mesh scratch VRAM** and **no shader cache recompilation**. Built on [Vodka 0.8.1](https://github.com/skuza-oss/vodka/releases/tag/v0.8.1) ([changes since v0.8.10](https://github.com/cgz12345/vodka-legacy/compare/v0.8.10...v0.8.11)).

### What caused the v0.8.10 FPS drop & how v0.8.11 fixes it

In v0.8.10, widening mesh scratch slots to 32 MiB to eliminate flickering/disappearing scenery shrank the ring buffer from 64 slots down to **8 slots**, forcing up to 8× more compute-to-graphics batch flushes per frame and stalling GPU overlap. We apologize for shipping that performance regression.

- **4-Arena unified output + indirect mesh pool.** Replaces 64 fixed per-slot output/indirect buffers (and v0.8.10's 8-slot wide ring) with **4 rotating shared output+indirect arenas** and full 64-slot batching, cutting per-batch D3D12 resource barriers from ~55 down to **2** (`output` + `indirect`) and restoring full GPU batch overlap.
- **GPU high-water mark adaptive wide coverage (default ON).** `PREP_FAST` tracks each indirect mesh pipeline's actual peak group count on the GPU and feeds it back asynchronously. Small pipelines reserve compact 128 KiB–2 MiB slices so batches stay full, while large or flicker-prone pipelines automatically expand up to full 32 MiB (4× wide) single-dispatch coverage. Existing shader caches stay valid.
- **Lower mesh scratch VRAM across all card tiers:**
  - `>= 12 GB` GPUs: `4 × 112 MiB = 448 MiB` (down from `524 MiB` in v0.8.9).
  - `6–8 GB` GPUs (GTX 1060 6 GB, RX 5500 XT / 5700 XT, Vega 56/64): `4 × 64 MiB = 256 MiB` (half of v0.8.9).
  - `<= 4 GB` GPUs & UMA iGPUs (GTX 1050 4 GB, Intel Arc 140T #254): `4 × 32 MiB = 128 MiB`, still keeping full 32 MiB single-draw wide coverage.
- **UMA iGPU scratch budgeting (#254).** On unified-memory iGPUs where Windows reports a small firmware reservation (e.g. 128 MiB dedicated / 16 GB shared), scratch allowance now uses up to a quarter of the DXGI local budget (capped at 2 GiB) instead of collapsing the mesh pool to 2 MiB.
- **Ray tracing toggle on DXR hardware (#255).** On lower-end RTX 20/30 cards, run `./Play-LARP-NoMesh.cmd -RayTracing off` in PowerShell (sets `LARP_RT=off`) to skip hardware BVH builds and trace against an empty TLAS for performance comparison.
- **Counted indirect & indexed prep fixes.** Counted single-record indirect draws reuse wide coverage, and indexed mesh preparation initializes its header consistently.

### Install and play

1. Download **vodka-nomesh-v0.8.11-win64.zip** under Assets and extract it into a new writable directory. Keep your existing saves and shader cache directory — **v0.8.11 does not invalidate v0.8.10 shader caches**. Do not mix executables or shader-replace folders from different releases.
2. Open **vodka-launcher.exe**, select the game directory, and start with **1664×936, XeSS Balanced, and optional 2× Frame Generation** where supported. For troubleshooting, compare 1280×720 with frame generation off.
3. **Recommended first run (if starting a fresh cache)** — in Settings → Advanced, turn off Lazy Pipeline Compilation, click **Prepare Shaders**, wait for completion, then click **Play**.
4. **Start sooner** — enable Lazy Pipeline Compilation and click **Play** directly. Initial compute compilation and traversal may still stutter while new pipelines warm up.

### Optional rollback & tuning switches

- `LARP_MESH_ADAPTIVE=0` — revert indirect mesh reservations to fixed 8 MiB per-draw sizing for A/B comparison.
- `LARP_MESH_ARENA_MB=<8..256>` — override individual arena size in MiB.
- `./Play-LARP-NoMesh.cmd -RayTracing off` — disable hardware RT on DXR-capable GPUs (#255).

### Verification and known limitations

Both Windows executables were built locally and verified against the clean source replay (`3ec96f22c9cd5a36cf7ef46d810ba8e80e87e78f`, 1,580 tracked files) and shader-pack SHA-256 fingerprint. All 25 mesh-emulation unit and D3D12 Debug Layer end-to-end tests passed, and live gameplay verification confirmed that v0.8.10's anti-flicker coverage is preserved while base frame rates recover to v0.8.9 levels with lower VRAM and zero device-removed errors.

**Known limitations / still open:**
- AMD Polaris (RX 570/580 #235, #236, #240, #259), Vega (#248), RDNA 1 (#227, #253, #257, #258), 4 GB Pascal (#251), and Intel Arc (#196, #204, #254) still need community hardware verification on v0.8.11 — no blanket fix is claimed for every GPU-specific crash or 4 GB VRAM bottleneck.
- MVFG 4× was changed upstream in Vodka 0.8.1 (v0.8.8 was based on Vodka 0.7.6); v0.8.11 follows upstream 2× FG behavior (#257).
- Please share feedback on existing issues with your GPU, driver, `BUILD-ID.txt`, and log excerpt (with personal paths removed). [Previous release](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.8.10) · [Build instructions](https://github.com/cgz12345/vodka-legacy/blob/v0.8.11/docs/v081-sync.md)

### Credits

Thank you to **OldWolf** (`bymsec/victory-rx580`), **Carl**, the **Vodka** and **LARP** teams, and merged PR / diagnostic contributors **meoxjdn** (PR #238), **lucabae** (PR #169), **vinsent0loy** (#178), **obojeoboje**, **rimu2222**, **OpusOfRivia**, **HombaGay420**, **hodenbaer**, **pitxyqq**, **Not4Eric**, and everyone who provided v0.8.10 regression reports and logs (#227, #248, #251, #253, #254, #255, #257, #258, #259, #260).

## Historical community-tested status — v0.8.5

Community-tested v0.8.5 is playable on several Pascal and RDNA1 systems, but compatibility and performance are not uniform. Keep a working older build as a fallback. The following status reflects community testing, not a claim that every GPU has been fixed.

### Confirmed progress

- **RDNA1 outdoor lighting:** close-range direct sunlight and shadows were restored in the tested RX 5700 XT scenes ([#91](https://github.com/cgz12345/vodka-legacy/issues/91#issuecomment-7672072803)); an RX 5600 XT user also reports improved lighting ([#76](https://github.com/cgz12345/vodka-legacy/issues/76)). This is substantial progress, not confirmation that every AMD lighting defect is gone.
- **Pascal:** GTX 1070 users report improved FPS and input latency in v0.8.5, although stutter, flickering and crashes remain ([#18](https://github.com/cgz12345/vodka-legacy/issues/18), [#79](https://github.com/cgz12345/vodka-legacy/issues/79)).
- **Map and phone rendering:** the purple map triangle/topology regression was fixed in v0.8.4 ([#77](https://github.com/cgz12345/vodka-legacy/pull/77)). A GTX 1080 Ti tester reports working phone, map and indoor lighting in v0.8.4 ([#103](https://github.com/cgz12345/vodka-legacy/issues/103)); remaining phone defects should be reported as specific rendering artifacts, not automatically attributed to the original black-screen issue.
- **Low-VRAM allocation:** v0.8.4 introduced the capacity-based Shadow Slabs default after a GTX 1060 6 GB report ([#85](https://github.com/cgz12345/vodka-legacy/issues/85)). v0.8.5 adds further memory-budget management and telemetry; long-session behavior still needs work.

### Remaining known problems

| Priority | Problem | Evidence / status |
| --- | --- | --- |
| **P0** | GPU hangs, device removal and long-session crashes (especially GTX 10-series) | GTX 1070 v0.8.5 logs show repeated `0x887A0006` hangs, unfinished submissions and queue waits, even with reported dedicated-memory usage below budget. A later watchdog/CPU exception also follows a prolonged GPU wait. Investigate command validity, fence ordering and resource lifetime rather than assuming an out-of-memory crash. [#18](https://github.com/cgz12345/vodka-legacy/issues/18), [#92](https://github.com/cgz12345/vodka-legacy/issues/92). |
| **P0** | RDNA1 progressive FPS degradation, stutter and memory pressure | A 59-minute RX 5700 XT v0.8.5 session shows rising GPU waits, VRAM above its DXGI budget and near-exhausted system commit. The root cause (residency, resource retirement, system commit, or other overhead) is not yet established. [#101](https://github.com/cgz12345/vodka-legacy/issues/101). |
| **P1** | Intermittent geometry/texture flicker and disappearing objects | GTX 1070 reports flicker with native rendering and with upscalers; RX 5700 XT reports intermittent missing sections of a yacht model. Mesh/indirect execution, aliasing and synchronization need investigation. [#18](https://github.com/cgz12345/vodka-legacy/issues/18). |
| **P1** | Remaining lighting, shadows and reflections | RDNA1 sunlight is substantially improved, but indoor speckled/over-bright surfaces, camera-dependent artifacts and shadow-edge defects still need work. Some artifacts occur at native resolution with FG and SR disabled. [#91](https://github.com/cgz12345/vodka-legacy/issues/91), [#98](https://github.com/cgz12345/vodka-legacy/issues/98), [#73](https://github.com/cgz12345/vodka-legacy/issues/73). |
| **P1** | Late texture/geometry streaming, cutscene loading and intermittent missing assets | GTX 1070 and GTX 1060 reports persist, even when some other visual or memory issues have improved. [#79](https://github.com/cgz12345/vodka-legacy/issues/79), [#85](https://github.com/cgz12345/vodka-legacy/issues/85). |
| **P1** | Support for older AMD Polaris and Vega GPUs | RX 570 reaches rendering but reports shadow-copy desynchronization/device hangs; Vega 64 has loading-stage hangs. Stable gameplay is not confirmed. RX 470/480/570/580/590, Vega 56/64 and Radeon VII compatibility patches are especially welcome. [#97](https://github.com/cgz12345/vodka-legacy/issues/97), [#95](https://github.com/cgz12345/vodka-legacy/issues/95). |
| **P2** | Shader compilation, F10/input, and third-party launcher integration | Some startup failures are build/launcher-specific (e.g. obsolete `--lang` argument in Launcher VI for v0.8.4); input-lock fixes need hardware confirmation. [#58](https://github.com/cgz12345/vodka-legacy/issues/58), [#96](https://github.com/cgz12345/vodka-legacy/issues/96), [#104](https://github.com/cgz12345/vodka-legacy/issues/104). |

**AMD players:** keep the default shader compatibility settings. The earlier test relaxing `LARP_NO_LIVE_QUADS` caused immediate device removal on an RX 5700 and was withdrawn. Please do not use the NVIDIA-only workaround below on AMD.

Material-specific defects may originate in upstream Vodka/LARP or the title; reports and code contributions that isolate the responsible pass are particularly helpful.

### Historical GTX 1060 workaround — v0.8.4 only

Thanks to [@realmalikov](https://github.com/realmalikov), who confirmed that this setting fixed the overblown reflections, indoor glare and pixelated phone screen on a **GTX 1060 6 GB** (with remaining phone brightness/visibility issues in some locations) in [#78](https://github.com/cgz12345/vodka-legacy/issues/78#issuecomment-7666647988).

**NVIDIA Pascal only; confirmed on GTX 1060. Do NOT use this on AMD.** An RX 5700 crashed with device removal when using the same setting ([#73 test result](https://github.com/cgz12345/vodka-legacy/issues/73#issuecomment-7666544782)). Other NVIDIA models are not yet verified.

If you are still using v0.8.4 on a GTX 1060 and encounter these specific visual issues, close the game and launcher, open PowerShell in the extracted v0.8.4 folder, and run:

```powershell
$env:LARP_NO_LIVE_QUADS='35dff73759428365,43fc2af1f70920f1,59b1ba494f18c894,b37565055f2f7d3b,c10e7d95d8266d2a'
.\vodka-launcher.exe
```

This historical, temporary session-only workaround is not a recommendation for newer releases; keep the current release defaults. To undo it, close the game, launcher and PowerShell, then launch normally. AMD users should keep the original compatibility defaults.

## Using v0.8.10

Use the complete Windows package from the [release page](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.8.10). Keep default GPU compatibility flags and a backup of your working release. Switching versions or performing further tests is entirely optional.

## ❤️ Contributors wanted — help us fix the hard problems

**Let's make older GPUs playable together!** I currently only have a Tesla V100 16 GB for local GPU testing. Community testing and focused code contributions on AMD and older NVIDIA hardware are especially valuable. Small PRs are welcome, including AI-assisted work, with honest test results.

[**Find an issue to work on**](https://github.com/cgz12345/vodka-legacy/issues) · [**Fork this project**](https://github.com/cgz12345/vodka-legacy/fork) · [**Open a pull request**](https://github.com/cgz12345/vodka-legacy/compare) · [Build from source](#build-from-source)

### Code we need most

| Priority | Code area | What a useful PR could do |
| --- | --- | --- |
| **P0** | D3D12 GPU execution and synchronization | Fix fence dependencies between graphics, compute and copy queues; audit submission retirement, retained resources, UAV/alias/legacy barriers, and waits that proceed before their prerequisites are satisfied. Add regression tests for the demonstrated failure, not just blanket synchronization. |
| **P0** | Long-session memory and residency | Investigate pool reclamation, alias lifetimes, texture paging, descriptor retirement, process commit growth and VRAM budget enforcement. Add telemetry that separates live allocations, reusable slack and pending retirement. Compare the same scene after prolonged traversal and after restarting. |
| **P1** | Mesh emulation / ExecuteIndirect | Validate GPU-generated arguments, count buffers, offsets, scratch-buffer ownership and transitions. Diagnose dropped indirect draws and intermittent missing geometry. A safe fix must preserve geometry, ordering and performance. |
| **P1** | AMD RDNA1 shader translation / rendering | Reproduce indoor temporal speckling and remaining shadow/reflection defects; isolate shader hashes/passes, quad/derivative correctness and temporal history behavior at native resolution. Preserve the v0.8.5 sunlight recovery and existing AMD stability workarounds. |
| **P1** | Texture streaming and descriptor compatibility | Investigate delayed geometry/texture availability, cutscene population, mapping invalid descriptors to null, and descriptor capacity/reuse. Avoid reducing streaming budgets blindly: smaller pools can worsen missing assets. |
| **P1** | Polaris, Vega and older NVIDIA compatibility | Bring up RX 470/480/570/580/590, Vega 56/64 and Radeon VII where feasible. Investigate GPU capabilities, shader wave behavior, legacy barriers, no-ray-tracing/barycentrics paths and driver-specific failures. Include GPU/driver and logs even if the card never enters the world. |
| **P2** | Performance, SR/FG and frame pacing | Profile base FPS, 1% lows, command preparation, pipeline compilation and GPU execution; improve translation and batching without reducing correctness. Investigate XeSS/FSR history, motion vectors, ghosting and stutter only after isolating native rendering. |
| **P2** | Infrastructure and diagnostics | Improve crash diagnostics/DRED, shader and pipeline regression tests, build/launcher compatibility and reproducible benchmarks. Documentation and minimal test harnesses are welcome. |

For the AMD lighting investigation, see [the development notes](https://github.com/cgz12345/vodka-legacy/blob/1703b3d6516ceacc793d3af623a09aa6e996d04f/docs/rdna1-lighting-followup.md). The work is no longer limited to missing sunlight: stability, long-session performance and flickering/missing geometry now deserve at least as much attention.

### Your first PR

1. Fork the repository and branch from [`vodka-dev`](https://github.com/cgz12345/vodka-legacy/tree/vodka-dev). Target that branch for new PRs.
2. Pick an issue and keep the change focused. For Vodka, submit reproducible patches in `vodka-port/` and integration tooling, not the generated source tree. Clearly distinguish upstream fixes from NoMesh-specific changes.
3. Link the issue, explain the root-cause evidence and code change, and include GPU/driver, exact build, reproduction steps and available before/after results. For performance changes, use the same scene/settings with frame generation off and a warmed cache; report base FPS and frame times. Report compile-only or untested work honestly.

Existing player reports are greatly appreciated. No additional experiments, logs or repeated tests are expected; contributions are entirely optional.

See [AGENTS.md](AGENTS.md) and the [build instructions](#build-from-source). Submit source changes only, not game binaries, assets or compiled shader caches. Accepted work will be credited to its authors. AI-assisted PRs are welcome, but avoid unverified claims, broad experimental changes and unnecessary performance regressions.

## General first-launch guidance

For v0.9.2-a, use the fresh package and matching launcher described above. The following settings and command examples are historical guidance from earlier versions; use the current launcher's options where they differ.

Extract the whole ZIP into a new writable folder. Keep the DLLs and shader folders together. Use the same launcher and cache for preparation and play.

### Recommended settings

Start with **1664×936**, **XeSS Balanced** and **XeSS frame generation 2×** where supported. Leave memory budgets on automatic. Restart after changing resolution or FG. For a base FPS comparison use 1280×720 with FG off.

### Recommended — prepare shaders before playing

1. Open `vodka-launcher.exe` and select your game folder.
2. In **Settings → Advanced**, search for **Lazy Pipeline Compilation** and leave it **off**.
3. Click **Prepare Shaders** and wait for it to finish. Then click **Play**. Let the initial pipeline loading finish too.
4. Keep the cache between runs. Some effects can still stutter the first time you see them.

### Start sooner — skip the separate preparation step

In **Settings → Advanced**, enable **Lazy Pipeline Compilation**, then click **Play** directly. Skip **Prepare Shaders**. The game still prepares compute and previously used graphics pipelines while loading. Cold startup may still take several minutes. A falling `being_made` count in the runtime log indicates progress. New graphics pipelines compile as needed, so entering a new area can briefly reduce FPS. To return to full preloading, turn the option off and follow the recommended steps above.

### PowerShell alternative

Open PowerShell in the extracted folder. Choose **one** of the following methods. Replace the example path with the folder containing `game_scarlett_master.exe`.

**Prepare first, then play** (recommended)

```powershell
$game = 'D:\Games\YourGame'
$env:LARP_CACHE_DIR = Join-Path $PWD 'cache'
$env:LARP_SHADER_REPLACE = Join-Path $PWD 'shader-replace'
.\vodka.exe prepare-shaders "$game"
if ($LASTEXITCODE -eq 0) {
    .\Play-LARP-NoMesh.cmd -GameExe "$game\game_scarlett_master.exe"
}
```

If memory is tight, add `--jobs 4` to the preparation command. The launcher normally skips the optional `--pipelines` driver check. Leave that flag out for ordinary play.

**Start directly and allow menu input during warmup** (optional)

```powershell
$game = 'D:\Games\YourGame'
$env:LARP_LAZY_PIPELINES = '1'
$env:LARP_NO_HOLD = '1'
.\Play-LARP-NoMesh.cmd -GameExe "$game\game_scarlett_master.exe"
```

`LARP_LAZY_PIPELINES` defers unseen graphics pipelines. `LARP_NO_HOLD` releases the startup menu input hold. Neither removes all loading or compilation stalls. Close this PowerShell window after playing to discard these session settings.

## Hardware notes

To verify XeSS 2×, compare presents per second with pictures shown in the log during steady gameplay.

| GPU | Evidence and limits |
| --- | --- |
| NVIDIA Volta | Local V100 gameplay confirmed XeSS 2× output. |
| NVIDIA Pascal | GTX 10-series users report successful gameplay and improved performance, but intermittent flicker, stutter and GPU hangs persist in v0.8.5. [#18](https://github.com/cgz12345/vodka-legacy/issues/18) · [#48](https://github.com/cgz12345/vodka-legacy/issues/48) |
| AMD RDNA 1 | RX 5600 XT / 5700 XT users report improved lighting in v0.8.5; remaining visual artifacts, long-session FPS degradation and stability are under investigation. [#73](https://github.com/cgz12345/vodka-legacy/issues/73) · [#91](https://github.com/cgz12345/vodka-legacy/issues/91) |

XeSS frame generation depends on the GPU and driver. Intel recommends Radeon RX 6000 or newer for AMD systems. [Intel XeSS hardware guidance](https://www.intel.com/content/www/us/en/developer/topic-technology/gamedev/xess.html)

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Slow first launch | Let shader and pipeline preparation finish. Compare the same scene after restarting with the same cache. |
| Low FPS or input lag | Turn frame generation off, check native FPS, then try 1280×720. Leave memory budgets on automatic for the first run. |
| Missing geometry, flicker or crashes | Record the scene, GPU, VRAM, driver, build and settings. Include a screenshot and the latest log from `logs/` when using the command launcher. |

For contributors investigating a D3D12 crash, run `Play-LARP-NoMesh.cmd -DebugDred` from a terminal in the extracted folder. The debug layer requires Windows Graphics Tools. Review logs for personal paths before attaching them to an [issue](https://github.com/cgz12345/vodka-legacy/issues).

> **Security:** Do not run untrusted PowerShell scripts posted in issues. The v0.8.4 topology fix for the purple map triangle was verified by its contributor; report any recurrence with the exact build.

This community project uses AI-assisted development and testing. We appreciate voluntary hardware reports and code contributions; ordinary players need not perform additional testing.

## Historical LARP and Vodka relationship

The archived LARP and Vodka histories share [fd650bb](https://github.com/cgz12345/vodka-legacy/commit/fd650bb970f16ac4f08de8f9e99a187ee6c4d6b9). Vodka builds from a pinned [upstream Vodka](https://github.com/skuza-oss/vodka) checkout plus this repository’s migration patches. The `larp/` directory supplies inputs to that process. Compare the generated `vodka-integration/` tree with LARP before porting a change.

| Area | Vodka implementation |
| --- | --- |
| Already present | XeSS SR and FG, the FFX include path from [#43](https://github.com/cgz12345/vodka-legacy/pull/43), device-removal fence handling, mono audio fallback, adaptive streaming budgets and in-world pipeline worker limits. |
| Texture memory | Vodka compacts sparse heaps by moving live textures and dropping cached ones. LARP has a separate optional heap eviction policy (`LARP_KEPT_BY_HEAP`). |
| XeSS history | Vodka checks the input epoch, dimensions and flags. LARP also compares successive camera views and explicitly pauses FG on bypassed presents. |
| Experimental features | LARP’s `LARP_FOCUS_MASK_CLEAR` switch has no corresponding Vodka implementation in this snapshot. |

This comparison covers [Vodka 89c42a0](https://github.com/cgz12345/vodka-legacy/tree/89c42a0f62caa8344e1198f1013e0280325234fe) and [LARP 5c6e555](https://github.com/cgz12345/vodka-legacy/tree/5c6e555727f5498162c2dcab062aa4115c869f1c). The preserved LARP branch includes development work beyond the v0.7.0 download.

### Build from source

**Reproduce v0.9.2-a:** use the exact matching source archive and source ledger from the [v0.9.2-a release](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.9.2-a). For ongoing development, see the [0.9.2 developer workflow](https://github.com/cgz12345/vodka-legacy/blob/vodka-dev/docs/DEVELOPING_VODKA_092.md).

**Reproduce v0.8.10** with the [source replay instructions](https://github.com/cgz12345/vodka-legacy/blob/v0.8.10/docs/v081-sync.md) and [Windows build workflow](https://github.com/cgz12345/vodka-legacy/blob/v0.8.10/.github/workflows/vodka-075-sync.yml).

**Reproduce v0.8.8:** check out [the exact release tag](https://github.com/cgz12345/vodka-legacy/tree/v0.8.8) in a clean clone. Follow the [pinned Windows integration workflow](https://github.com/cgz12345/vodka-legacy/blob/v0.8.8/.github/workflows/vodka-075-sync.yml) for toolchain, SDK, tests, build and runtime packaging. Despite the historical workflow filename, this release integrates Vodka 0.7.6.

From that clean checkout (Git, Python 3 and PowerShell):

```powershell
git config core.autocrlf false
git config core.longpaths true
git init vodka-base
git -C vodka-base config core.autocrlf false
git -C vodka-base fetch --no-tags https://github.com/skuza-oss/vodka.git 926b76cb0a931daeb6f8bf04cd99907f4ff2f1cf:refs/heads/vodka075
git -C vodka-base fetch --no-tags https://github.com/skuza-oss/vodka.git 0f331e0875b1fec4acfb663a098a4d4bd7bc0fdc:refs/heads/vodka076
python tools/prepare-vodka075.py --vodka vodka-base --out vodka-candidate --ledger candidate076.json
python tools/verify-vodka071-source.py --source vodka-candidate --ledger candidate076.json --expected-tree afb2758358de1e55bb12284484bfd3d0a811c8c9
```

Use a new output directory. Build from `vodka-candidate` following the remaining workflow steps. Deploy the matching shader replacements and runtimes together; do not mix files from different releases. For new development, use [`vodka-dev`](https://github.com/cgz12345/vodka-legacy/tree/vodka-dev) and its current integration workflow rather than assuming the release tree stays current.

[Community contribution history](https://github.com/cgz12345/vodka-legacy/blob/daec7e03cd4b195de42c8365c831c629dd5b1583/docs/contributions.md) · [Third-party notices](THIRD-PARTY-NOTICES.md) · [Earlier tuning guide](https://github.com/cgz12345/vodka-legacy/blob/89c42a0f62caa8344e1198f1013e0280325234fe/README.md)

## License & Credits

GPL-3.0-or-later (matching upstream LARP / Darner).

### Notable community contributors

This list recognizes substantial code contributions, technical investigations, reproducible diagnostics and real-hardware testing. Inclusion does not imply that an open issue is fixed or that a contributor is an upstream maintainer.

- **[@itszzshotz](https://github.com/itszzshotz)**: GTX/Pascal compatibility patches, shader optimizer and hot-path ideas, same-GPU gameplay comparisons, and the FidelityFX frame-interpolation include-path fix ([PR #43](https://github.com/cgz12345/vodka-legacy/pull/43)) ([integration notes](docs/contributor-gtx-audit.md), [#25](https://github.com/cgz12345/vodka-legacy/issues/25)).
- **[@LRigsLana](https://github.com/LRigsLana)**: verified map topology and indoor ambient fixes ([#77](https://github.com/cgz12345/vodka-legacy/pull/77), [#74](https://github.com/cgz12345/vodka-legacy/pull/74)).
- **[@lucabae](https://github.com/lucabae)**: RX 580/Polaris PSO capability investigation, real-hardware validation, and the original rasterizer, blend, sampler and depth-bounds compatibility fix ([PR #144](https://github.com/cgz12345/vodka-legacy/pull/144), [#141](https://github.com/cgz12345/vodka-legacy/issues/141)); the fix was adapted for the 0.8.7 candidate's generated source and cache handling.
- **[@joacoaurinegro17-lgtm](https://github.com/joacoaurinegro17-lgtm)**: controlled low-VRAM measurements ([#85](https://github.com/cgz12345/vodka-legacy/issues/85)).
- **[@KotTyzik](https://github.com/KotTyzik)**: RX 5700 compatibility testing and device-removal log ([#73](https://github.com/cgz12345/vodka-legacy/issues/73#issuecomment-7666544782)).
- **[@realmalikov](https://github.com/realmalikov)**: GTX 1060 lighting and phone-screen workaround verification ([#78](https://github.com/cgz12345/vodka-legacy/issues/78#issuecomment-7666647988)).
- **[@1titcharito-ops](https://github.com/1titcharito-ops)**: controlled RX 5600 XT performance/VRAM comparisons, v0.8.4 fix verification and the detailed five-test v0.8.5 native/FG benchmark, descriptor-capacity and AliasPool findings ([#6](https://github.com/cgz12345/vodka-legacy/issues/6#issuecomment-7666682420)).
- **[@rafabots](https://github.com/rafabots)**: log parser correction and regression tests for session-watch samples ([PR #126](https://github.com/cgz12345/vodka-legacy/pull/126)), plus submission-retirement and fence diagnostic review ([#105](https://github.com/cgz12345/vodka-legacy/issues/105)).
- **[@azazellovip](https://github.com/azazellovip)**: RX 5700 XT long-session performance and residency investigation, including recovery after GPU device restart ([#101](https://github.com/cgz12345/vodka-legacy/issues/101)); instrumented RDNA1 reflection-path and shader/resource analysis ([#128](https://github.com/cgz12345/vodka-legacy/issues/128)).
- **[@SumsiRI](https://github.com/SumsiRI)**: controlled GTX 1070 mobile performance/crash comparisons, detailed device-removal and submission-retirement evidence, and identification of a hazardous async-compute-off configuration ([#92](https://github.com/cgz12345/vodka-legacy/issues/92), [#105](https://github.com/cgz12345/vodka-legacy/issues/105)).
- **[@dimrzds](https://github.com/dimrzds)**: reproducible RDNA1 quad-mask shader-variant warnings across 19 runs, cross-version comparison and output-signature analysis ([#78](https://github.com/cgz12345/vodka-legacy/issues/78)).
- **[@kamnevsergeu-eng](https://github.com/kamnevsergeu-eng)**: 4h 17m RX 5700 XT stability and frame-pacing report ([#124](https://github.com/cgz12345/vodka-legacy/issues/124)).
- **[@xhzhhh985](https://github.com/xhzhhh985)**: long-session GTX 1660 Ti streaming, phone UI and reflection report with stall measurements ([#125](https://github.com/cgz12345/vodka-legacy/issues/125)).

### Upstream and external project credits

- **[@hodenbaer](https://github.com/hodenbaer)**: upstream Vodka [PR #1531](https://github.com/skuza-oss/vodka/pull/1531), scoped indirect lighting-dispatch guard and signature diagnostics, backported to the full 0.7.1 integration.
- **Upstream**: [Vodka](https://github.com/skuza-oss/vodka), [LARP](https://git.gtahub.st/gamingwithhomie69/larp) / Darner contributors.
- **Windows AMD pixel-shader fixes (`LARP_HEAP_FIRST_LANE`, `LARP_NO_LIVE_QUADS`)**: ported from upstream `v1.3.0-amd-rc.2` (with RX 5600 XT root-cause isolation by `@1titcharito-ops` in [#6](https://github.com/cgz12345/vodka-legacy/issues/6)).
- **Non-DXR-1.1 clean ray-query miss lowering (`LARP_RT_MISS`) & unbuilt-BVH indoor skip list**: credited to [`cicicitroen/pascal-gtx10`](https://github.com/cicicitroen/pascal-gtx10) (GPL-3.0-or-later).
