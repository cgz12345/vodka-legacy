# Vodka 0.9.2 · V100 · `f1da2a0a` Private BVH GPU-input + SSGI 手动试玩报告（2026-12-26）

- 报告目录 `tests/reports/vodka-092-v100-1225-f1da2a0a-private-bvh-gpu-input`
- 测试包：GitHub Actions run `51963408302` / artifact `17919011275`（仓库 `cgz12345/vodka-legacy`，`vodka-dev` 提交 `f3065f75825a6107bae875054f4c779aefb3955b`，workflow `Private BVH exact GPU and CPU input readback`）
- 源码树：`f1da2a0a6bee2a7d2751acf3273c2a2c6cdbddc5`（`candidate092.json` 声明与实际解包 `BUILD-ID.txt` 一致）
- 构建 ID：`a6c54a0310b3-20261226145543`
- 维护阶段：`isolated-private-bvh-gpu-input` · `candidate=true` · `production_ready=false` · `shader_cache_identity=source-only`
- 试玩会话：`20261226-234040-pbvh-gpuinput`（单次手动试玩：`LARP_PRIVATE_BVH_SSGI=1`、`LARP_PRIVATE_BVH_GPU_INPUT=1`、`LARP_TITLE_BVH_SSGI=0`、`LARP_TITLE_BVH_BUILD_PROBE=0`，**不开启原生 GPU 构建器**）
- 结论：**新包按指令启用 Private BVH GPU 输入路径；原生 GPU 构建器确认未参与；GPU 输入的每帧 readback 已能被解码（2,031 条），并出现 1 条 `private BVH exact GPU instance snapshot landed`，但 `scene_ready` 始终为 0、没有任何 SSGI 场景验证回执，SSGI 仍走 screen-only fallback；世界内 4–6 fps、GPU 等待占单帧 73%，卡顿但全程无 ERROR、无崩溃、无 device removed，最后正常退出 `rc=0`。**

## 0. 一句话结论

| 问题 | 结果 |
|---|---|
| 是否为最新 Private BVH GPU-input 包？ | 是。`LARP_PRIVATE_BVH_SSGI=1`、`LARP_PRIVATE_BVH_GPU_INPUT=1`、`LARP_TITLE_BVH_SSGI=0`、`BUILD_PROBE=0`；包哈希/着色器数量与 `candidate092.json` 校验一致 |
| 原生 GPU 构建器是否启用？ | **否**。`queued spilled` 0、`direct compute dispatch recorded` 0、`raw-memory bind allowed` 0、`native BVH pipeline lookup` 0、`UnprovenCpuOwnership` 0、`PreflightNoCpuSource` 0、`experimental native title BVH builder probe` 0 |
| Private BVH GPU 输入是否在跑？ | **是**。20 条 `private BVH GPU input receipt`（`Recorded` 15、`PlanRefused` 3、`UnprovedPiece` 2）；2,031 条 `private BVH exact GPU input readback decoded`（frame 3903–6023，`top=true gpu_spans=1`） |
| 是否真正拿到场景输入？ | **只落地 1 次 instance snapshot，仍未形成可用场景**。`private BVH exact GPU instance snapshot landed frame=4020 generation=239` 共 1 条；`opaque geometry snapshot landed` 0、`exact CPU instance snapshot landed` 0；15 条 `private BVH input refused: unsupported or unproved source top=true count=1..1024 gpu_requested=true`；2,031 条 readback 全部附注 `still requires live destination and trace binding` |
| SSGI 是否进入原生 BVH 覆盖？ | **否**。`scene_ready=0`（16 次回执全部为 0）、`scene_ready=1` 0、`known_opaque_hits=` 0、`SSGI partial native BVH` 0；仅 1 条 `SSGI native BVH requested but no validated game scene snapshot yet; screen-only fallback`（首次请求时打印），即屏幕空间回退 |
| 是否进入世界并稳定运行？ | 是。启动 101 s 后进入世界，世界内运行约 331 s，助手在约 7 分钟后关闭窗口，游戏自行 `rc=0` 退出（总 438 s）；`ERROR` 0 条、`card wait` 0、`freeze` 1 次 2.6 s（加载期管线编译）、`av_0xc0000005` 0、`device removed` 0、无新增 crash/stall 记录、`raw directory fault snapshot` 0 |
| 性能 | **很卡**。世界内 play log 采样 5–6 fps、154.7–218.0 ms/帧；分钟统计 4.8→6.4 fps，GPU 等待 152→112 ms/帧；bench p50 164.0 ms / p95 169.7 ms / p99 216.6 ms；同机无 BVH 基线 `35088bb` 会话 1 为 13–29 fps、p50 49.7 ms / p95 65.0 ms → **p50 慢 3.30×、p95 慢 2.61×** |
| 卡在哪一环？ | 世界内 hitch 帧 `gpu_wait_ms` 中位 121 ms / dt 164 ms（**73%**）；基线 `gpu_wait_ms` 中位 0 ms（`thin_wait 11 ms`、`reflex 51 ms`），瓶颈在 GPU 侧；具体 pass 本次未单独定位 |

