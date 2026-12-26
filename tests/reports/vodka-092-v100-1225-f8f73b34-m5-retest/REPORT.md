# 维护 5 候选 f8f73b34（BUILD-ID `f8f73b344c66-20261226023859`）V100 定向复测：BVH builder-only 与原生 TAAU

**日期**：2026-12-26（UTC 04:12–04:18） · **主机**：Tesla V100-SXM2-16GB（16384 MiB，驱动 582.78，RT tier 1.0，`--console series-s --card-budget 14848`） · **前一份报告**：`tests/reports/vodka-092-v100-1225-72fb6f4-retest`（commit `15fad70`）

---

## 0. 结论摘要

| 测试 | 轮次 | 进世界 | 实际退出状态 | 结果 |
|---|---|---|---|---|
| **BVH builder-only**（`LARP_TITLE_BVH_BUILD_PROBE=1`、`FULL_CAPTURE=0`、`SSGI=0`、`LARP_D3D12_DRED=hw`、XeSS Balanced、FG off） | **1/1**（按要求一次，挂死后立即停止，不重复） | **否** | `rc=2289696773 (0x887A0005)`；设备移除原因 `0x887A0006` | 首个世界提交（submission 15070 / fence 15375，30 lists）GPU 挂起。DRED 已启用并给出停住的 list：**list 13（id 26081），command 4157/9017，op 6 Dispatch**；该 list 的 31 条 compute 管线中 **26 条是 52 个 spilled builder 哈希、19 条是本轮全部 19 个 raw-memory 放行哈希（19/19）**。**无 page fault 地址、无 marker 指向单条 dispatch**。**builder-only 未完成首个世界帧** |
| **原生 TAAU E1**（清空全部 BVH 开关，`LARP_UPSCALER=off`，FG off） | **1/1**（E1 未进世界 → 未测 XeSS FG） | **否** | `rc=3221225477 (0xC0000005)`，5.6 s | 启动期崩溃于 `larp-image-b99f876b74d4a77f.dll+0xbfb84c (read 0xc)`。新增 `native upscaler mode selection` receipt：**picked=7 answered=6 caps=96**；新增故障指令字节 **`8b 70 0c e8 dc b8 39 04 48 89 c1 48 89 c7 e8`**、寄存器与栈（见 5.3）。**仍未进入游戏** |

**一句话**：maintenance-5 的取证能力生效了（DRED 给出 breadcrumbs、停住的 list/命令位置；TAAU 给出模式 receipt 与故障指令字节），但 **BVH builder-only 仍在首个世界提交上挂死，未完成首个世界帧**；**E1 仍以同一偏移、同一 read 0xc、同一栈启动崩溃**，因此 XeSS FG 本轮不测。builder-only 即便成功也**不等于 BVH SSGI 集成成功**——本轮连 builder-only 成功都没有，也没有任何回退/清洁 miss 被当作成功。

---

## 1. 候选与制品核验

