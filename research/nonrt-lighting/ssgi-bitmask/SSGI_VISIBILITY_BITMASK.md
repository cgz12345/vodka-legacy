# Experimental screen-space visibility bitmask

Research prototype, NOT enabled or wired into the game. Independent analytic
2-D scene, no title assets or copied shader code. Inspired by Olivier
Therrien, Yannick Levesque and Guillaume Gilet, Screen Space Indirect Lighting
with Visibility Bitmask, https://arxiv.org/abs/2301.11376 (v2).
The paper replaces horizon angles with finite angular-sector occupancy; this
prototype tests that idea in a single hemisphere slice, not the complete paper's
3-D multi-slice integration.

## Reproduce

Python 3 + NumPy. On Linux:

    OPENBLAS_NUM_THREADS=1 python ssgi_visibility_bitmask.py
    OPENBLAS_NUM_THREADS=1 python ssgi_visibility_bitmask.py --sectors 16 --out ssgi_visibility_bitmask_16.json
    OPENBLAS_NUM_THREADS=1 python ssgi_visibility_bitmask.py --sectors 64 --out ssgi_visibility_bitmask_64.json
    python -m py_compile ssgi_visibility_bitmask.py

An analytic 2-D camera casts 640 rays into segment geometry (nearer segments
occlude farther ones), producing only depth/position and outgoing radiance.
Three wall heights (1.55-m finite thin wall, 3.1-m occlusion, no wall), five
world-space receivers, three cameras give 45 comparisons. Independent ground
truth integrates 16,384 cosine-weighted ray intersections per receiver against
all scene geometry. The estimators never read scene geometry directly.

* Legacy local baseline: unoccluded distance-weighted visible surface radiance.
  This models the central shortcoming of the current ambient gather, not its
  precise 3-D area factors, SH, room mean, AO, clamp, temporal hold or floor.
* Finite mask: each observed surface sample spans a projected front/back
  angular interval (0.12-m assumed thickness and capped screen footprint).
  Near samples claim unclaimed sectors first; integrate new sectors with exact
  cosine integral over their angular bins; unknown sectors retain local
  fallback, not black. No normalization by visible coverage.
* Matched horizon comparator: identical data/integration, but each interval
  extends outward to the relevant hemisphere edge; illustrative one-sided
  horizon approximation, not a reference implementation of GTAO.

At 32 sectors:

| Scene | Legacy local MAE | Finite mask MAE | Horizon MAE | Legacy camera std | Mask camera std | Mean coverage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Thin wall | 2.194 | 1.652 | 1.765 | 0.890 | 0.951 | 39.2% |
| Occluded lamp | 1.173 | 0.785 | 1.086 | 0.762 | 0.601 | 46.2% |
| Open view | 5.137 | 4.573 | 4.460 | 1.587 | 2.293 | 31.7% |

MAE is linear irradiance absolute error, not a real game performance/quality
measurement. Finite mask improves the three MAEs vs unoccluded baseline by
24.7%, 33.1%, 11.0%, respectively. It does NOT beat matched horizon in open
view (4.573 vs 4.460) and its camera variability increases in two scenes.
Coverage remains poor: the camera cannot see the full hemisphere. Absolute
brightness error is high, particularly for the open view. More sectors do not
consistently fix those issues; 16/32/64 sensitivity reports included. This is a
negative integration gate, not a claim that the paper's complete method fails.
The prototype validates finite nonnegative values, complete/empty mask bounds,
and one ownership update per sector; CPU time in JSON is Python/NumPy time, not
GPU performance. Scene reference time is excluded from estimator timing.

## Strict integration contract for future implementation

Current 0.9.2-a crates/larp-gpu/src/ambient.rs already has optional
TRACE_DIFFUSE at 80x45 probes, 24 rays x up to 20 marching steps each, with
camera_seen, depth-derived normals, camera transforms, history_valid,
history depth and previous visible-radiance cell cache. On Resolve only, the
TRACE cells carry confidence-premultiplied RGB and confidence in alpha.
raise depth-aware interpolates these, then invokes blend_trace; it
retains baseline outside observed confidence and caps contributions. Do not
touch shader pack declarations, title resource bindings, or frame-generation.
No new proprietary resource is assumed.

A candidate should replace only the optional TRACE_DIFFUSE algorithm under a
separate disabled-by-default switch, never the default gather or hardware RT.
Use 4–8 screen-space azimuth slices at a probe, each with 32 angular sectors,
bounded travel and depth-derived finite slab, near-biased sample order; test
visibility with current-camera depth and validate the previous radiance
against the captured historical depth before using it. Geometry visibility
and radiance confidence must remain distinct: a depth blocker with invalid
radiance can occupy sectors, but must not contribute black as a measured
radiance sample. Do not retain stale trace cells on camera/history invalidation;
preserve existing zero-confidence fallback. Use unjittered or world-stable
sampling; reject discontinuities, out-of-bounds, NaN/Inf and depth mismatch.
Keep room floor, temporal hold, depth bilateral weights, and cap/scale unchanged.
Test independent side-by-side with the existing 24-ray tracer, not only the
unoccluded baseline.

First cost target: 4 slices x 12 intervals x 2 sides = 96 depth samples/probe,
~346k depth reads for 80x45 probes, excluding normal/reprojection/history and
radiance loads, versus current upper bound ~1.73M march steps. At 8 x 16 x 2
it's 256/probe (~922k). Neither estimate is GPU timing; sorting all 640 depth
samples as the CPU prototype does would be inappropriate for production.
One 32-bit mask per slice plus weighted accumulation; avoid dynamic loops
per occupied bit where equivalent weighted masks can be evaluated without
changing semantics. Include safe mask generation for count=32 (no shift by 32)
and compile tests for supported shader model. No persistent GPU buffer needed
if existing TRACE contract is reused. GPU tests must verify real old NVIDIA
and AMD, visual regressions on thin fences, bright interior lamps, window
edges, strong foreground occlusion, camera turn/disocclusion, and runtime
budget (GPU timestamp, not CPU estimates).

Do NOT integrate the current single-slice prototype unchanged. Production
requires real 3-D multislice sampling, reliable history confidence, and
validation that camera motion stability and open-view error do not worsen.
