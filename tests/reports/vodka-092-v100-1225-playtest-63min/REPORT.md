# Vodka 0.9.2 候选（6f8f80b）V100 实玩 63 分钟记录（2026-12-25）

> 性质：**人工实玩的一次连续会话记录**，非 harness 固定三轮基准，也不是 ≥30 分钟干净长稳。
> 构建：`6f8f80b65598-20261225110459`（`vodka.exe` 39,607,296 B，SHA-256 见 `sha256.txt`）；机器：Tesla V100-SXM2-16GB，驱动 582.78。
> 启动方式：`test-1225/tools/play_092.py`（与 `v2-r1` 同一环境：`LARP_ADAPTER=V100`、`LARP_ALLOW_NO_RT=1`、`LARP_LAZY_PIPELINES=1`、`LARP_DISPLAY_MODE=windowed`、`LARP_LANGUAGE=zh-CN`、`--console series-s --card-budget 14848`），**去掉了**基准 CSV、脚本自动 Enter 与自动关窗，由人操作；存档 `vodka-dev/playerun/data`（首次从 `shared/data-master` 播种），复用 `vodka-dev/cache` 预热缓存。
> **未强制关闭帧生成**：沿用存档设置 `frame_generation=2x` / `frame_generator=xess` / `upscaler=xess` / `upscaler_mode=balanced`、输出 1920×1080 窗口显示为 1568×912。因此窗口标题里的 fps 含 2× 帧生成；`session watch` 报的是世界内呈现帧率。

## 1. 会话概况

| 项 | 值 |
|---|---|
| 启动 → 退出（墙钟） | 2026-12-25 11:46:46Z → 12:50:27Z，**3823 s（63 分 43 秒）** |
| 窗口出现 / 置前 | +2.1 s，hwnd=5116458，标题 `Americas`，1568×912，`foreground ok` |
| 首次世界标题采样（draws > 100） | +42 s（`10498 draws/frame`） |
| 会话内世界分钟数 | `session watch` 记录 **63 分钟**（minute 1 11:47:49Z → minute 63 12:50:16Z） |
| 退出 | 玩家正常退出，`rc=0`；`title shutdown` 依次完成 `game saves` → `window placement` → `game input` → `pipeline cache` → `DLSS cleanup` → `TerminateProcess` |
| ERROR / WARN | **ERROR 0 条**；WARN 1907 条（明细见 §3） |
| 崩溃 / 设备丢失 / OOM | 无 |

## 2. 帧率、GPU 等待与显存

来源：`session watch` 每分钟一行（`sessionwatch-per-minute.csv`，共 63 行）与窗口标题 5 s 采样（`play-launcher.log`）。

| 指标 | 值 |
|---|---|
| 世界内逐分钟 fps（session watch） | 最小 **16.9**（minute 27，GPU 等待 21.2 ms）/ 中位 **21.3** / 均值 **23.0** / 最大 **43.2**（minute 41，GPU 等待 0.3 ms，下一分钟随即回落到 20.8 fps） |
| 每帧等待 GPU（session watch） | 0.3–21.5 ms，中位 9.6 ms；3 次 `sessionwatch: frames wait for the GPU >21 ms` 级别 WARN（minute 27/29/44） |
| 窗口标题采样（含 2× 帧生成） | 749 个世界采样：均值 23.5 fps / 中位 21 fps / 范围 3–60 fps；`draws/frame` 中位 5519、峰值 12121 |
| 卡上占用显存（含层自身） | 开盘 6828 MiB → 峰值 **8291 MiB** → 终盘 8060 MiB；预算 15376 MiB；系统共享 1090–1534 MiB |
| 场景中断（`scene break`） | 4 次：5 s（12:00:14Z）、16 s（12:09:59Z）、19 s（12:21:45Z）、30 s（12:30:02Z），每次中断后 20 s 世界帧率 18.4–24.1 fps；其中后三次前后对比：20.9→19.1、26.1→24.1、19.9→19.1 fps |

判读：

- 实玩下世界帧率整体在 17–43 fps、多数分钟 19–29 fps，与固定脚本轮次（22.02 fps / 45.45 ms，无帧生成）量级一致；显存无泄漏迹象（终盘低于峰值，全程未近预算）。
- GPU 等待随场景从 0.3 ms 波动到 21.5 ms，长时间游玩（第 26–45 分钟、显存爬升段）等待偏高，之后回落，存在明显的场景/流式相关抖动。

## 3. 稳定性细节

### 3.1 卡顿（freeze，3 次）

| 时间（Z） | 帧 | 时长 | 现场 |
|---|---|---|---|
| 11:52:15 | frame 8749 | **2006 ms** | `menu open: yes`，`settings last applied: 2403 ms ago`（与玩家在设置菜单切换 upscaler/模式 的时间重合，触发帧重置/管线重载） |
| 12:00:39 | frame 19278 | **11933 ms** | `pipelines waiting: most 75`；最长等待 `PipelineWait 4011 ms`、`PipelineWait 4010 ms`、`ThinWait 101 ms`；free RAM 最低 1634 MB；卡上 7514/15376 MB |
| 12:10:37 | frame 32299 | **11332 ms** | `pipelines waiting: most 1`；`PipelineWait 302 ms` ×2、`ThinWait 101 ms`；free RAM 最低 2899 MB；卡上 7581/15376 MB |

