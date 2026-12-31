# Stage75: skip shared-memory synchronization for one complete packet

Stages69–74 introduced exact compact mesh layouts; when they fit all
65,535 native groups in one packet, the packet prep only needs lane zero.
Emit that packet directly after the existing budget admission, with no
shared-memory store/barrier. All lanes exit uniformly on the dispatch's
one-packet root constant. The multi-packet route still uses the original
barrier and all packet writes, including zero-work packets. Zero requested
groups now avoid no-op atomic max/add, while record/refusal metrics and
actual budget accounting are unchanged. No clipping, new waits, or
relaxed GPU count validation. This targets prep overhead, not a claimed
measured FPS increase.

Expand actual device-local WARP prep plus ExecuteIndirect readback to
cap=65,535 (one packet), max group and zero-group records, all old caps,
zero counters, oversized and invalid Y and saturated budget cases. Check
every packet, actual executed groups, budget, admitted metrics on/off,
and original requested/max/logical/refusal counters. Full normal CI and
native FXC/WARP required before considering any candidate test.

## Exact validation receipt (rechecked 2026-12-31)

[CI run 52060411251](https://github.com/cgz12345/vodka-legacy/actions/runs/52060411251) passed every Windows job step. In the actual runtime log: `indirect::tests::nomesh_single_indirect_packets_warp_exact_readback` and `indirect::tests::nomesh_single_indirect_packet_capacity_covers_native_limit` passed; all 32 selected native NoMesh WARP tests passed, zero ignored. CPU shader suite was 832 passed, 9 ignored (not a full all-device test). Resource adapter, launcher, HLE and normal packaging smoke tests passed.

Independently downloaded artifact 17957845737: outer ZIP SHA-256 `cba0e39a17ae96dda6e322d792f9fb089da7e178fb7ad212556c71018fdacb2d` matches Actions metadata, both nested ZIP CRCs and all 8 internal file hashes match. Candidate ZIP SHA-256 `dcafc6b0814f5af2abf99ec9bf9635befecc1821ec1461b9bca0979ab72839fc`; corresponding source ZIP `851837b93b280c996aa12e406f0a0e6b2d05dc93b57221a9d32e6e5639e92353`. BUILD.json source commit `ab3996d4b7768e7a80b3b884c637a176ab35c543`, 94-leaf source ledger, reconstructed source ZIP Git tree `2a72dd7c7dd0f84dd9185b0b4f5f2551728dcc6f` matches exactly. This development package excludes game assets and optional vendor runtimes and remains production_ready=false.

## Next physical decision

Do not infer FPS from packet-count or WARP throughput. Existing physical Stage63/64 near 0.65 FPS came from earlier exact builds; later packet and synchronization changes have not been measured together on the V100. The next high-value check is one matched Stage64/75 native, FG-off scene/route, clean independent install/cache, first-frame validity then warmed frame intervals, draw counts, logical/actual/empty packet and refused-group counters, scratch size, GPU wait and normal exit. No need to perform repeated full tests or use the user's unrelated Codex work. Do not distribute this development candidate externally or release until a real gameplay result supports it.
