# LowSpec V2 integration branch — stage 1

The final target remains Vodka 0.9.0 with the latest Legacy 0.9.2-a compatibility backport, LowSpec optimizations and the original matched launcher, F9/F10, FSR and frame generation. This branch is not a release.

- Source: authorized, read-only `jpfalves/vodka-source` at `e71f45ab581e2a6e4562e3dd4413ee72a29add5b`.
- Public Legacy reference: v0.9.2-a source archive at release commit `999b5fc01317b5707a6a39b80f1923bd3f9de746`, pinned SHA-256 `e89ff4acd5aa9f2ef1ec01fa97a94baba40411dbb10c20211395bb3898006fc4`. Compare archive paths to the existing 0.8.11 / 0.9.0 merge stages; no automatic resolution.
- First actual source integration: optional `LARP_LOWSPEC_4G=1` budget governor on a clean pinned 0.9.0 checkout. Only 3–4 GiB dedicated adapters are affected; raw DXGI budget and explicit lower user cap remain ceilings. Lower immediately, recover by at most 64 MiB per second. The existing minimum 160 MiB margin and extra FG reserve remain intact, so the nominal target at a full 4 GiB budget is at most 3891 MiB before FG reserve. No live resources are released by this governor and no renderer geometry is skipped. No claim of increased FPS.
- Run portable governor tests and Windows typecheck independently of mesh conflicts. The Windows check does not build a ZIP or prove gameplay.
- No private-source archive or binary is uploaded in this evidence workflow; only status and identity metadata.

Next: consciously resolve each GPU/shader/launcher conflict against the release reference, bring over applicable 0.9.2-a correction dependencies, rebase the governor into the resolved cardmem implementation, then compile and validate a matching Windows package. 15 FPS and Full HD upscaled/2x FG remain experimental hardware-test goals.

## Verified scoped runtime integration — 2026-12-26

- [CI 51944157698](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/51944157698): embedded budget governor, 3 Windows tests passed.
- [CI 51950989757](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/51950989757): public Legacy `root-cbv-bounded-tail.patch` adapted to the native 0.9.0 caller while preserving its null-view fallback. Windows typecheck, 3 budget regressions and 1 root-CBV regression passed. Resulting draw blob `9ea897b156bdbcd8d4072eef23936eca5b6baecd`. The mesh-specific caller remains pending.
- [CI 51957627347](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/51957627347): native root-SRV bounded upload padding retained the shader-address bias and zeroed the tail; both native padding and half-open upload-block regressions passed on Windows, together with all prior scoped checks. Resulting draw blob `8524d02790c7ea72fcec386362a5acdeade307d3`. Promoted constant SRV and WARP fixtures were not included.
- [CI 51964429236](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/51964429236): promoted root missing-zero/cache recovery regression and the preceding scoped checks passed. Promoted short-SRV implementation is adapted; the WARP fixture remains pending. No executable or gameplay claim.

## NoMesh priority — shader ABI integration

- [CI 51969444696](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/51969444696) staged the two verified final public mesh modules, but the Windows compiler stopped at seven shader errors: `bary_gs`, `on_wine`, the two emulated barycentric semantics, and `Shader::emu_srv_handle`.
- Next scoped change adds the public shader resource binding-space ABI (u0/u1/t0/t1/b0 and matching DXIL metadata), exact semantic names, public Wine detection, and the final hash-verified public barycentric GS module. This does not yet wire GPU/runtime callers or pixel lowering. Shader typecheck, the mesh group-layout regression, then GPU module typecheck are separate gates. No fallback geometry is removed and no package is produced by this dependency workflow.


## NoMesh priority — GPU recording and resource-tracking dependencies

- [CI 51971836471](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/51971836471), commit `d8af1a5dddc2f032aa996e4f7ca27cba58d71c4a`: the shader library typecheck passed with zero compiler errors. The shader unit-test target did **not** compile (31 errors: missing mesh translation scopes and module finalization); GPU library typecheck separately found 24 errors, including missing `record`, `hwm`, `benchmark`, `MeshEmu`, host wave bounds, first-bind tracking, batch resource-state tracking, tracing and immediate UAV allocation. This is not a successful NoMesh build.
- Next narrow integration stages the real public recording and HWM modules and benchmark dependency from the same SHA-256-pinned final Legacy archive, with exact parent-declaration checks, and exposes the existing public `MeshEmu` shader ABI type. No replacement stubs, bypassed geometry, or synthetic wave capabilities. This also extends the Windows probe to test the public recording/coverage boundary and binding-replay regressions if the GPU library typecheck succeeds.
- Local validation: workflow YAML and embedded Python parse; synthetic flat/directory archive fixtures exercise module staging, exact export and duplicate rejection. These are staging-script checks only, not runtime or shader regressions.
- Remaining: real mesh lowering scopes plus their consumers (compute/index/vertex, shader finalization, fallback geometry), GPU host binding/resource transitions/fences and bounded memory allocation, caller and launcher integration; only then run the full package gates. CI still has to validate the new stage. Physical GTX 1050 Ti testing is pending.


