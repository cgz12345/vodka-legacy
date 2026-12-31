# XeSS actual present receipt consistency (#373)
 
The player reported bundled frame generation stutter on a GTX 1080 Ti; no backend, route, or timing logs for this symptom are available yet. Existing FSR interval drop partition and XeSS five-second input/SDK/timing receipts are retained. Do not attribute the reported stutter to the change below or claim a performance improvement.

Exact 32-leaf source tree: `9a1433f5f3cb1922390c850ca5799dbb799cbcb0`. In `crates/larp-gpu/src/xefg.rs`, `record_present` already clears the last generated multiplier for a failed SDK query, negative generation result, disabled FG or 0/1 picture. The separate shared `OBSERVED` can remain stale when the negative-result recovery attempts to disable FG but that SDK call also fails. Its update previously occurred after the XeLL wait and used a separate predicate. This is an independently observable state-consistency defect, not an established cause of stuttering. The XeSS swap-chain ownership of flip pacing is unchanged.

The patch publishes the same validated receipt to `OBSERVED` immediately when recording it, before XeLL waits, including the zero observation on failure. No SDK call, pacing interval, timing policy, generated count, input tag, capability/default or rendering change. Extend the existing exact plain/disabled/failed/status recovery test to check the observer receives the same 2, 0, 4 sequence across all five failure/ordinary cases. Windows runtime/package CI and physical measurements remain pending. Keep the player's working OptiScaler/HelixSR setup unchanged.

Patch SHA-256 `f34c793f372e41dc8d42c01b4102c1fa942cfac431b8ef0316b6ad53d233faf2`, resulting tree `23aad1d963bacc478c11e927a6e00e3dd2f655b8`. Unpublished maintenance only.
