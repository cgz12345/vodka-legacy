# 72fb6f4 候选 V100 定向复测报告（D BVH / E1 / E2 / E3 / B 默认）

- 报告目录：`tests/reports/vodka-092-v100-1225-72fb6f4-retest/`
- 被测候选：`cgz12345/vodka-legacy` `vodka-dev` 提交 `72fb6f46659201501929ec3da67f8ab2fed0f60b`
- Actions：run `51834223990`（number 53，"Vodka 0.9.2 Legacy development validation"，`conclusion=success`，windows 与 compact-experiment 两个 job 均 success）
- 制品：artifact `17868885426`（`vodka-legacy-092-candidate-72fb6f46…`，32,659,287 B）
- **BUILD-ID：`f33f7567695e-20261225191557`**（已核对与要求一致；前缀 `f33f7567695e` 即 `candidate092.json` 的 `source_commit` 前 12 位）
- 宿主：Tesla V100-SXM2-16GB 16 GB / 驱动 582.78 / RT tier 1.0（无 DXR 1.1、无 mesh shader）
- 日期：2026-12-26（本机时间）；测试期间未创建 release、未发布任何东西

> 本报告只针对这份新候选的定向复测（D、E1、E2，附带 E3 与 B 默认 sanity）。C 组和 F 组按要求没有重测；旧提交 `48781ba` 的整矩阵报告仍在 `tests/reports/vodka-092-v100-1225-48781ba-matrix/`。

## 0. 结论摘要

| 组 | 问题 | 结果（72fb6f4） | 与 48781ba 相比 |
|---|---|---|---|
| **D**（`LARP_TITLE_BVH_SSGI=1`） | 能否进入游戏 / BVH 是否真的工作 | **3/3 次都没进入世界**；builder 绑定被放行、builder compute 被记录与提交，但**世界首帧提交在 GPU 侧无响应，约 13.8–14.8 s 后被设备移除（`0x887A0006` 设备挂起，进程 `rc=2289696773 = 0x887A0005`）**。**仍无任何 BVH 成功证据**：`scene_ready=0`、`known_opaque_hits=0`、`native BVH SSGI exact diffuse trace receipts=0`、`query GPU readback=0`、`SSGI partial native BVH opaque occlusion dispatched=0`、`submission landed=0`；6 条 TLAS 输入回执仍全是负面事件 | 从 CPU 侧 `0xC0000005`（未进世界、20 s LineWait）变成"builder 放行 + 严格退休路径"后世界首帧 GPU 挂起；**BVH 路径仍未覆盖成功，不能算 BVH 工作** |
| **E1**（Game Default TAAU + FG off） | 能否进入游戏 | **2/2 次启动期崩溃**：`0xC0000005 at larp-image-b99f876b74d4a77f.dll+0xbfb84c (read 0xc)`，5.3–5.9 s，栈与 48781ba 完全相同。崩溃前可见 Series S 2/3 缩放告警，且 `upscaler` 行已改为 `the title's own renders at 1280x720 of a 1920x1080 output (the title's own scale…)`（48781ba 时是 1920x1080 of 1920x1080） | **仍未修复**；行为部分改变但同一偏移同一栈崩溃，未进入游戏 |
| **E2**（TAAU + XeSS 2x FG） | 能否进入游戏 / XeSS 是否真的生成帧 | **2/2 次启动期崩溃**：同一偏移 `+0xbfb84c`、同一栈，2.5–2.8 s。崩溃前 XeSS FG 已初始化成功（`XeSS FG: initialization flags flags=1 observed=4294967295`；`XeSS frame generation: its swap chain presents version="1.3.1" asked=2 most=2 multiplier=2`；`TAAU XeSS FG: native camera source available=true`），随后崩溃。**没有 `input_receipts`、没有生成帧、没有 `history resets`** → 实际 2x 插帧倍率**没有测得** | **仍未修复**；XeSS FG 初始化到 swap chain 后即崩，未进入游戏 |
| **E3**（原 XeSS 超分 balanced + FG off） | 对照 | 4/4 轮进入世界并跑完测量窗：真实 FPS 22.21 / 21.45 / 21.83 / 21.90 / 21.97（w、r1–r4）；1% low 19.58–20.68；生成帧 0、实际倍率 1.000；`history resets` 每轮 2 条。其中 **e3-r1 在测量窗跑完、关闭窗口阶段出现 host GPU device removed（`rc=2289696773`）**，其余 4 轮 `rc=0` | 路径本身可用；新增 1/5 轮关窗阶段设备移除，需留意 |
| **B**（默认，FG off） | sanity | w0 单轮 `rc=0`，进入世界 97.1 s，真实 FPS 21.98、1% low 20.78、p99 47.51 ms、无 ≥50 ms 帧；仅 1 条启动/首次进世界冷编译 `freeze: frame 3741 took 2508 ms`（`ThinWait 101 / PipelineMake 101 / PipelineWait 101 ms`，与 e3-w 的 frame 3647 同类），无 `stall: no frame begun`、无 `device removed`/`unhandled exception` | 新候选默认路径正常进世界，速度与旧候选同量级（仅单轮 sanity，非矩阵对比） |

