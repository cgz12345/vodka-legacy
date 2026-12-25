# NoMesh launcher: shader preparation modes

The public GTX 1070 0.9.2-a report in
[Astinix #18](https://github.com/cgz12345/vodka-legacy/issues/18#issuecomment-8069051078)
had a 34.8-minute Full prepare step (25,752 new translations, 16,993
pipeline checks created, and 8,765 native mesh checks unsupported).
The game used the same translation signature but still created 58,146
startup PSOs without cached entries. This is not a simultaneous controlled
Fast/Balanced vs Full comparison.

Fresh Windows launcher configurations now start with **Balanced** rather
than Full. Balanced still translates shaders and warms compute plus
previously drawn graphics shaders. Fast only translates; Full also checks
generic pipelines and is retained as an explicit option. No existing
saved launch mode, profile, or old configuration default is overwritten;
the selection is still persisted and passed to the existing runner.
Linux/Proton initial policy is unchanged.

All 14 existing translated locale catalogs now explain the modes
accurately. Local frontend regression: 492/492 passed; TypeScript/Vite
production build succeeded. Windows backend has a fresh-profile selection
and explicit-mode persistence regression; native CI and real cold-cache
timing remain to be checked. The change does not promise a game FPS boost
or eliminate the first-time real PSO compilation.

The first Windows CI for this default change
([51804529008](https://github.com/cgz12345/vodka-legacy/actions/runs/51804529008))
passed runtime validation but failed one launcher regression: a fresh
Balanced configuration was incorrectly treated as an edited legacy
Default and renamed Profile 1 (647 passed, 1 failed, 11 ignored).
The follow-up persists a per-installation `balancedDefaultV092` marker
only for new Windows installations. Native profile migration, explicit
Default selection/deletion and frontend bootstrap all use that same
baseline. Old configs without the marker keep Full, explicit choices
remain stored, and fresh Balanced settings stay on Default until changed.
New native save/reload and profile-switch cases and a frontend save test
cover the distinction; Windows rerun remains required.

For development builds only, CI now caches Cargo registry index/archive
downloads (no compiled workspace outputs) and validates the normal
runtime before building and verifying the portable package. The optional
diagnostics/replay typecheck still gates overall CI success but follows
the early upload, so local playtesting does not wait for validation of
features absent from that normal package. Full runtime/launcher tests and
the separate formal-release workflow remain required and unchanged.
