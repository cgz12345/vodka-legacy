# Retain camera-cut history reset for optional Frame Warp

Upstream [Continued PR #1255](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1255),
head `ecafd99aea41d5430db5c7eaa7e51c8b2dc07f55`, base
`180d6c2a7e8df7051b4088494b3265021efcb397`, reviewed diff SHA-256
`7a4f7b588338f74a806eca7c14e889f96d55761c76e476d28de4093de9d4eaac`.
Changes only Native in upstream. Author reports RTX 4090 offscreen NGX
feature-15 Reset sequence 0,0 before fix and 1,1 after a skipped cut on two
warm slots, then zero again. The hidden-window landmark present failed
identically on both builds, and no in-game cutscene or AMD test is claimed.
No device removal attribution.

Exact released Legacy 0.10.2 also has optional feature 15, default off.
Its CPU pose tracker declines a cut frame, but unlike current upstream Native,
Legacy's NGX evaluate did not explicitly set the SDK Reset key at all.
There are independent direct and two margin states (each margin state lives
behind its own fence-leased Arc). A Native slot iteration is not a correct
direct port.

The independently adapted, **default-off** experiment
`LARP_FRAME_WARP_RESET_EPOCH=1` publishes a non-owning monotonic epoch
on consumed, current submitted inputs with existing reset/signature-reset,
explicit submitted miss, existing input invalidation and mode transition.
It does not publish a new history reset merely from an abandoned recording.
Each live direct or margin NGX instance captures the epoch at evaluation,
sets Reset when its own last accepted epoch differs, and acknowledges only
that captured epoch on successful SDK return. Newly created/recreated
features start unacknowledged. Skipped evaluations do not acknowledge.
No new feature allocation, reference, lock, wait, eviction or GPU dispatch;
SDK key and all ordinary behavior remain untouched while the flag is off.
A successful SDK return is not proof of GPU completion.

No change to the existing predictor, FrameID sequence, SDK present IDs,
input guards, XeSS/FSR/TAAU/FG history semantics, shader code, or cache keys.
This is not the XeSS render-clock experiment from #18. It cannot prove the
remaining lighting problem or a performance improvement, and the existing
FG paths may have separate camera-cut policies.

Patch SHA-256 `ed7510155753965bde4af2115675160a6558802f37fc7d6119ee3cd878da1604`,
official source tree `64254516e68f8eda12054fb2be9fb9eebf2bf8f0` to
`3d7f683e9ae2f76e4f8a00efeb626169401bf7a9`. Exact reverse-check and
whitespace check successful; independently checked clean application to the
22-leaf official-based integrated candidate, but not included there.
The [Windows CI](https://github.com/cgz12345/vodka-legacy/actions/runs/53220852021)
tests distinct feature state, skipped cuts, failed and delayed acceptance,
recreated feature and disabled mode, existing missed-present and FG/margin
safety, then typechecks the actual application. Actual NGX device/hardware
test is still required; no public package or release.

### Independent Windows CI receipt

Run 53220852021 succeeded. The exact source archive-to-tree reconstruction,
all seven individually selected GPU-library tests (one actual test executed
per selection; no failures or ignores), overlay suite and ordinary title
application `cargo check --locked -p larp --bin vodka` passed.
Artifact 18434206986 SHA-256 `3d9d7241dcbbf00b157be061b1e3a3a8cdfc10a06be3fb5252e89755810c4b1e`
was downloaded independently; all four ZIP entries had valid CRCs; source
commit `92e00cf8b79d2788898cd4a1200b0777ae06de08`, exact tree
`3d7f683e9ae2f76e4f8a00efeb626169401bf7a9` matched. This is log-only,
not a package or actual NGX-device run. No release or hardware claims.
