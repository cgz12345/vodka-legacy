# Upstream #1188 card-memory/pipeline fast paths, Legacy review (2027-01-01)

[Upstream PR](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1188), head 1fc6bfb9759d06ea4d7a6304d281e108f20f1eef, attributes original work to Zalthor/Vodka-RDNA. It combines eight files, sparse tile copy-queue ownership, allocator growth, texture placement, view mirror and pipeline direct-claim. Its stated Wine test result is 40 passed/1 failed/3 ignored (the reported Wine-only failure was stated to reproduce on base); no actual gameplay validation.

The direct claim hunk is in Legacy-shaped source, but cannot be imported as-is. Exact published 0.10.2 source SHA 8b237914d25aefcf44ef7c0eafc6e24d3936a750149442df442d6872a6827ea2:
- pipeline/make.rs `claim` checks `compiler_guard::active()` before claiming. A guarded worker may be parked/replaced; the title thread cannot. Upstream new `claim_direct` does not reproduce that check. It also defaults on; not appropriate for Legacy on older drivers.
- Legacy `wait_until_ready` has eager selective-compute path `(p.computes() && lazy_pipelines() && selective_compute()) || p.culls()`, which differs from the upstream prediction helper. Eligibility must be decided at the actual wait branch, not by a separate prediction with mutable queue/slow conditions; skipped `start` must always fall back to enqueue if inline admission fails.
- `start` includes a serialized zero-worker fallback and warmup release handshake, unlike a simple queue store. `WAITING`/peak/finished counts must balance once even where worker handoff or warmed-state release races.
- Existing default path already queues and claims a requested job inline when compiler guard and adaptive-cache conditions allow. The performance delta for bypassing queue insertion is unmeasured; no FPS improvement claim.
- The broader copy-queue/sparse/tile and texture changes need individual ownership, fence, pressure and lifetime evidence. Do not combine them with #389's confirmed old alias heap overlap or re-enable the deferred risky 0.10.2 optimizations wholesale.

Decision: no direct merge now. Any future narrow opt-in must preserve compiler guard, adaptive cold-cache waits, queue ownership & zero-worker/warm-up transitions, and prove the new path materially benefits matched physical tests. The 0.10.2 user-facing package unchanged.

Upstream #1219 lighting-split scheduling is a different issue: modifies only native/crates/hustler-pc/src/engine/order.rs, measured job duration vs ranking weight. It is neither Legacy's non-RT lighting algorithm nor a fix to the bed/reflective surfaces; no compatible transfer claimed. Upstream #1208 separately reports Native skeleton stretching that disappears in Legacy, not evidence of a common NoMesh geometry bug.
