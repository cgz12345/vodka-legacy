# 本地重建 35088bb（BUILD-ID `c3a27319f009-20261226134219`）V100 手动试玩：BVH 关闭的首局 device removed；开启 `LARP_TITLE_BVH_SSGI=1` 后原生 builder 已 dispatch，但 exact CPU TLAS 输入被拒、首个世界提交 GPU 卡住，两局均在 card wait 中 `0xC0000005` 写 0 崩溃

**日期**：2026-12-26（UTC 13:42 前后完成本地构建；14:00–14:12 三局手动试玩） · **主机**：Tesla V100-SXM2-16GB（16384 MiB，驱动 582.78，RT tier 1.0，`--console series-s --card-budget 14848`） · **前一份报告**：`tests/reports/vodka-092-v100-1225-931933fd-m8-retest`（commit `dfda954`）

---

## 0. 结论摘要

| 会话 | 配置 | 进入世界 | 实际退出状态 | 结果 |
|---|---|---|---|---|
| **1 `20261226-220017`**（pid 36792） | **BVH 全关**（`TITLE_BVH_SSGI=0`、`BUILD_PROBE=0`、`QUERY_STATS=0`）、FG off、`SSGI_BITMASK=1`、`REFLECTION_CONFIDENCE=1`、`EXPOSURE_WAIT=1`、**未设 `LARP_D3D12_DRED`** | **是**（约 2.5 min；世界内 16–20 fps，draws/frame ≈ 6.5k–10.5k） | `rc=2289696773 (0x887A0005)`，`DXGI_ERROR_DEVICE_REMOVED`（241 s） | `device removed while checking relay fences ([u64::MAX,u64::MAX]) … submission=44391 queue=graphics target_fence=45935 … no GPU diagnostics requested`；提交 44391 共 25 lists；**该局没有开 BVH（助手按无 BVH 基线启动）**，不是 BVH 证据 |
| **2 `20261226-220606-bvhssgi-fg2x`**（pid 24380） | **`LARP_TITLE_BVH_SSGI=1`**、`BUILD_PROBE=0`、`QUERY_STATS=1`、`LARP_D3D12_DRED=hw`、`LARP_TITLE_BVH_DRED_MARKERS=1`、**XeSS FG 2x**（`LARP_FRAME_GENERATION=2x`、`LARP_FRAME_GENERATOR=xess`） | **世界首帧 5706 开始但未完成**（无完成的世界帧、无 `in the world` 报告） | `rc=3221225477 (0xC0000005)`，unhandled AV `write 0x0` @ `larp-image-b99f876b74d4a77f.dll+0x23cf683`（139 s） | builder：`queued spilled` 53（52 唯一）、`pipeline lookup ready=true` 17（7 唯一）、`raw-memory bind allowed` 19、`direct compute dispatch recorded=true` 17（count 1→4096）、CPU call returned 17；**TLAS 输入被拒**：`exact CPU TLAS source refusal reason=UnprovenCpuOwnership`（count 1,2,3,4,8）+ `input receipt event=PreflightNoCpuSource` 18 / `NoMatchingPreflight` 3；**`scene_ready`/`known_opaque_hits`/`SSGI partial native BVH opaque occlusion dispatched` 均 0 条**。世界提交 **22826 / fence 23999（30 lists）** 卡住：`card wait 1: … reached 23998 of 23999 wanted`，list 15 的 29 条管线里含 **26/52 spilled、19/19 raw-memory、7/7 lookup**；`stall: no frame begun for 20 s (frame 5706)`、`larp-relay CardWait 7625 ms`、`freeze: frame 5706 has not ended after 20066 ms`；`unhandled … card wait under way: 18 s`；Breakpad 上传 50,397,269 B minidump；**无 device removal 行、无 DRED 报告** |
| **3 `20261226-220928-bvhssgi-nofg`**（pid 6820） | 同会话 2，但 **FG off**（`LARP_FRAME_GENERATION=off`，其余相同） | 同上（首帧 3089 开始但未完成） | 同地址、同调用链的 `0xC0000005`（121 s） | 同一套回执计数（`raw-memory bind allowed` 21、lookup 17 行 6 唯一）；世界提交 **12358 / fence 13041（30 lists）** 卡住：`reached 13040 of 13041 wanted`，list 14 含 **26/52 spilled、19/21 raw-memory、6/6 lookup**；`card wait … after 5 s` 14:11:07.997 与 `after 20 s` 14:11:23.703；`stall 20 s (frame 3089)`、`CardWait 9252 ms`、`LineWait 0xa 9252 ms`、`freeze 20085 ms`；`unhandled … card wait under way: 19 s`；Breakpad 50,397,269 B；**无 DRED 报告** |

**一句话**：本地重建的最新提交（源码树 `35088bb5…`，含 `maintenance-raw-fault-snapshot.patch`、`maintenance-global-cas.patch`、`maintenance-raw-order.patch`）在 V100 上开了 `TITLE_BVH_SSGI=1` 后，**原生 BVH builder 管线确实排队、查询并在世界首帧被 dispatch 记录（count 到 4096）**，但 **exact CPU TLAS 输入两次都因 `UnprovenCpuOwnership` 被拒**，没有任何 `scene_ready=true` / `known_opaque_hits` / `SSGI partial native BVH opaque occlusion dispatched` 回执；紧接着世界首帧提交在 GPU 上卡住（relay `CardWait`，与 M8 builder-only 的 30-list 首帧提交卡住同构），约 18–19 s 后进程在 `larp-image-b99f876b74d4a77f.dll+0x23cf683` 以 `0xC0000005 write 0x0` 崩溃，**与是否开帧生成无关**（FG 2x / FG off 两局同样是该地址）。未开 BVH 的首局则在世界内正常跑了约 2.5 min（16–20 fps）后以 `0x887A0005 device removed` 结束（该局未请求 DRED）。**三局都没有把 screen-only 回退、clean miss 或任何回执当作成功；本轮不是 BVH SSGI 集成成功。**

