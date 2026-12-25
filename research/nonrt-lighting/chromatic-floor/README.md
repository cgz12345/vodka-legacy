# Chromatic floor arithmetic study

Target: 0.9.2-a dry-day grey/white shadow appearance in public
[Issue #18](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8071440196).
The screenshots retain red car paint and warm direct sunlight, so
blind global saturation adjustment is not an appropriate first step.
See the report for exact visual observations and limitations.

The source under test is the reconstructed candidate for wrapper
48781ba0291b5df13038c95b5fe5bb5511f4238e, tree
2a0348b98be14bae03a85ac560e6e0e6fec7fd49. This study does **not** alter its
code, config, package, or any default. It uses deterministic synthetic
nonnegative linear-RGB radiance, not screen-encoded RGB samples.

Run:

```
python research/nonrt-lighting/chromatic-floor/energy_contract.py
```

## Why this experiment

- Current `TINTED_FILL` combines a componentwise max with an additive
  luminance fill. Even when the incoming RGB already meets the floor's
  luminance, 35% of the componentwise max can add energy to dim channels.
- A luminance-only floor can keep already sufficient RGB exactly and add
  only the missing luminance. The final diffuse componentwise maximum
  likewise creates surplus luminance when two differently colored
  contributions cross in different channels.
- The non-RT title probe component cap changes its chromaticity. A bounded
  mixture of the original cap and its hue-preserving rescale could keep
  precisely the old luminance while permitting part of the source tint.
  This changes RGB component bounds and must remain opt-in pending game
  visual testing, especially with noisy saturated probe inputs.
- The default stable specular miss is grey by design: min of room/recent
  luminance. An experimental tint can preserve that exact luminance,
  keep channel ratios within [0.75,1.25], and become exactly neutral
  when the normalized room/recent sources disagree.

## Results and limits

25,000 deterministic synthetic cases. Legacy tinted floor mean excess
0.99%, p95 6.90%, max 30.67%; among already-sufficient inputs it still
changes RGB in 25.51%. Legacy final merge (using the existing component
cap) mean excess 1.71%, p95 12.32%, max 32.47% over the required
max-luminance. The proposed luminance lower bound reaches exactly the
required luminance, and never brightens an already sufficient input.
Synthetic independent room/recent colors only admit a non-neutral
reflection tint in 12.13% of cases, while matching warm/cool sources
retain limited tint and neutral stays unchanged. New bounded probe
hue and stable tint have unchanged luminance to floating-point tolerance.
See `results.json` and the assertions for exact numbers.

These metrics establish arithmetic invariants, not the frequency of
visible bugs, a photometric calibration, WARP parity, improved gameplay,
or correct scene geometry. The next step after the current maintainer
test is a separate opt-in implementation, native WARP comparison, then
same-camera user visual evaluation. No current release change.

## Independent GPU arithmetic contract

`chromatic_contract.hlsl` implements the alternative floor, bounded probe
tint and stable miss tint as a standalone SM6.0 compute fixture. The
Windows WARP runner `warp_test.cpp` checks 4,104 cases (eight explicit
warm/cool/neutral/black/invalid cases and 4,096 deterministic random
cases) against independent double-precision C++ reference calculations
and the energy and ratio invariants, with an explicit fenced readback.
The 4,096 source-extracted C++ arithmetic checks also passed locally
under g++ C++17 with warnings treated as errors. Full Windows compilation
and GPU execution are tracked by the separate research workflow; neither
this shader nor the runner is wired into the game package under test.

## Opt-in prototype against the fixed 48781ba source

`runtime-opt-in.patch` is a separately stored, **unapplied** experimental
patch for source tree 2a0348b98be14bae03a85ac560e6e0e6fec7fd49 only.
It defines a potential developer switch `LARP_AMBIENT_CHROMATIC_LUMA=1`
(non-RT only), applies the tested arithmetic to diffuse floors/merge,
probe limits, depth-free safety floor, and stable miss/hold, while
retaining the old policy when the switch is off or compilation fails.
The runtime switch is **not** present in the current game download:
the patch is intentionally outside the source manifest pending validation.

The research workflow temporarily applies the patch to the pinned
reconstruction, extracts the actual optional ambient shader, immediately
reverses the patch and verifies the source is clean. It compiles the actual
CS 5.1 raise/reflect/bound/depth-free entry points and compares a
same-sequence synthetic lamp scene with the old tinted-fill/stable
profile. Other source trees skip this pinned experiment instead of
applying unreviewed changes. Changes to real-game quality, speed, HDR
color or art direction are not established by this fixture.

The standalone Windows [research CI 51820050681](https://github.com/cgz12345/vodka-legacy/actions/runs/51820050681)
completed successfully on 2026-12-25: **4,104 synthetic GPU arithmetic
contracts passed** with WARP; the same run also passed the current
candidate's native-format BLAS, software-BVH and exact guarded feedback
fixtures (69,120 channel checks). This is evidence for the standalone
math and pinned source fixtures, not the new runtime opt-in patch or
actual hardware/game rendering.
