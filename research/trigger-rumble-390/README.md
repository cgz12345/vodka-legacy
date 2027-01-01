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
