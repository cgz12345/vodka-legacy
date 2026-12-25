# Developing Vodka Legacy 0.9.2

The active Vodka development branch is [`vodka-dev`](https://github.com/cgz12345/vodka-legacy/tree/vodka-dev). It is an integration repository, not the complete current Vodka source tree. The historical `larp/` tree is an input/reference for reconstruction, **not** where new Vodka 0.9.2 runtime changes should be made.

The current development build is a candidate, not a stable player release. If you only want to play, use the [releases page](https://github.com/cgz12345/vodka-legacy/releases).

## 1. Prepare the exact source

You need Git and Python 3. Use a new directory for the three separate checkouts:

| Directory | Purpose |
| --- | --- |
| `vodka-legacy-dev` | This repository (your fork if submitting a PR). The versioned patch manifest and integration tools live here. |
| `vodka-base` | Pinned upstream source and Git object store. Do not develop directly here. Both 0.9.2 and 0.8.1 tags are required by the replay. |
| `vodka-candidate` | Generated, complete Legacy **source worktree**. Make and test runtime/launcher/shader changes here. |

Commands below work in PowerShell. On Bash use the same Git/Python commands (use `python3` if that is your Python executable). Replace the first clone URL with your own fork if desired.

```powershell
git -c core.autocrlf=false -c core.longpaths=true clone --branch vodka-dev https://github.com/cgz12345/vodka-legacy.git vodka-legacy-dev
git -C vodka-legacy-dev config core.autocrlf false
git -C vodka-legacy-dev config core.longpaths true

git -c core.autocrlf=false -c core.longpaths=true clone --depth 1 --branch v0.9.2 https://git.gtahub.st/github/git.vodka.build--skuza--vodka.git vodka-base
git -C vodka-base config core.autocrlf false
git -C vodka-base config core.longpaths true
git -C vodka-base fetch --depth 1 origin tag v0.8.1

cd vodka-legacy-dev
git rev-parse HEAD
python tools/prepare-vodka092.py --vodka ../vodka-base --out ../vodka-candidate --ledger ../candidate092.json
```

The prepare script checks the upstream commit/tree, compressed overlay bytes, every follow-up patch's SHA256 and the source tree after each patch. It also reconstructs the pinned 0.8.1 shader inputs needed for the 0.9.2 delta. The final result is a clean detached, deterministic synthetic commit. The output directory must not already exist.

Record the wrapper's Git commit from `git rev-parse HEAD` and keep `candidate092.json` (it contains `upstream_commit`, `source_commit` and `source_tree`). These identify exactly what your changes are based on. The pinned source manifest is [here](../tools/vodka092_candidate/manifest.json); the exact Windows workflow is [here](../.github/workflows/vodka-092-dev.yml).

## 2. Work on the generated candidate

Create a local feature branch **inside the generated candidate worktree**. This is deliberately not a new branch of the wrapper repository; the worktree shares Git objects with `vodka-base`.

```powershell
git -C ../vodka-candidate status --short
git -C ../vodka-candidate rev-parse HEAD
git -C ../vodka-candidate rev-parse "HEAD^{tree}"
git -C ../vodka-candidate switch -c contribution/my-feature
```

The first status should be clean; the two hashes should match `source_commit` and `source_tree` in your ledger. Open `vodka-candidate` in your editor. Edit runtime, shader, launcher, or tests there, then use normal Git to inspect and commit changes:

```powershell
git -C ../vodka-candidate status --short
git -C ../vodka-candidate diff
git -C ../vodka-candidate add path/to/changed-source.rs path/to/test.rs
git -C ../vodka-candidate commit -m "Describe the fix and add regression coverage"
```

Use the actual paths you changed. Keep game files, extracted assets, secrets, pipeline caches, build binaries, logs containing user data and the generated candidate itself out of the wrapper PR. Do not push the feature branch to upstream Vodka. You can make multiple local commits; the exporter uses their combined diff against the exact prepared baseline.

## 3. Build and test the same source

For a Windows build use Visual Studio C++ Build Tools and the Windows SDK, Rust with the toolchain pinned by the generated `rust-toolchain.toml`, PowerShell, Node 24, pnpm 11.21.0, and the prerequisites described in the CI workflow. From inside `vodka-candidate`:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/fetch-ffx.ps1
cargo check --locked -p larp -p larp-gpu -p larp-hle -p larp-game --tests
cargo check --locked -p larp -p larp-gpu -p larp-hle -p larp-game --tests --features larp/diagnostics,larp/replay
./scripts/check.ps1 -Scope Runtime -GpuBatches
./scripts/check.ps1 -Scope Launcher
./scripts/build-release.ps1 -SkipInstaller -CpuBaseline x86-64 -DeveloperSourceKeysOnly
```

Run the tests relevant to your change as well. The Windows build must use its matching launcher, executable, shader replacements and cache identity from the same generated tree. Commit the intended changes before packaging; the package script requires a clean source checkout. CI/build/WARP checks are useful, but do not claim to have tested real GPU or older CPU hardware unless you actually did.

For a CPU compatibility change such as [#261](https://github.com/cgz12345/vodka-legacy/issues/261), keep native supported instruction paths intact, document the fallback and real feature checks, and add differential instruction/edge-case tests (including relevant register and flag semantics). A successful x86-64 baseline build alone does not prove that every runtime AVX2/BMI2 instruction is translated correctly on an AVX1-only processor. If you do not have that hardware, label the result as unverified on it.

## 4. Export the patch or open a PR

From **the wrapper checkout** (`vodka-legacy-dev`), with the candidate's intended changes committed and clean, use the exporter. For a patch to share without modifying the wrapper:

```powershell
python tools/export-vodka092-patch.py --candidate ../vodka-candidate --ledger ../candidate092.json --name my-feature.patch --output ../my-feature.patch
```

The helper exports a full-index binary-safe Git diff against the prepared source commit, replays it in an isolated Git index and compares the result with your candidate's actual tree. It refuses dirty worktrees, a foreign baseline, and existing output files. Share the resulting patch plus your SHA256/base/source-tree receipt and a short test summary.

For a PR using the checked-in patch manifest, first create a branch in your wrapper fork and confirm its base is the development revision used to prepare your source:

```powershell
git switch -c my-feature-patch
python tools/export-vodka092-patch.py --candidate ../vodka-candidate --ledger ../candidate092.json --name my-feature.patch --write-wrapper
git diff -- tools/vodka092_candidate/manifest.json
git status --short
git add tools/vodka092_candidate/my-feature.patch tools/vodka092_candidate/manifest.json
git commit -m "Add my-feature Legacy compatibility patch"
```

The helper adds exactly one patch and one manifest entry containing its SHA256 and resultant source tree. It will refuse the manifest update if the wrapper's source baseline or patch sequence has changed. Review what is staged. Independently replay the updated wrapper into a **new** candidate directory to verify the complete sequence:

```powershell
python tools/prepare-vodka092.py --vodka ../vodka-base --out ../vodka-candidate-verify --ledger ../candidate092-verify.json
git -C ../vodka-candidate-verify rev-parse "HEAD^{tree}"
git -C ../vodka-candidate rev-parse "HEAD^{tree}"
```

The two tree hashes must be identical. Push only the wrapper branch to your fork and open a PR against **cgz12345/vodka-legacy:`vodka-dev`**. Add the original prepared source identity, a description of the change, test results and whether real hardware testing was done. A source patch with that receipt in an issue is also welcome; a maintainer can replay and review it without asking you to regenerate unrelated code. Please keep credit for your own and other contributors' work.

## 5. When the development branch moves

Do **not** diff against bare upstream or against the historical `larp/` tree to create a Legacy patch. Keep your original ledger and export the standalone patch first. If `vodka-dev` advanced while you were working, prepare a fresh candidate and ledger from the new wrapper revision in a different directory, then apply your patch there with `git apply --check` and `git apply` (resolve any conflicts, review the changes, commit, and rerun your tests). Export a new patch against that new ledger. Alternatively, share the original verified patch and identity so maintainers can port it.

Vodka 0.9.2 and the separate experimental [`lmb-dev`](https://github.com/cgz12345/vodka-legacy/tree/lmb-dev) branch are distinct porting efforts. We do not assume that a patch for one applies to the other; keep the 0.9.2 contribution project-agnostic where practical and review any later port separately. Upstream maintenance changes do not invalidate the exact pinned source and receipt.

If upstream mirrors are temporarily unavailable, do not silently substitute a different snapshot. Report the failing fetch; a verified existing checkout containing both pinned commits can be reused.
