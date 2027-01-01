# PR #342 – isolated LowSpec budget governor

The PR contained an experimental 0.9.0 source integration (908 files) and did not establish end-to-end gameplay. Instead of importing the older engine or its generated shader/cache assets, this leaf adapts the distinct 96-line Rust budget-governor idea in experiments/lowspec-v2/lowspec_budget.rs to the exact released Continued 1.1.3 source.

Source tree 4f362e4c6728e2e4a73b3de668353d49193b785c; patch budget-governor.patch SHA256 ef7de9155a5d04be0e7db8a8eadff1bc6a528b25c1f44ae77dad96d54d8e6a50.

Only opt-in LARP_LOWSPEC_4G=1 on real native NVIDIA adapters with 3–4 GiB of dedicated VRAM. The ordinary DXGI sample stays raw; the effective budget is capped by DXGI, physical memory and 4051 MiB, decreases immediately and rises at most 64 MiB per second. Explicit launch caps take precedence, zero/unknown DXGI budgets stay zero, and current target margin, frame-generation reserve, admission and resource lifetimes remain untouched. Default path has no additional governor lock. No changes to title streaming budgets, shader translation, launcher binaries or GPU synchronization.

[CI 52619120844](https://github.com/cgz12345/vodka-legacy/actions/runs/52619120844) passed all five exact tests covering scope, lower-only cap, user cap, zero budget, existing margins and shader identity classification. Physical GTX 1050 Ti testing with matched scene, frame times, host memory and texture quality is still necessary. Dynamic budget smoothing can make a low-memory card slower or thinner, not inherently faster. The cap in the old PR is already above the observed 4GB RX570 system budget. Do not enable broadly or present these unit tests as gameplay evidence.

2027-01-01: [WildWills](https://github.com/cgz12345/vodka-legacy/pull/342#issuecomment-8281088447) offers testing on i7-7700 / GTX 1050 Ti; installed VRAM capacity not confirmed. [Maintainer reply](https://github.com/cgz12345/vodka-legacy/pull/342#issuecomment-8281553200) asks only for existing ordinary public 0.10.2 experience/log and VRAM capacity if available; no experimental package shared, no old branch build, memory cap change, or claim that the governor improves FPS.