## NoMesh priority — physical wave selection

- [CI 51979023699](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/51979023699), commit `70498b01165c8c476ca50f9e53ff74b0bb8f9e3a`: all five pinned public modules staged and the shader library typecheck passed. The separate shader test target still has 31 missing-translation/finalization errors. GPU typecheck reduced from 24 to 14 errors: the recording/HWM/benchmark modules and `MeshEmu` export resolved the missing-module/type errors; two benchmark dependencies remain. No executable package.
- Next concrete fix records the queried physical D3D12 wave bounds as a coherent pair; `host_wave64_only` uses the verified Legacy predicate (both bounds must be 64), never the user-selected translation override. Unknown, 32-only (Pascal), and variable 32–64 bounds do not activate a wave64-only path. Restores the Legacy noninitializing host getter for the benchmark module without creating another GPU device. Keeps the native max-wave API unchanged.
- Local YAML/Python parsing, synthetic staging fixture, duplicate rejection and public predicate/getter digest verification passed. Rust is not installed in this local environment. The Windows probe runs two standalone Rust hardware-choice regressions before attempting the full shader and GPU checks; the latter remain required, including real lowering, binding/resource states, allocation and fence/caller integration. No hardware FPS or geometry-parity claim and no packaging in this probe.


### Physical-wave stage — Windows checkout correction

- [CI 51986194338](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/51986194338), commit `45e6844ab19a28fc0bc7485be23d996305a9b9c3`: the pinned shader ABI stage succeeded, but the physical-wave staging script exited 1 before compiling or running its standalone tests. The receipt did not record the exact failure location, so the cause is not yet confirmed.
- The concrete staging defect is that the new script required raw LF bytes, unlike the already working shader ABI script. Windows can check out CRLF. Now normalize CRLF only when normalization recovers exactly the pinned native Git blob; normalize the new wrapper Rust module before comparing the verified public predicate. Keep all upstream and native hash checks. The workflow records only a fixed whitelist of stage failure identifiers, never private diagnostics.
- Local synthetic regression: all four combinations of LF/CRLF host and emitter fixtures produce identical resulting blob hashes; modified input and duplicate application are rejected; YAML/Python syntax pass. Windows Rust and cargo checks are still pending. No runtime behavior or package gate is relaxed.


## NoMesh priority — actual translation scopes and layout state

- [CI 51993207868](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/51993207868), commit `a727bac935433b5a1ec9d73764d6af98a5064253`: physical-wave staging succeeded and **both** standalone Rust regressions passed on Windows. Shader library typecheck passed again. GPU errors dropped from 14 to 12 (physical wave predicate and noninitializing host getter resolved); the shader unit-test target still has 31 missing-scope/finalization errors. No executable produced.
- Next stage adapts the exact, SHA-256-verified public lowerer hunk that defines the real compute/index/vertex translation scopes, masked/fused/depth packing, RAII scope restoration, vertex/primitive layout and output-buffer state. It includes the public `depth_packed_offsets` implementation, not placeholder functions. The native lowerer is pinned to the successful ABI-stage blob; no runtime mode is activated while its export lowering/callers remain pending.
- Local staging regression: verified public hunk digest, identical post-stage output for LF/CRLF, rejection of modified or duplicate input, and YAML/Python parsing. Added a real lowerer regression exercising nested scope restoration across an unwind plus normal return. The Windows probe first checks the shader library, then the existing layout regression and, if compiled, the scope regression. Actual emit/finalization, stage conversion, buffer state/fence integration, launcher and physical tests remain pending.


## NoMesh priority — compute/index/vertex lowering core

- [CI 52000584834](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/52000584834), commit `0596e06b7bf45fcfc95abd4af0656e5332fac39f`: scope integration and shader-library typecheck passed. Windows physical-wave regressions still pass (2). The shader unit-test target reduced from 31 to 12 errors: all previously missing scope functions are now recognized, but ten references to the lowering result's `mesh_emu` field and two calls to `finish_module` still fail. GPU has the same 12 known missing dependency/method errors. No executable.
- Next stage stages 18 individually SHA-256-pinned public lowerer hunks: actual compute arena initialization, group-ID mapping, index/vertex/primitive output generation and packed writes, VS unpack, prologue, guarded output handling, and the associated input/export dispatch. Adds the emulated state fields and exposes the public slot-map flag and output ABI types. It is not yet activated in the native constructor: stage conversion, shader finalization and `MeshEmu` result propagation must be coherently wired next; hardware fallback and caller/fence coverage remain required.
- Local verification: all public hunk anchors were uniquely matched against the authorized native lowerer before staging; synthetic LF/CRLF fixtures produce identical output and changed/duplicate inputs are rejected. YAML/Python syntax passes. Windows compiler verification of the new core remains pending; adapted lowerer diagnostics are limited to known public mesh identifiers, not private source. No package or gameplay claim.


