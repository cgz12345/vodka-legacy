# Fixed receiver, changing camera: world surfel research

This CPU experiment is separate from the real 48781ba game candidate.
The fixed synthetic receiver and camera positions are in a square scene
with 384 colored Lambertian radiance patches, including a warm light panel
and a box occluder. Only observations in the camera frustum and not
blocked from the camera enter a bounded world-position/normal cache.
True receiver irradiance uses geometric weights and exact synthetic
occlusion. No texture, game binary, inferred light source or real GPU
performance is involved.

Run `python view_turn_fixture.py`, or with `--out results.json`.
The initial complete cache, bounded partial cache, and unobserved
changing-light case deliberately distinguish best-case from failure:

- Full static oracle (512 entries, 100-frame age, 72-frame full-turn
  warmup, 91 measured frames) has 100% contributing coverage by
  construction. Cached observed+exact-occlusion RGB agrees to FP
  tolerance with oracle; screen-only observation misses most radiance.
  This ideal case is **not** a predicted game-improvement percentage.
- Capacity 128, age 24 frames, ten warmup views: mean known geometric
  weight coverage only 38.74%, minimum 28.21%. Known-only RGB error
  remains 63.16%, albeit below the screen-only fixture's 76.80%; there is
  no safe way to assume unseen radiance or full city coverage.
- Changing an unseen warm panel while old observations remain live can
  overstate the reference luma by 12.84%. A known epoch reset prevents
  that excess, but temporarily loses coverage. Actual game material
  emissivity changes do not currently have a proved cache epoch.
- Treating pre-exposed observations as fixed world radiance, despite
  synthetic exposure varying with yaw, gives 20.67% RGB error in the
  fully warmed static test. Exact synthetic exposure normalization
  removes this arithmetic error. The game's cache radiance/exposure
  domain must be established from the actual title resource before
  applying any normalization.

A practical next design is a bounded GPU world-position/normal surfel
cache with exact frame/camera source, explicit confidence/age, world
lifetime/invalidation, and established exposure-domain receipts. Use
the existing software/native BVH only for confirmed occlusion, and
retain a safe screen-space fallback when data are partial or uncertain.
The four-anchor world reflection path currently in the candidate is a
different, sparse approximation. Do not label the world cache or this
synthetic oracle as full ray-traced lighting, and do not change the
candidate until the maintainer's current real hardware report.
