# Vodka 0.9.2 · V100 · `758953e4` Private CPU-built BVH + SSGI 手动试玩报告（2026-12-26）

- 报告目录`tests/reports/vodka-092-v100-1225-758953e4-private-bvh-ssgi`
- 测试包：GitHub Actions run `51959658475` / artifact `17917198709`（仓库 `cgz12345/vodka-legacy`，`voc` 分支提交 `7e5f8167ef826591a3da5af6c4c121cc4ae7e6fc`，workflow `Isolated private CPU-built BVH and SSGI`）
- 源码树：`758953e41ffb0a92df47c54cd46258dfb9329847`（`candidate092.json` 声明与实际解包 `BUILD-ID.txt` 一致）
- 构建 ID：`d7167befdef7-20261226142456`
- 维护阶段：`isolated-private-bvh-ssgi` · `candidate=true` · `production_ready=false` · `shader_cache_identity=source-only`
- 试玩会话：`20261226-224644-pbvh-nofg`（单次手动试玩，用户要求用 `LARP_PRIVATE_BVH_SSGI=1`、`LARP_TITLE_BVH_SSGI=0`，**不开启原生 GPU 构建器**）
- 结论：**Private BVH 开关已按指令启用，原生 GPU 构建器确认未参与；但 Private BVH 的 CPU 输入全部被拒（`private BVH input refused` 15 条，`scene_ready=0`），SSGI 仍在 screen-only fallback，世界内 4–6 fps、GPU 等待占单帧 73%，卡顿但未崩溃、无 device removed。**

## 0. 一句话结论

| 问题 | 结果 |
|---|---|
| 是否为带 BVH 的 Private BVH 包？ | 是。`LARP_PRIVATE_BVH_SSGI=1`、`LARP_TITLE_BVH_SSGI=0`、`BUILD_PROBE=0`；包哈希/着色器数量与 `candidate092.json` 校验一致 |
| 原生 GPU 构建器是否启用？ | **否**。`queued spilled` 0、`direct compute dispatch recorded` 0、`raw-memory bind allowed` 0、`native title BVH` 0、`UnprovenCpuOwnership` 0、`experimental native title BVH builder probe` 0 |
| Private BVH 是否真正抓到场景输入？ | **否**。15 条 `private BVH input refused: unsupported or unproved CPU source top=true count=1..1024`；`opaque geometry snapshot landed` 0；`exact CPU instance snapshot landed` 0；`scene_ready=0`（4 次回执全部 `scene_ready=0`） |
| SSGI 实际走的路径？ | `SSGI native BVH requested but no validated game scene snapshot yet; screen-only fallback`（1 条 WARN），即屏幕空间回退，**不是** BVH 覆盖 |
| 是否进入世界并稳定运行？ | 是。启动 101 s 后进入世界，运行 209 s 正常退出 `rc=0`；`ERROR` 0 条、`card wait` 0、`freeze` 1 次 2.7 s（管线编译）、`av_0xc0000005` 0、`device removed` 0、无新增 crash/stall 记录、`raw directory fault snapshot` 0 |
| 性能 | **很卡**。世界内 4–6 fps（play log 采样 4–12 fps、87–227 ms/帧）；基准帧 p50 164.7 ms / p95 228.7 ms / p99 238.4 ms；同机无 BVH 基线 `35088bb` 会话 1 为 13–29 fps、p50 49.7 ms / p95 65.0 ms → **p50 慢 3.31×、p95 慢 3.52×** |
| 卡在哪一环？ | 帧内 `gpu_wait_ms` 中位 129 ms / dt 185 ms（**73%**）；基线 `gpu_wait_ms` 中位 0 ms（`thin_wait 11 ms`、`reflex 51 ms`），说明本次瓶颈在 GPU 侧而非 CPU/调度。具体是哪一个 pass 本次未单独定位 |

## 1. 包核验与部署

| 项 | 值 |
|---|---|
| `vodka-win64.zip` | 59,882,038 B · sha256 `43caa89152e3c3…`（与 `SHA256SUMS.txt` 一致） |
| 解包 | 360 个文件 / 104,456,960 B；342 个 `shader-replace` 文件（日志记录 usable 98）；不含运行库目录 |
| `vodka.exe` | 40,027,136 B · sha256 `4a6a873acc626eb79f44…`（与 `SHA256SUMS.txt` 一致） |
| `vodka-launcher.exe` | 21,387,776 B · sha256 `279639a1ca4d5dbe……` |
| 运行库 `xess/fsr/dlss/mfg/streamline/D3D12` | 与上一轮本地部署 `C:/v100-work-raworder/raworder-35088bb/play` 逐字节一致（同 `scripts/get-runtimes.ps1` sha256 `3acfcedc…`）；zip 内不带运行库，由本机复制 |
| 新着色器缓存 | 隔离根 `C:/v100-work-pbvh/pbvh-758953`，`cache` junction → 新建空目录 `C:/v100-caches/pbvh-758953`；日志 `shader_hits=0 shader_misses=2704`（render phases checkpoint）/ `2710`（startup），确认无旧缓存复用 |
| 存档 | 从共享主存档 `D:/GTA6.CYBERLEEK/test-1225/shared/data-master` 复制到 `runs/play/data`，副本 `crashes.log`/`stalls.log` 与只读母本逐字节相同 |
| 试玩入口 | `C:/v100-work-pbvh/pbvh-758953/play_pbvh.py`（`evidence/play_pbvh.py.txt`），原日志 `logs/play-pbvh-nofg.log` |