---

## 1. 候选与制品核验（本地重建，替代 GitHub CI）

按用户要求「直接让本地 AI 编译最新提交，不用等 GitHub」：**没有下载 GitHub artifact，也没有等待 CI**；在 `C:\v100-work-raworder` 按 `.github/workflows/native-bvh-raw-order.yml` 的步骤本地重放（`git archive 72fb6f4` 取 wrapper、七个 stage 的 `test_stage.py` + `stage.py`、`prepare-vodka092.py --ledger`、`fetch-ffx.ps1`、`build-release.ps1`、`verify-vodka-package-coherence.py`、`verify-vodka-symbols.py`）。四项新着色器测试按要求未在本地重跑（GitHub 已通过）；完整性能矩阵未重跑。

| 项 | 要求 / 依据 | 实际 | 一致 |
|---|---|---|---|
| 仓库提交 | `cgz12345/vodka-legacy` `vodka-dev` 固定提交 `e74154a631e110179057dcc5ca38d166a2659f2b`（"Correct raw global scalar-base addresses and UAV group fences for native BVH"） | 本地 `origin/vodka-dev` = `e74154a`，`git reset --hard` 后工作区 clean 再重放 | 是 |
| 最终源码树 | `35088bb512e26ebe95498c8826fe7be4efb426cf` | `candidate092.json`：`source_tree=35088bb5…6cf`（ledger 对照通过）；`source_commit=c3a27319f0099e49e52654091de5201799847f3a` | 是 |
| 阶段 / 补丁 | `maintenance_stage=isolated-v100-native-bvh-raw-order`；`production_ready=false` | 同名；`post_patches=132`（M8 为 129，+`maintenance-raw-fault-snapshot.patch`、`maintenance-global-cas.patch`、`maintenance-raw-order.patch`，末项 sha256 `3fb88d01a243ca7111d77f66236f093c04b8592e6933f2016b40956688a00a38`）；`hardware_test_base=31a6e81a…`、`hardware_test_wrapper=68a476d7…`、`candidate=true`、`shader_cache_identity=source-only` | 是 |
| BUILD-ID | 本地构建产出 | `c3a27319f009-20261226134219`（`play/BUILD-ID.txt` 28 B，sha256 `b41866ad…a7c49`） | — |
| 外层 ZIP | 本地产物 | `vodka-candidate/dist/vodka-win64.zip` **58,919,916 B**，sha256 `7ec1b7820de2957c2cf590d709b66bc9904840a872f6cfc05d8be3f2e9962208`，与包内 `SHA256SUMS.txt` 一致；360 项，解压 104,343,320 B | 是 |
| EXE / 启动器 | 本地产物 | `vodka.exe` 39,923,712 B，sha256 `ddf555ee561c38838188d121d7b3dc06d3f54822204e7dd639009566baf9ad89`；`vodka-launcher.exe` 21,377,536 B，sha256 `5afa19925420c4b299db3e2106f51f9b85ba942118c617fc01af1622b41601a1`（与 `play/` 解压实测一致） | 是 |
| 符号 | PDB 核验通过 | PDB GUID/Age `75dd1685-78bd-434f-a0ee-f3c4833956b9/1`，pdb sha256 `b6b1fb5cc1797b225e7a0b13893ccfbfae697cf1b4798ef1d5ab24a86d2e8d9`（`verify-vodka-symbols.py` OK，`artifact/vodka-symbols.json`） | 是 |
| 着色器 | 全新、不沿用旧缓存 | `shader-replace/` 共 **342** 个文件（`fresh-shaders/` 从 `target/shader-replace` 复制）；packaged 与 launcher/runtime 一致性 `verify-vodka-package-coherence.py --stage unpacked --fresh-shaders fresh-shaders --build-id c3a27319f009-20261226134219 --source-keys-only` → OK（"Verified matching launcher/runtime build … and 342 shader files"） | 是 |
| 内嵌 VIrage | 固定哈希 | `virage-v0.7.3.legacy1-win-x64.zip` sha256 `fc12a27c…3ccb6f` OK、`virage-v0.7.3.legacy1-source.zip` sha256 `a85bd44d…1f646b` OK（run `51838008063` artifact `17869320208` 下载比对，`artifact/candidate092.json`） | 是 |
| 运行时 | 本包脚本拉取验签 | `scripts/get-runtimes.ps1`：D3D12 Agility、DLSS、Streamline、MFG、FSR、XeSS SDK 3.0.2、SDL3.dll（`logs/local-get-runtimes.log`）；`tools/fetch-ffx.ps1` 拉取 FidelityFX SDK v2.4.0（commit `7539ae8bc`…，13 文件，`logs/local-fetch-ffx.log`） | — |
| 工具链 | — | Rust `1.98.1-x86_64-pc-windows-msvc`、`dxc` `C:\VulkanSDK\1.4.363.1\Bin\dxc.exe`、node `v22.23.4`（工作流写 24，本地 22 可用）、pnpm `10.34.10`、Python 3.13.14、20 核 | — |
| 本地构建 | `./scripts/build-release.ps1 -SkipInstaller -CpuBaseline x86-64 -DeveloperSourceKeysOnly -VirageBundleDir …` | `BUILD_RC=0`，8 分 38 秒（`logs/local-build-release.log`）；`logs/local-maintenance-{5,6,7,8}-test.log`、`local-raw-fault-crash-snapshot-test.log`、`local-native-bvh-global-cas-test.log`、`local-native-bvh-raw-order-test.log` 全部 OK；`artifact/verification.txt` 为本地核验摘要 | — |