## NoMesh priority — scoped stage conversion and result ABI

- [CI 52013482940](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/52013482940), commit `6f62d3c3be4ff0df512cdd5686a42bb564213e04`: all 18 core emitter hunks staged and shader library typechecked successfully. The separately added native-PSO first-bind guard staged successfully; GPU typecheck errors dropped to 9 (benchmark counter, close trace, batch state tracking, immediate UAV allocator). First-bind pipeline wiring is still pending. Both physical-wave tests passed. Shader unit-test target retains 12 errors: ten missing actual mesh result fields and two missing module-finalizer calls. No executable.
- Next stage connects the real public scoped compute/vertex stage conversion to the core emitter and propagates its actual packed `MeshEmu` layout through `Lowered` and `HostShader`. Backports the public conservative vertex-operation refusal and logical-wave helpers, respecting the native ordinary-compute behavior; no global runtime activation while cache identity, finalization, capability and pipeline callers remain incomplete. Native fields and three input blobs are pinned to the validated stages. No synthetic mesh result or omitted geometry.
- Local validation: verified the 14 selected public hunk identities, checked the shader ABI and subsequent conversion anchors against the authorized native shader, tested deterministic LF/CRLF fixture staging and rejected modified/duplicate input; YAML/Python parsed. CI verification, the real `finish_module` integration, full shader regressions and GPU runtime gates remain pending. No test-hardware or package claim.

## NoMesh GPU checks and Windows packaging

[NoMesh run 52024092984](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/52024092984) passed on Windows at `145bc9062228937e03c2d248470546773c998cba`. Both Rust libraries typechecked. The two shader checks and 13 selected GPU regressions passed, including the authenticated VSH6 round trip, native VSH5 round trip, batch reset, readback ownership, pipeline switching and coverage bounds. The host integration now closes deferred batches, restores buffer state, accounts for queue fences and releases recording-owned readback slots before recycling the list.

| Run | First blocking check | Disposition |
| --- | --- | --- |
| [52029154716](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/52029154716) | Dirty native checkout | Record the staged integration in a local runner commit before invoking the native packager. |
| [52030435896](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/52030435896) | The previous translation manifest did not match the modified shader source. | Keep normal manifest verification in the profile-table build. |
| [52037693380](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/52037693380) | No authorized corpus was configured for regeneration. | Use the verified Legacy developer source-key mode for the experimental portable package. |
| [52075689494](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/52075689494) | The developer cache verifier passed. The native packager rejected a mismatch with the launcher's replacement shader digest. | Require byte-for-byte reproduction of the exact active shader inventory with the same SDK before staging the matching launcher digest locally. Rebuild from an empty replacement output directory and preserve the native comparison. |

The developer package uses the modified source/settings digest. It must reject the checked-manifest identity. The separate profile-table workflow still requires a matching manifest or checked regeneration from an authorized corpus. No release or changes to the source repository are performed.

### Verified Windows x64 integration package

[Windows run 52079323654](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/52079323654) succeeded on 2026-12-27 in 25m50s at wrapper `6f5334e0cea9c71189e07019d9aa37bf48448dbf`. The GitHub [experimental artifact](https://github.com/jpfalves/vodka-legacy-lowspec/actions/runs/52079323654/artifacts/17965276400) contains the native portable ZIP, its SHA-256 file and the integration receipt.

| Verified item | Result |
| --- | --- |
| ZIP inside the Actions artifact | `lowspec-090-nomesh-integration-source-only-win64.zip` |
| Inner ZIP SHA-256 | `bc02f268a958159a4e8d1960f3270cd5601cb0130a334343f267470de8d09212` |
| Actions archive SHA-256 | `1418c9a0062b27d6ee9d4c71a5ab19ea1f7a49160ec258bcb36bf1a0430831dd` |
| Local integrated build ID | `97700a2e91e1-20261227081933` |
| Programs | `vodka.exe` and `vodka-launcher.exe`, both AMD64 PE32+ and sharing the same identity |
| Shader replacements | 183 files reproduced byte for byte, including 97 DXIL outputs. The native packager independently verified the digest on a fresh build. |
| Tests | 13 GPU regressions, two shader regressions, the cache identity guard and 398 launcher tests passed. |

The extracted runtime accepted its developer source key and rejected the normal checked-manifest identity. The package uses the 0.9.0 runtime and its launcher. The integration receipt keeps `final_v2`, `full_nomesh_runtime_verified` and `gameplay_verified` false. Remaining work includes full runtime routing through the emulated compute/index/vertex path, hardware fallback and geometry coverage, and physical GTX 1050 Ti validation. This package does not establish gameplay compatibility or frame rate.