**一句话**：这份候选修掉了 D 组的"builder 管线被丢弃 / 绑定被拒"问题（`native-bvh-exact-builder-raw-memory.patch` 与 `native-bvh-strict-sendprep-retirement.patch` 的日志效应都能看到），但 **D 组世界首帧的 GPU 挂起 → 设备移除仍然使 BVH 路径无法验证（无任何正向回执）**；**E1/E2 的 V100 启动崩溃没有修好**（新增的 Series S TAAU 缩放限幅生效了，但崩在同一偏移/同一栈）；E2 因此仍然拿不到实际生成帧与 `input_receipts`。E3 正常但出现 1/5 轮关窗阶段设备移除。画质好坏不做判断，留给主人实玩。

---

## 1. 候选与制品核验

| 项 | 值 |
|---|---|
| git 提交 | `72fb6f46659201501929ec3da67f8ab2fed0f60b`（`vodka-dev`） |
| Actions run | `51834223990`（push，attempt 1，`conclusion=success`；jobs: windows success 19:09:28–19:49:04Z、compact-experiment success 19:49:06–19:58:26Z） |
| artifact | `17868885426` `vodka-legacy-092-candidate-72fb6f46659201501929ec3da67f8ab2fed0f60b`，32,659,287 B，created 2026-12-25T19:34:58Z |
| artifact zip sha256 | `19b363ff0d7f97ea9a66a7e5f7ace3c9d93738bad95fd14981920ccb46384374`（`gh api …/artifacts/17868885426/zip` 下载） |
| 内含 `vodka-candidate/dist/vodka-win64.zip` | 32,773,182 B；sha256 `7c1c72e4f4d7c6ab53eee50d80b2a4685591775691b49d0818f455685219b4aa`；**与包内 `SHA256SUMS.txt` 一致** |
| **BUILD-ID**（包内 `BUILD-ID.txt`） | **`f33f7567695e-20261225191557`**（与要求逐字一致） |
| `vodka.exe` | 39,926,272 B；sha256 `1f173fd95058ce6db98eaa3cf8628dac351efc0a8a4605a5258ed7b2ed7e2716` |
| `vodka-launcher.exe` | 21,192,704 B；sha256 `ddaa9c12503fe3211be75586ad5dd28e2f83b0bfe78a20e9cc4789888c637c30` |
| shader 文件 | `shader-replace/` 342 个文件 |
| `candidate092.json` | `source_tree=f5e7036d9f7408aa820262cb3779b3109368f17c`；`base_source_tree=af3624ddb9559623e741c2d1e8fb37b852901709`；`composite_tree=c2771b415c2caa37f93eb91fd61f1e9cae3211e6`；`source_commit=f33f7567695ea80bfdd2c21f546e53727767ab4d`；`upstream_commit=330ec3044bb28214297d22537148ecd81efd78fd`；`post_patches=116`；`compact_experiment=true`；`candidate=true`；`production_ready=false` |
| 相对 48781ba 的新 patch | `native-bvh-exact-builder-raw-memory.patch`、`native-taau-series-s-stock-scale.patch`、`native-bvh-strict-sendprep-retirement.patch` |
| 运行时 | 沿用已验证模板（与 48781ba 相同版本）：D3D12 Agility 1.620.2、DLSS 310.9.16、Streamline 2.14.16、MFG 1.7.3、FSR 2.4.0、XeSS SDK 3.0.2、SDL3 3.4.20，外加 `bindings.ini` |
| 上一份（48781ba）对照 | git `48781ba`；BUILD-ID `5bacd545fc9f-20261225165707`；`source_tree=2a0348b98be14bae03a85ac560e6e0e6fec7fd49`；`vodka.exe` sha256 `8ca04e41…` |

制品来源与实际值见 `artifact/`（`candidate092.json` 完整副本、`SHA256SUMS.txt`、`BUILD-ID.txt`、`verification.txt`）和 `build-info.json`。

## 2. 测试方法

