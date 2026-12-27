# Vodka Legacy LowSpec V2

**Windows x64 · Experimental 1 · December 27, 2026**

> [!WARNING]
> **Known issue in Experimental 1.** The game scene failed to render on the GTX 1050 Ti 4 GB, blocking gameplay on the tested system. [See the NoMesh test results](#known-rendering-issue-on-the-gtx-1050-ti).

[**Download the Windows x64 ZIP (22.8 MiB)**](https://github.com/jpfalves/vodka-legacy-lowspec/releases/download/v2.0.0-experimental.1/lowspec-090-nomesh-integration-source-only-win64.zip) · [Pre-release v2.0.0-experimental.1](https://github.com/jpfalves/vodka-legacy-lowspec/releases/tag/v2.0.0-experimental.1) · [SHA-256](https://github.com/jpfalves/vodka-legacy-lowspec/releases/download/v2.0.0-experimental.1/SHA256SUMS.txt) · [Build details](https://github.com/jpfalves/vodka-legacy-lowspec/releases/download/v2.0.0-experimental.1/integration.json)

LowSpec V2 targets GPUs with limited VRAM and no native mesh shader support, starting with the GeForce GTX 1050 Ti 4 GB. This build pairs the Vodka 0.9.0 runtime and launcher with selected compatibility changes from [Vodka Legacy v0.9.2-a](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.9.2-a).

## Download and run

1. Download [`lowspec-090-nomesh-integration-source-only-win64.zip`](https://github.com/jpfalves/vodka-legacy-lowspec/releases/download/v2.0.0-experimental.1/lowspec-090-nomesh-integration-source-only-win64.zip). The `source-only` label refers to the shader cache mode. Both Windows executables are included.
2. Extract the ZIP once into a new writable folder. Keep your previous build and saves. Use the runtime, launcher and shaders from this package together.
3. Open `vodka-launcher.exe` from the new folder. For a baseline run, leave `LARP_LOWSPEC_4G` unset.

Already downloaded [the original Actions build](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/52079323654)? The portable ZIP is identical. You can keep using your existing copy.

<details>
<summary>Verify the portable ZIP in PowerShell</summary>

Open PowerShell in the download folder and run the following command before extracting the ZIP.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath '.\lowspec-090-nomesh-integration-source-only-win64.zip'
```

The expected SHA-256 is `bc02f268a958159a4e8d1960f3270cd5601cb0130a334343f267470de8d09212`. You can also compare the result with [`SHA256SUMS.txt`](https://github.com/jpfalves/vodka-legacy-lowspec/releases/download/v2.0.0-experimental.1/SHA256SUMS.txt).

</details>

## What changed

- **Optional VRAM management.** On GPUs with 3–4 GiB of dedicated memory, `LARP_LOWSPEC_4G=1` lowers the effective budget immediately when available memory drops. It restores up to 64 MiB per second as memory becomes available. The DXGI budget, lower user limits and frame generation reserve still apply.
- **NoMesh integration.** The build includes shader translation components for compute and vertex stages, tracks GPU resource states across batches and synchronizes readback buffers with queue completion. The full path from compute dispatch to rendered geometry still needs work.
- **Windows packaging.** The workflow checks that the launcher and runtime share a build ID and that a clean rebuild reproduces the shader files byte for byte.

## Verification

[Integration notes](docs/lowspec-v2-integration.md#verified-windows-x64-integration-package) · [Windows build 6f5334e](https://github.com/jpfalves/vodka-legacy-lowspec/commit/6f5334e0cea9c71189e07019d9aa37bf48448dbf) · Build ID `97700a2e91e1-20261227081933`

| Automated check | Result |
| --- | --- |
| Windows x64 package | `vodka.exe` and `vodka-launcher.exe` passed architecture and build ID checks |
| Regression tests | 13 GPU tests, 2 shader tests and 398 launcher tests passed |
| Shader files | All 183 files matched byte for byte, including 97 DXIL outputs |
| Shader cache | The runtime accepted the developer cache key and rejected the standard manifest key |

### Known rendering issue on the GTX 1050 Ti

Test system · Windows 11 · Intel Core i7-7700HQ · GeForce GTX 1050 Ti 4 GB · 24 GB RAM

**Scene rendering.** The FPS counter approached **10–15 FPS** while the screen showed no game geometry or scenery. With no visible scene, this reading cannot be used as a gameplay benchmark.

**Mesh shader emulation.** We suspect a fault in the NoMesh module. Its component tests passed, but we still need to trace the full rendering path to confirm the cause.

**Shader compilation.** The tester observed **roughly 10% lower CPU utilization** than in earlier runs. This is a single observation. To measure efficiency, we still need to compare compilation times with the same shader count and cache state. The effect on gameplay FPS is unknown.

### Remaining tests

- Check where geometry stops reaching the screen in the NoMesh path on Pascal. Verify that characters, scenery and textures appear correctly.
- Once the scene renders, compare dedicated and shared GPU memory, frame times and FPS in the same scene with the VRAM setting off and on.
- Check for `Device Removed` during extended sessions and test FSR and frame generation separately.

## Earlier Vodka Legacy releases

<details>
<summary>Show the upstream v0.8.10 README and older release notes</summary>

The downloads, settings and test results below apply to earlier upstream builds. For LowSpec V2, use the [experimental package above](#download-and-run).

Vodka Legacy is an independent compatibility fork of [Vodka](https://github.com/skuza-oss/vodka) and LARP. Legacy v0.8.10 uses upstream Vodka 0.8.1.

[**v0.8.10 (Windows x64)**](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.8.10) · [Direct ZIP download](https://github.com/cgz12345/vodka-legacy/releases/download/v0.8.10/vodka-nomesh-v0.8.10-win64.zip) · [v0.8.9 rollback](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.8.9) · [v0.8.5 rollback](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.8.5)

Vodka Legacy translates mesh shader work into compute and raster passes for Direct3D 12 GPUs without native mesh shaders. It also includes compatibility paths for missing barycentrics and ray tracing.

| Choose | When to use it | Executable |
| --- | --- | --- |
| **Vodka Legacy v0.8.10** | Vodka 0.8.1 with wide mesh dispatch, stable ambient lighting and Vega fixes | `vodka.exe` |
| [Earlier LARP-based NoMesh v0.7.0](https://github.com/cgz12345/vodka-legacy/tree/daec7e03cd4b195de42c8365c831c629dd5b1583) | Use the earlier LARP-based NoMesh release if it runs better on your system or you need a comparison. | `larp.exe` |

> **Our earlier LARP-based v0.7.1 release was withdrawn** after reports of crashes and rendering regressions. I released it without enough gameplay testing, and I’m sorry for the time you spent troubleshooting. Please keep your saves and shader cache when changing versions.

## Development branches

- [`vodka-patch`](https://github.com/cgz12345/vodka-legacy/tree/vodka-patch) — public/default branch for release documentation and the historical replay path.
- [`vodka-dev`](https://github.com/cgz12345/vodka-legacy/tree/vodka-dev) — **the active Vodka development branch**, currently reconstructing pinned upstream Vodka 0.9.2 plus Legacy patches. Target new Vodka development PRs here; see the [current developer workflow](docs/DEVELOPING_VODKA_092.md). This candidate is not a stable release.
- [`lmb-dev`](https://github.com/cgz12345/vodka-legacy/tree/lmb-dev) — separate experimental LMB port, not a replacement source tree for Vodka contributions.
- [`larp-patch`](https://github.com/cgz12345/vodka-legacy/tree/larp-patch) — preserved final LARP-based source, separate from ongoing Vodka work.

[Archived branches and exact commit history](https://github.com/cgz12345/vodka-legacy/blob/vodka-dev/docs/branch-archive-20261216.md). Use release tags for reproducible builds.

## Vodka Legacy v0.8.10 for Windows x64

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

This historical, temporary session-only workaround is not a recommendation for v0.8.10; keep the current release defaults. To undo it, close the game, launcher and PowerShell, then launch normally. AMD users should keep the original compatibility defaults.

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
2. Pick an open issue, investigate it, and make a focused change. For Vodka, keep the reproducible changes in `tools/vodka070_merge/`, `vodka-port/` and the integration tooling rather than committing the generated source tree.
3. Open a PR, link the issue, explain the suspected cause and what you changed. Include your GPU, driver, before/after results and what you have or have not tested.

**Small PRs are welcome!** You don't need to fix everything. Feel free to use Codex, Claude Code, Cursor or any other AI tool. Just tell us what you changed and whether you were able to test it. Thanks for helping!

For a starting point, see [AGENTS.md](AGENTS.md) and the [build instructions](#build-from-source). Submit source changes only, not game binaries, assets or compiled shader caches. Contributions will be reviewed, and accepted work will be credited to its authors.

## First launch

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

**Working on the current Vodka development branch?** Start with [Developing Vodka Legacy 0.9.2](docs/DEVELOPING_VODKA_092.md). It explains the three checkouts, how to generate and edit the exact Legacy candidate, how to build/test it, and how to export a verified source patch and manifest for a PR. Do not edit the historical `larp/` tree for new 0.9.2 runtime changes.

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

Use a new output directory. Build from `vodka-candidate` following the remaining workflow steps. Deploy the matching shader replacements and runtimes together; do not mix files from different releases. For new development, use [`vodka-dev`](https://github.com/cgz12345/vodka-legacy/tree/vodka-dev) and its current integration workflow rather than assuming the release tree stays current.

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

</details>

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