## 1. 包核验与部署

| 项 | 值 |
|---|---|
| `vodka-win64.zip` | 59,905,312 B · sha256 `58eec863c883d7aa…`（与 `SHA256SUMS.txt` 一致） |
| 解包 | 360 个文件 / 104,511,232 B；342 个 `shader-replace` 文件（日志记录 usable 98）；不含运行库目录 |
| `vodka.exe` | 40,081,408 B · sha256 `0bd84c853c69b26d…` |
| `vodka-launcher.exe` | 21,387,776 B · sha256 `588582188f9b055a…` |
| `candidate092.json` | 30,804 B · sha256 `bbc1c04278e17d96…`；`post_patches` 135 项，末项 `maintenance-private-bvh-gpu-input.patch` sha256 `c1d0e951…` |
| 运行库 `xess/fsr/dlss/mfg/streamline/D3D12` | 与上一轮本地部署 `C:/v100-work-pbvh/pbvh-758953/play` 逐字节一致（同 `scripts/get-runtimes.ps1` sha256 `3acfcedc…`）；zip 内不带运行库，由本机复制 |
| 新着色器缓存 | 隔离根 `C:/v100-work-pbvh2/pbvh-f1da2a0a`，`cache` junction → 新建空目录 `C:/v100-caches/pbvh-f1da2a0a`；日志 `shader_hits=0 shader_misses=2704`（render phases checkpoint）/ `2710`（startup），确认无旧缓存复用 |
| 存档 | 从共享主存档 `D:/GTA6.CYBERLEEK/test-1225/shared/data-master` 复制到 `runs/play/data`；副本 `crashes.log`/`stalls.log`/`vram-observed.json` 与只读母本逐字节相同 |
| 试玩入口 | `C:/v100-work-pbvh2/pbvh-f1da2a0a/play_pbvh2.py`（`evidence/play_pbvh2.py.txt`），原日志 `logs/play-pbvh-gpuinput.log` |

## 2. 方法与偏差披露