- 每个组独立目录（`g2-b-default`、`g2-d-title-bvh`、`g2-e1-taa`、`g2-e2-taa-xessfg`、`g2-e3-xess`），各自 `play/`、独立 `cache/`（NTFS junction 到 `C:\v100-caches\g2-*`）、每次运行独立存档副本（`shared/data-master`）、独立 `rund`（`LARP_HOME`）。每组首次运行即暖缓存（w 轮），后续 r 轮复用同一组缓存。
- 公共环境（完整字符串见 `groups.json`）：`LARP_RT=off;LARP_RT_MISS=1;LARP_ALLOW_NO_RT=1`；所有其它实验开关显式置 0（`LARP_AMBIENT_EXACT_DEPTH/WORLD_VISIBILITY/WORLD_DIFFUSE/WORLD_CACHE/SSGI_BITMASK/SSGI_BVH_REQUESTS/HISTORY/ONCE/STABLE/TINTED_FILL/REFLECTION_CONFIDENCE=0`、`LARP_TITLE_BVH_SSGI/QUERY_STATS/BUILD_PROBE/HEADER_PROBE=0`、`LARP_TITLE_BVH_RELAXED_SUBMIT=0`（不放松 BVH 同步）、`LARP_SOFTWARE_BVH_CAPTURE_STATS=0`），另加 `LARP_BENCH_CPU=1` 让 hitch/CPU 阶段写入 CSV。
- harness 基础 env：`LARP_HOME`、`LARP_DATA_DIR`（rund/data）、`LARP_GAME_DIR`、`LARP_CACHE_DIR=<root>/cache`、`LARP_SHADER_REPLACE=play/shader-replace`、`LARP_XESS_PATH=play/xess`、`LARP_FSR_PATH=play/fsr`、`LARP_ADAPTER=V100`、`LARP_ALLOW_NO_RT=1`、`LARP_SKIP_SHADOW_MESH=0`、`LARP_PROMPTS=auto`、`LARP_DSP_REVERB=1`、`LARP_LANGUAGE=zh-CN`、`LARP_LAZY_PIPELINES=1`、`LARP_FRAME_GENERATION=off`（E2 显式改回 `2x`）、`LARP_DISPLAY_MODE=windowed`、`LARP_BENCH_CSV=rund/bench.csv`、`LARP_LOG=info`；不设任何 `LARP_MESH_*`。
- 启动参数：`play/vodka.exe run --execute --console series-s --card-budget 14848 <GAME_EXE>`；`settings.ini`（每组相同的 52 项存档设置）：`upscaler=xess, upscaler_mode=balanced, frame_generation=2x, frame_generator=xess, resolution=1920x1080, frame_rate=60, reflex=boost`（`LARP_FRAME_GENERATION=off` 运行时覆盖为关，E2 除外）。
- 组定义：
  - B：默认；D：B + `LARP_TITLE_BVH_SSGI=1`；E1：`LARP_UPSCALER=off`；E2：`LARP_UPSCALER=off;LARP_FRAME_GENERATION=2x;LARP_FRAME_GENERATOR=xess`（重启进程生效、独立目录/缓存/存档）；E3：`LARP_UPSCALER=xess`。
- 轮次：B `w0` 30/20（单轮 sanity）；D `w0` 30/20、`r1` 45/60、`stats1` 15/45（附加 `LARP_TITLE_BVH_QUERY_STATS=1`，不用于计时）；E1/E2 各 `w` 20/15、`r1` 45/60；E3 `w` 20/15、`r1..r4` 45/60（r4 为补跑，用于确认 e3-r1 的设备移除是否复现）。
- 测量窗口：`start_s = world+75`（w0 为 world+30），按 `bench.csv` 的 `elapsed_us` 切片；真实 FPS=平均帧时间倒数，1% low=最慢 1% 帧平均倒数，p99 取窗口内 `frame_us` 分布；`bench.csv` 累计 `native_present_ok_total/generated_present_ok_total/present_nonzero_total` 给出实际呈现帧、生成帧与倍率（`(native+generated)/native`）。无窗口数据（未进世界）的轮次不产出性能数字。

## 3. D 组（`LARP_TITLE_BVH_SSGI=1`）——未进入世界，BVH 仍未证明工作

### 3.1 三次运行都停在"世界首帧 → GPU 设备移除"

| 运行 | 启动时刻(UTC) | rc | 总时长 | 进世界 | 世界首帧失败点 | 设备移除时刻(UTC) | 空等时长 |
|---|---|---|---|---|---|---|---|
| w0 | 01:31:10Z | `2289696773` (0x887A0005) | 111.3 s | 否 | graphics queue submission **14690** / fence 14961（30 lists）；`graphics queue reached 14960 of 14961 wanted` | 01:32:56.658Z | 13783.3 ms |
| r1 | 01:36:20Z | `2289696773` | 59.4 s | 否 | submission **5002** / fence 5272；`reached 5271 of 5272 wanted` | 01:37:15.079Z | 13794.1 ms |
| stats1 | 01:33:46Z | `2289696773` | 62.7 s | 否 | submission **4962** / fence 5236；`reached 5235 of 5236 wanted` | 01:34:44.434Z | 14824.7 ms |

