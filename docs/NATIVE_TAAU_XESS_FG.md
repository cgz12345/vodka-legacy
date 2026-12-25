# Native TAAU + Intel XeSS Frame Generation (development)

Adapted from [wienernoob's PR #202](https://github.com/cgz12345/vodka-legacy/pull/202).
The contributor's nested source patch is
`c6530f5d250fa232288260920ac2a244dd095a5a53e8a4ed5ee2bce74e4b179d`
(SHA-256). The original demonstrated the path on GTX 1660 Super at
1280×720 to 1920×1080. That is not a measurement of this 0.9.2 port.

## Use

In the launcher choose **Game Default (TAAU)** for Upscaler, **XeSS** for
Frame generation type, **2×** for Frame generation, then restart the
game. On NVIDIA/AMD the existing Intel library limit is 2×. Its SDK/runtime
and driver requirements are unchanged. No new experimental environment
variable, runtime download, or manual shader replacement is necessary.

Unlike the earlier patch, the 0.9.2 launcher does not force
`LARP_UPSCALER=off` on every native-FG launch: the modern title picker
already follows the saved native choice. An explicitly disabled external
upscaler in a developer's command line works as well. Existing profiles
and all other upscalers are left alone. Enablement is at startup; if
starting with an external upscaler, restart to activate native capture.

## Narrow integration

- Only the exact title compute shader `22f4971293b8fdcc` is eligible.
  Verify its root-table binding metadata, live depth `R32G8X24_TYPELESS`
  SRV at 32 dwords, `R16G16_FLOAT` motion SRV at 80 and
  `R16G16B16A16_FLOAT` output UAV at 160. Reject aliases, nonzero mip/plane,
  invalid dimensions or array/multisample geometry, replacement shaders,
  and inconsistent camera/projection. Use the contributor's known motion
  convention (previous minus current render pixels; scale one; zero
  external-upscaler jitter) only for that hash.
- Preserve deferred translation. Only its direct Dispatch/DispatchX
  takes the existing ordered external handoff, with the title camera
  captured before waiting. Other lists and commands remain deferred;
  no global `LARP_DEFER_LISTS=0`. A frame/reset crossing or unavailable
  camera discards the receipt. GPU copies and submitted-input ownership
  use the existing checked XeSS FG guide-copy path. No guessed indirect
  dispatch, missing metadata, or arbitrary native shader may generate.
- Retain the native resolve output extent through submission. A different
  HUD-less output refuses generation, and a change of native/external
  provenance or native output size resets the temporal signature.
- Invalid inputs leave a plain present, not a stale guide. The game log
  reports camera registration, first validated inputs, distinct refusal
  reasons, and the existing XeSS proxy's actual generated multiplier.

## Validation

Local isolated source-contract tests: exact hash, epoch/camera receipt,
typed geometry, output extent, startup selection, and selective dispatch gate, 6/6.
Full frontend tests 494/494, and TypeScript/Vite build passed. Exact
source replay and Windows runtime/launcher checks must accompany the
candidate. Neither WARP nor the earlier PR proves real title integration
on current V100/GTX1070/Radeon hardware.

For the developer's matched test, hold save/scene/settings/resolution
constant, warm the cache, then compare native TAAU with FG off against
the same settings with XeSS FG 2×. Separately compare XeSS upscaling with
FG off. Record exact build ID, real FPS/1% lows, output multiplier, and
the native-input validation log. Verify temporal texture breakup,
character cloth, wet foliage, UI, and cuts/loading. Do not infer FG
success from the requested multiplier alone and don't burden ordinary
players with repeated tests.

The periodic XeSS FG meter includes `input_receipts`, separating actual
missing/stale submissions, native output mismatches, invalid camera or
guide data, SDK failures, accepted tags and history resets. These
counts are diagnostic, not a change to frame generation behavior.
