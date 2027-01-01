# Developing Vodka Legacy 0.10.x (Continued 1.1.3)

For **new 0.10.x changes**, branch from `vodka-continued-dev`. The wrapper repository is not the generated runtime source tree. `vodka-dev` is the previous 0.9.2 line and its old replay instructions remain valid only for that line. `vodka-patch` is the public/default release-documentation branch; please target development PRs to `vodka-continued-dev`.

## Reconstruct and edit the current source

Use Git and Python 3.10+. Start with a clean wrapper checkout, with CRLF conversion disabled so the patch bytes match the CI digests:

```powershell
git -c core.autocrlf=false clone --branch vodka-continued-dev https://github.com/cgz12345/vodka-legacy.git legacy-wrapper
cd legacy-wrapper
git config core.autocrlf false
git rev-parse HEAD
```

Record the wrapper commit and use it for the entire experiment. Obtain **vodka-legacy-v0.10.1-source.zip** from the [v0.10.1 release](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.10.1), not the automatically generated GitHub source ZIP or a game archive. Save it beside the wrapper. For an offline Git server, transfer only the checked-out wrapper and this source archive.

```powershell
python tools/reconstruct-continued-maintenance.py . ../vodka-legacy-v0.10.1-source.zip ../legacy-candidate
cd ../legacy-candidate
git status --short
git rev-parse 'HEAD^{tree}'
git branch replay-base
git switch -c my-feature
```

The output directory must not already exist. The helper checks the archive SHA-256, exact base tree and every ordered patch SHA-256/tree from [the cumulative Windows CI workflow](../.github/workflows/post-0101-maintenance.yml). It does not download or execute external code. Stop if any digest or tree check fails. Do not apply patches from a different branch or use the old 0.9.2 prepare tool here. The resulting source tree should be clean. On the thirty-three-leaf baseline verified by [run 52973886686](https://github.com/cgz12345/vodka-legacy/actions/runs/52973886686) the final tree is `23aad1d963bacc478c11e927a6e00e3dd2f655b8`; the live workflow may contain newer unverified leaves. Use the [maintenance candidate status](maintenance-candidate-status.md) to distinguish a verified baseline from an active build and record the exact wrapper commit. Generated commit IDs may differ locally due to commit metadata, whereas the Git tree must match.

**Independent reconstruction check (2027-01-01 UTC):** a fresh Linux checkout at wrapper `a33d4878c5201a32bedb524325c29bb89a66e6d5`, Python 3.12.16 and Git 2.56.1, successfully replayed all 33 ordered patches from the verified 0.10.1 archive into the exact tree `23aad1d963bacc478c11e927a6e00e3dd2f655b8`, with a clean working tree. It rejected both an altered archive and a one-byte-changed input patch before creating the candidate directory. This verifies the source-replay procedure on Linux as well as the Windows CI replay; it is not a Linux runtime build, a gameplay test, or the separate conservative qualification tree.

Edit **legacy-candidate** directly (for example `apps/larp`, `crates/larp-gpu`, `launcher`). Do not commit the complete candidate to the wrapper. Experimental guest CPU work may use a separate feature/branch, with native CPU fast paths unchanged; the ordinary replay above intentionally excludes the separate AVX1 experiment.

## Build and test

The exact Windows toolchain, pinned FFX dependency, DXC, launcher and package steps are documented in [post-0101-maintenance.yml](../.github/workflows/post-0101-maintenance.yml). Install the source's Rust toolchain, Visual Studio C++ build tools/Windows SDK, Node 24 and pnpm 11.21.0. In the candidate, use its audited `scripts/fetch-ffx.ps1` for the required SDK or the pinned FFX stock archive identified by CI. The full portable build also uses the pinned VIrage bundle identified by CI, verified by the package script. Keep inputs unchanged, inspect scripts rather than downloading arbitrary DLLs, and do not use a release package from another build.

```powershell
# Inside legacy-candidate, with the prerequisites installed:
cargo check --locked -p larp
cargo test --locked -p larp-overlay
# Run the exact affected crate/module tests with --exact and verify nonzero test count.
# For a full Windows portable build from a clean committed candidate:
.\scripts\build-release.ps1 -SkipInstaller -VirageBundleDir <verified-virage-bundle-directory>
```

Refer to CI for the precise per-feature tests/FFX preparation and the five-profile shader manifest verification. Use a separate test installation and save backups. Do not claim old-CPU or GPU/game compatibility from a build or synthetic tests alone.

## Analyze existing player reports

Use the [read-only launcher-log triage helper](launcher-log-triage.md) to separate launches, actual FG backend receipts, native FPS, memory and fault evidence before asking for additional tests. It is not a substitute for a controlled A/B capture.

## Export a focused contribution

After editing and testing, commit source changes in the candidate. From there:

```powershell
git diff --check replay-base HEAD
git diff --binary --full-index --output=../legacy-wrapper/my-feature.patch replay-base HEAD
git rev-parse 'replay-base^{tree}'
git rev-parse 'HEAD^{tree}'
Get-FileHash ../legacy-wrapper/my-feature.patch -Algorithm SHA256
```

Replay the patch in a second clean reconstructed tree before submitting. Submit a focused source-only patch (and any relevant attribution, expected base tree, resulting tree, SHA-256, tests, exact runtime/build and hardware details). Explain assumptions and untested paths. Do not commit game binaries, assets, generated shader caches, logs with personal paths, or compiled dependencies. For acceptance the maintainer will add the verified leaf to the cumulative workflow, rebuild and test it against the current base; a patch from an older candidate may require a rebase first.

## Release status

The current public release is [0.10.2](https://github.com/cgz12345/vodka-legacy/releases/tag/v0.10.2). The ordered maintenance replay in this guide still requires the exact published 0.10.1 source archive as its pinned input, not the 0.10.2 archive. The 0.10.2 conservative release and the cumulative development replay are different trees. This guide does not imply that development builds or experimental CPU compatibility paths are playable.