- 错误行：`ERROR larp_gpu::host: host GPU device removed while waiting for the relay; … device removed: GPU 不响应更多的命令，最为可能的原因是调用应用程序传递了无效的命令。 (0x887A0006)`（进程退出码 `2289696773 = 0x887A0005`）；`card wait 1: the relay not finished after 5 s; it waits for the graphics queue to reach <fence>; graphics queue reached <fence-1> of <fence> wanted`；`device removal: the submitting thread was between submissions (1 submissions started and not finished), of 0 lists, for 13783.3 ms`（r1 13794.1 ms、stats1 14824.7 ms）。没有 `unhandled exception`，也没有旧的 `freeze: frame …` / `LineWait` / `stall: no frame begun for 20 s`。
- 日志里 `world_seconds` 缺失（harness 从未看到世界帧），所以没有世界内 FPS/1% low/显存/GPU 数据，也没有世界截图。

### 3.2 相对 48781ba 的实际进展（新 patch 生效的证据，每次运行一致）

- `native title BVH builder probe: queued spilled compute pipeline` × **53 条消息**（52 个唯一 shader hash；w0 日志 01:31:13 起）；`native title BVH: verified spilled builder raw-memory bind allowed; ordinary walker guards retained hash="…"` × **21**（21 个唯一 hash，即补丁里 `BUILDER_RAW_MEMORY` 的 21 个 spilled builder stage；w0 里第一批在 01:32:37.479Z）。48781ba 时这两类分别是 0 与 0（当时 builder 绑定被通用未建-RT 策略丢掉，最终 20 s LineWait → `0xC0000005`）。
- `native BVH pipeline lookup; unavailable may be pending or refused hash="…" ready=true` × 17；`native title BVH direct compute dispatch recorded=true count=… reason="recorded"` × **17**（build 14 次 + rehydrate 3 次）；`native title builder CPU call returned; GPU completion not established kind="build"/"rehydrate" … ledger_invalid=false` × **17**。
- `INFO larp_gpu::host::sendprep: native title BVH: sendprep bypass refused; using strict retirement path` × 1（每轮）。
- 这些说明：**新候选确实让原版 builder 的 spilled compute 管线通过绑定校验、被记录并进入提交队列；严格退休路径也已接管 sendprep**。

### 3.3 仍然没有 BVH 成功证据（必须如实写明）

对 3 次运行 `err.txt` 的关键字统计（`evidence/keyword-counts.json`，D 各轮一致）：

| 关键字 | w0 / r1 / stats1 |
|---|---|
| `native title BVH exact CPU TLAS input receipt` | 6 / 6 / 6（见下） |
| `native BVH SSGI exact diffuse trace receipts` | **0** |
| `scene_ready` | **0** |
| `known_opaque_hits` | **0** |
| `native BVH SSGI query GPU readback` | **0** |
| `SSGI partial native BVH opaque occlusion dispatched` | **0** |
| `native title BVH submission landed` | **0** |
| `no validated game scene snapshot yet; screen-only fallback`（回退提示） | **0** |
| `ambient SSGI: sparse BVH request planner; traversal requires verified native scene native_query_requested=true` | 1（仅规划行） |
| `ambient SSGI: experimental visibility bitmask requested (8x32 sectors)` | 1（`LARP_TITLE_BVH_SSGI` 隐含启用） |

6 条 TLAS 输入回执全部是**负面事件**（`crashes/D-tlas-receipts.txt` 原文）：
- w0：`PreflightNoCpuSource count=1`、`PreflightNoCpuSource count=2`、`BudgetRefused count=1`、`NoMatchingPreflight count=1`、`NoMatchingPreflight count=2`、`BudgetRefused count=2`；r1、stats1 相同组合（dt 略有差异）。
- 另有 `WARN larp_gpu::rt: host ray tracing: a dispatch over structures nothing has built is dropped (LARP_DROP_UNBUILT_RT=0 runs it) hash="6d7fe7745ab9c6d8" title=0x0 …`（w0 共 5 次同类）、`host ray tracing: a program with query sites runs with its walks …` 等既有告警。
- stats1（`LARP_TITLE_BVH_QUERY_STATS=1`）也没有出现 `native BVH SSGI query GPU readback` 行，因此没有 `known_opaque_hits` 可读。

**结论（按要求写明）：D 组 3/3 次运行都没有进入世界；`scene_ready` 为 0、`known_opaque_hits` 为 0、`native BVH SSGI exact diffuse trace receipts` 为 0，也没有任何 `SSGI partial native BVH opaque occlusion dispatched` 或回退提示行。BVH 路径没有覆盖到成功状态：不能把屏幕空间回退或任何其它路径当成 BVH 成功，也不能声称 BVH 已经工作。**

### 3.4 挂起提交里有什么（只列日志事实，不作根因断言）