| 项 | 期望 / 要求 | 实际 | 一致 |
|---|---|---|---|
| Wrapper commit | `c7fe23eff1c6d22aa45e91d062dd57e102c8a48c` | Actions run `51884477499` 的 `head_sha` = `c7fe23e…a48c`（workflow "Isolated maintenance 5 physical retest input and fault evidence"，number 1，push，success，created 02:32:23Z、updated 03:12:49Z） | 是 |
| Artifact | `17888386980` | `vodka-legacy-092-maintenance-5-research-c7fe23e…a48c`，59,733,582 B，created 02:58:13Z；外层 zip SHA256 `9698ab044d94b4b976eb26c00393f7e1b4f18871fc6df6dda5457390ce9fd5fa`（与 `research/maintenance-5/README.md` 记录一致） | 是 |
| 内部 ZIP SHA256 | `02a3152713907aa38c3f2074f0815e325e3f355a4398a9780f539a181973cd56` | `vodka-candidate/dist/vodka-win64.zip`（59,839,373 B，360 项）SHA256 = `02a3152713907aa38c3f2074f0815e325e3f355a4398a9780f539a181973cd56`，与包内 `SHA256SUMS.txt` 一致 | 是 |
| BUILD-ID | `f8f73b344c66-20261226023859` | 包内 `BUILD-ID.txt` 逐字一致；`vodka.exe --version` 输出 `build="VODKA-BUILD-ID:f8f73b344c66-20261226023859;"` | 是 |
| 源码树 | `df46c44f2014e4a85d68f020f70ad486f50be48d` | `candidate092.json` 的 `source_tree` 一致（`source_commit=f8f73b344c665b50251c371ad87193a72f3cb622`，`maintenance_stage=isolated-v100-retest-input-fault-evidence`，`hardware_test_base=f5e7036d…`，`hardware_test_wrapper=72fb6f46…`，`candidate=true`，`production_ready=false`，`post_patches=125`） | 是 |
| EXE | README 记录 `583b4a93…5407` | `vodka.exe` 39,940,096 B，SHA256 `583b4a93d66a8948e116bcbc04ce403e9f849e3e8cde22a29f6161517ade5407` | 是 |
| 启动器 | — | `vodka-launcher.exe` 21,387,776 B，SHA256 `69c2e2fbd9fa1d76fa2c27112dadc12284860f1f1ee51cd14436ae2e8baa69b5` | 已记入 build-info |
| 着色器 | — | `shader-replace/` **342** 文件（来自本包，未混用旧模板） | 是 |
| 运行时 DLL | 第三方运行时 | 制品 zip 只含 EXE/启动器/着色器/脚本/virage 包（360 项），**D3D12 Agility、dlss、fsr、mfg、streamline、xess、SDL3.dll、bindings.ini 从上一轮已验证模板原样复制**（`scripts/get-runtimes.ps1` 与旧模板逐字节相同）；EXE、启动器、着色器和 BUILD-ID 全部来自本包 | 说明 |

`means`：两组 `play/` 与 `new-play-template-m5` 做 `diff -rq` 一致；新 EXE/启动器哈希与 72fb6f4（`1f173fd9…` / `ddaa9c12…`）不同，未混用旧 EXE/启动器/着色器。详见 `build-info.json`、`artifact/verification.txt`、`artifact/candidate092.json`。

本候选在 72fb6f4 基础上新增 9 个 post patch（`candidate092.json` 末 9 项）：`maintenance-mesh-arena-probe`、`maintenance-dstorage-reserve`、`maintenance-virage-bundled-launcher`、`maintenance-arena-runtime-only`、`maintenance-combined-traces`、`maintenance-cpu-report-link`、`maintenance-hwm-lazy-id`、`maintenance-first-person-ownership`、**`maintenance-tla-input-and-fault-evidence`**（后者即 TLAS 源拒绝原因/预算与故障取证补丁，SHA256 `3e5c9998…f6113`）。

---

## 2. 隔离与方法