## 2. 方法与偏差披露

- 环境（`env.txt`）：`LARP_PRIVATE_BVH_SSGI=1`、`LARP_TITLE_BVH_SSGI=0`、`LARP_TITLE_BVH_BUILD_PROBE=0`、`LARP_TITLE_BVH_QUERY_STATS=1`、`LARP_RT=off`、`LARP_RT_MISS=1`、`LARP_ALLOW_NO_RT=1`、`LARP_AMBIENT_SSGI_BITMASK=1`、`LARP_AMBIENT_REFLECTION_CONFIDENCE=1`、`LARP_EXPOSURE_WAIT=1`、`LARP_D3D12_DRED=hw`、`LARP_TITLE_BVH_DRED_MARKERS=1`、`LARP_FRAME_GENERATION=off`、`LARP_FRAME_GENERATOR=xess`、`RESOLUTION=1920x1080`、`UPSCALER=xess`、`UPSCALER_SCALE=balanced`、`DISPLAY_MODE=borderless`、`LOG=info`。
- 单次手动试玩，没有自动驱动：启动器只把窗口置前，进入游戏的 Enter 由助手用窗口消息发送（VK 0x0D）。
- **GPU 释放**：试玩前 V100 被本地 AI 的 `strata.exe`/`strata-vision.exe`/`strata-desktop.exe`（PID 5036/41280/7536）占用 14,409/16,384 MiB、97% 利用率；经用户选择「帮我结束 strata 后启动」后结束这三个进程，测试前记录 `112 MiB / 16384 MiB / 0 %`（`logs/pre-gpu.txt`）。本地 AI 未自动重启，需用户自行拉起。
- **本轮仅 1 局**：按用户「用刚才那组参数，特别是 PRIVATE_BVH_SSGI=1、TITLE_BVH_SSGI=0」执行；没有重跑 FG 2x，也没有开启 builder-only 轮次。
- `gate — shader`：`shader_hits=0` 只说明缓存全冷；本轮 2.7 s 的 `freeze`（frame 3931，`PipelineMake 101 ms`，`pipeline: stall on draw/dispatch ms=55`）属新着色器首帧编译，与基线会话 1 的 2.6 s 加载期 freeze 同类。
- 窗口尺寸 `1568x912`（标题 `Americas`，无边框），与上一轮一致。

## 3. 时间线与日志证据

- `22:46:44` 启动（pid 43276，hwnd 1907320）；2 s 内窗口就绪，标题画面 5–8 fps。
- `14:48:14Z` 着色器缓存冷启动：`shader_hits=0 shader_misses=2704`。
- `14:48:20Z` 加载期世界首帧管线编译：`freeze: frame 3931 took 2708 ms`（`ThinWait 101 ms`、`PipelineMake 101 ms`、`pipeline: stall on draw/dispatch ms=55 kind="graphics_no_depth"`）。
- `14:48:21Z` SSGI 侧启用：`ambient SSGI: sparse BVH request planner; traversal requires verified native scene native_query_requested=true`；`experimental visibility bitmask requested (8x32 sectors)`。
- `14:48:23Z` 起 Private BVH 拒绝：`private BVH input refused: unsupported or unproved CPU source top=true count=1,2,3,4,5,6,7,8,16,32,64,128,256,512,1024`（共 15 条），随后 `SSGI native BVH requested but no validated game scene snapshot yet; screen-only fallback`。
- 首次分钟统计：`14:48:51Z minute 2: in the world 4.8 fps with 162.2 ms a frame waiting for the GPU`；`basic BVH SSGI exact diffuse trace receipts missing_or_conflicting_trace=11 bound_without_proved_scene=109 scene_ready=0`（4 次回执：`11/109`、`9/111`、`13/107`、`9/111`，均 `scene_ready=0`）。
- `14:49:51Z minute 3: in the world 6.0 fps with 129.7 ms a frame waiting for the GPU (the run's best minute: 4.8 fps with 162.2 ms)`。
- `14:50:00Z` 最后一次拒绝 `count=1024`；`14:50:13Z` 正常退出 `rc=0 after 209s`。
- 无 `ERROR`、无 `card wait`、无 `stall:`、无 `exception 0xc0000005`、无 `device removed`、无 `raw directory fault snapshot`；`crashes.log` 未新增 pid 43276 的 block（现有 1,046 个历史 block 属 7 个旧进程，`evidence/crashes-log-summary.json`）；`stalls.log` 未新增条目（与主存档一致）。
- 运行期 `nvidia-smi` 采样 6,682/16,384 MiB、100% 利用率；`vram-observed.json` 世界内 `local_used` 中位 6,551 MiB、峰值 6,627 MiB（基线 6,597 / 7,125 MiB），显存占用正常。