- 失败的 graphics-queue submission 的 lists 中包含大量 compute/mesh 管线。把该提交里出现的 compute hash 与本次运行自己的 builder 集合求交（`evidence/d-builder-in-hung-submission.txt`）：
  - w0：52 个唯一 builder spilled-compute 管线里有 **26 个**出现在 submission 14690；21 个 raw-memory 放行 hash 里有 **19 个**出现在该提交（r1、stats1 数字相同，submission 分别为 5002、4962）。
  - 同一提交也包含非 builder 的普通 compute/mesh 管线（该提交本身是带 30 个 list 的首帧批量），而 E3-r1 关窗阶段失败的 submission 27604 里也能看到 `[compute 9146291b38ea9ce1]` 这类普通 compute，因此**不能仅凭管线归属断言挂起只来自 builder**；日志可确认的是：世界首帧提交已经承载了 19/21 个刚被放行的 builder raw-memory hash 与 26/52 个 builder 管线，而它始终未完成，随后设备被移除。
- 时间线（w0）：01:32:37.479Z 起 builder raw-memory 绑定与直接 dispatch 记录、builder CPU 调用返回（`GPU completion not established`）；01:32:37.8Z 起世界首帧相关日志（`NoMesh ambient dispatch coverage vendor=Nvidia … diffuse_recorded=0 diffuse_skipped=1 … pipeline_pending=1`、`sendprep bypass refused` 01:32:38.2Z）；01:32:47.877Z `card wait 1`（5 s 未完成）；01:32:56.658Z device removed。r1/stats1 同构（空等 13.8–14.8 s）。

### 3.5 与 48781ba D 组对照

| 项 | 48781ba（5 次：w0/r1/r2/r3/stats1） | 72fb6f4（3 次：w0/r1/stats1） |
|---|---|---|
| 进世界 | 否 | 否 |
| 崩溃/退出 | `rc=3221225477 (0xC0000005)`，`larp-image…+0xbfb84c` 等多条异常；每次伴随 `freeze: frame ~1236–3883 took 4.3–5.7 s`、`frame has not ended after 20 s … LineWait`、`stall: no frame begun for 20 s` | `rc=2289696773 (0x887A0005)`；`host GPU device removed while waiting for the relay … (0x887A0006)`；`card wait 1` 5 s → 13.8–14.8 s 后移除；无 freeze/stall 行 |
| builder `queued spilled compute pipeline` | 53 条/轮 | 53 条/轮（52 唯一） |
| builder raw-memory 放行 | 0 | **21**（每轮） |
| `direct compute dispatch recorded=true` | 0 | **17**（build 14 + rehydrate 3） |
| `sendprep bypass refused`（strict retirement） | 0 | **1** |
| TLAS 输入回执 | 6 条，全负面（`PreflightNoCpuSource`/`PreflightNoCopy`、`BudgetRefused`、`NoMatchingPreflight`） | 6 条，全负面（`PreflightNoCpuSource`×2、`BudgetRefused`×2、`NoMatchingPreflight`×2） |
| `scene_ready` / `known_opaque_hits` / diffuse trace receipts / query readback / `submission landed` | 0 / 0 / 0 / 0 / 0 | **0 / 0 / 0 / 0 / 0** |
| 失败前最后阶段 | 世界首帧（frame 1260/1236 等）freeze → LineWait 20 s → 崩溃，`3041 draws/frame; dropped 1519 without a host pipeline`、`mesh_emu/frame direct=322, indirect=2215 …` | 世界首帧提交（submission 14690/5002/4962，30 lists）GPU 挂起 → 设备移除 |

## 4. E 组（TAAU / XeSS 2x 插帧）

### 4.1 E1：Game Default (TAAU) + FG off —— 2/2 仍启动崩溃

| 运行 | 启动(UTC) | rc | 总时长 | 关键日志（按时间） |
|---|---|---|---|---|
| e1-w | 01:35:02Z | `3221225477` | 5.9 s | `WARN larp_hle::settings: Series S native TAAU: using stock 2/3 scaling mode instead of unverified larger render pool`（01:35:06.870Z）；`INFO vodka::hooks: upscaler: the title's own renders at 1280x720 of a 1920x1080 output (the title's own scale; set the render scale to change it)`（01:35:06.924Z）；`WARN larp_gpu::dlss: Series S native TAAU: unverified scale above two thirds; preserving the title's render and resolve sizes`（01:35:07.328Z）；`larp: unhandled exception 0xc0000005 at larp-image-b99f876b74d4a77f.dll+0xbfb84c (read 0xc: nothing mapped there)`（约 01:35:07.3Z） |
| e1-r1 | 01:37:25Z | `3221225477` | 5.3 s | 同样三行告警/提示后同偏移崩溃 |

