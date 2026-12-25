# CI65: avoid feedback work without HWM writes

- The actual PREP_COMPACT shader has no HWM UAV, while PREP_FAST alone writes it. In compact-only batches, do not mark/transition the HWM buffer or request a readback just for unused feedback. Mixed batches retain the existing writes and transitions; previous writes on the same recording still get their closing transition/copy. No change to geometry, dispatch order, or adaptive sizing.
- Exact production mask test passes direct-only, compact-only, ordinary, mixed and high slot cases. Scoped Windows runtime/diagnostics test typechecks pass (27.87s / 27.79s). Native and real-hardware performance still unverified.
- Base 30d1505266f3fbe41a6134d0c0424ac67902fce3, output 9ce6d2f958cf89b35d0b5c7260185d4af7008c2f.
