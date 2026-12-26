# Local shadow flicker: measured #18 video evidence

[Astinix's 0.9.2-a clip, 2026-12-26 00:42:22 UTC](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8080411307) was downloaded directly from its public attachment. 5,713,662 bytes, SHA-256 `4a0af87e9e8b990500bf6e7ec8c45b2cb538c8b7e748552df7de6159a4ed80a8`, 1920x1080, 128 decoded timestamped frames, nominal 60 Hz recording. The overlay reports 14–18 displayed FPS / 7–9 real FPS, XeSS 2x. Recording rate is not render rate. The camera pans around the stationary character at a rocky shoreline and is nearly stationary during the final visible flash. The water appears dark; the screenshot alone cannot establish the correct water luminance.

Two fixed screen regions quantify the abrupt *local* change, after the main pan, without comparing different cameras or claiming a physical reflectance measurement. Rock ROI `x=1060,y=520,w=390,h=340`; grass reference ROI `x=180,y=330,w=380,h=230`. FFmpeg decoded gray levels, no resampling of presentation timestamps:

| Presentation time (s) | Rock mean | Fraction rock <80 | Grass mean |
| --- | ---: | ---: | ---: |
| 1.783 | 154.13 | 11.24% | 129.96 |
| 1.800 | 111.40 | 31.95% | 129.84 |
| 1.817 | 83.17 | 62.74% | 129.71 |
| 1.883 | 83.17 | 62.75% | 129.69 |
| 1.900 | 141.18 | 11.41% | 129.55 |
| 1.933 | 153.88 | 10.35% | 129.34 |

Rock region mean dropped roughly 46% while grass mean changed <1%. The visual event is a very brief hard-edged shadow pattern appearing over multiple rocks and disappearing, not a uniform exposure change. This is not a controlled comparison against upstream, and decoded frames do not identify native vs generated frames. A global tone curve plus material-specific changes, moving/omitted geometry, raster shadow/cascade update, deferred shadow data, temporal history, and FG are not ruled out. No corresponding trace/log of this exact frame is available.

Source audit of maintenance-3 tree `d19c803f83564302b541ce7de0c55944d8990308`: `draw.rs::is_shadow_mesh_pass` explicitly keeps all ordinary NVIDIA/Windows raster mesh shadows unless a setting was overridden; `vendor.rs::skip_shadow_mesh_default` selects only Intel under Wine. The optional far/keep setting is an inferred square-depth-target/cascade filter, not proof of a title shadow identity. Its existing `shadow_skip` interval and policy summary can demonstrate actual skipping if enabled. No setting was supplied with this clip. `shader_replace.rs::DISTANT_SHADOW_MISS` has four separately gated bundled empty-scene ray-query variants, default off on no-DXR; `no_ray_query.hlsli` has deterministic misses, not a true visibility trace. No evidence establishes one of these programs as the specific source; do not enable all, enlarge an unrelated budget, or suppress shadows to hide the issue.

For future *local* controlled captures, first isolate the approved exact package with normal settings, same scene, camera, time, exposure, native frames and FG disabled. Explicitly keep raster shadow meshes (`LARP_SKIP_SHADOW_MESH=0`); retain exact hash/trace, frame times and scene settings. If reproduced, compare native scene output before FG with presented output, then identify a traced shadow producer/consumer history. Only then test a single alternate shadow or temporal path; do not request repeated tests from community players. Existing SSGI/BVH candidate validation remains separate. No runtime setting, source manifest, or release changed for this observation.

## Reproduce the measurement

Requires Python 3.11+, NumPy and FFmpeg/FFprobe on PATH. The original user attachment is not duplicated in the repository. On a locally downloaded copy:

```sh
python roi_luma.py clip.mp4 --roi rock:1060:520:390:340 --roi grass:180:330:380:230 > roi.csv
python -m unittest -v
```

The program reads the actual decoded PTS in display order, checks frame count, writes one row per PTS/ROI, and records source SHA-256/dimensions on stderr. Two synthetic unit tests pass (localized drop vs stable reference, bounds and threshold). ROI luminance is only meaningful for stationary/registered geometry and is not a universal flicker or image-quality score.