崩溃栈（两次一致）：
```
#0 larp-image-b99f876b74d4a77f.dll+0xbfb84c
#1 larp-image-b99f876b74d4a77f.dll+0x24735e1
#2 larp-image-b99f876b74d4a77f.dll+0x23cf580
#3 larp-image-b99f876b74d4a77f.dll+0x23cf2d3
#4 larp-image-b99f876b74d4a77f.dll+0x23cf104
#5 larp-image-b99f876b74d4a77f.dll+0x2215eca
#6 vodka.exe+0xbed5fe
#7 KERNEL32.DLL+0x2e8d7
#8 ntdll.dll+0x8c53c
```
与 48781ba 对比：新候选的 Series S 原生 TAAU 缩放限幅确实生效（48781ba 时 `upscaler` 行是 `the title's own renders at 1920x1080 of a 1920x1080 output (the render scale set; …)`，现在降到标题自己的 1280x720），**但崩溃模块与偏移、寄存器与栈完全同族（`+0xbfb84c`，read `0xc`），时刻也仍在 `upscaler` 行之后约 0.4 s**。E1 **未进入游戏**，没有世界帧、没有截图。

### 4.2 E2：TAAU + XeSS 2x FG —— 2/2 仍启动崩溃，XeSS 生成帧未测得

| 运行 | 启动(UTC) | rc | 总时长 | 关键日志（按时间） |
|---|---|---|---|---|
| e2-w | 01:35:26Z | `3221225477` | 2.8 s | `INFO vodka::run: ambient lighting title viewport source (independent of upscaler) available=true`、`INFO vodka::run: TAAU XeSS FG: native camera source available=true`；`Series S native TAAU: using stock 2/3 scaling mode…`；`INFO vodka::hooks: upscaler: the title's own renders at 1280x720 of a 1920x1080 output (the title's own scale; …)`；`INFO larp_gpu::xefg: XeSS FG: initialization flags flags=1 observed=4294967295`（01:35:29.077Z）；`INFO larp_gpu::xefg: XeSS frame generation: its swap chain presents version="1.3.1" asked=2 most=2 multiplier=2`（01:35:29.282Z）；`INFO larp_gpu::host: swap chain: presenting to a window width=1920 height=1080 format=28 tearing=true vsync=false sync_interval=0`；`WARN larp_gpu::dlss: Series S native TAAU: unverified scale above two thirds; preserving the title's render and resolve sizes`（01:35:29.309Z）；随后 `larp: unhandled exception 0xc0000005 at larp-image-b99f876b74d4a77f.dll+0xbfb84c (read 0xc: nothing mapped there)` |
| e2-r1 | 01:37:30Z | `3221225477` | 2.5 s | 相同序列（`XeSS FG: initialization` 01:37:32.631Z、swap chain presents 01:37:32.838Z、`Series S native TAAU` 告警、同偏移崩溃） |

- 崩溃栈与 E1 完全相同（`+0xbfb84c` 起同 8 层）。
- 对两次运行 `err.txt` 的统计（`evidence/keyword-counts.json`）：`input_receipts`=**0**、`generated_present`=**0**、`history resets`=**0**、`XeSS frame generation: its swap chain presents`=1、`XeSS FG: initialization`=1。
- 因此：XeSS FG 初始化成功并把 swap chain 报告为 `asked=2 most=2 multiplier=2`，但**进程在产生第一帧之前就崩了——没有实际生成帧、没有 `input_receipts`、没有 `history resets`，实际 2x 倍率未测得**。E2 **未进入游戏**。
- 对比 48781ba：同样是 4/4 启动期 `+0xbfb84c` 崩溃（崩溃前同样有 XeSS FG init/swapchain 行与 `available=true`），新候选没有改变这个结果。

### 4.3 E3：原 XeSS 超分 balanced + FG off —— 正常（1/5 轮关窗阶段设备移除）

| 运行 | rc | 启动(UTC) | 进世界 | 世界 s | 总 s | 真实 FPS | 1% low | p50/p95/p99 ms | ≥50 ms | ≥100 ms | 窗口帧数 | native fps | generated fps | 倍率 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| e3-w | 0 | 01:37:33Z | 是 | 92.1 | 130.2 | 22.21 | 20.61 | 44.96 / 46.18 / 47.19 | 1 | 0 | 333 | 22.21 | 0.00 | 1.000 |
| e3-r1 | **2289696773** | 01:39:43Z | 是 | 36.7 | 143.5 | 21.45 | 19.58 | 46.47 / 48.16 / 49.29 | 7 | 0 | 1287 | 21.44 | 0.00 | 1.000 |
| e3-r2 | 0 | 01:42:07Z | 是 | 37.0 | 145.1 | 21.83 | 20.50 | 45.87 / 47.32 / 48.16 | 0 | 0 | 1310 | 21.83 | 0.00 | 1.000 |
| e3-r3 | 0 | 01:44:32Z | 是 | 37.1 | 145.0 | 21.90 | 20.68 | 45.70 / 47.00 / 47.80 | 0 | 0 | 1314 | 21.90 | 0.00 | 1.000 |
| e3-r4 | 0 | 01:47:17Z | 是 | 37.0 | 144.6 | 21.97 | 20.54 | 45.43 / 47.00 / 47.99 | 1 | 0 | 1318 | 21.97 | 0.00 | 1.000 |

