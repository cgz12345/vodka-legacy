# Guarded, isolated phone-emissive source experiment

Credits: AkaiPandaTV, [#385 revised proposal](https://github.com/cgz12345/vodka-legacy/issues/385#issuecomment-8284748485), [text validation and liveness report](https://github.com/cgz12345/vodka-legacy/issues/385#issuecomment-8290030057). Their two distinct translated DXIL outputs after modification (normal and masked quad) were reported validated; the 32/64 host limits were byte-identical for each form. Their static read identifies the original displaced instructions and 37 trailing s_code_end words and reports matching original mask and dead high registers. No game bytecode or DXIL is included or fetched. This independent source experiment is not that identical tested binary.

The previous raw proposal fits 36 words of padding but can produce nonfinite values (e.g. zero texel and zero exponent). This version appends a small private trailer to the *translator's clone* of the exact program; the title code/container is not edited on disk and original padding is untouched. It keeps the contributor's raw sample/exponent reconstruction and shape/mip predicate, but requires lux 240–272 (encloses only the reported 254–255 region), computes candidate RGB in private registers and checks all three finite classes before committing any channel. If any channel is NaN or infinity, all original emissive outputs remain. Original tint block and previous three phone rules remain unchanged. The exact observed dimensions still are not unique material identification. No claim of low-lux behavior or physical visual improvement.

Only explicit LARP_PHONE_SCREEN_EXPERIMENT=1, a host below DXR 1.1 with clean misses, PS stage, exact 7040-byte FNV, 62 declared VGPRs, original hook words and genuine terminal/padding layout qualify. Export patches must not overlap the hooks or terminal. Check original reachable instruction CFG (both hooks must be encountered in order, without indirect jumps or premature termination), original IR register effects, no relative VGPR access, no high VGPRs, stable EXEC between hooks, and s0/s1/s2 dead after second hook on all paths. Require this also with the three existing code rules. Candidate IR must build on both host wave policies and second trampoline must not clobber SCC/VCC. If any preflight check fails, use original stock rules only. Decode/IR fixtures are synthetic, not proprietary title contents. Actual exact original fixture is not available to this cloud build, so acceptance of the exact real shader remains unknown. Tests cover dimensions, lux and all-or-nothing reference finite behavior, branch/refusal cases, synthetic decoder/IR, guard instructions and stock rules.

Cache: the option is custom (LATER_SWITCHES) and the selected trailer/hook words are included in per-program rule digest; the compiler implementation sources changed, so this isolated branch cannot reuse the published full manifest. Do not put into the cumulative development package until its exact original fixture, actual DXIL validation/physical comparison and independently regenerated cache identities are verified. Only source patch and test CI; no package or release.

Base published v0.10.2 source ZIP SHA-256 8b237914d25aefcf44ef7c0eafc6e24d3936a750149442df442d6872a6827ea2, exact tree 64254516e68f8eda12054fb2be9fb9eebf2bf8f0. Patch SHA-256 258f1f76d0a8ca882dccf8685b5cb5e4815134be6cfd2d46ed234d115ecb884e; resulting source d66ca5bde8093471672fe478c6b2e7f68a074575. Reverse/reapply and whitespace verified locally, Windows CI pending.


[Windows CI 53196226049](https://github.com/cgz12345/vodka-legacy/actions/runs/53196226049) succeeded. All five selected exact tests executed and passed: layout/order/liveness, all-or-nothing finite math, extended decoded trampoline, original clean-miss phone rule and source completeness. Source reconstruction was exact. This is synthetic decoder/IR and policy validation only: no exact original title fixture, actual translated game shader, physical screenshot, regenerated public shader cache or release.


## Internal audit for an explicitly authorized original container

[Offline preflight CI 53224119468](https://github.com/cgz12345/vodka-legacy/actions/runs/53224119468)
reconstructs the exact source above plus `phone-preflight.patch`, SHA-256
`b92a2e9e97046869a10d411dca72380e0f72aa56ce115161d7203d0e29dd0525`,
source tree `b1de320790412e98ca0b4258e61b767eab57fd4b`. Device-free tool only.
It accepts exactly one explicitly supplied <=64 MiB original container and
full BLAKE3 identity, verifies the selected translatable pixel stage, code
length 7040, VGPRs 62 and FNV 9d883fdae7bbeed0, then runs both the normal and
masked-quad translator and real SDK validator. The guarded variant must
actually select the appended private trailer; stock must not. Any failed
preflight or validation is a refusal, not a successful comparison. Outputs
only rules/code/validated DXIL hashes and lengths, fixture/mode/width, no title
shader bytes, no file scanning or game/cache writes. It does not load a
D3D12 device.

For a future *authorized* local comparison, use a trusted existing SDK
validator path and the original container explicitly supplied by its owner,
not a downloaded/community binary. Run fresh processes for NVIDIA and AMD
fixtures and fixed 32/64 assumptions (not the actual driver or GPU width),
stock with `LARP_PHONE_SCREEN_EXPERIMENT=0`, guarded with =1 and clean
NoRT misses enabled. The command accepts fixture, width, mode, local file,
full 64-character BLAKE3. Do not upload the original container or translated
shader; only the JSON evidence or refusal. The internal build has no exact
game input yet. Actual material, visual output, driver PSO, performance and
hardware compatibility still require separate evidence.

Offline preflight build [53224119468](https://github.com/cgz12345/vodka-legacy/actions/runs/53224119468) succeeded: one exact malformed/identity guard test passed; Windows executable was built. Artifact 18434433867 SHA-256 `22852ce3106f8a42a8a61f6fc9b17762bc6f148abbe7abb8bf49782cfebd124f`, all four CRCs valid; source commit `18cbcd33c7d0e022f8d17a1771979085615c437a`, tree `b1de320790412e98ca0b4258e61b767eab57fd4b`; PE `phone_screen_preflight.exe` SHA-256 `cee79048f2f3ea1cdd44aede3f3cdebfe50f99771b4e8c85490ab4b0a23c7479` matches artifact checksum. Exact real container still not provided or tested, no translated game shader validation or picture evidence, no release or external distribution.
