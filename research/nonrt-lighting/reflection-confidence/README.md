# Reflection confidence experiment (independent, opt-in future integration only)

## Scope and result
Motivated by temporal reprojection / disocclusion rejection and edge-aware denoising techniques used in modern screen-space reflection pipelines. This is an independent implementation, not AMD FidelityFX source or a reproduction of the AMD algorithm. It does not trace new rays or restore unknown off-screen geometry. It addresses view-change flicker and history leaks rather than asserting the exact cause of reported window/bed highlights. The full temporal filter is not wired into the title runtime.

Run `python reflection_confidence.py` (NumPy). Seed123 synthetic test fixed MSE .00235518→.00082677 (64.9% reduction), rejecting different view/generation/frame, exposure jump, depth, normal, roughness, bad geometry/provenance, interpolation-cross-edge, wrong previous-camera depth, missing motion/depth; bright depth-boundary window did not leak. Synthetic only; HLSL not compiled here and game visuals/performance unverified.

## Binding audit (Vodka Legacy 0.9.2-a)
- `ambient::Views` carries just a bound output UAV, one depth SRV, dimensions, slices, history_depth. There are no normal/roughness/motion resources. Root signature in ambient.rs binds one t0 and u0 + two scratch UAVs. Reusing untyped adjacent descriptors is not safe.
- `draw.rs::ambient` Role::Miss validates depth format / 2x size and opaque root constant for optional world cache; fallback runs before the title's screen-space resolve. World cache approximates normals by depth discontinuity-rejected derivatives, has no material roughness, no correspondence. It calls dlssfg::current_camera() without a frame identity attached to the call result. `history_depth` is false for Role::Miss. Do not turn this into a frame-history path.
- `stable_miss` + `bound_light` uses a room mean and recent radiance, with optional turn hold/world anchors. This changes with visible scene radiance and can make illumination view-dependent, but not enough information to disambiguate real specular reflection motion. Existing vanilla SSR can overwrite miss fill; filtering final SSR would risk damaging real reflections.
- `rr.rs`/rrraw guide path holds normal/roughness and specular motion resources but is a separate RR stage; the reflection fallback being stabilized is not proven to coexist in the same render-grid/view/frame there. No integration by guessing.

## Integration contract; do not wire until independently verified
1. Capture a *fallback-only*, scene-linear exposure-normalized color texture with explicit pixel provenance and valid geometry. Preserve native hits/SSR; no blanket filtering. Copy history of original current estimate to separate resource—not recursively filtered. If history tap is invalid, output fresh estimate unmodified.
2. Bind current/prior normal+roughness (normal unit in common world coordinate frame), current/prior linear camera depth (meters), and verified prior correspondence in prior texel-center coordinates with **predicted prior-camera linear depth for that same world surface**. No direct comparison with current camera z because translation changes it. Surface motion alone cannot explain specular-image motion; roughness controls conservative strength. Dynamic/moving geometry with unverified prior depth must reject.
3. At acquisition verify frame/opaque viewport identity, render dimensions, camera capture association, exposure encoding, motion sign/jitter and coordinate convention, history generation. Require previous serial=current−1, same view and generation, adjacent capture, no reset/cut, exposure ratio <= 2^0.25. If any unknown: history disabled. Never substitute last camera from a different pass.
4. Use explicit new root signature, nine SRVs/two UAVs, distinct input and output, UAV ordering, ping-pong original fallback history and geometrical history; keep resources/descriptors until queue fence. Descriptor validation must precede GPU bind. For half-res, choose representative depth/normal from exact corresponding full-res geometry and reject mixed-footprint/edge; no blind resize.
5. Initial switch default OFF; record rejection counts and confidence, time cost, memory; standalone WARP test comparing CPU output, then same-frame GPU captured fixtures (opaque static/camera-pan, moving vehicle/disocclusion, windows/bed, near sky/depth edges, dynamic res, abrupt exposure/camera cut). Verify no native reflection changes; compare default static fill and opt-in output at matched cameras. Only publish after real GPU testing. At 1080p half-res, allocate per-resource bytes from exact formats; estimate memory and pass cost before implementing persistent buffers.

The HLSL uses straightforward independent read-only neighborhood gathers, no group-shared storage, and one write per pixel. The CPU reference uses 3x3 samples and strict compatible interpolation taps. This is an experiment, not a currently usable runtime switch.

### Optional actual neutral reflection fill

The existing non-DXR default writes a stable, screen-uniform neutral miss
estimate. Astinix's 0.9.2-a issue #18 and the maintainer's bright-window/bed
observations warrant a bounded alternative, not a claim that all such
artifacts have the same cause. `LARP_AMBIENT_REFLECTION_CONFIDENCE=1` now
selects a real runtime shader after the known opaque miss dispatch, only
with the established typed scalar depth slot and verified half-resolution
geometry. It gathers fresh local probes, rejects depth-discontinuous
neighbours, and only attenuates the old neutral estimate. Missing/invalid
evidence keeps the old safe fallback. Alpha/water and depth-free paths are
unchanged; no real roughness, motion vectors, normal buffer or ray hits are
inferred. The default/ordinary release and DXR paths are unchanged. The
extra fresh gather needs actual frame-time measurement.

The Python reference `neutral_depth_fixture.py` passed 1728 channel
assertions on the 64x36-to-32x18 depth-step scene. The Windows WARP harness
now compiles and directly dispatches the production neutral reflection
entry point on the corresponding typed UAV, with the same bounded
dark/bright probe input; that hardware-independent fixture is pending CI.
Actual scene visual quality remains a separate validation.
