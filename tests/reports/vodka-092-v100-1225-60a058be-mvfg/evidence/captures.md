# MVFG capture evidence index

All PNGs are 960x540 half-resolution captures (default LARP_CAPTURE output).

| run | mode | dir | valid in-world on-demand frames | selected in report |
|---|---|---|---|---|
| mvfg4x_cap | scene plane | capture/mvfg4x | 1429..1548 (21 frames) | 1447, 1500 |
| mvfg6x_cap | scene plane | capture/mvfg6x | 1400..1520 (21 frames) | 1430, 1507 |
| mvfg4x_bb | back buffer | capture/mvfg4x_bb | 1360..1471 (22 frames) | 1365, 1444 |
| mvfg6x_bb3 | back buffer | capture/mvfg6x_bb3 | 1336..1447 (22 frames) | 1336, 1447 |
| mvfg6x_bb2 | back buffer | capture/mvfg6x_bb2 | 1472 (1 frame; capture attempt 2) | (not selected) |
| mvfg6x_bb | back buffer | capture/mvfg6x_bb | none in world (capture attempt 1, trigger hit stale log; only 1..1024 power-of-two/title frames) | (not selected) |

Scene-plane frames were triggered by writing now every 0.35 s for 8 s after "MVFG frame generation: context made";
back-buffer frames in mvfg4x_bb / mvfg6x_bb3 by writing now every 0.3 s for 8 s after context made.
Triggers for these runs are in logs/triggers/<tag>-triggers.txt.

MVFG capture runs also wrote 2^k frames (1..1024) covering title/loading; those are not world evidence.
