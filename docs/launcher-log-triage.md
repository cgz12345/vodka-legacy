# Ordinary launcher-log triage
 
For maintainers receiving an existing `launcher.log`, run the read-only Python standard-library tool:

```powershell
python tools/triage-launcher-log.py path/to/launcher.log > summary.json
python tools/test-triage-launcher-log.py
```

No game launch, third-party binary, uploads, driver changes or cache deletion. It never outputs raw lines, path names or arbitrary settings; the summary contains PCI, build identity, selected setting tokens and structured observations. Keep the original log private; review the summary before sharing. The tool is a diagnostic helper only, not part of the release package or a new runtime leaf.

Reports split launcher headers and subsequent runtime build identities, keeping partial sessions instead of mixing launches with identical build IDs. Distinguish:

* Saved FG choice, external proxy load/configuration **versus** actual private FSR interval, native XeSS swapchain/input meter, or Streamline DLSS state receipts. A third-party XeFG option is **not** proof of native XeSS. No receipt is unknown.
* Native world-minute FPS, application-present counters (not display scanout), sparse SDK picture-count snapshots and frame-generation failures/drops. Missing counters in any interval produce null totals, not fabricated zeros. Shared FSR presenter counters may include backend transitions.
* World-minute local-memory samples versus their respective budgets, PC free RAM/commit, mesh startup settings (not evidence every shader uses the fast route), draw-heavy hitch warning distribution (not full native frame-time distribution), and observed fault codes/exit markers. Device codes are surfaced separately, not attributed to a cause. A launcher stop alone is not a clean title shutdown.

For exact per-frame controlled A/B comparisons use [physical qualification](maintenance-physical-qualification.md), `tools/perf-compare.py` and `tools/nomesh-bench.py` rather than this sparse-log aggregate.

## Verification

Six synthetic tests passed, including two same-build launches, external-proxy versus native FG, absence versus zero, partial counters, standalone logs, redacted selected settings, crash vs title shutdown, memory and partial XeSS receipts. Exact committed bytes were downloaded and both tests and four real existing public issue logs rerun. No logs or raw paths stored in this repository.

| Existing issue | Independent aggregate result |
| --- | --- |
| [#373](https://github.com/cgz12345/vodka-legacy/issues/373#issuecomment-8255518264) | Three 0.10.1 runs; last has 10 world-minute samples, median 16 native FPS, 12,846 application native presents, no private generated count, Streamline 1/2/3/4/6 sparse samples and 3 re-enable reports; not native XeSS/FSR. |
| [#374](https://github.com/cgz12345/vodka-legacy/issues/374#issuecomment-8252026945) | Two native 67df 8 GiB sessions; final 22 world-minute samples, median 8.9 native FPS, grouped off, DXGI 0x887A0005/0007, no title shutdown. |
| [#371](https://github.com/cgz12345/vodka-legacy/issues/371#issuecomment-8245525728) | Final identified native 731f session: 170 FSR/shared windows, 7,034 generated, 1,786 dropped, 5,248 private generated presented; newer reason partition absent, not zero. |
| [#18](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8213415159) | Final identified GTX1070 session: 135 native XeSS meter windows, accepted 3,515, history reset 134, explicit missing 0. No-submission includes menus; no claim of world-only reset rate. |

No new cause is inferred by this tool. Do not request another gameplay test solely to populate a missing counter.