- **独立目录**：`D:\GTA6.CYBERLEEK\test-1225\g3-bvh-build-probe`（BVH）与 `g3-e1-taa-native`（E1），互不共享 `play/`、`runs/`、`logs/`、`cache/`。
- **独立缓存**：`cache` 为 junction，指向 `C:\v100-caches\g3-bvh-build-probe` 与 `C:\v100-caches\g3-e1-taa-native`，**运行前均为空目录**（不同于上一轮 `g2-*` 缓存，也不共用）。
- **相同存档**：每轮由 `harness.py` 把共享只读主本 `shared/data-master` 复制为该轮自己的 `runs/<tag>/data`（`7952987A`）；两组副本互相独立。
- **启动与公共环境**（`harness.py` 固定）：`play\vodka.exe run --execute --console series-s --card-budget 14848 <GTA6.Xbox.v1.0.2.1-CYBERLEEK>\game_scarlett_master.exe`；先清除父进程全部 `LARP_*`/`LMB_*`，再设 `LARP_HOME=runs\<tag>`、`LARP_DATA_DIR=runs\<tag>\data`、`LARP_GAME_DIR`、`LARP_CACHE_DIR=<root>\cache`、`LARP_SHADER_REPLACE=<root>\play\shader-replace`、`LARP_XESS_PATH`、`LARP_FSR_PATH`、`LARP_ADAPTER=V100`、`LARP_ALLOW_NO_RT=1`、`LARP_SKIP_SHADOW_MESH=0`、`LARP_PROMPTS=auto`、`LARP_DSP_REVERB=1`、`LARP_LANGUAGE=zh-CN`、`LARP_LAZY_PIPELINES=1`、`LARP_FRAME_GENERATION=off`、`LARP_DISPLAY_MODE=windowed`、`LARP_BENCH_CSV=runs\<tag>\bench.csv`、`LARP_LOG=info`。
- **BVH 轮 extras**（`timeline.json.extras` 原文）：
  `LARP_RT=off;LARP_RT_MISS=1;LARP_ALLOW_NO_RT=1;LARP_AMBIENT_EXACT_DEPTH=0;LARP_AMBIENT_WORLD_VISIBILITY=0;LARP_AMBIENT_WORLD_DIFFUSE=0;LARP_AMBIENT_WORLD_CACHE=0;LARP_AMBIENT_SSGI_BITMASK=0;LARP_AMBIENT_SSGI_BVH_REQUESTS=0;LARP_AMBIENT_HISTORY=0;LARP_AMBIENT_ONCE=0;LARP_AMBIENT_STABLE=0;LARP_AMBIENT_TINTED_FILL=0;LARP_AMBIENT_REFLECTION_CONFIDENCE=0;LARP_TITLE_BVH_SSGI=0;LARP_TITLE_BVH_QUERY_STATS=0;LARP_TITLE_BVH_BUILD_PROBE=1;LARP_TITLE_BVH_FULL_CAPTURE=0;LARP_TITLE_BVH_HEADER_PROBE=0;LARP_TITLE_BVH_RELAXED_SUBMIT=0;LARP_SOFTWARE_BVH_CAPTURE_STATS=0;LARP_D3D12_DRED=hw;LARP_UPSCALER=xess;LARP_FRAME_GENERATION=off;LARP_BENCH_CPU=1`
  —— 与要求一致：`BUILD_PROBE=1`、`FULL_CAPTURE=0`、`SSGI=0`、`DRED=hw`、XeSS（balanced，未另设质量档）、FG off；**`LARP_TITLE_BVH_RELAXED_SUBMIT=0`，未开宽松提交**；日志出现 `sendprep bypass refused; using strict retirement path`，严格路径在位；未设置任何“绕过未构建 RT 检查”的开关（`LARP_ALLOW_NO_RT=1` 是 V100 无 RT 硬件的固定运行前提，上一轮所有组相同）。
- **TAAU 轮 extras**：仅 `LARP_UPSCALER=off`（FG off 由公共环境固定；`LARP_TITLE_BVH_*` 等全部未设置——`timeline.json.extras` 只有这一项）。
- **停止规则**：BVH 仅跑 `bvh1` 一次，进程退出后**未重试**；E1 仅跑 `e1` 一次，崩溃后**未测 XeSS FG**，本轮无 E2 运行。未采截图、未重跑 C/F 等其它组、未做任何发布。
- 轮次参数（仅影响世界后测量，本轮均未进世界）：BVH `--warmup 10 --measure 10 --start-timeout 600`；E1 `--warmup 20 --measure 15 --start-timeout 600`。

---

## 3. BVH builder-only 探针（`g3-bvh-build-probe/bvh1`）

### 3.1 运行时间线与实际退出状态