后两次都发生在场景中断记录的数十秒内（`scene break 1` 记录 12:00:14、中断 5 s；`scene break 2` 记录 12:09:59、中断 16 s），并伴随 `WARN larp_gpu::pipeline::make: pipeline: world wait expired, dropping work until ready; hair or lighting may stay incorrect`（12:00:31、12:00:35，frame 19278）——表现为**场景切换后新管线编译等待导致的 11–12 秒卡死**，期间画面可能停在半成品（日志自己提示“hair or lighting may stay incorrect”）。这是本次实玩最明显的稳定性缺陷。

### 3.2 hitch 阈值提醒

- `larp_gpu::host: hitch: frame interval exceeded threshold` 共 **1833** 条；`dt_ms` 中位 67.1、p90 72.6、最大 11954.6；≥500 ms **11** 次、≥1000 ms **5** 次；按 5 分钟桶分布：{0:181, 1:274, 2:202, 3:116, 4:116, 5:474, 6:97, 7:8, 8:132, 9:187, 10:1, 11:36, 12:9}，集中在启动/进世界前 5 分钟与切换设置/场景段。

### 3.3 其余 WARN 分类（共 1907）

| 模块 | 条数 | 内容 |
|---|---|---|
| `larp_gpu::host` | 1833 | 全部为上述 hitch 阈值提醒 |
| `larp_hle::settings` | 27 | 存档 `settings.ini` 里 26 个未识别键被忽略（`language`、`hud_placement`、`hud_scale`、`exposure`、`nvapi_cvv`、`decoration_texture_shift`、`object_detail_distance`、`texture_distance_*` ×11、`texture_upgrades_a_frame`、`people/vehicle/weapon_texture_limit`、`texture_level_bias`）；另有 `resolution` 只能由 `LARP_RESOLUTION` 给出、文件内被忽略 |
| `larp_gpu::rt` | 15 | 无 tier 1.1 → host RT 关闭；8 条 `dispatch over structures nothing has built is dropped`（`LARP_DROP_UNBUILT_RT`）；2 条 `query sites` 程序按 walks 运行 |
| `larp_gpu::list` | 11 | 8 条 `copy resource: incompatible native resource geometry omitted`（480×288，format 19）；3 条 `indirect execution: dropped (said once per signature)` |
| `larp_gpu::descriptor::host` | 4 | 视图堆 606782 之后读到空槽、`count=1245184 end=606782 missing=638402 host_slots=1000000` 等（启动期一次） |
| `larp_gpu::stall::freeze` | 3 | §3.1 的三次 freeze |
| `larp_gpu::sessionwatch` | 3 | GPU 等待 >21 ms 告警（minute 27/29/44） |
| `larp_gpu::fsr` | 2 | `D3D12_RESOURCE_HEAP_TIER_2 not supported`（V100 为 Tier 1，仅提示） |
| `larp_gpu::pipeline::make` | 2 | 世界等待超时、丢工作（见 §3.1） |
| `larp_gpu::nvprofile` | 1 | 驱动 profile 的 shader heap 设置未写入（需管理员） |
| 其余各 1 | 6 | `heapfeed` 首帧等待 title 线程拷贝 2.7 ms、`shadow` 2.6 ms、`dstorage::store: insufficient or unknown free space, skipping writes floor_mb=16384`（启动时 D 盘剩 ~18 GB 触发的跳过写入，非致命）、`regions`、`pipeline::host::builder` root 签名超预算重试、`kernel` 拒绝 `rpcrt4.dll` 等 |

### 3.4 玩家当场切换的设置（`out.txt`）

- upscaler：`xess → fsr → xess → dittosr → xess → fsr`（每次都在 title 的 frame reset 生效）
- upscaler_mode：`balanced → performance`
- frame_generator：`xess ↔ fsr`（记录为“下次启动生效”）
- perf_overlay：`default(off) → simple → full → default(off)`；perf_alerts：`auto → off → auto`
- 全程无崩溃，菜单与实时切换路径可用。

## 4. 结论与局限

- **可以确认**：该候选在 V100 上支持一次 **63 分钟连续实玩并正常退出**（rc=0、0 ERROR、无崩溃/设备丢失/OOM），显存未泄漏；与 `v2-r1` 固定轮次的“可进世界、可退出”互相印证。
- **发现的问题**：两次 11–12 秒卡死发生在场景切换时（`PipelineWait` 最多 4 s，`pipeline: world wait expired` 丢工作，提示头发/光照可能一时不正确）；设置菜单切换会触发约 2 秒冻结；长时间游玩 GPU 等待有 21 ms 级抖动；27 条 `settings.ini` 未知键与 `resolution` 忽略、`dstorage store` 因剩余空间 <16 GB 跳过写入，建议开发侧一并看。
- **局限**：本次是人工实玩、无脚本定时采样、无 `nvidia-smi` 全程采样、未抓画质对照帧（未做室内/水面/手机 UI 专项核对）；2× 帧生成处于开启状态；后台有 Epic/EOS/Steam/Strata 等常驻进程（启动前 nvidia-smi 显示 2594 MiB 占用、0% 利用率，未做全程采样）。**不作为发布签署，也不替代固定三轮基准与干净长稳。**

## 5. 本目录文件

- `REPORT.md`（本文件）、`analysis.txt`（脚本汇总的原始统计输出）、`sessionwatch-per-minute.csv`（63 分钟逐分钟 fps/GPU 等待/显存）
- `play-launcher.log`（启动器 5 s 采样与时间线）、`out.txt`（层启动信息与菜单操作记录）、`err-clean.txt.gz`（去 ANSI 的完整 WARN/INFO 日志，原文 4,545,521 B）
- `sha256.txt`（构建 ID 与各文件 SHA-256；原始 `playerun/err.txt` 与 `vodka.exe` 留在 `test-1225` 未提交）
