# #332: streaming retention versus missing geometry

**Isolated source research, no gameplay fix claim.** [#332](https://github.com/cgz12345/vodka-legacy/issues/332) reports RX 5700 XT 8 GB / Windows 11 26H2 / driver 26.12.1 / SSD. Since 0.8.10 city driving may show blurry roads, only part of a car, missing cars and clipping despite reasonable FPS and VRAM. No logs were supplied; the evidence does not identify whether texture residency, title streaming, geometry copies or collision behavior dominate.

## Exact source distinction

The 0.8.10 port added a short release-burst heuristic: physical chunk return volume of at least 128 MiB within 16 frames under near-target pressure triggers 30-frame extra idle-mip cap reduction. It operates only on zero-user cached textures; it is not a geometry or collision mechanism.

Upstream 0.9.2's kept-budget decision explicitly uses `Figures::base_target()` rather than `Figures::target()`, because accounting FG reserve twice drains reusable mips before ordinary memory pressure (#4993). The actual reconstructed current Legacy overlay (source tree `35088bb512e26ebe95498c8826fe7be4efb426cf`, wrapper `e74154a631e110179057dcc5ca38d166a2659f2b`) retains the older `ReleaseWindow` trigger and still compares against the FG-adjusted target. This is a real policy inconsistency, but not evidence that the issue is caused by this path; FG-off runs may not exercise the distinction. Earlier #321 pressure work is already present in this candidate and is not repeated here.

## Proposed experiments

- Default `LARP_KEPT_BURST_MODE` or unrecognized value = existing legacy behavior.
- `LARP_KEPT_BURST_MODE=base` uses the same ordinary-margin target as the upstream kept-budget logic for the extra optional burst cap reduction. Ordinary pressure still triggers burst relief.
- `LARP_KEPT_BURST_MODE=off` disables only the extra idle-cache cap halving. The original cap (including explicit cap and zero if no valid budget), ongoing retirements, ordinary pressure-deficit trim, hole-credit behavior, placement refusal and all geometry/command/lifetime checks are unchanged. No live texture is pinned or evicted by this mode directly.

`LARP_STREAMING_RECEIPTS=1` enables release-build interval counters, without new driver queries, resource scans or blocking waits. Each line reports current pressure/card budget/use/ordinary+FG targets; title physical chunk-return bytes since prior line (not reclaimed VRAM); kept-mip hits/misses/entries/drops/bytes; number of distinct trim samples at which optional burst halving was active (not frames or unique bursts); piece allocation refusals/no upload/unreadable reads/wait timeouts and rectangle expansions with lost system copies. Counts are interval events, not proofs of a particular missing asset, known bad collision, or completed GPU copies. The first line covers observed startup events and has no previous frame. Concurrent events may land in an adjacent interval; they are not lost. No new polling while disabled.

If a later controlled player test is practical, use same warmed route, cache, scaler, FG, and explicit settings: record one current default and one `base` run with receipts. Only test `off` if receipts show extra trims still active and there is enough budget; do not disable ordinary pressure or restrict indirect geometry coverage. Compare visual texture pop-in and car/road geometry, actual raw receipt counts, pressure, and any crash/latency changes. If extra trim isn't active in the affected segment, roll back this as a proposed explanation and focus on actual piece failures or title streaming. Do not require repeated tests of the community or use this experiment to conclude collision is fixed.

## Reproducibility

Patch raw SHA256 `91c684324f681e8d65c98143fa296c4356ec0ba4e9113cff71d6f710a1cabe6d`; gzip SHA256 `916e41c33ff8092ea0f5712af47b06a5f74ff3c949155086fa3dfeac641acffd`; verified exact postpatch tree `954de253571eb34cef576e4676a56e0331c245f6`. Independent clean worktree application with `--index --whitespace=error-all` and hash verification succeeded. Stage Python tests verify exact reconstruction metadata and refuse corruption/duplicate/live edits. Focused Windows CI typechecks normal/diagnostic runtime and executes actual Rust policy/interval/counter tests; local cloud has no Rust compiler. No formal release or gameplay result is implied.