## 4. 性能对照（同机同 V100）

| 指标 | 本次 private BVH（`758953e4`） | 基线无 BVH（`35088bb` 会话 1） | 比值 |
|---|---|---|---|
| play log 世界内 fps | 4–12（典型 5–6） | 13–29 | — |
| play log 世界内 ms/帧 | 86.9–227.0（典型 150–200） | 34.4–76.5 | — |
| bench 世界内 frame_us p50 | 164,706 µs | 49,735 µs | **3.31×** |
| p95 | 228,711 µs | 64,993 µs | **3.52×** |
| p99 | 238,438 µs | 70,303 µs | 3.39× |
| 世界内 hitch 帧 gpu_wait 中位 | 129 ms / 185 ms（73%） | 0 ms（thin 11 ms / reflex 51 ms） | — |
| draws/frame | 1,307–9,686 | 3,974–10,505 | 同量级 |
| 世界内 local_used 中位/峰值 | 6,551 / 6,627 MiB | 6,597 / 7,125 MiB | 接近 |

- 结论：卡顿与 Private BVH 路线同行出现，但本轮没有 BVH 场景覆盖（`scene_ready=0`），又不能排除 new shader 冷缓存（`shader_misses=2710` 但世界内已全 compiled）与路线本身 1 pass 开销；由于只跑了 1 局、未做 A/B 重复，**不能定量拆分**「Private BVH 回退路径本身」与「与基线同参数但新增补丁」各自贡献多少。可确认的是 GPU 侧等待占主导（73% 帧时间 `gpu_wait`），并非 CPU 或 present 阻塞。

## 5. 限制与边界

1. 只跑了 1 局 209 s（世界内约 105 s），样本量小；分位来自 620 个有效帧行。
2. `scene_ready=0` 意味着本次实测**没有验证** Private BVH 的真实场景覆盖，只验证了「开关打开、原生 GPU 构建器未被派发、拒绝日志与回退可观测、系统不崩」。
3. 拒绝原因是 `unsupported or unproved CPU source top=true`，说明 Private BVH 侧对 CPU 源/所有权证明的判据仍不满足；本次没有修改任何代码或补丁。
4. 性能对照用的基线会话 1 是 `35088bb`（无 BVH、FG off、同 flags、同机同驱动 582.78），非同一包内 A/B；对照不足以归因。
5. 运行前结束的 `strata*.exe` 是用户本地 AI，与候选无关；本轮未重启它。
6. `bench.csv` 自带表头与 VA 泄漏数据：`vram-observed.json`、`game-window.json`、`settings.ini` 取自本次隔离存档副本。

## 6. 证据索引

| 文件 | 说明 |
|---|---|
| `summary.json` / `build-info.json` | 结构化结论与全部包/运行元数据、哈希、解包与运行库核对 |
| `artifact/` | `SHA256SUMS.txt`、`BUILD-ID.txt`、`candidate092.json`、Actions `artifact-metadata.json` / `run-metadata.json` |
| `runs/play/20261226-224644-pbvh-nofg/{err.txt,out.txt,bench.csv,env.txt}` | 会话原始日志（`err.txt` ~1.2k 行） |
| `runs/play-shared-data/{crashes.log,stalls.log,vram-observed.json,game-window.json,settings.ini}` | 副本的崩溃/卡顿/显存/窗口记录 |
| `logs/play-pbvh-nofg.log`、`logs/pre-gpu.txt` | 启动器每分钟窗口/帧率采样与测试前 GPU 快照 |
| `evidence/key-lines.txt` | 关键日志行摘录（含时间戳与 `err:` 行号） |
| `evidence/session-analysis.json` | 全文抽取统计（关键词计数、拒绝/回执事件、bench 分位、hitch 分解） |
| `evidence/crashes-log-summary.json` | 崩溃日志与主存档一致性核对、本次新增 block 数 |
| `evidence/play_pbvh.py.txt` | 本次试玩启动器源码 |
| `sha256.txt` | 本目录除自身外全部文件 SHA256 |
