# GTX 1650 Max-Q 4 GB #347: release-based submission timing

[New report 8295239415](https://github.com/cgz12345/vodka-legacy/issues/347#issuecomment-8295239415)
reports improved performance with 0.10.2 but a crash during a police chase;
the other project's ≈30 FPS was Classic, not Native, and not a controlled
same-route/settings benchmark. Public launcher.log SHA-256
`a7d8fa990eee9ce05d86096c9e2dcb4a63cbeb3996fa7ff799879b6c59747b93`,
4,359,666 bytes, 10,343 lines. Reproducible minimal aggregate parser and
summary here; no original log, raw paths, addresses or personal identifiers.

## Exact observed facts

- Single exact stock 0.10.2 BUILD-ID 31f52fbb7c9f-20261231212525.
  Selected NVIDIA 10de:1f99, GTX1650 Max-Q, 3935 MiB dedicated, driver
  621.47, wave32 fixed, hardware Mesh supported, no software-Mesh runtime
  receipt. 32 GiB RAM, 8 logical CPUs; 4 thin translators, 1 background/2
  requested in-world pipeline worker caps. Note: 8 logical not proof of
  physical-core topology. 1280×720 XeSS Balanced active 736×416; FG off,
  texture detail two levels down, draw scale 20%, crowd/traffic 10%.
  The session ran ~36 minutes, including ~5–6 minutes before world.
- 30 active-world minute samples: native median **16.95 FPS**, range
  13.4–24.9; median reported per-frame GPU wait 2.4 ms. 335 five-second
  host windows with >=1,000 draws: median 17.3 FPS (range 1.3–40).
  These are differently sampled quantities.
- 30/30 in-world samples over 3,344 MiB WDDM budget (median local use
  4,339, peak 4,910 MiB; shared median 1,098 MiB). System commit headroom
  median 6,466.5 MiB, minimum 5,768 MiB in these minute samples. This is
  real sustained GPU memory pressure but not proof of an allocation fault.
  Far texture pressure level 4, internal pager budget 3,977 MiB with zero
  reported pool/paging refusals, most retained mip accounting only 0–9 MiB.
  51 cache-only pipeline/shader release events; no evidence of persistent
  cache deletion or PSO wait as the main issue.
- 7,452 recorded hitches (threshold approximately 65 ms); 486 >=100 ms.
  Deferred-list submission wall time >= half of interval in 200/486,
  GPU wait in 10/486, PSO wait in 0/486. For 18 hitches >=250 ms,
  thin 11/18 and GPU wait 1/18. These interval components can nest.
- The **first and unhandled crash** was title code +0x32a679c, access
  violation 0xC0000005 on an invalid read. Instruction begins `mov rax,[rcx]`
  and the recorded RCX is not a canonical x64 pointer. No recorded
  DEVICE_HUNG/REMOVED, 0x8007000E, DRED, no-frame stall or device-reset
  before it. This is not proof of the original bad-pointer cause,
  storage corruption, pagefile exhaustion, or that a driver change fixes it.
  Do not patch a generic title read or swallow the exception based on this.
- Separate XeSS history evidence: 232 printed reset-bearing 120-dispatch
  windows (27,840 is a partial denominator because quiet windows can be
  absent); 3,505 frame-gap resets, 3,499 one-skipped, six larger, max delta
  1716, 46 requested-or-invalid-time, one initial, no backwards. This
  supports investigating the opt-in #18 clock experiment on this card
  but does not prove its benefit or attribute the crash. No FG in this log.

The original issue concerns RX570 4 GB, whose earlier 0.8.11 log was
predominantly GPU-wait-bound. The GTX1650 has hardware mesh and this session
has substantially different timing; do not assume the same root cause.

## Limited source change

The exact released .2 source `host::HITCH_THIN_WAIT` is emitted from
`list::thin::Batch::finish` total caller wall time less prefix-send time.
Depending on submit-ahead vs immediate it includes earlier close or not,
inline execution, wait-for-change of own in-flight work, waits for another
submission's placement, seals and other management. **It is not pure CPU
waiting or pure GPU time.** Existing `LARP_THIN_TRACE_MS` emits per-batch
diagnostics and last-done detail, but is noisy for sustained gameplay.

Explicit opt-in `LARP_THIN_SUBMISSION_AUDIT=1` independently aggregates
approximately 5-second caller timing windows: close in window separately
from earlier close, inline work, own recording wait, other submission settle
wait, remainder, prefix-send excluded from total, counts, slow >=35ms,
maximum, and explicit accounting-over-total/contended sample counts.
Reuses existing clock measurements when detailed trace is already on;
adds small timer readings only when auditing, does not turn on heavy
recording trace. Nonblocking aggregate mutex, logging outside lock, no queue
or worker scheduling/priority changes, no new waits, refs, D3D operations,
cache changes or claim of improved performance. Worker/GPU activity can
overlap wall times; sums over independent submissions are not frame time.
Default remains off. Tests cover inclusion and excluded intervals,
nonnegative remainder, loss accounting, existing prefix/promotion and
scheduler safety.

Exact official v0.10.2 archive SHA-256
`8b237914d25aefcf44ef7c0eafc6e24d3936a750149442df442d6872a6827ea2`,
tree `64254516e68f8eda12054fb2be9fb9eebf2bf8f0` → `d4b1adafc892a17995da9f4ce749b08163b83d8c`.
[Patch](thin-audit.patch) SHA-256 `d7841ed6897591765ac48a54213e7fbd134f5a27470479b4f6cfd02ac5f9fb06`,
independent replay/reverse and whitespace checks passed.
No repeat user/player crash test requested. Await isolated Windows CI
and then a naturally authorized later profiling session; no release or
external candidate distribution.


### Independent qualification receipt

[Run 53226939789](https://github.com/cgz12345/vodka-legacy/actions/runs/53226939789) passed all seven exact runtime regressions, all 54 overlay tests, and ordinary title application typecheck. Downloaded artifact 18436813209 CRC (four entries) verified; SHA-256 `d50d0f10d41d092b0b1d1391c1539686886b03f4e57fbf6370a48dd8ac80c5e7`, source `78c91623434216f0fc99b8ddac2f60558d31ec6b`, tree `d4b1adafc892a17995da9f4ce749b08163b83d8c`. Logs and source identity only; not a hardware or performance test. Appended to the independent 25-leaf qualification only after the previous exact 23-leaf package passed.
