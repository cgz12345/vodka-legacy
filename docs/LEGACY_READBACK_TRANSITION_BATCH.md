# Legacy readback transition batching

Issue #319 asks whether older non-Enhanced-Barrier GPUs such as RX 580
can improve further. Issue #302 reported an older-driver difference,
but that driver and the timing comparison have not been independently
verified. No driver replacement is recommended or required.

This small compatible optimization groups the **existing ordinary
whole-buffer transitions** on the dedicated legacy readback-tail list.
All known default-UAV source resources already start in COMMON; every
distinct source is transitioned before the first copy and restored
afterward. Previously two distinct sources required two ResourceBarrier
API calls before copying, now one call with two entries. Up to 128
entries are batched at a time. Duplicate source ranges are still
deduplicated by actual resource identity, every state transition remains
in order, and no GPU dependency or copy is removed. Legacy batching's
existing escape hatch `LARP_LEGACY_BARRIER_BATCH=0` retains one call per
transition. Enhanced-barrier mode is unchanged.

The expanded existing native WARP regression submits both forms on
separate sections of the tail recording with repeated sources, checks
the pre-copy call count (2→1), identical two transition entries, all six
copied 256-byte payloads, and no D3D12 debug-layer errors. CI and real
hardware measurement are still needed. Captured counters under existing
card timing distinguish pre-readback transition API calls and entries;
this is a CPU-side submission optimization, not a measured FPS claim.