| 时刻 (UTC) | 事件 |
|---|---|
| 04:12:45 | 启动（`launch_time=2026-12-26T04:12:45Z`，pid 11744） |
| 04:12:46.708826 | `WARN larp_gpu::bvh: experimental native title BVH builder probe: original calls and allocations preserved; raw rendering walkers disabled`（探针启用） |
| 04:12:46.716845 | `INFO larp_gpu::host: device-removed data (DRED) on (LARP_D3D12_DRED): auto-breadcrumbs and page faults are recorded for a GPU crash's report, at a little GPU and CPU time`（DRED 已启用，无 “not a switch word” 警告） |
| +7.0 s（约 04:12:52） | 标题画面到达（`title_seconds=7.0`，`title_elapsed_us=1193229`）；之后 25 次 Enter 尝试 |
| 04:14:19.29–.54 | builder 调用集中完成：17 次 `native BVH pipeline lookup … ready=true`、17 次 `direct compute dispatch recorded=true`、17 条 `native title builder CPU call returned; GPU completion not established` |
| 04:14:30.031 | `card wait 1: the relay not finished after 5 s; … graphics queue reached 15374 of 15375 wanted …`（首轮 blocker 采样） |
| 04:14:37.712 | `ERROR … device removal: collecting DRED data` |
| 04:14:37.713 | `ERROR … host GPU device removed while waiting for the relay; breadcrumbs (done/count, list) […]; a list stopped at command 4157 of 9017 (op 6 Dispatch) …`；退出码 `2289696773 = 0x887A0005` |
| 04:14:43 左右 | 进程结束，`total_seconds=117.8`，`world_seconds` 缺失 |

- **实际退出状态**：`rc=2289696773`（`0x887A0005`，`DXGI_ERROR_DEVICE_REMOVED`）；移除原因 `device removed: GPU 不响应更多的命令，最为可能的原因是调用应用程序传递了无效的命令。 (0x887A0006)`。日志无 `unhandled exception`、无 `freeze: frame`、无 `stall: no frame begun`、无 `LineWait`。
- **没有进入世界**：`world_seconds` 为空，无世界内 FPS/显存/截图；`bench.csv` 只有 3719 行标题/加载期帧（世界外数据不作为性能结论）。

### 3.2 builder 活动（严格退休路径，探针生效）

| 日志事件 | 行数（唯一值） |
|---|---|
| `native title BVH builder probe: queued spilled compute pipeline shader=…` | 53（52 唯一） |
| `native title BVH: verified spilled builder raw-memory bind allowed; ordinary walker guards retained hash="…"` | **19**（19 唯一，全部属于上面 52 个） |
| `native BVH pipeline lookup; … ready=true` | 17 |
| `native title BVH direct compute dispatch recorded=true` | 17（`count=1,2,3,…,4096`，`reason="recorded"`） |
| `native title builder CPU call returned; GPU completion not established` | 17：`kind="build"` 14 次（call 1–14；13 次 `count=16`、1 次 `count=7`，`allocation_count=8 allocation_epoch=8 ledger_invalid=false`）+ `kind="rehydrate"` 3 次（call 15/16/32，`count=16`） |
| `native title BVH: sendprep bypass refused; using strict retirement path` | 1 |
| `native title BVH exact CPU TLAS input receipt` | **0**（`FULL_CAPTURE=0`，本轮未请求 TLAS 捕获） |
| `scene_ready` / `known_opaque_hits` / `native BVH SSGI exact diffuse trace receipts` / `native BVH SSGI query GPU readback` / `SSGI partial native BVH opaque occlusion dispatched` / `native title BVH submission landed` | 0 / 0 / 0 / 0 / 0 / 0 |

- 17 次 builder CPU 调用全部只走到 “CPU call returned; **GPU completion not established**”，没有任何完成回执。
- 与 72fb6f4 D 组的 21 条 raw-memory 放行不同，本轮实际绑定并放行的是 **19** 条（19 ⊆ 52 spilled）；因按要求不重复挂死，未再追这一差异。

### 3.3 DRED 证据（原文行见 `evidence/bvh1-dred-and-builder-lines.txt`、`runs/…/err.txt` 行 631 等）