说明：`build-info.json` 记录以上逐项哈希；`artifact/` 下为本地构建的 ledger、SHA256SUMS、verification.txt、vodka-symbols.json 与 BUILD-ID；**没有使用任何旧 EXE / 旧着色器缓存**（`cache` 指向新建空目录 `C:\v100-caches\raworder-35088bb`；会话 2 启动时 `shader_misses=5598, loaded_with_blob=5435`，会话 3 才复用本候选自己生成的缓存 `shader_hits=3747, shader_misses=0`）。

---

## 2. 隔离与方法

- **隔离根**：`C:\v100-work-raworder\raworder-35088bb`（`play/` = 本包解压 + 运行时；`runs/play/` 手动试玩；`logs/`；**不在** `D:\GTA6.CYBERLEEK\test-1225` 下）。**缓存**：`cache` 为 junction → `C:\v100-caches\raworder-35088bb`（新建空目录）。**存档**：首次启动把共享只读主本 `test-1225/shared/data-master` 复制为 `runs/play/data`（`7952987A`），三局共用同一份隔离存档副本；**原游戏目录 `D:\GTA6.CYBERLEEK\GTA6.Xbox.v1.0.2.1-CYBERLEEK` 与共享主存档未写入**（`LARP_GAME_DIR` 只读指向）。
- **启动方式**：本轮为**手动试玩**，用 `raworder-35088bb\play_raworder.py`（`D:\GTA6.CYBERLEEK\Play-RawOrder-35088bb.cmd` 封装），不是 `harness2.py` 的测量矩阵。命令行 `play\vodka.exe run --execute --console series-s --card-budget 14848 <游戏 exe>`；清空父进程 `LARP_*`/`LMB_*` 后设 `LARP_HOME=runs/play`、`LARP_DATA_DIR=runs/play/data`、`LARP_GAME_DIR`、`LARP_CACHE_DIR=cache`、`LARP_SHADER_REPLACE=play\shader-replace`、`LARP_XESS_PATH=play\xess`、`LARP_FSR_PATH=play\fsr`、`LARP_BENCH_CSV=runs/play/sessions/<stamp>/bench.csv`；公共环境 `LARP_ADAPTER=V100`、`LARP_ALLOW_NO_RT=1`、`LARP_SKIP_SHADOW_MESH=0`、`LARP_PROMPTS=auto`、`LARP_DSP_REVERB=1`、`LARP_LANGUAGE=zh-CN`、`LARP_LAZY_PIPELINES=1`、`LARP_LOG=info`、`LARP_RT=off`、`LARP_RT_MISS=1`、`LARP_RESOLUTION=1920x1080`、`LARP_UPSCALER=xess`、`LARP_UPSCALER_SCALE=balanced`、`LARP_AMBIENT_{EXACT_DEPTH,WORLD_VISIBILITY,WORLD_DIFFUSE,WORLD_CACHE,SSGI_BVH_REQUESTS,HISTORY,ONCE,STABLE,TINTED_FILL}=0`、`LARP_AMBIENT_{SSGI_BITMASK,REFLECTION_CONFIDENCE}=1`、`LARP_EXPOSURE_WAIT=1`、`LARP_DISPLAY_MODE=borderless`。启动器只负责置前窗口、不驱动按键；三局进入游戏所需的 Enter 由助手在窗口置前后通过 `PostMessage` 发送（无自动脚本按键）。
- **三局差异（env.txt 原文见 `runs/play/<会话>/env.txt`）**：

| 项 | 会话 1 `20261226-220017` | 会话 2 `20261226-220606-bvhssgi-fg2x` | 会话 3 `20261226-220928-bvhssgi-nofg` |
|---|---|---|---|
| `LARP_TITLE_BVH_SSGI` / `BUILD_PROBE` / `QUERY_STATS` | `0 / 0 / 0` | **`1 / 0 / 1`** | **`1 / 0 / 1`** |
| `LARP_D3D12_DRED` / `LARP_TITLE_BVH_DRED_MARKERS` | **未设 / 未设** | `hw / 1` | `hw / 1` |
| `LARP_FRAME_GENERATION`（/ `GENERATOR`） | `off`（未设 generator） | **`2x`（`xess`）** | **`off`** |
| 其他 | 同上公共环境 | 同上 | 同上 |
| 窗口（置前） | `Americas` 1568×912，+6.1 s | `Americas` 1621×912，+4.6 s | `Americas` 1621×912，+5.6 s |

- **GPU 检查**：测试前 `logs/pre-gpu.txt`（UTC `2026-12-26T13:5xZ`）：`112 MiB / 16384 MiB / 0 %`；compute apps 仅 PID 2252 `EpicGamesLauncher.exe`、PID 3620 `EOSOverlayRenderer-Win64-Shipping.exe`、PID 2692 `[Insufficient Permissions]`（无量化/本地 AI 占用）。**运行后**：三局结束无 `vodka.exe` 残留；之后用户重新启动了本地 AI（`strata.exe` PID 5036、`strata-vision.exe` PID 41280、`strata-desktop.exe` PID 7536，`nvidia-smi` 显示 `14409 MiB / 16384 MiB`），**与本测试无关**，未终止任何第三方进程。
- **如实披露与要求对照**：
  1. **轮次顺序与原要求不同**：原指令要求「先实测 builder-only（`BUILD_PROBE=1, SSGI=0`），成功进入世界才进行第二轮 `SSGI=1`」；实际执行中用户在首局前改为「直接让我玩」，助手先以**无 BVH 基线**启动会话 1（用户本意是要试 BVH，这一点已在对话中确认是我的执行偏差）；随后直接以 `TITLE_BVH_SSGI=1` 启动会话 2。**单独的 builder-only（`BUILD_PROBE=1, SSGI=0`）轮次未执行**。
  2. 会话 2 以 `0xC0000005` 崩溃后，为隔离“是否帧生成导致”补跑会话 3（同一 BVH 配置、FG off）；这是针对新配置 `TITLE_BVH_SSGI=1` 的唯一一次隔离复核，**不是重复旧测试、也不是对旧包的复测**。
  3. **失败即停**：三局均为用户试玩、崩溃/移除后进程自行退出；未在同一配置上反复重跑，未跑 harness2 的 `--warmup/--measure` 性能矩阵，未重跑四项新着色器测试与完整性能矩阵。
  4. 会话 2/3 未写出 device-removal，而是直接 `0xC0000005` AV，因此**启用了 DRED 但没有 DRED 报告输出**；会话 1 未启用 DRED，日志自称 `no GPU diagnostics requested`。三局均 **0 条 `raw directory fault snapshot`**。
  5. 未做任何 release/标签、未上传游戏文件。

