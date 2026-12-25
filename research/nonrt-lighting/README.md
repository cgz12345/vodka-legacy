# Next-generation non-RT lighting research

Development only; the shipped v0.9.2-a default is unchanged. The problem is not one
global brightness parameter. The current miss fill relies on recent/slow
screen radiance, the spatial diffuse estimate depends on the visible scene,
and none can reconstruct all hidden geometry. Camera-dependent diffuse fade,
glossy bed/window artifacts and true exposure changes must be distinguished.

## Four parallel research tracks

| Track | Deliverable | Verified evidence | Status |
| --- | --- | --- | --- |
| Old Wolf compatibility | `tools/vodka092_candidate/nonrt-world-visibility-diffuse.patch` | The existing 34fb51b8a0312e82 replacement HLSL verifies depth slot 0 + 2752 bytes (688 dwords); scalar SRV type, plane/mip, dimensions checked. Odd half-resolution handling only on the known miss slot. | Integrated behind opt-in; old spatial path still used if proof fails |
| [SSSR / spatiotemporal reflection](reflection-confidence/README.md) | Independent HLSL + NumPy reference for depth/normal/roughness/history validity | Seed 123 synthetic MSE 0.00235518→0.00082677, −64.9%; disocclusion and edge cases pass | Research; exact game normal, roughness, motion and capture history unavailable at current miss hook |
| [Visibility bitmask SSGI](ssgi-bitmask/SSGI_VISIBILITY_BITMASK.md) | Independent analytic 2-D screen-slice estimator, 16/32/64-sector comparisons | 32-sector average absolute errors improved 24.7%, 33.1%, 11.0% on thin-wall, occluded-lamp, open categories versus unoccluded comparator; temporal camera variability worsened in some cases | Research; not safe to enable unmodified |
| [Software BVH](software-bvh/README.md) | CPU builder/refit and GPU compute-only closest-hit/occlusion shader | 45,000 rays compared to independent brute force; 37,206 hits; node/triangle storage 53,216 bytes for the 768-triangle synthetic test; ASan/UBSan pass | Research; scene extraction and GPU runtime performance not established |

References: bymsec/victory-rx580 commits
[644f1c2](https://github.com/bymsec/victory-rx580/commit/644f1c23b2e75cb15fbf76d663138d7c20e0b3ab)
and [6f69333](https://github.com/bymsec/victory-rx580/commit/6f69333c0f8b0faac3f5fe61d4dab1e4335ec153)
(GPL-3.0); [AMD FidelityFX SSSR](https://github.com/GPUOpen-Effects/FidelityFX-SSSR)
and [FidelityFX Denoiser](https://github.com/GPUOpen-Effects/FidelityFX-Denoiser);
[Screen Space Indirect Lighting with Visibility Bitmask](https://arxiv.org/abs/2301.11376);
[TinyBVH](https://github.com/jbikker/tinybvh) and
[Microsoft D3D12 Raytracing Fallback](https://github.com/microsoft/DirectX-Graphics-Samples/tree/master/Libraries/D3D12RaytracingFallback).
The standalone reflection, SSGI and BVH experiments are original implementations,
not copied implementations of those projects. Preserve the upstream credits.

## First opt-in runtime integration

The existing four world-space colored-radiance anchors are experimental. The
new source patch improves the **bounded world-cache contribution** without
claiming a full physically correct RT replacement. It requires verified
depth and camera metadata, estimates visibility along the screen-visible
segment with 12 samples, treats distant foreground ambiguity or offscreen
sections as unknown, and performs non-renormalized depth-compatible four-probe
upsampling. The optional diffuse track also admits high-contrast neutral/warm
radiance anchors (not proven emissive), uses approximate receiver normal,
distance, age and visibility, and adds at most 0.04 linear luminance before
the existing diffuse level/AO. No full-image exposure reduction or material
emissive override. It never changes native hardware RT.

Experimental settings (each off by default, intended for developer comparison):

- `LARP_AMBIENT_EXACT_DEPTH=1`: prefer the verified scalar depth binding.
  If proof fails, retain the existing spatial fallback and do not run new
  unverified history/world-depth effects.
- `LARP_AMBIENT_WORLD_VISIBILITY=1`: world-cache reflected contribution with
  conservative visibility and depth-compatible interpolation.
- `LARP_AMBIENT_WORLD_DIFFUSE=1`: also enable bounded offscreen diffuse
  anchors and high-contrast neutral source candidates. Requires intentional
  non-RT and valid depth and camera; never use guessed resources.
- `LARP_AMBIENT_SSGI_BITMASK=1`: separate in-game opt-in visibility-bitmask
  SSGI (80x45, eight azimuths, 32 cosine-energy sectors, twelve depth taps per
  azimuth at most, 5m radius). Finite depth thickness occupies only its own
  angular interval; previously occupied and unvalidated-history sectors add
  no light. Exact scalar depth is mandatory. Uses existing bounded spatial
  blend and cannot restore completely offscreen illumination by itself.
  Test this flag alone first, without the world experiments.
- Existing `LARP_AMBIENT_HISTORY=1` remains a separate experimental diffuse
  history tracer; do not assume it is validated with the new mode.

A small analytic box fixture tests clear, wall-crossing, thin wall, unrelated
foreground and hidden occluder scenarios. The proxy's mean absolute visibility
error changes from 0.60 to 0.4795 on these five cases; thin or offscreen
occluders are still missed and unrelated foreground can reduce confidence.
Checks also cover the fixed diffuse energy bound, back-facing receiver rejection
and zero contribution from incompatible-depth bright probes. No measured
gameplay brightness or FPS improvement.

The independent Windows research workflow compiles the two standalone compute
kernels and runs the standalone software BVH WARP compute fixture (descriptor
tables, dispatch, readback, 4,109 comparisons against exhaustive CPU tests).
It separately dispatches both the actual historical trace and SSGI bitmask
shader on a stepped depth fixture, requiring finite bounded radiance, nonzero
hits and zero stale history output. It also and runs actual WARP ambient frames with red and warm neutral lamps
entering/leaving view. The frame harness logs the low-resolution world diffuse
max luminance and nonzero probe count and fails on nonfinite values, exceeded
0.04 bound or D3D12 debug-layer errors. The shader regression test also compiles
the actual opt-in runtime variants. Reflection metrics in the frame fixture
do not independently prove diffuse photometric correctness.

## Hardware validation before changing the default

The maintainer's V100 screenshots show the same doorway/wall and character
getting darker as a lamp leaves the camera, plus shiny stippled bed linen and
window highlights. This is consistent with screen-dependent lighting, but
could also contain camera exposure changes, reflection-source or material
binding defects. Compare the same save, time/weather, exact fixed camera route,
native TAA/no frame generation and exposure on V100; use RTX 3060 paired DXR
reference if available. Separate each flag, record base FPS, frame times,
linear pre-postprocessing radiance when captured, common world-surface
brightness and temporally invalid history. Never claim the screenshots are
resolved from CPU/Rust/CI tests alone. Actual game assets/screenshots stay local.
