# Cross-version mesh and feedback interval evidence

This maintainer tool reads existing text logs from older or newer Vodka versions. It does not run the game or require ordinary players to make another report.

```sh
python research/perf-intervals/summarize.py --min-draws 5000 old.log new.log
python research/perf-intervals/summarize.py --start 2026-12-25T12:00:00Z --end 2026-12-25T12:01:00Z log.txt
python -B research/perf-intervals/test_summarize.py
```

The parser handles raw and escaped ANSI, UTF-8/UTF-16 BOMs and PowerShell hard wrapping within a timestamped record. Build and selected-adapter receipts identify sessions where available; timestamps are not matched across detected session boundaries. Only mutually unique mesh/flush/CPU feedback interval matches within 350 ms of a retained host report are combined. Missing evidence remains absent, rather than converting an unavailable metric into zero. CPU feedback output uses the opt-in HWM trace's actual reported interval frame counts. The report contains only build ID, PCI vendor/device/memory, input SHA256 and numeric aggregates, not raw lines, filenames or paths.

Host FPS and work counts here are interval medians, not controlled comparison, native/generated present proof, or 1% lows. GPU wait is the host's measured submission wait, not GPU execution time. Optional CPU trace sums are concurrent CPU durations, not GPU timings or disjoint per-frame phases. Use `tools/perf-compare.py` for actual frame CSVs and precise percentiles; do not infer latency or cause from this parser alone.

## Validation against retained project logs

Four local tests passed (wrapped old log, escaped new log, strict matching/session boundaries, missing/partial metrics/filters). Ran the parser on the actual two retained V100 logging formats, with `--min-draws 5000`:

- [0.8.6 report log](../../tests/reports/vodka-070-v100/audit-8e010a6/logs/p086b-fgoff.launch.err), SHA256 `fd180f46d7c6f013788cd68b81a6f1269f92eddd5b495e4c94b165f1aec86070`: two eligible host samples; no mesh metrics logged.
- [0.9.2-era emulation run](../../tests/reports/vodka-092-v100-1225/runs/sw-emu/err.txt), SHA256 `7e57ade8ae2e6a368521d9129203dd73deb5dcad8ef401ce432877961d523660`: 22 eligible host intervals, 22 matched mesh intervals. Median host 21.8 FPS, 1276 mesh flushes/frame, average batch median 21.8, 91 arena overflows/frame, 1536 global barriers/frame. These logs are unrelated test conditions, not an A/B speed attribution; the older log cannot substantiate a mesh comparison. Neither log verifies the new HWM trace on physical hardware. Issue #325's attachment remained empty on a renewed attempt at 22:01 UTC, so no Radeon RX 570 measurements or causal conclusion are fabricated.