---

## 3. 三局时间线与证据

（时刻均为 UTC；本地 22:xx 为 UTC+8。原始 `err.txt` 见各 `runs/play/<会话>/err.txt`，关键行摘录见 `evidence/session{1,2,3}-key-lines.txt`。）

### 3.1 会话 1 `20261226-220017`（pid 36792，无 BVH 基线，FG off，未设 DRED）

| 时刻 (UTC) | 事件 |
|---|---|
| 14:00:17.654 | 启动（`[play] launched pid=36792 build=c3a27319f009-20261226134219`） |
| +6.1 s | 窗口 `Americas` 1568×912 `borderless`，置前成功；`LARP_LOG=info` |
| ~14:00:42 起 | 助手发送 Enter，标题画面进入加载（`bench.csv` 共 7,620 行，`elapsed_us` 0→232.5 s） |
| 14:01:24.500 | `session watch minute 1: no second of it in the world`（加载期） |
| 14:01:54.480 | `ambient SSGI: experimental visibility bitmask requested (8x32 sectors)`（SSGI bitmask 生效） |
| 14:01:56.817 | `freeze: frame 4308 took 2608 ms; longest waits: PipelineWait 101 ms …`（**加载期管线编译单次，非 GPU 挂死**） |
| ~14:01:54–14:01:58 | 世界进入；标题栏自 `+101 s` 起 `draws/frame` 7914→9646（共 23 个 ≥6000 draws 采样：13–23 fps、6484–10505 draws、57.8–62.8 ms/frame） |
| 14:02:25.407 | `session watch minute 2: in the world 20.6 fps with 7.0 ms a frame waiting for the GPU; card's own in use 6516 (+5327), budget 15376 …` |
| 14:03:25.635 | `session watch minute 3: in the world 19.0 fps with 1.3 ms a frame waiting for the GPU (best minute 20.6 fps)` |
| 14:03:49.615 | `session watch: scene break 1 (16 s with under 500 draws a frame: a load, a menu or a cut to black) and 20 s of the world since: before it 20.4 fps … after it 17.8 fps with 5.0 ms` |
| 14:04:16.629 | **`ERROR device removal: collecting DRED data` → `device removed while checking relay fences ([18446744073709551615, 18446744073709551615]); retirement graphics=unknown, compute=unknown; submission=44391 queue=graphics target_fence=45935 completed_at_check=unknown; no GPU diagnostics requested`**；`device removal: the submitting thread was preparing a submission (2 submissions started and not finished), of 29 lists, for 3.8 ms; pipelines: no creation running; objects let go at once 115980 and after a running submission 2211735` |
| 14:04:16.630 | 25 条 `in the line at the failure, submission 44391 (graphics queue, fence 45935), list 0..24 (1..25 of 25 as they run)`；`larp: host GPU failure: device removed while checking relay fences …`；`rc=2289696773`；`crashes.log` 3 个 block（`unix time 1798293856, process 36792`） |
| +241 s | 进程退出 |

- `bench.csv`：7,620 行、232.5 s；`frame_us` p50 17,981 / p95 63,450 / p99 67,462 / max 2,563,402 µs（含标题/加载期帧，**不作为性能结论**；世界内标题栏采样 13–23 fps）。
- **错误行** 29 条 ERROR（全为设备移除相关）；`stall`/`card wait` 0 条；`stalls.log` 中本局无条目（4 条旧记录属更早进程：frames 2556/2486/2604）；`raw directory fault snapshot` 0 条；`DRED` 相关 0 条（未启用）。
- 判断：这是**无 BVH** 路径在世界内正常渲染约 2.5 min 后的 `device removed (0x887A0005)`；因未请求 DRED，**无移除原因码、无 breadcrumb、无 page-fault 数据**，无法判断是 GPU 挂起触发 TDR 还是其它原因；显存日志约 6.5–6.8 GB / 15376 MB budget（非 OOM）。**不作为 BVH 证据**。

### 3.2 会话 2 `20261226-220606-bvhssgi-fg2x`（pid 24380，`TITLE_BVH_SSGI=1`、`QUERY_STATS=1`、`DRED=hw`、`DRED_MARKERS=1`、FG 2x XeSS）

