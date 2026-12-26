# attempt0-title-only (not a builder test)

First launch of the M8 package (`2026-12-26T10:10:27Z`, pid 5392) did not reach the world and never triggered the builder probe dispatch path; it was not a GPU hang.

- harness invoked WITHOUT `--focus`: Enter was posted with PostMessage only (`enters=95`), the game window never took the key; the title screen stayed up until the start timeout.
- `foreground_ok` was not present in the show record (key absent), unlike bvh1 where it is `true`.
- builder probe registered at startup only (`queued spilled compute pipeline`=53), `native BVH pipeline lookup`=0, `verified spilled builder raw-memory bind allowed`=0.
- GPU stayed at title frames; util never rose; no DRED/device removal in this attempt.
- terminated via start timeout: `timeout=true returncode=null total_seconds=405.2 title_seconds=7.3`; process was ended with taskkill, no crash.
- key harness log:

```
[bvh1] launched pid=5392 at 2026-12-26T10:10:27Z
[bvh1] title screen reached at +7.3s (elapsed_us=1010569)
[bvh1] window show: {'visible_before': True, 'style_before': '0x14cf0000', 'visible_after': True, 'style_after': '0x14cf0000'}
[bvh1] start timeout after 400s
[bvh1] done rc=None total=405.2s
```
