# RX 5600 XT switching follow-up (#389, 2027-01-01)

Source: [reporter's follow-up](https://github.com/cgz12345/vodka-legacy/issues/389#issuecomment-8287051646). Five attachments (36,529,535 bytes / 103,226 lines); no raw logs or personal paths copied. All 11 Play attempts report native RX 5600 XT 6,103 MiB, PCI 1002:731f, UMD 32.0.21045.29003. Three attempts are 0.10.1 e8fc10ccf9fd-20261229215241, eight are 0.10.0 09c7c932ddef-20261228184115; none is AMD 0.10.2. All 11 have a launcher end marker (nine Game stopped, two Play finished); those markers alone are not proof of a clean application exit. No explicit device-removal, ERROR or exception line was found in these files. This does not refute the reported occasional crash or ghosting.

| Attachment | SHA-256 |
|---|---|
| 1launcher.log | 44afba5d8e9f52eaee58ca65ba6884c91b91dff4f69665c4362fef295f3fe82e |
| 2launcher.log | 17c84d7f644cab91b7205b8d998efbf1c8f0d183d46118323a384d2b7c036435 |
| 3launcher.log | 1fea34fabe8aae508b268c14726a64766dc9f03196cf30a3c9629c0db26eb1db |
| 4launcherpart1.log | d5cd9c0555c14ad44a8e5a06410a5108dd9f353e3a2c01e84ce94c697dc961a4 |
| 4launcherpart2.log | 8fded82ec561fbcc9100b071f47df4160a43f3e121e087cb2f9d1b482eb73495 |

## Confirmed transient, not a proved SDK leak

Across 1,207 card summary records, 1,182 exceed their effective budget. These samples are not equally spaced; 900-frame summary intervals may differ in length. 31 title SR context creations in 11 attempts. The strongest switch evidence is 4launcherpart1, first 0.10.0 attempt, 1664×936 output:

- 18:31:44.618697 XeSS render 832×464, then 18:31:45.661210 XeSS render 960×544. Immediately afterward (18:31:46.046193), isolated alias layout rejects optional allocation, raw pair budget 5,276,762,112 B (5,032 MiB), used 8,387,117,056 B (7,998.6 MiB). The ordinary fallback still lays out 1,257 MiB. A separate 1,211 MiB layout had been made at 18:31:45.117379, after an earlier 1,257 MiB layout at 18:31:39.535657.
- 18:31:55.234027 FSR at same render scale; optional isolation refuses again. 18:32:18.717943 FSR increases render to 1104×624; fallback lays out 1,278 MiB.
- 18:31:13 / 18:32:25 / 18:33:22 summary local usage 5,934 / 7,444 / 5,862 MiB; alias pool 1,278 / 2,535 / 1,257 MiB, largely stable geometry/textures/streaming. At 18:32:25 the 900-sample window had 900 at-budget samples, minimum paired headroom −5,133 MiB. This is a peak paired overrun, **not** an exact 10–11 GiB peak reconstructed from the last budget. Source verifies the subtraction before rounding with paired budget and usage.
- Independent repeat, attempt 6, 1280×720: XeSS 992×560 → 736×416 at 18:51:15.873158; 18:51:16.226011 raw pair used 8,280,444,928 B (7,897 MiB), budget 5,474,693,120 B (5,221 MiB). The next 18:52:02 window minimum paired headroom −4,780 MiB; 18:52:56 −554 MiB. This strongly supports transient growth even without backend switching, but not a fixed memory leak.
- 0.10.1 attempts contain only their initial context creation, not a matching switching experiment. Long 0.10.0 final attempt likewise contains one creation, 843 summaries (842 above budget). 0.10.1 and 0.10.0 can exceed budget without switches. 0.10.0 long sample min free RAM 397 MiB, 0.10.1 min 254 MiB; commit headroom remains tens of GiB.

Source audit of official 0.10.0 archive SHA 85980b76eaf0a8901b0aa83725276da9251238f88b5f91be6d66d514a7317ed6: cardmem.rs BudgetWindow::observe pairs per-sample effective budget and usage, fresh_figures queries actual local DXGI figures. poolheap.rs fresh guard refuses *optional* isolation and fallback still makes the required layout; this is not an allocation guard for every mandatory render target. Layers retain placed heap through resource references; dropping a layout is not equivalent to retiring every live GPU resource. Official 0.10.2 archive SHA 8b237914d25aefcf44ef7c0eafc6e24d3936a750149442df442d6872a6827ea2 still has this lifecycle; the optional focus isolation policy is separate.

### Existing late-heap receipts isolate a real resource lifetime

The same first attempt prints two explicit "alias heap still held ten seconds after layout retirement" receipts: at 18:32:28 layout 6 (1,257 MiB), at 18:32:41 layout 7 (1,278 MiB). Attempt 2 prints one at 18:40:07 layout 2 (1,269 MiB). All have late_objects=0, all five descriptor slot classes zero, busy=0; the bounded staged scans report zero matching resources (25, 32 and 27 scanned, respectively). This establishes actual retained heap accounting rather than only a change in DXGI usage; the limited scans do not establish the absence of any other owner. Neither the all-zero slot count nor the nonzero waiting-list age identifies the retaining object.

0.10.2 already maintains non-owning heap/tag IDs, counts tag add/remove events, inspects a retired heap once at age ≥10 seconds, and reports distinct age buckets in host memory snapshots. These diagnostics are not equivalent to the exact time of last tag release. The next useful narrow diagnostic would correlate the existing layout-retired observation with its actual final host tag release, capture elapsed age and paired submission counters without driver calls or holding the alias table during logging, preserve tag-attachment failure as unknown, and avoid claiming the final tag release proves physical resident bytes are immediately reclaimed.

Next: keep leaf 48 SR lifecycle receipts and complement existing *layout ownership/removal, live/retired heap bytes and fence completion* evidence around observed context changes; distinguish SDK destruction from title resource lifetimes and DXGI usage. No forced fence, blanket evictions, heap budget increase, or unsafe early release; no claim that disabling auto isolation fixes the spike. Validate exact stock/candidate on existing compatible hardware only if safely available. Do not request repeated crashing runs. Ghosting still requires visual evidence.

Reproduce: `python analyze_switches.py <logs...>`; `python -m unittest -v test_analyze_switches` (2 tests passed, all five real logs parsed). Output summarizes named events and paired samples, excludes raw paths/addresses; no inference of instantaneous absolute peak from minimum paired headroom.