- e3-r1 的备注：窗口 60 s 已完整测完（1287 帧），随后在 `closing window (WM_CLOSE)` 阶段 01:42:06.311Z 出现 `ERROR larp_gpu::host: host GPU device removed while waiting for the relay; … device removed: GPU 设备实例已经暂停。使用 GetDeviceRemovedReason 以确定相应的措施。 (0x887A0005)`；`device removal: the submitting thread was preparing a submission (2 submissions started and not finished), of 30 lists, for 14.2 ms`；`in the line at the failure, submission 27604 (graphics queue, fence 27961), … 26 lists`；进程退出码 `2289696773`。r2/r3/r4（以及 w）未复现，4/5 轮 `rc=0`。e3-r1 的窗口数据仍按上述规则纳入（`timeline.world_seconds=36.7`、60 s 窗完整）；但退出码异常如实标注。
- 显存/GPU（w / r1 / r2 / r3 / r4）：本地显存中位 6032 / 6206 / 6731 / 6210 / 6578 MiB、峰值 6047 / 6304 / 6775 / 6231 / 6677 MiB；共享峰值 1068 / 1073 / 1329 / 1082 / 1202 MiB；GPU 利用均值 97.9 / 97.5 / 97.1 / 97.9 / 94.0%；功耗均值 98.4 / 99.0 / 99.7 / 100.2 / 96.9 W；温度峰值 50 / 51 / 52 / 52 / 52 °C。
- hitch（中位 ms/s，w / r1 / r2 / r3 / r4）：`thin_wait` 7.10 / 8.94 / 7.13 / 8.18 / 8.77；`reflex_wait` 33.87 / 34.62 / 34.89 / 34.64 / 33.88；`submission_prepare` 2.75 / 2.55 / 2.44 / 2.41 / 2.62；`present_call` 0.50 / 0.43 / 0.38 / 0.39 / 0.44；`heapfeed` 0.38 / 0.18 / 0.19 / 0.15 / 0.24；`pso_wait` 0（中位，详见 `summary.md` 的完整 10 列）。
- 路径确认：`INFO larp_gpu::dlss: upscaler: the title made its FidelityFX context upscaler="XeSS" flags=0x29 hdr=true depth_inverted=true auto_exposure=true max_render=1120x624 max_upscale=1920x1080`、`INFO larp_gpu::xess: XeSS: context initialised init_flags=0x102 exposure_texture=false auto_exposure=true result=0, success`；`generated_present_ok_total` 恒 0、倍率 1.000（FG off 预期）。
- `history resets`：每轮 2 条（`upscaler temporal history resets backend="XeSS" dispatches=120 requested_or_invalid_time=… initial_or_invalidated=… frame_gap=… output_changed=0 render_changed=0`），各轮字段：w `(0,1,4)` → `(1,0,2)`；r1 `(0,1,1)` → `(1,0,2)`；r2 同 r1；r3 `(0,1,1)` → `(1,0,3)`；r4 同 r1（括号内为 `requested_or_invalid_time, initial_or_invalidated, frame_gap`）。
- e3-w 进入世界时有一次启动帧 `freeze: frame 3647 took 2508 ms; longest waits: ThinWait 101 ms, PipelineMake 101 ms, PipelineWait 101 ms …`（w0 预热轮的冷编译，属预期启动 hitch），世界进入耗时 92.1 s；r 轮世界进入 36.7–37.1 s。

### 4.4 B 默认（sanity，单轮）

`g2-b-default/w0`：`rc=0`、进入世界 97.1 s、440 帧 / 19.98 s；真实 FPS **21.98**、1% low **20.78**、p50 45.49 / p95 46.78 / p99 47.51 ms、最大 49.13 ms、≥50 ms 0 帧、≥100 ms 0 帧；本地显存中位 6472.1 / 峰值 6480.6 MiB、共享峰值 1198.7 MiB；GPU 97.9% / 98.1 W / 49 °C；hitch：`thin_wait` 7.24、`reflex_wait` 34.1、`submission_prepare` 2.53、`present_call` 0.47、`heapfeed` 0.17、`pso_wait` 0；`history resets` 2 条；无 `device removed`/`unhandled exception`。**仅作"新候选默认路径可正常进世界"的 sanity，不是性能矩阵轮次**（轮次少、窗口短）。

