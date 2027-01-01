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

## Active development

This branch is the 0.10.x development wrapper targeting Continued 1.1.3. It is not a separate public release. See the [current maintenance candidate status](docs/maintenance-candidate-status.md) and [developer guide](docs/DEVELOPING_CONTINUED_LEGACY.md) for the ordered source patch replay, verified build and remaining physical validation. Do not mix development artifacts with published game installations.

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
- [`vodka-continued-dev`](https://github.com/cgz12345/vodka-legacy/tree/vodka-continued-dev) — active Continued 1.1.3 compatibility line; use this development branch for new 0.10.x changes.
- [`vodka-dev`](https://github.com/cgz12345/vodka-legacy/tree/vodka-dev) — previous 0.9.2 maintenance branch and historical replay.
- [`lmb-dev`](https://github.com/cgz12345/vodka-legacy/tree/lmb-dev) — independent experimental LMB migration; **not yet a playable release**.
- [`larp-patch`](https://github.com/cgz12345/vodka-legacy/tree/larp-patch) — preserved LARP-based source.

[Archived branches and history](https://github.com/cgz12345/vodka-legacy/blob/vodka-dev/docs/branch-archive-20261216.md). Use exact release tags and source ledgers for reproducible builds.

## Historical release — Vodka Legacy v0.8.10 for Windows x64

This release focuses on scenery that disappears as the camera moves, lighting in dark interiors, and underwater rendering. It uses [Vodka 0.8.1](https://github.com/skuza-oss/vodka/releases/tag/v0.8.1) with the [Legacy changes since v0.8.9](https://github.com/cgz12345/vodka-legacy/compare/v0.8.9...v0.8.10).

### What changed

- **Mesh rendering.** The previous single-chunk path could drop groups beyond its capacity. Eligible indirect draws now fit up to four original chunks into a single wide dispatch. The same scene coverage is available in smaller batches. Our gameplay comparison found similar frame rates across modes, so we recommend the single dispatch for simplicity. Performance varies by scene and GPU.
- **Lighting and water.** The Windows launcher enables stable ambient sampling and preserves more of the color of indirect light in dark areas. The underwater guard now handles the distant black tile mask as well as the full-screen composite. It defaults on for Wave64-only GPUs without RT. On other non-RT cards, try the optional profile below if you see a black horizon.
- **AMD.** Native Windows AMD devices using legacy D3D12 barriers now prefer whole geometry buffers to avoid a sparse copy-queue hang. The release also guards texture aliasing and includes Wave64 shadow variants. These changes do not establish that every loading crash is fixed.
- **Intel and NVIDIA.** Revised Intel exposure ordering and pipeline startup diagnostics. NVIDIA on Wine/Proton gets a synchronization point after long compute runs. Frame generation can wait on a GPU fence event when its queue fills, with polling as a fallback.

### Install and play

1. Download **vodka-nomesh-v0.8.10-win64.zip** under Assets. Extract it into a new writable directory. Keep your old build and saves. Do not mix launcher, runtime or shader files from different releases.
2. Open **vodka-launcher.exe**, select the game directory and start with **1664×936, XeSS Balanced and XeSS frame generation 2×** where supported. For troubleshooting, compare 1280×720 with frame generation off.
3. **Recommended first run** — in Settings → Advanced, turn off Lazy Pipeline Compilation. Click **Prepare Shaders**, wait for completion, then **Play**.
4. **Start sooner** — enable Lazy Pipeline Compilation and click **Play** directly. Cold compute compilation can still take several minutes. Initial traversal may stutter.

### Optional comparisons

Close the launcher before changing profiles. Run **Play-Vodka-Wide.cmd** for the single-dispatch profile with underwater, NVIDIA material and local shadow workarounds. In a terminal, add `paired`, `four` or `eight` to that command to compare smaller batches with the same workarounds. For example, run `./Play-Vodka-Wide.cmd four` in PowerShell. Restart the normal launcher to return to defaults.

### Verification and open issues

Both Windows executables were built locally. 342 frontend tests and 31 targeted GPU tests passed, including WARP barrier checks and packaged shader tests. We verified 311 shader files and compared the mesh preparation shader across 24 synthetic cases. The candidate gameplay checks covered object visibility, underwater rendering and lighting. The final archive has not been tested on every GPU.

Still investigating RX 570/580 command-list failures (#235, #236, #240), Radeon VII missing assets and slow restarts (#241, #242), GTX 1070 device loss (#216), Arc startup stalls (#196, #204) and long-session frame pacing. If a problem persists, please reply on the existing issue with the build ID, driver, scene and a short log around the first error. Remove personal paths before sharing. [Previous release](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.8.9) · [Build instructions](https://github.com/cgz12345/vodka-legacy/blob/v0.8.10/docs/v081-sync.md)

### Contributors

- **meoxjdn** — merged [PR #238](https://github.com/cgz12345/vodka-legacy/pull/238), following the Vega 56 investigation in #237.
- **lucabae** — adapted the fence wait from [PR #169](https://github.com/cgz12345/vodka-legacy/pull/169). The shadow-buffer threshold shipped in v0.8.9. The experimental shader arithmetic change is excluded.
- **vinsent0loy** — RenderDoc captures and the underwater tile-mask diagnosis in [#178](https://github.com/cgz12345/vodka-legacy/issues/178).
- **obojeoboje**, **rimu2222** and **OpusOfRivia** — ports of upstream [#2749](https://github.com/skuza-oss/vodka/pull/2749), [#3392](https://github.com/skuza-oss/vodka/pull/3392) and [#3517](https://github.com/skuza-oss/vodka/pull/3517).
- **HombaGay420** ([#2792](https://github.com/skuza-oss/vodka/pull/2792), [#3999](https://github.com/skuza-oss/vodka/pull/3999), [#4370](https://github.com/skuza-oss/vodka/pull/4370)), **hodenbaer** ([#3688](https://github.com/skuza-oss/vodka/pull/3688)), **pitxyqq** ([#3040](https://github.com/skuza-oss/vodka/pull/3040)) and **Not4Eric** ([#2872](https://github.com/skuza-oss/vodka/pull/2872)) — upstream work adapted for this release.

Thank you to the Vodka and LARP teams, and to everyone who supplied logs, patches, recordings and hardware comparisons. The reports from evpez93, Chiuauaa, Maresk7402, GabrielBosco and DTSDeveloper helped narrow down the remaining hardware-specific problems.

## Remaining known issues

Earlier reports remain open where fixes are incomplete or lack confirmation on affected hardware. The following are unresolved or partially addressed, not a request for further player testing.

| Priority | Issue | Current status |
| --- | --- | --- |
| **Highest** | AMD RDNA1 (RX 5600 XT / 5700 / 5700 XT): missing lighting and shadows, black or flat grey surfaces | Under investigation. [#73](https://github.com/cgz12345/vodka-legacy/issues/73), [#91](https://github.com/cgz12345/vodka-legacy/issues/91). Some players report improved stability over LARP but worse lighting. The root cause has not been confirmed. |
| High | GPU hangs or crashes on older cards | Keep AMD shader compatibility defaults. A test narrowing the `LARP_NO_LIVE_QUADS` workaround caused device removal on an RX 5700; that test has been withdrawn. [Test report](https://github.com/cgz12345/vodka-legacy/issues/73#issuecomment-7666544782). |
| High | Indoor reflections, overexposed specular surfaces and phone-screen rendering artifacts | GTX 1060 workaround verified by [#78](https://github.com/cgz12345/vodka-legacy/issues/78#issuecomment-7666647988); AMD remains unresolved. See the GTX-only instructions below. |
| Medium | Slow texture/object streaming, VRAM pressure and stutter on older GPUs | [#79](https://github.com/cgz12345/vodka-legacy/issues/79), [#85](https://github.com/cgz12345/vodka-legacy/issues/85). v0.8.4 includes a low-VRAM shadow allocation fix; further improvements are needed. |

**Already addressed:** the purple map triangle/topology regression was fixed in v0.8.4 by [#77](https://github.com/cgz12345/vodka-legacy/pull/77). Recurrences on newer builds remain possible.

**AMD players:** please keep default shader compatibility settings. Do not repeat the withdrawn PowerShell test. No extra diagnostics or repeated tests are expected from players.

### Historical GTX 1060 workaround — v0.8.4 only

Thanks to [@realmalikov](https://github.com/realmalikov), who confirmed that this setting fixed the overblown reflections, indoor glare and pixelated phone screen on a **GTX 1060 6 GB** in [#78](https://github.com/cgz12345/vodka-legacy/issues/78#issuecomment-7666647988).

**NVIDIA Pascal only; confirmed on GTX 1060. Do NOT use this on AMD.** An RX 5700 crashed with device removal when using the same setting ([#73 test result](https://github.com/cgz12345/vodka-legacy/issues/73#issuecomment-7666544782)). Other NVIDIA models are not yet verified.

If you are still using v0.8.4 on a GTX 1060 and encounter these specific visual issues, close the game and launcher, open PowerShell in the extracted v0.8.4 folder, and run:

```powershell
$env:LARP_NO_LIVE_QUADS='35dff73759428365,43fc2af1f70920f1,59b1ba494f18c894,b37565055f2f7d3b,c10e7d95d8266d2a'
.\vodka-launcher.exe
```

This historical, temporary session-only workaround is not a recommendation for newer releases; keep the current release defaults. To undo it, close the game, launcher and PowerShell, then launch normally. AMD users should keep the original compatibility defaults.

## Using v0.8.10

Use the complete Windows package from the [release page](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.8.10). Keep default GPU compatibility flags and a backup of your working release. Switching versions or performing further tests is entirely optional.

## ❤️ Contributors wanted — PRs are welcome!

**Let's make older GPUs playable together!** I'm building this with AI and currently only have a Tesla V100 for testing. Anyone is welcome to send a PR, whether you write the code yourself or use AI. Every little improvement counts.

[**Find an issue to work on**](https://github.com/cgz12345/vodka-legacy/issues) · [**Fork this project**](https://github.com/cgz12345/vodka-legacy/fork) · [**Open a pull request**](https://github.com/cgz12345/vodka-legacy/compare) · [Build from source](#build-from-source)

### Can you help with AMD lighting?

I don't have an AMD card myself, so any help with the [RDNA1 lighting issue](https://github.com/cgz12345/vodka-legacy/issues/73) would be really appreciated! Feel free to try fixing it yourself or with your AI assistant and send a PR. Even a small fix or a useful idea helps.

The current Vodka 0.8.1 integration is developed on [`vodka-dev`](https://github.com/cgz12345/vodka-legacy/tree/vodka-dev). You can find the [investigation notes](https://github.com/cgz12345/vodka-legacy/blob/1703b3d6516ceacc793d3af623a09aa6e996d04f/docs/rdna1-lighting-followup.md) here. Players are not expected to run special experiments; existing reports are already valuable.

### Things we could use help with

| Area | Contributions we especially need |
| --- | --- |
| AMD & older NVIDIA GPUs | RX 5600/5700 XT and GTX 10-series compatibility, device hangs, crashes and long-session stability |
| Even older GPUs | Help bring support to AMD Polaris (RX 470/480/570/580/590), Vega (RX Vega 56/64 and Radeon VII), and other older GPUs where technically feasible. Hardware testing and compatibility patches are especially welcome. |
| Rendering correctness | RDNA1 lighting/shadows, rendering anomalies, reflections and missing geometry |
| Performance | CPU/GPU profiling, shader translation, memory management, stutter and 1% lows |
| Upscaling & frame generation | XeSS/FSR compatibility, ghosting and frame pacing |
| First-time contributors | Reproduction scripts, regression tests, build fixes and better documentation |

### Your first PR

1. Fork the repository and branch from [`vodka-dev`](https://github.com/cgz12345/vodka-legacy/tree/vodka-dev). Target that branch for new PRs.
2. Pick an open issue, investigate it, and make a focused change. For current Vodka Legacy 0.10.x, reconstruct the exact candidate and keep reproducible source patches in the wrapper, rather than committing the generated source tree.
3. Open a PR, link the issue, explain the suspected cause and what you changed. Include your GPU, driver, before/after results and what you have or have not tested.

**Small PRs are welcome!** You don't need to fix everything. Feel free to use Codex, Claude Code, Cursor or any other AI tool. Just tell us what you changed and whether you were able to test it. Thanks for helping!

For a starting point, see [AGENTS.md](AGENTS.md) and the [build instructions](#build-from-source). Submit source changes only, not game binaries, assets or compiled shader caches. Contributions will be reviewed, and accepted work will be credited to its authors.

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
| NVIDIA Pascal | GTX 10-series users have reported lighting artifacts and GPU hangs on earlier builds. [#18](https://github.com/cgz12345/vodka-legacy/issues/18) · [#48](https://github.com/cgz12345/vodka-legacy/issues/48) |
| AMD RDNA 1 | Some RX 5600/5700 XT users have entered and played the world; lighting/shadow loss and stability remain under investigation. [#73](https://github.com/cgz12345/vodka-legacy/issues/73) · [#91](https://github.com/cgz12345/vodka-legacy/issues/91) |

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

**Current 0.10.x development (Continued 1.1.3):** see [Developing Vodka Legacy 0.10.x](docs/DEVELOPING_CONTINUED_LEGACY.md). Reconstruct the exact cumulative candidate using the published 0.10.1 source archive and the ordered, digest-checked maintenance leaves. Edit the reconstructed source and submit a focused patch against the verified tree. Target new PRs to `vodka-continued-dev`.

**Historical v0.9.2-a replay:** use its exact [release source archive and ledger](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.9.2-a) and the [0.9.2 developer workflow](https://github.com/cgz12345/vodka-legacy/blob/vodka-dev/docs/DEVELOPING_VODKA_092.md). This is not the current 0.10.x development path.

The instructions below reproduce older published releases; they are not the current development workflow.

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

Use a new output directory. Build from `vodka-candidate` following the remaining workflow steps. Deploy the matching shader replacements and runtimes together; do not mix files from different releases. For new 0.10.x development, use [`vodka-continued-dev`](https://github.com/cgz12345/vodka-legacy/tree/vodka-continued-dev) and its current integration workflow rather than assuming the release tree stays current.

**Historical 0.7.1 reconstruction:** the [original workflow](.github/workflows/vodka-070-full.yml) and [migration notes](docs/vodka-070-backport.md) document the older path. In a clean checkout (Git with LF line endings, Python 3, PowerShell):

```powershell
git init vodka-base
git -C vodka-base config core.autocrlf false
git -C vodka-base fetch --no-tags https://github.com/skuza-oss/vodka.git 8c65543e1b02bdb7c3c84e28a6f285f5685c7121:refs/heads/replay-base ad61e45734ef790fe2de3f16e425eb566e48fc2d:refs/heads/vodka070 18918459d5c196a6a7704b281de2ac7b06334567:refs/heads/vodka-head 0585b4086b34ce767e0e2e16274ddab240ceba9a:refs/heads/vodka071
git -C vodka-base checkout --detach refs/heads/replay-base
python tools/prepare-vodka070-full.py --vodka vodka-base --out vodka-integration --ledger full071.json
python tools/verify-vodka071-source.py --source vodka-integration --ledger full071.json --expected-tree 99cdafbab43f93664d375afc47ec4962086c29c9
```

**NVIDIA profile selector (included in v0.8.8, [#18](https://github.com/cgz12345/vodka-legacy/issues/18)):** In Settings → Game → Paths & Driver Profile, NVIDIA users can select **1 GiB (default)** or **2 GiB**, then Apply NV Profile or launch Play. The selected value is saved and sent consistently through normal, elevated and PC Setup paths. The undocumented NVAPI DRS key `0x001ABC0F` requests `0x40000000` or `0x80000000` exactly, not a bitwise OR; persistent readback verifies the requested DRS setting, not physical VRAM allocation. A bare `vodka.exe nvprofile` defaults missing/512 MiB profiles to 1 GiB and preserves existing nonzero values otherwise; explicit admin commands are `vodka.exe nvprofile --shader-heap-mib 1024` and `vodka.exe nvprofile --shader-heap-mib 2048`. The standalone runtime also accepts `LARP_NV_SHADER_HEAP_MIB`; launcher selections take precedence over inherited environment overrides. Changing the request requires restarting the game. AMD/Wine driver profiles are unaffected. Native driver validation is pending.

**Development performance follow-up:** bounded early compaction scan retries, indexed sparse heap lookup, reduced temporary list allocations, and expanded opt-in per-phase CPU capture. See [performance follow-up and test instructions](docs/v086-performance-followup.md). This is historical development context; no verified in-game FPS gain is claimed.

For the historical reconstruction, the output directory must be new. Fetch the FidelityFX SDK and build from `vodka-integration` as in the original workflow. Preserve the generated shader replacement variants when deploying. The old `prepare-vodka-port.py` path is retained only as a staged fallback.

[Community contribution history](https://github.com/cgz12345/vodka-legacy/blob/daec7e03cd4b195de42c8365c831c629dd5b1583/docs/contributions.md) · [Third-party notices](THIRD-PARTY-NOTICES.md) · [Earlier tuning guide](https://github.com/cgz12345/vodka-legacy/blob/89c42a0f62caa8344e1198f1013e0280325234fe/README.md)

## License & Credits

GPL-3.0-or-later (matching upstream LARP / Darner).

### Notable community contributors

This list recognizes substantial code contributions, technical investigations, reproducible diagnostics and real-hardware testing. Inclusion does not imply that an open issue is fixed or that a contributor is an upstream maintainer.

- **[@itszzshotz](https://github.com/itszzshotz)**: GTX/Pascal compatibility patches, shader optimizer and hot-path ideas, same-GPU gameplay comparisons, and the FidelityFX frame-interpolation include-path fix ([PR #43](https://github.com/cgz12345/vodka-legacy/pull/43)) ([integration notes](docs/contributor-gtx-audit.md), [#25](https://github.com/cgz12345/vodka-legacy/issues/25)).
- **[@LRigsLana](https://github.com/LRigsLana)**: verified map topology and indoor ambient fixes ([#77](https://github.com/cgz12345/vodka-legacy/pull/77), [#74](https://github.com/cgz12345/vodka-legacy/pull/74)).
- **[@65tiankehan](https://github.com/65tiankehan)**: [GTX10xx community fork](https://github.com/65tiankehan/larp-gtx10xx), verified warm-manifest checkpoint, descriptor reservation measurements, compact-view layout inspiration, and bounded descriptor table demand diagnostics ([source audit](docs/v075-sync.md#community-contribution-follow-up)).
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