- 环境（`env.txt`）：`LARP_PRIVATE_BVH_SSGI=1`、`LARP_PRIVATE_BVH_GPU_INPUT=1`、`LARP_TITLE_BVH_SSGI=0`、`LARP_TITLE_BVH_BUILD_PROBE=0`、`LARP_TITLE_BVH_QUERY_STATS=1`、`LARP_TITLE_BVH_HEADER_PROBE=0`、`LARP_TITLE_BVH_FULL_CAPTURE=0`、`LARP_TITLE_BVH_RELAXED_SUBMIT=0`、`LARP_RT=off`、`LARP_RT_MISS=1`、`LARP_ALLOW_NO_RT=1`、`LARP_AMBIENT_SSGI_BITMASK=1`、`LARP_AMBIENT_REFLECTION_CONFIDENCE=1`、`LARP_EXPOSURE_WAIT=1`、`LARP_D3D12_DRED=hw`、`LARP_TITLE_BVH_DRED_MARKERS=1`、`LARP_FRAME_GENERATION=off`、`LARP_FRAME_GENERATOR=xess`、`RESOLUTION=1920x1080`、`UPSCALER=xess`、`UPSCALER_SCALE=balanced`、`DISPLAY_MODE=borderless`、`LOG=info`。
- **本轮只跑了这 1 局**，参数与上一包（`758953e4`）完全相同，仅新增包自带的 `LARP_PRIVATE_BVH_GPU_INPUT=1`（环境 diff 只有这一项；该开关名取自本包补丁 `research/private-bvh-gpu-input/gpu-input.patch.gz`，由本次启动器 `play_pbvh2.py` 写入环境）。
- 单次手动试玩，没有自动驱动：启动器只把窗口置前，进入游戏的 Enter 由助手用窗口消息/真实按键发送（VK 0x0D）。
- **退出方式**：世界内运行约 331 s 后，助手在 `23:47:5x` 用 `WM_CLOSE` 关闭窗口（不是游戏自行退出，也不是崩溃），游戏随后自行 `rc=0` 退出，启动器记录 `[play] game exited rc=0 after 438s`。这不影响日志与 bench 数据，但需与「自然跑完后退出」区分。
- **GPU 状态**：试玩前 `nvidia-smi` 为 `112 MiB / 16384 MiB / 0 %`，计算进程仅 `EpicGamesLauncher` / `EOSOverlayRenderer` / `[Insufficient Permissions]`，本轮没有需要停止的 `strata*.exe`；运行期间未单独采 `nvidia-smi`（显存取自 bench 与分钟统计）；结束后为 `112 MiB / 16384 MiB / 0 %`，无 `vodka.exe` 或 `strata*` 残留。
- 窗口尺寸 `1568x912`（标题 `Americas`，无边框）。
- `runs/play-shared-data/vram-observed.json` 是共享主存档里的旧文件（mtime 2026-12-25 14:15，`frameGeneration=2x`、`totalSamples=7691`），与本次会话无关，**未引用为本次显存数据**；本次显存改用 bench 的 `local_used_bytes` 与分钟统计的 `card's own in use`。

## 3. 时间线与日志证据

- `23:40:40` 启动（pid 43640，hwnd 2103846，窗口就绪 `+6.1s`，`1568x912`）；标题画面 27–30 fps。
- `15:40:47Z` `shader_replace: ... usable=98`；`15:42:09Z/15:42:11Z` 冷缓存 `shader_hits=0 shader_misses=2704` / `2710`。
- `15:42:16Z` SSGI 侧启用：`ambient SSGI: sparse BVH request planner; traversal requires verified native scene native_query_requested=true`；`experimental visibility bitmask requested (8x32 sectors)`。
- `15:42:18.504Z` 加载转世界首帧管线编译：`freeze: frame 3901 took 2608 ms`（`PipelineMake 101 ms`、`ThinWait 101 ms`）。
- `15:42:18.525Z` 起 Private BVH GPU 输入路径开始产出回执：
  - `e=Recorded count=1`（`15:42:18.525739Z`），同一时刻 `15:42:18.525761Z` 有 `private BVH input refused: unsupported or unproved source top=true count=1 gpu_requested=true`；
  - 随后 `15:42:18.530Z` 打印一次 `SSGI native BVH requested but no validated game scene snapshot yet; screen-only fallback`；
  - `e=Recorded` 计数依次为 `1,2,3,4,5,6,7,8,16,32,64,128,256,512,1024`（15 条，最后一条 `15:45:15.867877Z`）；`input refused ... gpu_requested=true` 也是这 15 个 count 值（15 条，最后一条 `15:45:15.205516Z`）。两类行在时间上交错出现（同一 count 值各一条），本报告按事实记录，不对内部调用先后作归因；
  - 例外回执 5 条：`e=PlanRefused count=1,2,3`（`15:42:30.614Z` / `15:42:31.463Z` / `15:42:42.672Z`）与 `e=UnprovedPiece count=1,2`（`15:42:31.463Z` / `15:42:42.672Z`）。