1. **DRED breadcrumbs**：设备移除行携带 85 条 `done/count, list` 节点。唯一被点名为“停住”的 list 是：
   `; a list stopped at command 4157 of 9017 (op 6 Dispatch), current list 13, id 26081, pipelines ["[compute ced45910ad577dcb]", …, 共 31 条 compute], commands 4141..4173 between its barriers`
   - 这 31 条 compute 中：**26 条属于本轮 52 个 spilled builder 哈希**；**19 条属于本轮 19 个 raw-memory 放行哈希（19/19 全部在列）**。交集清单见 `evidence/bvh1-dred-evidence.txt` 的 `[stopped list]` 段。
   - 停住的 command 4157 所在区间 `4153..4164` 共 12 条命令，DRED 全部标为 **`op 6 Dispatch: no marker`**——没有把 stop 归到某一条具体 dispatch 的 marker/程序名。
2. **list 状态**：`list 14–29` 全部 `no completed breadcrumbs (0/N, first op op 46 BeginCommandList), execution unconfirmed`（其中一条 `no matching command list metadata`），即尚未开始；`list 13` 是唯一开始后停住的 list（4157/9017，14/30）。由此**推断**：submission 15070 的 list 0–12 已完成，**最后完成的 list 是 list 12（13/30）**；DRED 自身只点名停住的 list 13（及未开始的 14–29）。
3. **page fault**：DRED 报告里 **0 条** `DRED fault` / `page fault at 0x…` 行；`page fault` 一词只出现在 DRED 启用说明中。也就是说本次移除是 GPU 挂死（0x887A0006）而非 GPU 访问违例，**DRED 没有给出故障 VA / 分配归属**。
4. **队列 fence / card wait**（原文）：
   - `card wait 1: the relay not finished after 5 s; it waits for the graphics queue to reach 15375; graphics queue reached 15374 of 15375 wanted; compute queue reached 0 of 0 wanted; copy queue reached 4109 of 4109 wanted; last cross-queue waits: graphics for compute 0, compute for graphics 0; submissions started 15070, finished 15069`
   - `card wait: graphics queue copy dependency at first blocked sample: fence 4109 (reached 4109)`
   - `in the line at the failure: 1 flights, oldest first (the order they land in): submissions [15070]`
   - `device removal: the submitting thread was between submissions (1 submissions started and not finished), of 0 lists, for 12684.2 ms … submissions started 15070 finished 15069`
   - 首个世界提交 = **submission 15070（graphics queue，fence 15375，30 lists）**；list 13 即为上述停住 list（`in the line at the failure, submission 15070 …, list 13 (14 of 30 as they run): pipelines […31 条…]`）。
5. **其它 list 的管线集合**（挂起提交 30 个 list，完整表见 `evidence/bvh1-dred-evidence.json` 的 `per_list` 与 raw err 行 730–759）：list 2/4/6/8 各含相同的 3 条 compute（`9146291b38ea9ce1`、`3b471c122be79b3e`、`9f017d9011377efa`，非 builder 集）；list 15 含 `dede4add85d1b300`、`565cc0b38920b229`；list 17 含 11 条 compute；list 21 含 6 条；list 24 含 13 条；list 26 / 28 以 mesh 管线为主（失败摘要行被 “and 10 more” / “and 23 more” 截断）。**只有 list 13 携带 builder 的 26/52 spilled 与 19/19 raw-memory 集**。

**判断边界**：DRED 把挂死位置收敛到世界首帧提交 15070 的 **list 13 内部一组连续 Dispatch（4153–4164）**，而该 list 的 compute 管线集合正好覆盖全部 19 个 raw-memory 放行 builder 管线与 26/52 个 spilled builder 管线——这是目前最强的定位证据。但 DRED 在这段命令上**无 marker**、**无 page-fault VA**，同一 list 还含 5 条不属于 spilled 集合的 compute（`ced45910ad577dcb`、`3cf39f4495b908d0`、`8f9eb68d0c6dd5cf`、`969c1cef8b783b39`、`e30970f1727063fd`），其它 list 也有普通 compute/mesh 工作，因此**仍不能断言某个具体 builder kernel 导致了挂死**。**builder-only 未完成首个世界帧：无 builder 成功，更不是 BVH SSGI 集成成功。**

