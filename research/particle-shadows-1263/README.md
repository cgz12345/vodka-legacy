# Particle shadows restart policy — Continued #1263

Credit [Sinkleberg PR #1263](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1263/files), commit b97818dbce, upstream #1189 reports a mid-session crash after toggling particle shadows.
Reviewed exact source and found the same bool field/key at 0x5a9 in both
our released Legacy and optional Native catalogs. Both marked live,
PS5-Pro preset automatically enabled it. Adopt restart-only policy for
both runtimes, match frontend startOnly handling, remove auto-ownership
from Pro/legacy Pro inference; preserve already-persisted manual choice
rather than resetting the setting or globally forcing off. No lighting
shader, frame-generation, mesh, rendering or memory policy changes.
This removes the reported live-transition risk; does not claim the
underlying crash is fixed or particles physically tested. Does not alter
any other settings, current save, or normal start choice.

`restart.patch` SHA-256 `3c36ad6bd01ff88b60c764105a64b533f5605c0d5bd05ab7047431fffd6f0cb0`,
exact archive base tree `64254516e68f8eda12054fb2be9fb9eebf2bf8f0` →
`f38e58e26c1c60155ec1c54b179d57af3cb2c55c`. Strict whitespace and remote
byte equality verified. Tests exact bool field offset, unchanged choices
and start classification in both catalogs; real isolated Legacy settings
block application on/off/default (running value unchanged, saved value
changes, applied following reload; no queued live reset), existing
reflection and RT-local-shadow restart regression. Frontend full suite
includes new test that choosing Pro and leaving it never touches manual
on/off/default particle profile, plus existing metadata ownership test.
Workflow commit `c0c3aafec5de9739aacb0df2e73d1748e418c313` pending CI.
No external test package or official release.

## Initial catalog fixture correction

[First run 53235075649](https://github.com/cgz12345/vodka-legacy/actions/runs/53235075649)
failed the added catalog fixture's `def.at_launch()` assertion, not the
restart policy. The exact source defines `at_launch()` as output-size
settings passed solely by environment, not `When::Start` persisted fields.
Correct fixture now requires **not** at_launch, no environment override,
exact bool offset/choices and `When::Start`. HLE live-toggle/INI/reload
assertions unchanged. New patch SHA-256
`c3bf52516a3cbdc3710d276d660764120fce4b4eae5289e31731df849475319c`,
isolated tree `9579b806e71daeae6995ac9144517d3d911770ee`. Strict local
replay/reverse check passed. Corrected workflow
`b76eee6b9906659791b84fc5c717433f34101fa4` pending. Do not use the initial
failing test or prior prospective tree for combined qualification.
