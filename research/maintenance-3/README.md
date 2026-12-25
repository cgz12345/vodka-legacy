# Post-retest maintenance and diagnostics (isolated)

The already-delivered physical V100 target is still wrapper `72fb6f46659201501929ec3da67f8ab2fed0f60b`, source `f33f7567695ea80bfdd2c21f546e53727767ab4d`, ordinary [artifact 17868885426](https://github.com/cgz12345/vodka-legacy/actions/runs/51834223990/artifacts/17868885426). This research must not replace it before evaluating its hardware report. No production manifest or formal release is changed.

The previous maintenance-2 full bundle (source `bbcd910b89c36a72b2c8d9a8891721b472b00980`, exact tree `389e484680abdda4ab1136e26712bada22d0a33c`) passed all Windows CI. This stage retains that exact mesh-arena, DirectStorage, and VIrage work, then combines two independently successful default-off diagnostic patches:

- XeSS recording dispatch receipts: [CI 51840968621](https://github.com/cgz12345/vodka-legacy/actions/runs/51840968621), `LARP_XESS_DISPATCH_TRACE=1`, per-context bounded reasons/successes, exact render/output sizes and resource addresses. This is not proof the phone preview bug is caused by XeSS.
- Mesh HWM CPU accounting: [CI 51848050810](https://github.com/cgz12345/vodka-legacy/actions/runs/51848050810), `LARP_MESH_HWM_CPU_TRACE=1`, separate claim/poll/completed data/CPU lock and polling durations. Normal and diagnostic typechecks plus three focused tests passed. This is not proof that HWM causes the RX 570 frame-rate regression.

Their implementation hunks applied without edits; the runtime-only flag list and exact cache-identity tests were merged deliberately rather than replacing either earlier flag. The combined patch applies to the maintenance-2 intermediate tree, producing `1edff33d3a4f7a52b9e7e83864345c33d1672474`. Windows CI reruns both sets of exact tests together.

## Support reliability

The [#295 report](https://github.com/cgz12345/vodka-legacy/issues/295) includes an illegal instruction at the faulting offset inside the image DLL. The reported bytes `c4 e2 79 59 c0` decode as `vpbroadcastq xmm0,xmm0` (AVX2). The next instruction `c5 f9 d4 05 ...` decodes as `vpaddq`; the first faulting instruction is the relevant one. This is evidence of an instruction compatibility problem, not proof of GPU failure or the exact CPU model. The original report's `Arch: unknown` belongs to the GPU field, not the CPU. The report did not include CPUID model or usable CPU flags, so the particular machine remains unconfirmed.

The launcher previously directed Report issue to the upstream repository and a nonmatching issue-template name. Its new fixed link targets this project's existing `gpu-crash-report.yml` and actual `description` and `logs` fields, containing only static text. The local, user-initiated Copy diagnostics includes bounded, redacted CPUID brand text (no serial or machine name) and the available x86-64-v3 instruction check that the launcher already uses. The report distinguishes unsupported and unknown from supported; no data is transmitted, no CPU capability check is bypassed, no new AVX2 instruction translation is claimed. Existing #314 contributor work remains separate.

The new support patch gives final tree `d19c803f83564302b541ce7de0c55944d8990308`. Copied manifest stage verifies each SHA and tree, refuses the live source wrapper, duplicate and tampered staged inputs. Exact tests check the CPU brand and feature formatting, correct issue form and local report integration. The normal portable package plus VIrage paired source, shadow shader bytes, full runtime/launcher and PDB gates have now passed; see the exact verified build receipt below. Both trace switches are default OFF. Real graphics/compatibility validation still requires actual game hardware.

## Verified build receipt (2026-12-25 UTC)

[Windows CI 51851249667](https://github.com/cgz12345/vodka-legacy/actions/runs/51851249667) completed successfully, including all exact policy/diagnostic tests, full runtime and launcher regressions, the actual portable ZIP/shadow variants and linked-symbol verification. The independently downloaded archives were CRC-checked and their outer digests matched GitHub's artifact receipts. The inner ZIP contained 360 entries (258 DXIL files); both bundled VIrage archives matched the pinned digests. The source ledger matched an independent local reconstruction.

| Field | Exact value |
|---|---|
| Wrapper | `c734c5d47233705209c3b6f6a351317230554156` |
| Source commit | `8e0153a6c559e5f71159d3a8decf70fc3f4efaee` |
| Source tree | `d19c803f83564302b541ce7de0c55944d8990308` |
| BUILD-ID | `8e0153a6c559-20261225214134` |
| Portable [artifact 17875831162](https://github.com/cgz12345/vodka-legacy/actions/runs/51851249667/artifacts/17875831162) SHA-256 | `86ed335d39ccac7687033c2715bde9edcad6f03c369c856634c27fb7db8c8995` |
| Inner portable ZIP SHA-256 | `842a51b40c5edc9e97c1c1ccef41b1865adcb32c9dd5820bd8e3c33f01c3c48b` |
| Runtime EXE SHA-256 | `4c017afde1c6d21b4d514b941c4ab0fc76455fb0387395560905efc64a92365b` |
| Launcher EXE SHA-256 | `713f125718f4eed15ec121f51638090569fb3bac0cad57e3d2f3635f978a994c` |
| [Symbols artifact 17876291678](https://github.com/cgz12345/vodka-legacy/actions/runs/51851249667/artifacts/17876291678) SHA-256 | `0e59442eb4fd970d20d4ac8b27c7105140ebb9990bb63148bcc21a316fd9831b` |
| PDB SHA-256 | `e71ceb381f5f618e273c12ede94ff01996ff411b6a13e1854c7b4d04939bbfd3` |
| PE/PDB CodeView GUID, Age | `28e2db7c-f8e6-41c9-a920-f0eb698dad30`, 1 |

The independently generated PDB receipt matched all five CI receipt fields. This artifact remains an isolated **research** candidate, not a production release or proof of game compatibility/performance. Keep the original physical target unchanged until its report is reviewed. In particular, neither the Radeon performance diagnosis nor the phone-preview rendering diagnosis is established by CI.
