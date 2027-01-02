# Missing game shader archive preflight — Continued #1264

Credit [Sinkleberg PR #1264](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1264/files), commit 811cf3fc82.
Upstream #1213 startup failure report: missing shaders.rpf manifests as an
unhelpful runtime error. Reviewed public source diff; its separate new Native
runner does not exist in archived 0.10.2. Our 1.1.3-derived launcher shares
Runner::launch for Play and Prepare, including optional native command;
actual Linux path is normalized by the selected-game LaunchContext. Prior
PC Setup listed only appdata0.rpf and ttdb_graphics.ttpf, whereas runtime
shader manifest preparation names shaders.rpf.

Independent adaptation on exact official source: add shaders.rpf to PC
Setup and use a consistent archive presence probe in actual Play/Prepare
before any cache creation, save backup, profile change or child launch.
Leave Profile, file selection and synthetic export alone. Windows retains
existing validation of the selected title folder. Linux case-sensitive host
can accept a case-variant regular file from Wine/Proton path; otherwise
require file rather than directory. No file opening, game content copy,
cache deletion, access escalation or download. Not a hash/content
integrity verifier. Existing localized "Missing: {0}. Re-copy your game dump."
used for genuine absence/non-file; separate filesystem errors propagate.
Tests cover missing and directory, restored regular file, untouched
unrelated fixture, PC Setup missing each startup file and localized frontend.

`preflight.patch` SHA-256 `7892b227962fdc387e89e3ba14958536a9ae130089de65d8b6c95f504d190341`,
exact archive tree `64254516e68f8eda12054fb2be9fb9eebf2bf8f0` →
`7b4e3087dcef7aa7bc4154ae3d4ea6f9f6f6bc56`. Verified strict whitespace,
reverse and remote patch byte equality. First [53234763392](https://github.com/cgz12345/vodka-legacy/actions/runs/53234763392)
Linux exact source extraction and standalone actual presence function test
passed (missing/directory/regular/case variant), artifact 18439806530,
CRC and SHA-256 `b2218975450f6c7909c46773d63196582d7e7d6a7832d8c5d5ecb4951a486593`
verified, one exact test passed. This is not a full Linux launcher build.
Windows setup failed due a wrong path, not a code/test failure; corrected
workflow commit `62e05cde87797939661d0ef4e68af348d249fc1b` in
[rerun 53234866745](https://github.com/cgz12345/vodka-legacy/actions/runs/53234866745).
Pending exact Windows launcher regression and frontend checks. No release.

## Corrected full independent results

Both jobs in [53234866745](https://github.com/cgz12345/vodka-legacy/actions/runs/53234866745)
passed. Windows artifact 18439184087 SHA-256
`086b71a19bf0459fa293f72d85ea86213332222df7455417bc30e6d104cdc2ba`,
three ZIP members CRC-verified. Exact source `56860c16e5d712b4a6e43888694ab09f505a4a58`,
tree `7b4e3087dcef7aa7bc4154ae3d4ea6f9f6f6bc56`. All three required exact
backend tests ran and passed; 564/564 frontend and build succeeded.
Linux artifact 18439997695 SHA-256
`427dd7702112a4962c0264d95fe70d31b67efadc4c25a6dc2f4159fc9f387b05`,
ZIP CRC and actual presence-function one exact test passed. No claim of
full Linux launcher build or title runtime. Eligible for next combined
candidate after current package verification; no official release.
