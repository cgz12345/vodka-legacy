# LMB Legacy: independent development track

Status: source audit complete; implementation and native GPU validation pending. This is not a release. This branch must not alter main or vodka-dev.

## Source and reference pins

- LMB upstream: https://git.gtahub.st/larp-more-better/larp-more-better (GPL-3.0-or-later; upstream README, LICENSE, and CREDITS retained).
- Mirror: https://github.com/larp-more-better/larp-more-better
- v0.8.1 tag and both remote HEADs resolved to commit 82a3657af3d76bd4daaa305663344a59ff32d8b5 on 2026-12-24 UTC; tree 52cc80ae81eef6891def36861bb824ea835d0864. On 2026-12-25 UTC, both remotes rewrote that tag and HEAD to eb5ba05611369b495a6cdffde0dd7fe9fd794485, with byte-identical tree (parent/timezone metadata changed). Current reconstruction pins the latter commit; the original audit remains source-tree identical.
- Reference only: Vodka upstream v0.9.2, commit 330ec3044bb28214297d22537148ecd81efd78fd / tree f298391192a514a1f11ae6a69754fc774bd2d2e1.
- Reference only: Legacy dev wrapper ec2e4491713733f49666e5a6bfe9e5c22d251eca, reconstructed source tree 212ae65ba8a76632a19e78897ca7087b0a120441.
- No title data, proprietary game assets, game executables, or foreign shader caches in the branch.

## Why a separate port, not a fork of the existing overlay

Both upstream trees have 1,504 tracked blob paths. Only 410 path/blob pairs match; 289 shared paths differ and 805 paths on each side have no counterpart. The current Legacy overlay changes 426 paths versus Vodka 0.9.2: 115 exist but differ on LMB, 109 are missing on LMB, 201 are new relative to both baselines, and only one existing changed path has identical baseline bytes. These are path/blob counts, not estimates of effort or semantic compatibility. In particular LMB keeps a native Rust launcher in launcher/apps/larp-launcher and launcher/crates, not Vodka's Tauri frontend; the LMB configuration is lmb.toml.

Verified LMB entrypoints: host.rs checks real MeshShaderTier and shader model 6.6; draw.rs, list.rs, indirect.rs, pipeline/host.rs and shader emit/by_hash/code.rs contain mesh-specific paths. LMB has neither the Legacy GPU mesh_emu module nor the shader emit/mesh_emu module. Its shader cache has its own translator-key and cache-record validation. Existing LMB raw reflections and frame generation are upstream features to preserve, not overwrite.

## Implementation order and gates

1. Baseline: reconstruct the exact LMB source in a clean directory, establish Windows x64 toolchain/build and native launcher tests; record clean baseline results, dependencies, license and credits. Never run Vodka publishing workflows for this line.
2. Shader translation and capability policy: port the smallest coherent NoMesh IR/emit set (mesh, amplification, vertex pulling, no-barycentric and optional no-RT paths); keep capability checks truthful, retain native mesh for supported hardware, and include all translation options in LMB's own cache identity. Test fixed shader fixtures, root signatures/bindings, DXC/dxv output, invalid inputs, and cache segregation.
3. Runtime: port compute-to-raster Mesh emulation, direct/indirect execution, coverage/chunking and safe overflow fallback as one semantic unit; adapt host GPU resource ownership, legacy barriers, cross-queue fence and lifetime semantics to LMB rather than replacing host.rs/draw.rs wholesale. Verify WARP, ring-buffer/capacity, indirect argument and cancellation tests; no native mesh requirement on the NoMesh route.
4. Compatibility: support Wave32/Wave64, legacy D3D12 barriers, resource/descriptor limits, memory budget and pipeline creation failure behavior; check AMD RDNA1/Polaris, NVIDIA Pascal/Volta and Intel. Re-evaluate the known reports from Vodka Legacy (#227/#228/#254/#266/#276/#296/#303/#307/#308/#309/#310) against the new code, not copy their diagnoses. Keep speculative experiments off by default.
5. User experience: preserve LMB native launcher, F10 settings, profiles, localization, upstream improvements including texture streaming and controller behavior; integrate NoMesh/no-RT detection and startup diagnostics with existing config. Prevent cross-branch mixing of caches, runtime, shader replacement packs and updater channels. Test fresh installs in a separate folder; no overwrite of either user's saves or Vodka installation.
6. Regressions and performance: compile the whole workspace and launcher; run native Windows tests with scoped WARP where appropriate, shader validator and runtime/launcher contract tests. Record all failures and ignored cases; compare staged port against the unchanged LMB baseline on a supported device, then compare V100 and older GPUs against stable Vodka Legacy 0.8.11 and the 0.9.2 candidate. Use identical resolution/route/quality, no FG baseline, warmed caches, three alternating runs, FPS/1% low/P95/P99, GPU wait and VRAM. Check dense traffic, flicker, dark ground, reflections, water, phone and long play stability.
7. Distribution: only a distinct, explicitly experimental Actions artifact until source/build/package identities agree and actual GPU tests have been reviewed. Main and stable release tags remain unchanged. Formal releases require user go-ahead, not a passing CI alone.

## Reproducible audit

From the Legacy wrapper branch, reconstruct its verified reference with tools/prepare-vodka092.py. Use independent local upstream checkouts matching the pins above, then run:

    python3 tools/audit-lmb-port.py --lmb /path/to/lmb --vodka /path/to/vodka092 --legacy /path/to/legacy092 --out lmb-audit.json

The audit enumerates committed blob modes and hashes only; it does not modify any checkout. All changed paths require semantic review, even when their starting bytes match. Do not apply the Vodka overlay to LMB as a whole.

## Acceptance criteria for initial port

Native mesh and NoMesh both compile and retain their own cache identities. NoMesh successfully starts and renders with native Mesh Shader disabled, with no skipped draws or fake hardware capability. All applicable native tests pass. A separate portable candidate is available for real GPU testing; no FPS or stability claims until hardware results exist.