- `15:42:18.816Z` 起逐帧 `private BVH exact GPU input readback decoded; still requires live destination and trace binding top=true gpu_spans=1 frame=...`：**2,031 条**，frame `3903`–`6023`（最后一条 `15:47:56.553Z`），全部带 `still requires live destination and trace binding`。
- `15:42:43.944Z`（frame 4020，generation 239）出现唯一一条 `private BVH exact GPU instance snapshot landed`；`opaque geometry snapshot landed` 与 `exact CPU instance snapshot landed` 均为 0。该条之后，SSGI 回执仍全部 `scene_ready=0`，且 `known_opaque_hits=`、`SSGI partial native BVH`、`scene_ready=1` 均未出现。
- SSGI 回执：`native BVH SSGI exact diffuse trace receipts` **16 条**（`15:42:45.837Z` → `15:47:38.659Z`，每 20 s 一条），`missing_or_conflicting_trace` / `bound_without_proved_scene` 依次为 `11/109`、`15/105`、`7/113`、`7/113`、`3/117`、`12/108`、`4/116`、`2/118`、`2/118`、`2/118`、`2/118`、`5/115`、`6/114`、`3/117`、`4/116`、`8/112`，**全部 `scene_ready=0`**。
- 分钟统计：`15:42:47Z minute 2: in the world 4.8 fps with 152.0 ms a frame waiting for the GPU`；随后 minute 3–7：`6.0 fps / 122.3 ms`、`6.1 / 121.0`、`6.0 / 122.5`、`6.3 / 114.7`、`6.4 / 112.3`；显存 `card's own in use` 6,253–6,262 MiB / 预算 15,376 MiB。
- `15:47:5x` 助手关闭窗口；`[play] game exited rc=0 after 438s`；世界内 play log 采样 t=101–432 s（66 个采样）。
- 无 `ERROR`、无 `card wait`、无 `stall:`（除 freeze 行的模块路径匹配）、无 `exception 0xc0000005`、无 `device removed`、无 `raw directory fault snapshot`；`crashes.log` 未新增 pid 43640 的 block（现有 1,046 个历史 block，本轮 pid 43640 为 0，`evidence/crashes-log-summary.json`）；`stalls.log` 未新增条目（与主存档一致）。

## 4. 性能对照（同机同 V100）

| 指标 | 本次（`f1da2a0a` GPU-input） | 上一包 Private CPU BVH（`758953e4`） | 基线无 BVH（`35088bb` 会话 1） | 本次 / 基线 |
|---|---|---|---|---|
| play log 世界内 fps | 5–6（分钟统计 4.8–6.4） | 4–12（典型 5–6） | 13–29 | — |
| play log 世界内 ms/帧 | 154.7–218.0 | 86.9–227.0（典型 150–200） | 34.4–76.5 | — |
| bench 世界内 frame_us p50 | **164,012 µs** | 164,706 µs | 49,735 µs | **3.30×** |
| p95 | **169,678 µs** | 228,711 µs | 64,993 µs | **2.61×** |
| p99 | 216,640 µs | 238,438 µs | 70,303 µs | 3.08× |
| 世界内 hitch 帧 gpu_wait 中位 | 121 ms / 164 ms（73%） | 129 ms / 185 ms（73%） | 0 ms（thin 11 ms / reflex 51 ms） | — |
| draws/frame | 6,880–9,251 | 1,307–9,686 | 3,974–10,505 | 同量级 |
| 世界内 local_used 中位/峰值 | 6,254 / 6,392 MiB | 6,551 / 6,627 MiB | 6,597 / 7,125 MiB | 接近 |

- 本次与上一包同路线、同参数的单局结果几乎一致（p50 164.0 ms vs 164.7 ms，均为 4–6 fps、GPU 等待占 73%）：新增的 GPU 输入 readback 路径没有把帧率拉回来，仍比同机无 BVH 基线慢 3.30×（p50）/ 2.61×（p95）。
- 由于只跑了 1 局、两局均为新包冷缓存且未做 A/B 重复，**不能定量拆分**「Private BVH 路径自身开销」「回退路径」「新补丁/冷缓存」各自贡献；可确认的是 GPU 侧等待占主导（73% 帧时间 `gpu_wait`），不是 CPU 或 present 阻塞。