| 时刻 (UTC) | 事件 |
|---|---|
| 14:06:06.635 | 启动（`pid=24380`，`BUILD-ID c3a27319f009-20261226134219`） |
| +4.6 s | 窗口 `Americas` 1621×912 `borderless`，置前成功 |
| 14:06:07.393 | `WARN bvh: experimental native title BVH builder probe: original calls and allocations preserved; raw rendering walkers disabled`（`SSGI=1` 走同一 builder 探针路径） |
| 14:06:07.403 | `DRED indexed builder breadcrumb contexts requested`；`device-removed data (DRED) on (LARP_D3D12_DRED): auto-breadcrumbs and page faults are recorded …` |
| 14:06:11.215–17 | `native title BVH builder probe: queued spilled compute pipeline shader=…` **53 行（52 唯一）** |
| 14:06:11.673 | `XeSS frame generation: its swap chain presents version="1.3.1" asked=2 most=2 multiplier=2`（FG 2x 生效；随后 19 条 `XeSS frame generation: 60.0 presents a second, 60.0 pictures shown …`） |
| ~14:06:26 | 助手发送 Enter 进入加载；`bench.csv` 5,689 行，`elapsed_us` 0→95.8 s |
| 14:07:12.425 | `session watch minute 1: no second of it in the world`（加载期） |
| 14:07:44.665 | `mesh_emu: mesh emulation runtime buffers ready arenas=4 arena_mb=112 output_mb=32 …`（世界资源就绪） |
| 14:07:47.567 | `mesh_emu/frame: direct=0 … flushes=0 …`（首个世界帧的 mesh 统计） |
| **14:07:47.902–48.178** | **18 条 `ERROR larp_gpu::regions: title memory read inside a buffer the GPU owns: the bytes there are not what the GPU holds … at=0x9636f0000 len=1 …`**（地址 `0x9636f0000`、`…f1000`…`…ff000`、`0x9737e8000`…、`0x95be98000`） |
| **14:07:47.910–48.064** | `native title BVH direct compute dispatch recorded=true count=1,2,3,4,5,6,7,8,16,32,64,128,256,512,1024,2048,4096 reason="recorded"` **17 行**；`native BVH pipeline lookup; … ready=true` **17 行（7 唯一哈希）**；`verified spilled builder raw-memory bind allowed; ordinary walker guards retained hash="…"` **19 行（19 唯一哈希）**；`native title builder CPU call returned; GPU completion not established` **17 行** |
| **14:07:48.174–48.215** | `native title BVH exact CPU TLAS source refusal reason=UnprovenCpuOwnership count=1,2,3,4,8`（5 行）；`native title BVH exact CPU TLAS input receipt event=PreflightNoCpuSource count=1..4,8` 与 `event=NoMatchingPreflight count=1,2`（7 行，合计 **PreflightNoCpuSource 18 / NoMatchingPreflight 3**） |
| 14:07:48.194 | `host::sendprep: native title BVH: sendprep bypass refused; using strict retirement path` |
| 14:07:48.283 | `ambient SSGI: sparse BVH request planner; traversal requires verified native scene native_query_requested=true`；`ambient SSGI: experimental visibility bitmask requested (8x32 sectors)` |
| ~14:07:47.97 起 | **帧 5706 开始后无新帧**（标题栏停留在 `60 fps 16.7 ms/frame 9 draws/frame`；`bench.csv` p50 16,666 µs，p95 16,812，p99 17,379，max 370,480） |
| **14:08:05.368** | `WARN cardwait: card wait 1: the relay not finished after 5 s; it waits for the graphics queue to reach 23999; graphics queue reached 23998 of 23999 wanted; compute queue reached 0 of 0 wanted; copy queue reached 6060 of 6060 wanted; …`；`graphics queue copy dependency at first blocked sample: fence 6060 (reached 6060)`；16 条 `oldest unfinished on the graphics queue: submission 22826 (fence 23999), list N of 30`（N=1..16，其中 7 个 list 带管线；**list 15 含 29 条管线槽，覆盖 26/52 spilled、19/19 raw-memory、7/7 lookup**，见 `evidence/cardwait-overlap.json`） |
| **14:08:07.969** | `stall: no frame begun for 20 s (frame 5706); probing_driver_cache=false; the submitting thread is between submissions (of 0 lists) for 7601.8 ms; 2 threads of ours noted a wait (10 more idle) …`；`stall: thread 36600 "larp-relay": CardWait at 0x0 for 7625 ms`；`stall: thread 35576 "": LineWait at 0xa for 7625 ms`；`freeze: frame 5706 has not ended after 20066 ms; longest waits: CardWait 7625 ms (thread 36600 "larp-relay"), LineWait 7625 ms (thread 35576 ""), 0 more …` |
| **~14:08:11.526** | **`larp: first-chance exception 0xc0000005 at larp-image-b99f876b74d4a77f.dll+0x23cf683 (write 0x0: nothing mapped there)`**；指令字节 `c7 04 25 00 00 00 00 21 d4 8b 4d 48 83 c4 48`（`mov dword ptr [0], 0x4d8bd421` 形式）；调用链 `#0 larp-image-b99f876b74d4a77f.dll+0x23cf683 → #1 +0x2215c35 → #2 +0x2215eca → #3 vodka.exe+0xbf365e → #4 KERNEL32.DLL+0x2e8d7 → #5 ntdll.dll+0x8c53c`；随后 **`larp: unhandled exception 0xc0000005 … card wait under way: 18 s`**（同一寄存器/指令） |
| 14:08:18.977 | 标题 Breakpad：`Added file 'upload_file_minidump' (T:\00000000-0000-0000-0000-000000000000.dmp)`，`Payload size: 50397269`（上传到 `submit.backtrace.io/paradise/…`） |
| +139 s | 进程退出 `rc=3221225477 (0xC0000005)`；`crashes.log` 1 个 block（`unix time 1798294098, process 24380`） |

- **没有完成的世界帧**：`sessionwatch` 未报 `in the world`（仅 minute 1 的加载期行）；世界首帧 5706 开始后即卡住。
- **BVH/SSGI 回执缺失项（均为 0 行）**：`native BVH SSGI exact diffuse trace receipts`（`scene_ready`）、`known_opaque_hits=`、`SSGI partial native BVH opaque occlusion dispatched; a miss is unknown`、`SSGI native BVH requested but no validated game scene snapshot yet; screen-only fallback`、`native BVH SSGI query GPU readback`、`native title BVH submission landed`、`raw directory fault snapshot`、`device removed`。`ERROR` 行 18 条全为 `regions: title memory read inside a buffer the GPU owns`。
- **DRED 未产出**：虽已启用 `LARP_D3D12_DRED=hw` 与 `LARP_TITLE_BVH_DRED_MARKERS=1`（启动日志确认），但进程以 AV 退出、没有走 device-removal 报告路径，故本局**没有 breadcrumb / marker 配对 / indexed context / page-fault 数据**。

