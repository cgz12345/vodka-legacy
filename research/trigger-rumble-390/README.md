# DualShock 4 / SDL trigger-rumble fallback (#390)

Status: unpublished opt-in maintenance leaf 51. The official v0.10.2 source
archive (SHA-256 8b237914d25aefcf44ef7c0eafc6e24d3936a750149442df442d6872a6827ea2)
confirms the report's four-channel GameInput storage, but Sony's HID worker
reads only the body pair; the DS4 report has no trigger motors. SDL already
probes trigger support and ignores its trigger pair when unsupported. This is
source evidence, not a physical comparison of 0.9.2-a versus 0.10.2.
The weaker overall body vibration has not been explained or corrected.

This candidate independently implements a bounded fallback, inspired by
Momikas's report: `LARP_TRIGGER_RUMBLE_FALLBACK=mix` adds max(left,right)
once to each body motor with u16 saturation. No 2x trigger or 4x body
amplification. Unset, off, and unrecognized values retain stock behaviour.
Only actual DualShock 4 HID and SDL pads with a valid property handle
reporting no trigger capability are eligible; DualSense, supported SDL
trigger motors, XInput, and generic non-SDL HID are unchanged. Mute and
stale generation checks apply to both pairs atomically. Existing
USB/Bluetooth framing, stop/retry, and haptic modes remain unchanged.
The flag is runtime-only, excluded from shader blob and manifest identity.

Three exact CI tests exercise bounded/disabled/stale/muted requests,
actual DS4 USB/Bluetooth output byte positions and CRC (DualSense unchanged),
and SDL body output callback with and without trigger capability. Existing
manifest tests cover cache invariance. Windows CI is required; no physical
controller is available in this environment.

For future controlled physical acceptance, use the same DS4 USB device,
game build, route and in-game vibration strength, comparing off vs mix on
the identical candidate. Check engine/brake/road vibration, body-only
events, pause/menu, zero slider, mute/unmute, disconnect and reconnect.
Do not claim improved overall vibration or distribute this candidate
before authorization and physical results.

## Exact released source comparison: body-strength regression

Compared the two official source assets, not the wrapper trees:

- v0.9.2-a archive SHA-256 `e89ff4acd5aa9f2ef1ec01fa97a94baba40411dbb10c20211395bb3898006fc4`
- v0.10.2 archive SHA-256 `8b237914d25aefcf44ef7c0eafc6e24d3936a750149442df442d6872a6827ea2`

The native DS4 output conversion and HID report functions are text-identical.
SHA-256 of the UTF-8 functions (LF, no final newline):

| Function in gameinput/playstation.rs | Both versions |
|---|---|
| motor_speeds | `fa55a9105965c1216a8c76c92cbc5dff89054258924f804e35baf0e5b87d9d23` |
| rumble_report_with_lightbar | `472b628b88ae116767697ed52f4f145779dee3cdca19536c8b3cb18bddac176e` |

The stock title callback still clamps the two body floats independently to
0..1, multiplies by 65535 and casts to u16. The same Sony worker calls
`motor_speeds`, which returns the body pair unchanged for DS4 and applies
actuator strength only for DualSense. The old callback already dropped the
trigger levels when publishing its body request; it did forward them to the
PlayStation adaptive-trigger hook, but that is not hardware trigger rumble
on a DS4. Consequently the trigger fallback is a proposed enhancement, not
proof that stock 0.9.2-a physically drove four DS4 motors or that the new
body algorithm caused the weaker effect.

Real changes include the packed atomic-to-mutex four-channel mailbox, SDL
per-device trigger capability/slot binding and independent hold/stop timing,
plus the haptics startup policy: 0.9.2-a attempted PS5 PadHaptics group gain
on the exact title; 0.10.2 attempts it only when forced on or a DualSense is
present at startup, and otherwise uses the Xbox group's +8 dB actuator
playback compensation. The Sony worker's audio-carried branch explicitly
requires DualSense, so the latter does not by itself explain weaker DS4
motor bytes. Do not replace this policy globally or multiply all body
levels without evidence.

If the regression remains after the opt-in trigger fallback, compare the
same physical DS4 USB route, source/backend choice, title vibration strength
and actual body/trigger callback versus outgoing motor levels in both exact
release versions. Reported road/brake sensations cannot distinguish title
requests from driver/backend response or scheduling. No hardware test has
been performed and no new community test was requested.
