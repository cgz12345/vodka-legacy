# Exposure histogram ordering / small read-map metadata, independent candidate

Astinix reported in [#18 (09:51 UTC)](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8090144383) that the same locations turn gray with game time; in [09:54 UTC](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8090188003) the whole screen brightens looking at a lamp and dims looking away, indoors or outdoors. A later [10:05 UTC clip](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8090388687) provides visual evidence; no same-scene exposure value, settings or log was supplied. This could involve title metering/adaptation, history/indirect illumination or reflections, not solely BVH. It is distinct from the earlier local shoreline luminance change.

Exact M5 source tree df46c44f2014e4a85d68f020f70ad486f50be48d already documents a missing inter-dispatch UAV dependency: the exposure histogram clear `d511f57ab09c0a90` and sum `214cae4f6e1ef745` write the same two bins buffers, without a title barrier. Its workaround `LARP_EXPOSURE_WAIT=1` defaulted only to Intel, despite the dependency being vendor-independent. The isolated patch enables the existing precise sum-only compute/UAV synchronization on all vendors by default, retains explicit opt-out `LARP_EXPOSURE_WAIT=0`, leaves unrelated programs and queue/texture rules unchanged, and records a one-time receipt when the native barrier is submitted to the command list. Legacy D3D12 emits exactly one global UAV barrier; enhanced uses the existing compute-only access mask. This repairs a real ordering gap, **not proof** of the reported NVIDIA symptom or a substitute for physical frame analysis.

Opt-in `LARP_EXPOSURE_READBACK_TRACE=1` adds bounded, metadata-only receipt logging for 1x1 RGBA float/typeless read-mapped colour targets, once per buffer/frame and globally capped at 2400 attempts. It reports frame, candidate identity, format, last reported landed frame and pending-copy metadata via a nonblocking lock. It never reads GPU bytes, waits, fences, maps, clears, or changes the returned pointer; the shape is a candidate, not title role proof. Existing bookkeeping may be incomplete or stale, so the receipt cannot prove the actual exposure value or causal ordering. Use paired same-save/time/camera capture with stock rendering and current XeSS/FG off only after pending tests; compare on/off using the exact same build and guard against camera turn confounds. The existing capture tool can report actual small float target texels if a known capture is available.

Patch tree 836d0aba93aaa0ec9071403b477363e4fac2e284; raw SHA256 8f9a9031016207c037b62e0b6d2f0ad0c1ffd68042f8059ed776c91eb8a7d408, gzip SHA256 72ca0ff4aa565a9f06338f69ecb60166f3acb462736b6d628fead780efac8096. Exact local tree and reverse-apply verified. Windows normal/diagnostic typecheck and all four strict targeted regressions passed in [focused CI 51931961021](https://github.com/cgz12345/vodka-legacy/actions/runs/51931961021). The isolated full portable workflow reconstructs the same tree and requires all runtime/launcher, shader, package and symbol checks. Kept separate from the three physical test candidates; no release, no claim game visual improvement.

## 10:05 UTC video evidence (0.9.2-a, Astinix)

Public issue comment linked above: 6,855,646 bytes, SHA256 `2fbe8205dc6fd77aaffb02936e221fc2f1c4acf06b68d05336e65bc3964212c5`, 1280×720, 23.733 s. Visual inspection shows the same small interior with an extremely bright doorway; the white walls, character and floor become almost black when the camera turns away from the door, then brighten on turning back. It repeats several times. This is a broader lighting problem than the previous shoreline-local change.

For reproducibility, decode at 4 samples/s using FFmpeg `fps=4,scale=320:180,format=rgb24`, exclude HUD by selecting rows 27:153 and columns 64:256, calculate display-referred Y' = 0.2126 R + 0.7152 G + 0.0722 B, and take median across pixels (0–255). Sample-time labels are output sample indices divided by 4, not precise source-frame timestamps.

| Sample time (s) | Median Y' |
|---:|---:|
| 1 | 245.2 |
| 3 | 154.0 |
| 5 | 18.2 |
| 6 | 154.1 |
| 8 | 18.8 |
| 12 | 12.0 |
| 14 | 236.6 |
| 18 | 15.1 |
| 20 | 190.1 |
| 23 | 15.3 |

This quantifies a visible repeated swing on the submitted video, not a calibrated exposure ratio or matched world-space pixel measurement. Camera-dependent scene composition, tone mapping, bloom and video encoding can affect it. The histogram ordering repair is independently justified by source dependency; physical A/B remains necessary. Do not infer this clip proves the repair corrects the symptom. No video or game assets are added to the repository.