- freeze/stall 明细：`g2-b-default/w0` 有且仅有 1 条 `freeze: frame 3741 took 2508 ms`（`ThinWait`/`PipelineMake`/`PipelineWait` 各 101 ms，日志时间 `01:30:05.406Z`，在日志首行后约 95 s、世界检测前约 2 s，属首次进入世界的启动冷编译；该帧不在 19.98 s 测量窗内，所以帧分布里没有 ≥50 ms 样本）。无 `stall: no frame begun`、无世界内 freeze。`summary.md` 的 `freeze: frame` 计数为 1，与此一致（e3-w 同样为 1 条，其余 11 轮为 0）。

## 5. 证据索引

| 路径 | 内容 |
|---|---|
| `artifact/` | `artifact-info` 字段已在 `build-info.json`；`candidate092.json`（完整）、`SHA256SUMS.txt`、`BUILD-ID.txt`、`verification.txt` |
| `build-info.json` | 候选/run/artifact/包/BUILD-ID/EXE/launcher/shaders/新 patch 表/宿主/组根目录 |
| `groups.json` | 公共 env、harness env、argv、组定义与附加变量、轮次、复跑命令 |
| `summary.json` / `summary.md` | 逐轮 rc/世界/帧/FPS/1%low/p50-p99/max/显存/GPU/presents/hitch/CPU 阶段；`summary.md` 另含三张汇总表 |
| `runs/<root>/<tag>/` | `timeline.json`、`analysis.json`、`bench.csv.gz`、`bench.cpu.csv.gz`、`err.txt.gz`、`out.txt.gz`、`gpu.csv`、`gpu-procs.txt`、`settings.ini`、`game-window.json`、`vram-observed.json`、`harness.log.gz` |
| `crashes/<root>/<tag>/` | 仅失败/异常轮（D w0/r1/stats1、E1 e1-w/e1-r1、E2 e2-w/e2-r1、E3 e3-r1）：`crash-blocks.txt`（`crashes.log` 中本次时间戳的崩溃块）、`err-key-lines.txt`、`err-tail.txt`、`err.txt.gz`、`timeline.json` |
| `crashes/D-tlas-receipts.txt` | D 三次运行的全部 `native title BVH exact CPU TLAS input receipt` 与 `host ray tracing` 关键行、事件汇总（确认仅负面事件） |
| `evidence/keyword-counts.json` | 每个运行的 29 个关键字计数（覆盖 `scene_ready`/`known_opaque_hits`/diffuse receipts/query/fallback/sendprep/series-s/XeSS FG 等） |
| `evidence/receipts.txt` | 各运行关键回执原文（TLAS、SSGI planner、bitmask、Series S TAAU、XeSS FG init、history resets、device removed…） |
| `evidence/d-builder-in-hung-submission.txt` | D 三次运行挂起 submission 内 compute hash 与 builder 管线/raw-memory 集合的交集（26/52、19/21） |

## 6. 限制与判断边界

- **D 组没有进入世界**，因此没有 D 的世界内 FPS/1% low/显存/GPU/截图；E1/E2 在 2.5–5.9 s 启动期崩溃，同样没有世界内数据与截图。任何"BVH 画面效果"目前都**没有观测到**。
- 本轮不采集世界内同镜头截图（D/E1/E2 无法进入世界；E3/B 的截图属于上一份 48781ba 报告的范围，且是旧候选）。主人点名的家里床发光、移动视角建筑/窗台不规则亮斑、远处建筑/植被闪烁、夜间室内、湿地反射、黑色地面、手机 UI **本轮均未观察**，**画质优劣不做任何结论**，留给主人实玩判断。
- 新候选的默认路径能进入世界（B w0），但 D 的 GPU 挂起发生在**世界首帧提交**（带 30 个 list 的首帧批量）；由 E3-r1 关窗阶段同一提交族里也出现普通 compute `9146291b38ea9ce1` 可知，日志不足以断言挂起一定只由 builder 引起，但**足以确认：这份候选在 V100 上 D 组无法完成世界首帧，BVH 结果没有产出**。
- E3 的 e3-r1 关窗阶段设备移除是 1/5 轮的观测，r2/r3/r4 未复现；原因未定，如实记录。E1/E2 的启动崩溃 2/2 复现且栈与 48781ba 一致，**没有修复的迹象**。
- 未重跑 C、F（按要求）；未重跑 A 官方包；未创建 release/未发布；Build-ID 已按要求核对为 `f33f7567695e-20261225191557`。
- 所有结论均来自本机 V100 的实际日志与 `bench.csv`；Windows `ETW/DRED` 未启用（`no GPU diagnostics requested`），无法给出 D 组设备移除的驱动级原因。