### 3.3 会话 3 `20261226-220928-bvhssgi-nofg`（pid 6820，同 BVH 配置、FG off）

| 时刻 (UTC) | 事件 |
|---|---|
| 14:09:28.121 | 启动（`pid=6820`，`BUILD-ID c3a27319f009-20261226134219`） |
| +5.6 s | 窗口 `Americas` 1621×912 `borderless`，置前成功 |
| 14:09:28.910 / .920 | builder 探针警告；`DRED indexed builder breadcrumb contexts requested` + `DRED on` |
| 14:09:33.212–41.973 | 缓存复用：`startup cache reuse checkpoint="startup" shader_hits=3747 shader_misses=0 …`（复用会话 2 由本候选生成的 source-only 缓存）；`queued spilled compute pipeline` 53 行（52 唯一） |
| ~14:09:35 | 助手发送 Enter 进入加载；`bench.csv` 3,048 行，`elapsed_us` 0→77.6 s |
| 14:10:33.729 | `session watch minute 1: no second of it in the world` |
| 14:10:48.800 | `mesh emulation runtime buffers ready …` |
| 14:10:49.889 | `mesh_emu/frame: direct=0 …`（首个世界帧的 mesh 统计） |
| **14:10:51.983–52.05** | **18 条 `ERROR regions: title memory read inside a buffer the GPU owns … at=0x9636f0000 …`**（同会话 2 地址集合） |
| **14:10:51.983–52.049** | `direct compute dispatch recorded=true count=1..4096` **17 行**；`pipeline lookup … ready=true` **17 行（6 唯一哈希）**；`raw-memory bind allowed` **21 行（21 唯一，含 `5062bc7a48e842f8`、`5279ae36796c31fc`）**；`builder CPU call returned; GPU completion not established` **17 行** |
| **14:10:52.05–52.29** | `exact CPU TLAS source refusal reason=UnprovenCpuOwnership`（count 1,2,3,4,8）；`input receipt event=PreflightNoCpuSource 18 / NoMatchingPreflight 3`；`ambient SSGI: sparse BVH request planner … native_query_requested=true`、`visibility bitmask requested (8x32 sectors)`；`sendprep bypass refused; using strict retirement path` |
| ~14:10:52.03 起 | **帧 3089 开始后无新帧**（标题栏停留在 `60 fps 16.7 ms/frame 16 draws/frame`；`bench.csv` p50 26,680 µs，p95 33,467，p99 33,727，max 363,604） |
| **14:11:07.997** | `card wait 1: the relay not finished after 5 s; … graphics queue reached 13040 of 13041 wanted; … copy queue reached 3537 of 3537 wanted`；`oldest unfinished … submission 12358 (fence 13041), list N of 30`（N=1..16；**list 14 含 29 条管线槽，覆盖 26/52 spilled、19/21 raw-memory、6/6 lookup**） |
| **14:11:12.026** | `stall: no frame begun for 20 s (frame 3089); … the submitting thread is between submissions (of 0 lists) for 9214.5 ms; 2 threads …`；`thread 42420 "larp-relay": CardWait at 0x0 for 9252 ms`；`thread 41828 "": LineWait at 0xa for 9252 ms`；`freeze: frame 3089 has not ended after 20085 ms; longest waits: CardWait 9251 ms … LineWait 9251 ms … WideWait 100 ms …` |
| **~14:11:12.025** | `first-chance exception 0xc0000005 at larp-image-b99f876b74d4a77f.dll+0x23cf683 (write 0x0)`，同一指令字节与调用链；**`unhandled exception 0xc0000005 … card wait under way: 19 s`** |
| 14:11:23.703 | `card wait 1: the relay not finished after 20 s; … reached 13040 of 13041 wanted …`（第二次 cardwait 列表转储） |
| 14:11:23.793 | Breakpad `upload_file_minidump`（`Payload size: 50397269`） |
| +121 s | 退出 `rc=3221225477 (0xC0000005)`；`crashes.log` 1 个 block（`unix time 1798294283, process 6820`） |

- `stalls.log`：本局 1 条（frame 3089，20 s）；`vram-observed.json`（本局结束快照）：`peakUsedMb=7049, medianUsedMb=6679, medianBudgetMb=15376, totalSamples=2950, frameGeneration=off, upscaler=xess, upscalerMode=balanced, cardBudget=14848, driverVersion=32.0.15.8278, rayReconstruction=default, scalingMode=1/1`。
- 与会话 2 的差异仅为：FG off（无 `xefg` 行）、`raw-memory` 21 对 19、lookup 6 对 7 个唯一哈希（启动缓存命中不同所致）；崩溃地址、调用链、`card wait → stall/freeze → AV` 形态完全一致。

### 3.4 与 M8 builder-only（`931933fd`，BUILD_PROBE=1、SSGI=0、DRED=hw、harness2）对照