### 3.4 与 72fb6f4 D 组对照

| 项 | 72fb6f4 D（`LARP_TITLE_BVH_SSGI=1`，3 次） | f8f73b34 bvh1（builder-only，1 次） |
|---|---|---|
| 进世界 | 否 3/3 | 否 1/1（按要求只 1 次） |
| 退出 | `2289696773`（`0x887A0005`），原因 `0x887A0006` | 同 |
| DRED | 未启用，无 DRED 报告 | **启用**；85 条 breadcrumbs；停住 **list 13（id 26081）command 4157/9017 op 6 Dispatch**；无 page fault、无 marker |
| `queued spilled compute pipeline` | 53 条 / 52 唯一 | 53 / 52 |
| raw-memory 放行 | 21 | **19** |
| lookup ready / dispatch recorded / builder CPU call | 17 / 17 / 17（build 14 + rehydrate 3） | 17 / 17 / 17（build 14 + rehydrate 3） |
| `sendprep bypass refused` | 1 | 1 |
| TLAS CPU 回执 | 6 条，全负面（`PreflightNoCpuSource`×2、`BudgetRefused`×2、`NoMatchingPreflight`×2） | **0 条**（本轮 `FULL_CAPTURE=0`、`SSGI=0`，未请求捕获） |
| `scene_ready` / `known_opaque_hits` / diffuse receipts / query readback / landed | 0 / 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 |
| 挂起提交定位 | 14690 / 5002 / 4962（队列快照）；26/52 builder、19/21 raw-memory | 15070（fence 15375）；**DRED breadcrumb：list 13 内 26/52 builder、19/19 raw-memory** |

本轮 `SSGI=0`、`FULL_CAPTURE=0`，因此新增 `maintenance-tla-input-and-fault-evidence.patch` 的 TLAS 源拒绝原因/预算行为（`native title BVH exact CPU TLAS source refusal` 等）在本轮**不可观察**（0 条相关日志）；本轮没有测 SSGI 集成、traversal 或任何回退路径。

---

## 4. 原生 TAAU E1（`g3-e1-taa-native/e1`）

### 4.1 运行结果与退出状态

- 启动 `2026-12-26T04:17:22Z`（pid 28420）；`total_seconds=5.6`；`title_seconds`、`world_seconds` 均缺失（未到标题画面判定阈值）；**未进入世界**。
- **实际退出状态**：`rc=3221225477`（`0xC0000005`，`EXCEPTION_ACCESS_VIOLATION`）；无 `freeze: frame`、无 `stall: no frame begun`。
- 本轮 extras 只有 `LARP_UPSCALER=off`；`FG off` 来自公共环境；全部 BVH 开关未设置。没有 `input_receipts`、`history resets`、XeSS 生成帧相关日志（均为 0 条）。

### 4.2 native upscaler mode selection receipt（新补丁输出）

- `2026-12-26T04:17:27.474290Z INFO vodka::hooks: native upscaler mode selection; resource creation not established picked=7 answered=6 caps=96`
  - **picked=7**（标题原选择，FidelityFX 档）→ **answered=6**（返回给标题：无 PC upscaler 应答时映射为标题自带 TAA2，见 `larp/apps/larp/src/hooks.rs` 的 `map_upscaler_mode`）→ **caps=96（0x60，含 0x40 位）**。
  - 该行本身注明 “resource creation not established”——**只证明模式选择回执，不证明原生 TAAU 的渲染尺寸/资源已建立或路径成功**。