## 5. 与上一包（`758953e4`）的差异

- GPU 输入路径确实生效：上一包是 0 条 `private BVH GPU input receipt`、拒绝信息为 `unsupported or unproved CPU source top=true`；本包有 20 条回执、2,031 条 readback 解码、1 条 `exact GPU instance snapshot landed`，拒绝信息改为 `unsupported or unproved source top=true gpu_requested=true`（`gpu_requested=true` 表明拒绝发生在 GPU 输入被请求的路径上）。
- 但 SSGI 仍未获得可用场景：`scene_ready` 16 次全为 0，`known_opaque_hits=` 仍 0，`screen-only fallback` 仍出现；落地的那 1 次 instance snapshot 之后 readback 仍逐帧提示 `still requires live destination and trace binding`，说明 `landed` 与 `scene_ready` 之间还有未满足的条件（本次只观察日志，未验证具体缺哪一环）。
- 本次没有崩溃也无需 DRED：全程 `ERROR` 0、`av_0xc0000005` 0、`device removed` 0、无 `raw directory fault snapshot`；DRED 虽按参数启用（`LARP_D3D12_DRED=hw`、`LARP_TITLE_BVH_DRED_MARKERS=1`）但没有触发条件，因此没有 DRED 转储可交。

## 6. 限制与边界

1. 只跑了 1 局 438 s（世界内约 331 s），结束时由助手 `WM_CLOSE` 关闭而非自然跑完；分位来自 2,075 个世界内 bench 帧行。
2. `scene_ready=0` 意味着本次实测**没有验证** Private BVH 的真实 SSGI 场景覆盖，只验证了「开关打开、原生 GPU 构建器未被派发、GPU 输入回执/readback/单次 landed 可观测、SSGI 仍走回退、系统不崩」。
3. 15 条 `gpu_requested=true` 的拒绝与 15 条 `e=Recorded` 并存，`PlanRefused` 3 / `UnprovedPiece` 2 也表明 GPU 输入规划本身有失败项；本次没有修改任何代码或补丁，归因留给开发侧。
4. 性能对照的基线是 `35088bb`（无 BVH、FG off、同 flags、同机同驱动 582.78），非同一包内 A/B；上一包 `758953e4` 是单局对照，样本量同样有限。
5. `vram-observed.json` 为共享主存档旧文件（与母本逐字节相同），未作为本次显存依据；运行期间没有 `nvidia-smi` 采样。

## 7. 证据索引

| 文件 | 说明 |
|---|---|
| `summary.json` / `build-info.json` | 结构化结论与全部包/运行元数据、哈希、解包与运行库核对 |
| `artifact/` | `SHA256SUMS.txt`、`BUILD-ID.txt`、`candidate092.json`、Actions `artifact-metadata.json` / `run-metadata.json` |
| `runs/play/20261226-234040-pbvh-gpuinput/{err.txt,out.txt,bench.csv,env.txt}` | 会话原始日志（`err.txt` 5,269 行） |
| `runs/play-shared-data/{crashes.log,stalls.log,vram-observed.json,game-window.json,settings.ini}` | 副本的崩溃/卡顿/（旧）显存/窗口记录 |
| `logs/play-pbvh-gpuinput.log`、`logs/pre-gpu.txt` | 启动器每分钟窗口/帧率采样与测试前 GPU 快照 |
| `evidence/key-lines.txt` | 关键日志行摘录（含时间戳与 `err:` 行号） |
| `evidence/session-analysis.json` | 全文抽取统计（关键词计数、GPU 输入回执序列、readback 解码、SSGI 回执、bench 分位、hitch 分解） |
| `evidence/crashes-log-summary.json` | 崩溃/卡顿/vram 文件与主存档一致性核对、本次新增 block 数 |
| `evidence/play_pbvh2.py.txt` | 本次试玩启动器源码 |
| `sha256.txt` | 本目录除自身外全部文件 SHA256 |