| 项 | M8 `931933fd` bvh1（builder-only） | 本轮会话 2（`SSGI=1`，FG 2x） | 本轮会话 3（`SSGI=1`，FG off） | 本轮会话 1（无 BVH 基线） |
|---|---|---|---|---|
| 进入世界 | 否（首个世界提交挂死） | 首帧开始但未完成 | 首帧开始但未完成 | **是**（约 2.5 min） |
| `queued spilled compute pipeline` | 53 / 52 唯一 | 53 / 52 唯一 | 53 / 52 唯一 | 0 |
| `raw-memory bind allowed` | 21（21 唯一） | 19（19 唯一） | 21（21 唯一） | 0 |
| `pipeline lookup ready=true` | 18 行 / 7 唯一 | 17 行 / 7 唯一（全 true） | 17 行 / 6 唯一（全 true） | 0 |
| `direct compute dispatch recorded` | 18 | **17**（count 1→4096，末条 4096） | **17**（count 1→4096） | 0 |
| `builder CPU call returned; GPU completion not established` | 17（build 16 + rehydrate 1） | 17 | 17 | 0 |
| exact CPU TLAS 回执 / 拒绝 | 0 / 0 | **7 行：PreflightNoCpuSource 18、NoMatchingPreflight 3；拒绝 UnprovenCpuOwnership ×5** | 同左 | 0 |
| `scene_ready` / `known_opaque_hits` / `SSGI partial dispatch` / screen-only fallback | 0 / 0 / 0 / 0 | **0 / 0 / 0 / 0** | **0 / 0 / 0 / 0** | 0 / 0 / 0 / 0 |
| 停住信号 | DRED：device removed（`0x887A0005`，原因 `0x887A0006`），submission 5238 / fence 5529、30 lists，停住 **list 13** 11423/15360 | cardwait：submission **22826 / fence 23999**、30 lists，`oldest unfinished` 的 16 个可见 list 中 **list 15** 带 builder 组；relay `CardWait`；stall 20 s；freeze 20,066 ms | 同构：submission **12358 / fence 13041**、30 lists，**list 14** 带 builder 组；stall 20 s；freeze 20,085 ms | 无 stall/cardwait；device removed 直接出现在 relay fence 检查 |
| 停住 list 管线覆盖 | 26/52 spilled、19/21 raw-memory、33 条 compute（DRED 全表） | 26/52 spilled、**19/19** raw-memory、7/7 lookup（cardwait 仅列前 16 list 的管线，覆盖不完整） | 26/52 spilled、**19/21** raw-memory、6/6 lookup（同上） | 提交 44391 共 25 lists（非 builder，无 spilled 集对照） |
| DRED 报告 | 有（87 breadcrumbs、marker 6965 vs 7546 不一致、indexed contexts matched 0、无 page fault） | **启用但未产出**（进程 AV 先发生） | **启用但未产出** | 未启用（`no GPU diagnostics requested`） |
| 退出 | `rc=0x887A0005`（80 s） | **`rc=0xC0000005` AV**（139 s） | **`rc=0xC0000005` AV**（121 s） | `rc=0x887A0005`（241 s） |
| 额外现象 | — | 加载窗口 18 条 `regions: title memory read inside a buffer the GPU owns` ERROR | 同左（18 条） | 无 |

**结构性观察**：两次 `SSGI=1` 运行的首个世界提交都是 **30 lists**，其中恰好一个 list（s2 的 list 15、s3 的 list 14）携带 **26/52 个 spilled builder 管线**——与 M8 DRED 停住的 list 13（26/52）同一比例、同一批哈希；s2 该 list 同时覆盖全部 19 个 raw-memory 放行哈希、s3 覆盖 19/21（2 个新哈希 `5062bc7a…`、`5279ae36…` 不在其中）。这与“原生 BVH builder 组在首个世界提交里挂住 GPU”一致；**但本轮没有 DRED 的停住命令定位/上下文配对，cardwait 列表覆盖度又不完整，不能断言具体 kernel**，也不能把 `write 0x0` 的 AV 归因到某一条 dispatch。

---

## 4. 限制与判断边界

- **BVH 结论边界**：`TITLE_BVH_SSGI=1` 下原生 builder 管线确实进入主提交并被 `direct compute dispatch recorded=true` 记录（count 到 4096、lookup 全 `ready=true`、`verified spilled builder raw-memory bind allowed` 生效），但 **exact CPU TLAS 输入两次都被拒**（`UnprovenCpuOwnership`；`PreflightNoCpuSource` 18 / `NoMatchingPreflight` 3），**没有任何 `scene_ready`、`known_opaque_hits`、`SSGI partial native BVH opaque occlusion dispatched` 回执**；`sparse BVH request planner … native_query_requested=true` 只是请求。**不能视为 BVH SSGI 集成成功**；也没有出现 screen-only fallback 行，不能反推“回退到屏幕空间能正常跑”。
- **崩溃形式**：两局 `SSGI=1` 均在首个世界帧开始后 GPU 卡住（relay 等待 graphics fence 23999/13041；`graphics queue reached N-1 of N wanted`；`stall: no frame begun for 20 s`；`freeze … after 20,0xx ms`），约 18–19 s 后线程在 `larp-image-b99f876b74d4a77f.dll+0x23cf683` 触发 `0xc0000005 write 0x0`（指令字节 `c7 04 25 00 00 00 00 21 d4 8b 4d …`；调用链 `+0x23cf683 ← +0x2215c35 ← +0x2215eca ← vodka.exe+0xbf365e`），随后 Breakpad 抓取并上传 50,397,269 B minidump，进程以 `0xC0000005` 退出。**无法从日志判断这条写 0 是独立缺陷、崩溃处理路径的二次故障，还是映射/锁相关代码在 GPU 卡住后的副作用**（`larp-image-…dll` 为该构建运行时映像，日志没有符号化解析）；两局（FG 2x 与 FG off）同地址复现，**可确认与帧生成无关**。
- **DRED 与 software directory fault**：会话 2/3 已启用 `LARP_D3D12_DRED=hw` + `LARP_TITLE_BVH_DRED_MARKERS=1`，但未产生 device-removal 报告，所以**没有 breadcrumb/marker/indexed-context/page-fault 数据**；会话 1 未设 DRED。三局均 **0 条 `raw directory fault snapshot`**。因此按原指令“保存 DRED 与 software directory fault 日志”这一项在本轮**没有数据可存**（`crashes.log` 本轮的 block 只有异常摘要，见 `evidence/session{1,2,3}-crash-block.txt`）。
- `regions: title memory read inside a buffer the GPU owns` 18 条 ERROR（会话 2 在 14:07:47.9–48.18、会话 3 在 14:10:51.98–52.05，地址 `0x9636f0000…`、`0x9737e8000…`、`0x95be98000`/`0x95f921000`；会话 1 无）**来源与后果未查明**，本报告只作观察记录，不把它当根因。
- **会话 1（无 BVH）**：世界内 16–20 fps、6.5k–10.5k draws/frame、显存约 6.5–6.8 GB/15376 MB，约 2.5 min 后 `0x887A0005 device removed`（relay fence 检查时，`[u64::MAX,u64::MAX]`、`retirement graphics=unknown, compute=unknown`、`submission=44391 fence=45935`、25 lists）；未请求 DRED → 无原因码/DRED，**不能判断是挂起、TDR 还是别的原因**，也不能与本轮的 BVH 崩溃混为一谈。
- **执行偏差披露**：原要求的轮次是「先 builder-only（`BUILD_PROBE=1, SSGI=0`）→ 成功进世界才 `SSGI=1`」；因用户中途要求“直接让我玩”，会话 1 用了**无 BVH 基线**（非 builder-only），随后直接跑 `SSGI=1`（会话 2），崩溃后为隔离 FG 补跑会话 3（FG off）。**没有 builder-only 的独立轮次**；三局都是手动试玩（非 harness2 性能矩阵），未测稳态性能，未重跑四项着色器测试与完整性能矩阵，未做 release/标签，未上传游戏文件。
- 全部运行落在隔离根 `C:\v100-work-raworder\raworder-35088bb` 与独立缓存 `C:\v100-caches\raworder-35088bb`；原游戏目录与共享主存档未写入。崩溃后用户重启的本地 AI（`strata*.exe`）占用 GPU 与本测试无关；三局结束无 `vodka.exe` 残留。