- 相邻日志：04:17:27.417047 `WARN larp_hle::settings: Series S native TAAU: using stock 2/3 scaling mode instead of unverified larger render pool`；04:17:27.474301 `INFO vodka::hooks: upscaler: the title's own renders at 1280x720 of a 1920x1080 output (the title's own scale; set the render scale to change it)`；04:17:27.884479 `WARN larp_gpu::dlss: Series S native TAAU: unverified scale above two thirds; preserving the title's render and resolve sizes`；随后崩溃。

### 4.3 崩溃证据（AV 指令字节、寄存器、调用栈）

- `larp: first-chance exception 0xc0000005 at larp-image-b99f876b74d4a77f.dll+0xbfb84c (read 0xc: nothing mapped there)`，随即 `larp: unhandled exception 0xc0000005 at larp-image-b99f876b74d4a77f.dll+0xbfb84c (read 0xc: nothing mapped there)`（04:17:27.884–.887Z；两次输出内容一致，记录于 `crashes.log` 的 `unix time 1798258647, process 28420` 块）。
- **`access fault instruction bytes: 8b 70 0c e8 dc b8 39 04 48 89 c1 48 89 c7 e8`**（14 字节，位于故障 PC；地址属于 `larp-image…+0xbfb84c` 的只读代码窗口）。
- **寄存器**（第一机会与未处理输出相同）：

| | | | |
|---|---|---|---|
| `rax 0x0` | `rbx 0x208d42d9188` | `rcx 0x40` | `rdx 0x0` |
| `rsi 0x90738a680` | `rdi 0x90738a5c0` | `rsp 0x1be18ff620` | `rbp 0x4000` |
| `r8 0x1` | `r9 0x2edc1900` | `r10 0x7ff67be4c400` | `r11 0x956fdfbfc` |
| `r12 0x0` | `r13 0x88` | `r14 0x0` | `r15 0xffffffff00000000` |

- **调用栈**（`larp-image-b99f876b74d4a77f.dll` 除注明外）：

| # | 帧 |
|---|---|
| #0 | `larp-image-b99f876b74d4a77f.dll+0xbfb84c` |
| #1 | `larp-image-b99f876b74d4a77f.dll+0x24735e1` |
| #2 | `larp-image-b99f876b74d4a77f.dll+0x23cf580` |
| #3 | `larp-image-b99f876b74d4a77f.dll+0x23cf2d3` |
| #4 | `larp-image-b99f876b74d4a77f.dll+0x23cf104` |
| #5 | `larp-image-b99f876b74d4a77f.dll+0x2215eca` |
| #6 | `vodka.exe+0xbef96e` |
| #7 | `KERNEL32.DLL+0x2e8d7` |
| #8 | `ntdll.dll+0x8c53c` |

- 字节解读（仅指令解码，用于核对 `read 0xc`）：x86-64 下首 3 字节 `8b 70 0c` = `mov esi, dword ptr [rax+0xc]`；`rax=0` 即读 `0xc`，与异常 “read 0xc: nothing mapped there” 相符；随后的 `e8 …`/`48 89 c1`/`48 89 c7`/`e8 …` 为后续 `call`、`mov rcx, rax`、`mov rdi, rax`、`call` 等指令。**这只是故障指令字节的解码，不能据此指认对象或函数**（与 `research/retest-72fb6f4/README.md` 的边界一致）。
- 与 72fb6f4 E1 对照：同一偏移 `+0xbfb84c`、同一 `read 0xc`、`rax=rdx=0`、前 5 个返回 offset 完全一致；#6 为 `vodka.exe+0xbef96e`（旧候选为 `+0xbed5fe`，EXE 重建所致）；本轮新增了**指令字节**与**模式 receipt**。

### 4.4 XeSS FG

**未测**：E1 未进入世界，按要求不再测 XeSS FG（本轮没有 E2 运行，也没有 `input_receipts`/生成帧/`history resets`/倍率数据）。

---

## 5. 证据索引（均在 `tests/reports/vodka-092-v100-1225-f8f73b34-m5-retest/`）

