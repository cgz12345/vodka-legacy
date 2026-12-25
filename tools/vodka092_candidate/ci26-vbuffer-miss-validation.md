# Experimental empty-scene V-buffer candidate (#308)

The actual GTX 1070 launcher log in #308 contains one dropped mixed-with-far reflection V-buffer dispatch, hash `6d7fe7745ab9c6d8`, alongside the four distant-shadow hashes. The reason is an unbuilt console traversal structure, not a demonstrated road/terrain shader cause. The V-buffer is for per-material shading of ray hits; the ground symptom is not proven to originate here.

This separate, **default-off** experiment retains the title-derived miss initializers, pass counts/cap flags, non-traversal binning, output writes and table-list reads. It excludes only the seven native RayQuery blocks on `LARP_NO_RAY_TRACING` and disables RT diagnostic counters in that profile. The native source and output are otherwise unchanged. Only the specific bundled `6d7fe7745ab9c6d8.compute` is activated by `LARP_NORT_VBUFFER=1` in clean-miss/no-DXR mode, independent of `LARP_NORT_DISTANT_SHADOW`. No other V-buffer hash is modified.

The replacement validates the real PSV binding ranges before removing unused console address directory, fault, RTAS, positions and RT counter roots. User-data indices are not compacted. If any traversal root is actually bound, the replacement is refused. Normal/native DXR and external custom replacement behavior remain unchanged.

## Source/compiler evidence

- Official Microsoft DXC 1.10.2611 Linux artifact SHA256 `71ee050836a94a9086dd8dfae37c7aa82e7bec55743f4601c3c38d6fb648f005`.
- Four actual no-ray narrow/wide, Wave32/Wave64 DXIL compiles and independent DXV validation passed. Shader threads are (32,1,1); fixed Wave32 or Wave64 as required. Resource contracts contain only CB0, s1, t252 space1 and t253 space1, with bindless output writes and binning still in the DXIL. SFI0 `0x2004800` contains no ray-query flag. No RayQuery operations or traversal resources remain.
- Both native narrow and wide original/modified shader binaries are byte-identical under the exact build flags. All four native DXV checks pass. A no-ray compile with RT diagnostic counts defined produces byte-identical miss output; it cannot retain the traversal counter root.
- Three compact native/no-ray/Wave64 outputs compile and DXV-validate; their PSV/signature and SFI contracts exactly match the normal pack via the existing compact builder's verification routine.
- A separate opt-in policy test and the existing real packaged normal/Compact shader-loader contracts cover this key as well as the four distant shadows. No actual game/old-GPU validation is claimed.

The experimental switch is not a universal ray-tracing solution, a performance claim, or a verified fix for black ground. Keep it off by default pending controlled hardware tests.