---

## 5. 证据索引（均在 `tests/reports/vodka-092-v100-1225-35088bb-raw-order/`）

| 路径 | 内容 |
|---|---|
| `REPORT.md` | 本报告 |
| `build-info.json`、`summary.json` | 本地构建/制品/环境/三局会话的结构化记录（含每局 `builder_lines` 计数、`dispatch_counts`、`tlas_events`、`cardwait_overlap`、`bench`） |
| `artifact/BUILD-ID.txt`、`artifact/SHA256SUMS.txt`、`artifact/candidate092.json`、`artifact/verification.txt`、`artifact/vodka-symbols.json` | 本地构建 ledger 与核验摘要、哈希、PDB 回执 |
| `runs/play/20261226-220017/` | 会话 1 原始 `err.txt`（3,189,405 B，10,710 行）、`out.txt`、`bench.csv`（7,620 行）、`env.txt` |
| `runs/play/20261226-220606-bvhssgi-fg2x/` | 会话 2 原始 `err.txt`（296,247 B，2,531 行）、`out.txt`、`bench.csv`（5,689 行）、`env.txt` |
| `runs/play/20261226-220928-bvhssgi-nofg/` | 会话 3 原始 `err.txt`（300,375 B，2,497 行）、`out.txt`、`bench.csv`（3,048 行）、`env.txt` |
| `runs/play-shared-data/` | `crashes.log`（原始 265,361 B，含 1,051 个历史 block；本轮 pid 36792×3 / 24380×1 / 6820×1）、`stalls.log`（6 条：本轮 frame 5706、frame 3089 + 4 条更早进程）、`vram-observed.json`（会话 3 结束快照）、`game-window.json`、`settings.ini` |
| `logs/play-raworder.log`、`logs/play-bvhssgi-fg2x.log`、`logs/play-bvhssgi-nofg.log` | 启动器 stdout（窗口/置前/退出码/时长） |
| `logs/local-build-release.log`、`logs/local-prepare.log`、`logs/local-fetch-ffx.log`、`logs/local-get-runtimes.log`、`logs/local-*-test.log`、`logs/pre-gpu.txt` | 本地重放工作流与构建的原始日志（UTF-16 LE 已转 UTF-8） |
| `evidence/session-analysis.json` | 每局关键字计数、样本行、唯一哈希、异常堆栈、事件表、bench 统计、env 选择项 |
| `evidence/cardwait-overlap.json` | 每局 cardwait `oldest unfinished` 提交/列表与 spilled、raw-memory、lookup 哈希集合的交集 |
| `evidence/session{1,2,3}-key-lines.txt` | 去 ANSI 后的关键行（带 `err.txt` 行号；异常块含其后 7 行指令/寄存器/调用链） |
| `evidence/session{1,2,3}-crash-block.txt` | 从 `crashes.log` 按本轮 pid 筛出的 block（s1 3 个；s2、s3 各 1 个） |
| `evidence/crashes-log-this-run-summary.json` | `crashes.log` block 统计（1051 总数 / 10 个进程 / 历史 PID 分布） |
| `evidence/play_raworder.py.txt` | 手动试玩启动器脚本副本（与 `raworder-35088bb\play_raworder.py` 一致） |
| `sha256.txt` | 报告目录内全部文件（除其自身）的 SHA256 清单 |

说明：`crashes.log` 与 `stalls.log` 来自共享存档副本 `runs/play/data`，**运行前已含更早进程写入的历史条目**（`crashes.log` 1,051 个 block、10 个历史 PID；`stalls.log` 另有 4 条 frames 2556/2486/2604 的旧记录）；本轮新增仅上表所列，已按 pid 单独筛出到 `evidence/session{1,2,3}-crash-block.txt`。`evidence/*.txt` 为 ANSI 颜色剥离后的摘录；`runs/play/*/err.txt`、`out.txt`、`bench.csv` 保持原始字节。`logs/` 与 `.log` 文件被仓库 `.gitignore` 忽略，以 `git add -f` 强制跟踪。