| 路径 | 内容 |
|---|---|
| `REPORT.md` | 本报告 |
| `build-info.json`、`summary.json` | 候选/工件/运行的结构化记录（构建校验、退出码、DRED 解析、E1 崩溃解析） |
| `artifact/candidate092.json`、`artifact/SHA256SUMS.txt`、`artifact/BUILD-ID.txt`、`artifact/verification.txt` | 工件元数据与 SHA256 核验 |
| `runs/g3-bvh-build-probe/bvh1/` | `err.txt`（原始，254,922 B）、`out.txt`、`harness.log`、`timeline.json`、`bench.csv`、`bench.cpu.csv`、`gpu.csv`、`gpu-procs.txt`、`settings.ini`、`vram-observed.json`、`game-window.json`、`crashes.log`（原始，含该存档历史与本轮 block） |
| `runs/g3-e1-taa-native/e1/` | 同上（`err.txt` 43,213 B、`crashes.log` 251,320 B 等） |
| `evidence/bvh1-keyword-counts.json` | bvh1 关键字计数 |
| `evidence/bvh1-dred-evidence.json` / `.txt` | DRED 结构化解析：85 条 breadcrumbs、停住 list 13 全 31 条管线及与 spilled/raw-memory 集合交集、命令 4153–4164、card wait 原文、per-list 表 |
| `evidence/bvh1-dred-and-builder-lines.txt` | bvh1 全部 builder/DRED/card-wait/failure 行（带原始行号） |
| `evidence/bvh1-crash-block-this-run.txt` | 从该轮 `crashes.log` 按启动时间/进程筛出的本轮 block（pid 11744） |
| `evidence/e1-mode-and-crash-lines.txt` | E1 模式选择/缩放告警/异常块（带原始行号，含完整栈与寄存器） |
| `evidence/e1-crash-block-this-run.txt`、`evidence/e1-keyword-counts.json` | E1 本轮 `crashes.log` block（pid 28420）与关键字计数 |
| `evidence/extras-bvh1.txt` | BVH 轮 extras 原文 |
| `sha256.txt` | 报告目录内全部文件（除其自身）的 SHA256 清单 |

说明：`runs/*/…/crashes.log` 来自共享存档副本 `data/7952987A/crashes.log`，**在本次运行前已含更早测试写入的历史条目**（旧时间戳/旧进程）；本轮条目已按启动时间+pid 单独筛到 `evidence/*-crash-block-this-run.txt`。`evidence/*.txt` 为去掉终端 ANSI 颜色后的摘录；`err.txt`/`out.txt` 保持原始字节。

---

## 6. 限制与判断边界

- **BVH**：本轮只跑 1 次 builder-only（挂死后按要求停止），未重复挂死、无重复样本；**未完成首个世界帧**，因此“原生 builder 能否完成首个世界帧”的答案是**否（本轮未完成）**。DRED 定位到 list 13 的 Dispatch 区间，但**无 page fault VA、无 command marker**，不能断言具体哪个 kernel 导致挂死。builder-only 即使进入世界也只是 builder 探针成功，**不等于 BVH SSGI 集成成功**；本轮未启用 SSGI（`SSGI=0`）也未请求捕获（`FULL_CAPTURE=0`），没有任何回退/clean-miss 被算作成功。
- **TAAU**：E1 仍在启动期以 `+0xbfb84c` / `read 0xc` / 同一栈崩溃；模式 receipt 与指令字节是诊断增量，**不是修复证据**；XeSS FG 未测。
- 未测 SSGI、未测 TLAS 预算补丁的行为、未跑 E2 或其它组、未采截图；画质与可玩性判断留给主人。**未发布任何版本/稳定标签**。
- 两组目录、缓存、存档副本互相独立；EXE/启动器/着色器全部来自本包（EXE `583b4a93…`、启动器 `69c2e2fb…`），未混用旧 EXE/启动器/着色器。全部运行环境变量逐项记录于 `timeline.json.extras` 与 `build-info.json`。
