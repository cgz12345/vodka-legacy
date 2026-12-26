# 维护 6 候选 6a53d7bb（BUILD-ID `6a53d7bb6f30-20261226051026`）V100 定向复测：BVH builder-only 挂死与 E1 只读反汇编

**日期**：2026-12-26（UTC 06:09–06:12） · **主机**：Tesla V100-SXM2-16GB（16384 MiB，驱动 582.78，RT tier 1.0，`--console series-s --card-budget 14848`） · **前一份报告**：`tests/reports/vodka-092-v100-1225-f8f73b34-m5-retest`（commit `3eba92d`）

---

## 0. 结论摘要

| 测试 | 轮次 | 进世界 | 实际退出状态 | 结果 |
|---|---|---|---|---|
| **BVH builder-only**（`LARP_TITLE_BVH_BUILD_PROBE=1`、`FULL_CAPTURE=0`、`SSGI=0`、`RELAXED_SUBMIT=0`、`LARP_D3D12_DRED=hw`、`LARP_TITLE_BVH_DRED_MARKERS=1`、XeSS Balanced、FG off） | **1/1**（按要求一次，挂死后立即停止，不重复） | **否** | `rc=2289696773 (0x887A0005)`；移除原因 `0x887A0006` | 首个世界提交（submission 14766 / graphics fence 15060，30 lists）GPU 挂起，约 16.4 s 后设备移除。DRED 已启用并给出停住的 list：**list 10（id 25549），command 14518/15360，op 6 Dispatch**；该 list 的 31 条 compute 管线中 **26 条是 52 个 spilled builder 哈希、19 条是本轮全部 19 个 raw-memory 放行哈希（19/19）**。维护 6 新增的 builder dispatch marker **确实被记录**（该 list 7428 条 note；末尾可见 `… direct dispatch [compute e30970f1727063fd] group_base=0 groups=1x1x1 builder=false`），但 **DRED 配对因 runtime history 7013 条 SETMARKER 与 7428 条记录 note 不一致（差 415）被拒**，停住命令附近 8 条 Dispatch 全为 `no marker`；**无 page fault 地址**。**builder-only 未完成首个世界帧** |
| **E1 原生 TAAU** | **本轮未重跑**（按指示：E1 未启动，不必反复跑） | — | — | 对与 M6 包 **同 SHA256** 的 `larp-image-b99f876b74d4a77f.dll`（`3345a190…6898`）做只读反汇编：崩溃指令 `0xbfb84c: mov esi, dword ptr [rax+0xc]`；`rax` 由 `0xbfb840` 读取 `.data` 全局 `0x8420810`（崩溃时为 NULL，位于未初始化带）；**唯一写入者** `0x5adb55c`（初始化器 `0x5adb410..0x5adb5d0`，经 `.rdata` 初始化表项 `0x6186918 → 0x5ad76b0` 的 `call 0x145adb410` 调用）；调用链 `vodka.exe+0xbef96e → 0x2215ea0 → [rsi]（0x23cefe0）→ 0x23cf210 → 0x23cf4c0 → [rax+0x80]（rax=[0x75de450] → 0x2473560 退出回调分发器）→ 0xbfb0b0 → 0xbfb84c`。E1 仍不可启动，**XeSS FG / E2 本轮不测** |

**一句话**：维护 6 的维护性修复（目录命中刷新 id/epoch、builder dispatch marker）已进入候选并被本轮日志部分观察到（marker 记录存在、`sendprep bypass refused` 严格路径在位），但 **BVH builder-only 仍在首个世界提交上挂死、未完成首个世界帧**；新增 marker 因 runtime/notes 计数不一致（7013 vs 7428）被配对逻辑拒绝，**仍不能把停住点归因到单条 dispatch**。**E1 仍以同一 `+0xbfb84c` / `read 0xc` / 同一栈崩溃**，本轮按要求只做只读反汇编，给出 RVA 级故障点、RAX 定义与初始化路径，**未打补丁、未绕过检查**。builder-only 即便成功也**不等于 BVH SSGI 集成成功**；本轮连 builder-only 成功都没有，也没有任何回退/清洁 miss 被当作成功。

---

## 1. 候选与制品核验

| 项 | 期望 / 要求 | 实际 | 一致 |
|---|---|---|---|
| Wrapper commit | `61400c9e82e66b8bace5d90e866662d85c9f87c5` | `research/maintenance-6/README.md` 记录 wrapper `61400c9e…87c5`（Full Windows CI run `51900352833`） | 是 |
| Artifact | `17894572680` | 外层 `candidate-m6.zip`，**59,735,694 B**，SHA256 `cc32438d9a8b7c73e10359ff9c42f9d52a9cd19f0b9cc08b00084f370166ddca`（3 项：`vodka-candidate/dist/vodka-win64.zip`、`vodka-candidate/dist/SHA256SUMS.txt`、`candidate092.json`） | 是 |
| 内部 ZIP SHA256 | `b6a909b90c07852f03fc428b3301bfb0fff0abfc8d99b1b0cacb42d1af4ed51e` | `vodka-win64.zip`，**59,840,509 B**，360 项，SHA256 `b6a909b9…d51e`；与包内 `SHA256SUMS.txt` 行 `b6a909b9…d51e  vodka-win64.zip` 一致 | 是 |
| BUILD-ID | `6a53d7bb6f30-20261226051026` | 包内 `BUILD-ID.txt` 与已解压 `play/BUILD-ID.txt` 逐字一致 | 是 |
| 源码树 / 提交 | tree `0672e3b0c2dde25e65a506ea43bd087646175c3b` | `candidate092.json`：`source_tree=0672e3b0…7c3b`，`source_commit=6a53d7bb6f30c1a6de8d0f55f5f558faa9d61638`，`maintenance_stage=isolated-v100-retest-directory-breadcrumb`，`hardware_test_base=df46c44f…be48d`（即 M5 tree）、`hardware_test_wrapper=c7fe23ef…c8a48c`（即 M5 wrapper），`candidate=true`、`production_ready=false`、`compact_experiment=false`、`post_patches=126` | 是 |
| EXE | 39,942,656 B，`ddb67c174969847383eb9d817b02b7b83bacefe0f0d8406085f136ef71a825a9` | 实测一致 | 是 |
| 启动器 | 21,387,776 B，`2d4616d267ec293ddad7be58002211433e7464c3123d6af13a2355f256bba819` | 实测一致 | 是 |
| 着色器 | 342 文件 | `shader-replace/` **342**（258 `.dxil`、7 `.interface`、77 `.compute.views`，全部来自本包，未混用旧模板） | 是 |
| 脚本 | `scripts/get-runtimes.ps1` 16,210 B | `3acfcedc…7954`（与 M5 模板逐字节相同） | 是 |
| 符号制品 | `17894869199`（链接符号 / PDB） | **未下载**；README 记录 PDB sha `45141e9d…e90d0`、GUID `f862b7d6-a927-453c-8dfd-2caf54d62ecc` age 1 与 EXE 匹配 | 说明 |

**本候选相对 M5 的唯一新增 patch**：`maintenance-directory-and-builder-marker.patch`（sha256 `e29935a06becffc0ae6e3db7d9b3d234e147a3b62d1861a723bba8bb21a728cc`，`source_tree=0672e3b0…`；`post_patches` 125 → **126**）。内容（此前已读 patch）：

- `crates/larp-gpu/src/memory.rs`：`Memory::map` 命中已有目录项（`n != 0`）由 `return Ok(())` 改为 `return self.mark_used((n - 1) as usize)`；新编号 `next_handout()`（`handed += 1; refresh_epoch += 1`）；`refresh_key = 3<<62 | kind<<59 | (value & ((1<<59)-1))`；含单测与 WARP 实测（mapped-directory hit / fresh scan）。
- `crates/larp-gpu/src/draw.rs`：两处 native-list direct dispatch 前调用 `list.note_builder_dispatch(…)`，文本 `native-list direct dispatch [<kind> <hash>] group_base=<base> groups=<x>x<y>x<z> builder=<bool>`。
- `crates/larp-gpu/src/host.rs`：`builder_dispatch_markers_enabled(mode, strict, asked) = mode == DredMode::Hardware && strict && asked`；`note_builder_dispatch` 需 `dred_hw_on() && dred_on() && is_native_builder_recording()`，经 `OnceLock` 读 `LARP_TITLE_BVH_DRED_MARKERS == "1"` 后 `marker()`（`SetMarker` + 推入 `notes`）；`pair_dred_markers(history, notes, fault_va)` 统计 runtime 历史 SETMARKER 数并**要求与 notes 数相等**，不等则返回 `Err(count)` 并打印 `, marker count mismatch (… runtime, … recorded)` → 附近命令在报告中显示 `no marker`。

`means`：外层/内层/EXE/启动器/着色器/BUILD-ID 全部来自本包；第三方运行时 DLL（D3D12 Agility、dlss、fsr、mfg、streamline、xess、SDL3.dll、bindings.ini）从上一轮已验证模板原样复制，未混用旧 EXE/启动器/着色器。详见 `build-info.json`、`artifact/verification.txt`、`artifact/candidate092.json`。

---

## 2. 隔离与方法

- **独立目录**：`C:\v100-work-m6\g4-bvh-build-probe`（M6 工作根 `C:\v100-work-m6`，**不在** `D:\GTA6.CYBERLEEK\test-1225` 树下，未与 M5 的 `g3-bvh-build-probe` / `g3-e1-taa-native` 共享 `play/`、`runs/`、`logs/`、`cache/`）。
- **独立缓存**：`g4-bvh-build-probe\cache` 为 junction，指向 `C:\v100-caches\g4-bvh-build-probe`（新目录；未使用 M5 的 `g3-*` 缓存）。缓存内标题映像 `images/larp-image-b99f876b74d4a77f.dll` SHA256 `3345a1906bcb0841879332cb0b2c453fe5191981073399633a3daa2caa646898`，与 M5 E1 缓存同一哈希（第 4 节反汇编对两轮同样有效）。
- **独立存档副本**：`harness.py` 把共享只读主本复制为本轮自己的 `runs/bvh1/data`（`7952987A`），与 M5 副本互相独立。
- **启动与公共环境**（`harness.py` 固定）：`play\vodka.exe run --execute --console series-s --card-budget 14848 <GTA6.Xbox.v1.0.2.1-CYBERLEEK>\game_scarlett_master.exe`；先清除父进程全部 `LARP_*`/`LMB_*`，再设 `LARP_HOME`、`LARP_DATA_DIR`、`LARP_GAME_DIR`、`LARP_CACHE_DIR=<root>\cache`、`LARP_SHADER_REPLACE=<root>\play\shader-replace`、`LARP_XESS_PATH`、`LARP_FSR_PATH`、`LARP_ADAPTER=V100`、`LARP_ALLOW_NO_RT=1`、`LARP_SKIP_SHADOW_MESH=0`、`LARP_PROMPTS=auto`、`LARP_DSP_REVERB=1`、`LARP_LANGUAGE=zh-CN`、`LARP_LAZY_PIPELINES=1`、`LARP_FRAME_GENERATION=off`、`LARP_DISPLAY_MODE=windowed`、`LARP_BENCH_CSV=runs\<tag>\bench.csv`、`LARP_LOG=info`。
- **BVH 轮 extras**（`timeline.json.extras` 原文，共 27 项，逐项见 `evidence/extras-bvh1.txt`）：
  `LARP_RT=off; LARP_RT_MISS=1; LARP_ALLOW_NO_RT=1; LARP_AMBIENT_{EXACT_DEPTH,WORLD_VISIBILITY,WORLD_DIFFUSE,WORLD_CACHE,SSGI_BITMASK,SSGI_BVH_REQUESTS,HISTORY,ONCE,STABLE,TINTED_FILL,REFLECTION_CONFIDENCE}=0; LARP_TITLE_BVH_SSGI=0; LARP_TITLE_BVH_QUERY_STATS=0; LARP_TITLE_BVH_BUILD_PROBE=1; LARP_TITLE_BVH_FULL_CAPTURE=0; LARP_TITLE_BVH_HEADER_PROBE=0; LARP_TITLE_BVH_RELAXED_SUBMIT=0; LARP_SOFTWARE_BVH_CAPTURE_STATS=0; LARP_D3D12_DRED=hw; LARP_TITLE_BVH_DRED_MARKERS=1; LARP_UPSCALER=xess; LARP_FRAME_GENERATION=off; LARP_BENCH_CPU=1`
  —— 与要求一致：`BUILD_PROBE=1`、`FULL_CAPTURE=0`、`SSGI=0`、`RT=off`、`RT_MISS=1`、`RELAXED_SUBMIT=0`（严格提交）、`DRED=hw`、`DRED_MARKERS=1`、XeSS（balanced，未另设质量档）、FG off；日志出现 `sendprep bypass refused; using strict retirement path`。未设置任何“绕过未构建 RT 检查”的开关（`LARP_ALLOW_NO_RT=1` 是 V100 无 RT 硬件的固定运行前提，前一轮所有组相同）。
- **GPU 检查（不杀训练）**：`pre-gpu.txt`（UTC `2026-12-26T06:09:05Z`，测试前）：`Tesla V100-SXM2-16GB, 88 MiB, 16384 MiB, 0 %`；compute apps 仅有 PID 2252 `EpicGamesLauncher.exe`、PID 3620 `EOSOverlayRenderer-Win64-Shipping.exe`（两者 `[N/A]`）→ **无量化/计算训练占用**，按指示继续；未终止任何进程。`gpu-procs.txt` 在 launch 与 end 两次采样均为同样两个进程；`gpu.csv` 显存峰值 **6423 MiB**（挂起段 util 100%），进程退出后回到 **88 MiB**。
- **停止规则**：BVH 仅跑 `bvh1` 一次，进程退出后**未重试**（`attempts=1`）；**E1 本轮未运行**（任务要求只做一次 builder-only，E1 仅只读分析）；无 E2 / XeSS FG 运行。未采截图、未发布任何版本/稳定标签。
- 轮次参数（仅影响世界后测量，本轮未进世界）：`--warmup 10 --measure 10`（`timeline.json`）。

---

## 3. BVH builder-only 探针（`g4-bvh-build-probe/bvh1`）

### 3.1 运行时间线与实际退出状态

| 时刻 (UTC) | 事件 |
|---|---|
| 06:09:05 | 测试前 GPU 进程/显存采样（`pre-gpu.txt`；无量化训练） |
| 06:09:26 | 启动（`launch_time=2026-12-26T06:09:26Z`，pid 6728；harness `launched pid=6728`） |
| 06:09:28.214994 | `WARN larp_gpu::bvh: experimental native title BVH builder probe: original calls and allocations preserved; raw rendering walkers disabled`（探针启用） |
| 06:09:28.222340 | `INFO larp_gpu::host: device-removed data (DRED) on (LARP_D3D12_DRED): auto-breadcrumbs and page faults are recorded for a GPU crash's report…`（DRED 已启用；无 “not a switch word” 警告） |
| 06:09:31.822410 | `host queues: async compute enabled=true default=true` |
| 06:09:32.433596 起 | 53 条 `native title BVH builder probe: queued spilled compute pipeline shader=…`（52 唯一） |
| +7.4 s（约 06:09:33.4） | 标题画面到达（`title_seconds=7.4`，`title_elapsed_us=1182342`）；之后 24 次 Enter 尝试（`enters=24`） |
| 06:10:32.924163 | `session watch … minute 1: no second of it in the world; …` |
| 06:10:59.574760–06:10:59.820737 | builder 调用集中完成：17 条 `native BVH pipeline lookup … ready=true`、17 条 `native title BVH direct compute dispatch recorded=true`、17 条 `native title builder CPU call returned; GPU completion not established`、19 条 `verified spilled builder raw-memory bind allowed …` |
| 06:11:00.238926 | `native title BVH: sendprep bypass refused; using strict retirement path`（严格路径在位） |
| 06:11:13.822493 | `card wait 1: the relay not finished after 5 s; it waits for the graphics queue to reach 15060; graphics queue reached 15059 of 15060 wanted; compute queue reached 0 of 0 wanted; copy queue reached 4055 of 4055 wanted; last cross-queue waits: graphics for compute 0, compute for graphics 0; submissions started 14766, finished 14765` |
| 06:11:13.822520 | `card wait: graphics queue copy dependency at first blocked sample: fence 4055 (reached 4055)` |
| 06:11:19.629900 | `stall: no frame begun; every thread's stack follows (said once)` |
| 06:11:19.629979 | `stall: no frame begun for 20 s (frame 3691); probing_driver_cache=false; the submitting thread is between submissions (of 0 lists) for 10810.2 ms; …` |
| 06:11:19.629991 | `freeze: frame 3691 has not ended after 20066 ms; longest waits: CardWait 10837 ms (thread 32752 "larp-relay"), LineWait 10837 ms (thread 6656 ""), …; card memory 6226 MB used of 15376 MB; …` |
| 06:11:25.191039 | `ERROR larp_gpu::host: device removal: collecting DRED data` |
| 06:11:25.192209 | `ERROR larp_gpu::host: host GPU device removed while waiting for the relay; breadcrumbs (done/count, list) [86 项]; a list stopped at command 14518 of 15360 (op 6 Dispatch), current list 10, id 25549, pipelines [31 条 compute], marker count mismatch (7013 runtime, 7428 recorded), commands 14465..14529 between its barriers: …` |
| 06:11:25.192305 | `device removal: the submitting thread was between submissions (1 submissions started and not finished), of 0 lists, for 16373.2 ms … submissions started 14766 finished 14765; the last 96 things done, newest last:` |
| 06:11:25.1928x | 30 条 `in the line at the failure, submission 14766 (graphics queue, fence 15060), list N of 30 as they run: pipelines […]`（N=0..29） |
| 约 06:11:29.5 | 进程退出，`total_seconds=123.5`（`title_seconds=7.4`，`world_seconds` 缺失） |

- **实际退出状态**：`rc=2289696773`（`0x887A0005`，`DXGI_ERROR_DEVICE_REMOVED`）；移除原因 `device removed: GPU 不响应更多的命令，最为可能的原因是调用应用程序传递了无效的命令。 (0x887A0006)`。`err.txt` 末 `larp: host GPU failure: host GPU device removed while waiting for the relay; …` 行 11,175 字符，随 `crashes.log` 记录 3 条 pid 6728 block（unix `1798265485`）。
- **没有进入世界**：`world_seconds` 为空，无世界内 FPS/显存/截图；`bench.csv` 3,688 行仅为标题/加载期帧（世界外数据不作为性能结论）。
- **无异常类崩溃**：无 `unhandled exception` / `first-chance exception`、无 DRED page fault 条目；`stalls.log` 5 条（frame 2556 20 s、frame 2486 20 s、frame 2604 20 s、frame 2604 **60 s / 50185.9 ms**、frame 3691 20 s）。

### 3.2 builder 活动（严格退休路径，探针生效）

| 日志事件 | 行数（唯一值） |
|---|---|
| `native title BVH builder probe: queued spilled compute pipeline shader=…` | 53（**52** 唯一） |
| `native title BVH: verified spilled builder raw-memory bind allowed; ordinary walker guards retained hash="…"` | **19**（19 唯一，19 ⊆ 52 spilled） |
| `native BVH pipeline lookup; … ready=true` | 17（**仅 6 唯一哈希**：`3cea4534bbc15632`、`f6e47efa50226beb`、`3b90165a77d95cdf`、`198f6dfd2b81bcea`、`4b5aedc0e96b0770`、`28918b7150a7aad5`；`count` 1,2,…,8,16,…,4096、`ready=true`；全部 ⊆ spilled） |
| `native title BVH direct compute dispatch recorded=true` | 17（`reason="recorded"`） |
| `native title builder CPU call returned; GPU completion not established` | 17：`kind="build"` 14 次（call 1–13 各 `count=16`，call 14 `count=14`）+ `kind="rehydrate"` 3 次（call 15/16/32，`count=16`）；全部 `allocation_count=8 allocation_epoch=8 ledger_invalid=false` |
| `native title BVH: sendprep bypass refused; using strict retirement path` | 1 |
| `native title BVH exact CPU TLAS input receipt` | **0**（`FULL_CAPTURE=0`、`SSGI=0`，本轮未请求捕获） |
| `native title BVH submission landed` / `native BVH SSGI exact diffuse trace receipts` / `scene_ready` / `known_opaque_hits` / `SSGI partial native BVH opaque occlusion dispatched` / `native BVH SSGI query GPU readback` | 0 / 0 / 0 / 0 / 0 / 0 |

- 19 条 raw-memory 放行哈希中，**15 条没有任何 lookup 行**；4 条（`198f6dfd…`、`3cea4534…`、`4b5aedc0…`、`f6e47efa…`）出现在 lookup 的 6 个唯一哈希中；lookup 有 2 个哈希不在 raw-memory 集（`28918b7150a7aad5`、`3b90165a77d95cdf`，均为 spilled 成员）。
- 17 次 builder CPU 调用全部只走到 “CPU call returned; **GPU completion not established**”，没有任何完成回执；本轮 `SSGI=0`，因此新增 `maintenance-tla-input-and-fault-evidence.patch` 的 TLAS 源拒绝原因/预算行为在本轮**不可观察**（相关日志 0 条）。

### 3.3 DRED 证据（原文行见 `evidence/bvh1-dred-and-builder-lines.txt`、`runs/…/err.txt` 第 2491 行等）

1. **DRED breadcrumbs**：设备移除行携带 **86** 条 `done/count, list` 节点。唯一被点名为“停住”的 list 是：
   `; a list stopped at command 14518 of 15360 (op 6 Dispatch), current list 10, id 25549, pipelines ["[compute ced45910ad577dcb]", …, 共 31 条 compute], …`
   - 这 31 条 compute 中：**26 条属于本轮 52 个 spilled builder 哈希**；**19 条属于本轮 19 个 raw-memory 放行哈希（19/19 全部在列）**；**5 条不属于 spilled 集**：`ced45910ad577dcb`、`3cf39f4495b908d0`、`8f9eb68d0c6dd5cf`、`969c1cef8b783b39`、`e30970f1727063fd`。
   - `in the line at the failure` 的 list 10（11 of 30）管线表与上述 31 条一致。
2. **marker 记录与配对拒绝（维护 6 新行为，核心新证据）**：
   - `notes` 已记录：停住 list 10 共 **7428 条 note**；该 list 末尾 6 条 note 在失败摘要中重复 2 次（日志出现 12 次），内容均为：
     `list 10 of 30, of its 7428: native-list direct dispatch [compute e30970f1727063fd] group_base=0 groups=1x1x1 builder=false`
   - 但 runtime DRED 历史中 SETMARKER 计数为 **7013**（`markers_runtime_history=7013` vs `markers_recorded_notes=7428`，**delta=415**），`pair_dred_markers` 返回不一致 → 外层打印
     `, marker count mismatch (7013 runtime, 7428 recorded), commands 14465..14529 between its barriers: …`
   - 因此该区间附近 8 条命令（14514、14516、14518、14520、14522、14524、14526、14528）在报告中全部为 **`op 6 Dispatch: no marker`** → **无法把停住点归因到某一条 dispatch / 某个 builder kernel**。
   - 结论边界：维护 6 的 `note_builder_dispatch` marker 通道**生效了**（notes 中有 `native-list direct dispatch …` 文本，且该条 `builder=false`、`group_base=0 groups=1x1x1`），但本轮它**没有**带来逐命令归因；415 条差额的来源本轮未再复测、不作断言。维护者此前指出无 marker 的硬件 DRED 属预期；本轮 `LARP_TITLE_BVH_DRED_MARKERS=1` 已开，结果是 **有 notes 但配对被拒**。
3. **list 状态**：`list 11–29` 共 18 项（其中 list 19 `no matching command list metadata`）全部 `no completed breadcrumbs (0/N, first op op 46 BeginCommandList), execution unconfirmed`，即尚未开始；`list 10` 是唯一开始后停住的 list（14518/15360，11/30）。由此**推断**：submission 14766 的 list 0–9 已完成，**最后完成的 list 是 list 9（10/30）**；DRED 自身只点名停住 list 10 与未开始的 11–29。
4. **page fault**：DRED 报告中 **0 条** `DRED fault` / `page fault at 0x…` 行；`page fault` 一词只出现在 DRED 启用说明中。本次移除是 GPU 挂死（`0x887A0006`）而非 GPU 访问违例，**DRED 没有给出故障 VA / 分配归属**。
5. **队列 fence / card wait**（原文见 `evidence/bvh1-dred-evidence.txt`）：
   - `graphics queue reached 15059 of 15060 wanted; compute 0 of 0; copy 4055 of 4055; submissions started 14766, finished 14765`
   - `graphics queue copy dependency at first blocked sample: fence 4055 (reached 4055)`
   - `in the line at the failure: 1 flights, oldest first (the order they land in): submissions [14766]`
   - `device removal: the submitting thread was between submissions (1 submissions started and not finished), of 0 lists, for 16373.2 ms; … submissions started 14766 finished 14765`
   - 首个世界提交 = **submission 14766（graphics queue，fence 15060，30 lists）**；`list 10` 即上述停住 list。
6. **其它 list 的管线集合**（停住提交 30 个 list，完整表见 `evidence/bvh1-dred-evidence.json` 的 `in_line_at_failure` / `cardwait_list_pipelines` 与 raw err 行 2460–2490）：list 2/4/6/8 各含相同的 3 条 compute（`9146291b38ea9ce1`、`3b471c122be79b3e`、`9f017d9011377efa`，非 builder 集）；list 12 含 `dede4add85d1b300`、`565cc0b38920b229`；list 18/21/23/25/27/29 以普通 compute/mesh 管线为主（失败摘要行有 `and 9 more` / `and 22 more` / `and 221 more` 截断）。**只有 list 10 携带 builder 的 26/52 spilled 与 19/19 raw-memory 集**。

**判断边界**：DRED 把挂死位置收敛到世界首帧提交 14766 的 **list 10 内部一组连续 Dispatch（14465..14529 区间）**，而该 list 的 compute 管线集合正好覆盖全部 19 个 raw-memory 放行 builder 管线与 26/52 个 spilled builder 管线——这是目前最强的定位证据。但 DRED 在这段命令上**无 marker 配对**、**无 page-fault VA**，同一 list 还含 5 条不属于 spilled 集合的 compute（`ced45910ad577dcb`、`3cf39f4495b908d0`、`8f9eb68d0c6dd5cf`、`969c1cef8b783b39`、`e30970f1727063fd`），其它 list 也有普通 compute/mesh 工作，因此**仍不能断言某个具体 builder kernel 导致了挂死**。**builder-only 未完成首个世界帧：无 builder 成功，更不是 BVH SSGI 集成成功。**

### 3.4 与 M5（f8f73b34）bvh1 对照

| 项 | M5 f8f73b34 bvh1（1 次） | M6 6a53d7bb bvh1（1 次） |
|---|---|---|
| 进世界 | 否 | 否 |
| 退出 | `2289696773`（`0x887A0005`），原因 `0x887A0006` | 同 |
| 标题到达 / 总时长 | 7.0 s / 117.8 s | 7.4 s / 123.5 s |
| DRED | 启用，85 条 breadcrumbs | 启用，**86** 条 breadcrumbs |
| 停住 list | list 13（id 26081）command 4157/9017（14/30） | **list 10（id 25549）command 14518/15360（11/30）** |
| 停住 list 管线 | 26/52 spilled、19/19 raw-memory、5 条 not_spilled | 同构：26/52、19/19、同样 5 条 not_spilled |
| marker | 无 marker 机制（未设 `DRED_MARKERS`），附近命令无 marker | **notes 7428 条（`native-list direct dispatch … builder=false`）；runtime SETMARKER 7013 → 差 415，配对被拒**，附近 8 条 Dispatch 仍 `no marker` |
| page fault VA | 0 条 | 0 条 |
| 挂起提交 | 15070（fence 15375） | 14766（fence 15060） |
| `queued spilled compute pipeline` | 53 / 52 唯一 | 53 / 52 唯一 |
| raw-memory 放行 | 19 | 19（19 ⊆ 52） |
| lookup / dispatch recorded / builder CPU call | 17 / 17 / 17（build 14 + rehydrate 3） | 17（6 唯一哈希）/ 17 / 17（build 14 + rehydrate 3） |
| `sendprep bypass refused` | 1 | 1 |
| TLAS CPU 回执 / landed / diffuse / scene_ready / readback | 0 / 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 / 0 |
| 目录命中刷新 / 新 epoch 的可见日志 | —（无该 patch） | 日志中**没有**直接打印目录命中/epoch 的行；该修复只能由候选侧 WARP/单元测试与研究端记录佐证，bvh1 日志无法隔离其作用 |

---

## 4. E1 原生 TAAU 崩溃：只读反汇编（本轮不重跑、不补丁、不绕检查）

**范围**：E1 本轮未启动（任务明确“E1 崩溃本轮未修复，不必反复跑”）。以下分析针对崩溃现场所在的**同一份标题映像** `larp-image-b99f876b74d4a77f.dll`：M5 E1 缓存 `C:\v100-caches\g3-e1-taa-native\images\…` 与 M6 bvh 缓存 `C:\v100-caches\g4-bvh-build-probe\images\…` 的 SHA256 均为 **`3345a1906bcb0841879332cb0b2c453fe5191981073399633a3daa2caa646898`**（120,181,760 B），因此对两轮同样有效。崩溃现场（故障指令字节、寄存器、栈）取自 M5 E1 运行 `pid 28420` 的 `err.txt`（`evidence/e1-crash-block-reference-m5-run.txt`），本轮未产生新的 E1 现场。映像结构：image base `0x140000000`，`.text` RVA `0x1000`、vsize **99,875,174 B**，`.pdata` 异常目录 RVA `0xabcf000`、3,591,084 B → **299,257** 个函数条目。

### 4.1 故障块与 RAX 定义

- 故障指令（`+0xbfb84c`）：字节 `8b 70 0c e8 dc b8 39 04 48 89 c1 48 89 c7 e8`；首 3 字节 **`8b 70 0c` = `mov esi, dword ptr [rax+0xc]`**，现场 `rax=0x0` → 读 `0xc`（与 “read 0xc: nothing mapped there” 相符）。
- **RAX 的定义**（紧邻前一条，RVA `0xbfb840`）：`48 8b 05 c9 4f 82 07` = **`mov rax, qword ptr [rip + 0x7824fc9]`**；RIP 相对目标 = `0xbfb847 + 0x7824fc9 =` **RVA `0x8420810`**（`.data`，节范围 `0x67e2000..0xabce398`）。
- `0x8420810` 在 `.data` 中**超出该节 raw 大小 6,434,304 B**（位于未初始化/零填充带），进程启动时值为 0，直到运行期被写入；崩溃时它仍是 **NULL**（`rax=0x0`）。
- 崩溃函数边界：**`0xbfb0b0..0xbfbdaa`（大小 `0xcfa`）**（`.pdata` 函数条目；完整带注释反汇编见 `evidence/e1-fn-bfb0b0-annotated-disassembly.txt`）。进入故障分支的条件在 `0xbfb814`：`call 0x1415e6800; test al, al; jne 0x140bfb840`；`0xbfb840` 之后依次 `mov ecx, 0x40; mov esi,[rax+0xc]; call 0x144f97130`（分配）等。另一条（`al==0`）路径调用 TLS `gs:[0x58]` → `[rax+0x1440] == 1` 的守卫检查与 `[rbx] == -1` 等比较。

### 4.2 调用链（来自记录的栈 `#0..#6`，RVA 级）

| 帧 | 返回 RVA | 所在函数（`.pdata`） | 调用点与目标 | 说明 |
|---|---|---|---|---|
| #0 | `0xbfb84c` | `0xbfb0b0..0xbfbdaa` | 故障指令 `mov esi,[rax+0xc]` | 退出/清理回调目标 `0xbfb0b0` |
| #1 | `0x24735e1` | `0x2473560..0x247364c` | `0x24735de: call qword ptr [rcx+0x18]` → `0xbfb0b0` | **退出/清理回调表分发循环**：`r12 = lea 0x75ddc18`（表基），`r14 = count [0x75ddc1c] << 5`，步长 `0x20`，`rcx = r15 + r12 + 8`，回调位于 `[rcx+0x18]` |
| #2 | `0x23cf580` | `0x23cf4c0` | `0x23cf57a: call qword ptr [rax+0x80]`，`rax = [0x75de450]`、`rcx = lea 0x75de450` → 调用 `0x2473560` | 经全局对象 `[0x75de450]` 的接口槽 `+0x80` 进入分发器；进入该分支前 `0x23cf562` 有 `call qword ptr [rax+0xa0]`（`test al` / `je 0x1423cf580`） |
| #3 | `0x23cf2d3` | `0x23cf210` | `0x23cf2ce: call 0x1423cf4c0`（从 `0x23cf2cb: mov rcx, rsi` 进入；`0x23cf2c9: jmp 0x1423cf2d3`） | 对象空/无路径分支时调用清理子函数 `0x23cf4c0` |
| #4 | `0x23cf104` | `0x23cefe0` | `0x23cf0ff: call 0x1423cf210`（`0x23cf0f8 test al; 0x23cf0fa jne` 跳过；`al` 来自 `0x23cf0f3 call 0x145441be0`） | 清理循环体（`0x23cf104: jmp 0x23cf0ef`） |
| #5 | `0x2215eca` | `0x2215ea0` | `0x2215ec8: call qword ptr [rsi]`（`rcx = [rsi+8]`） | 标题/进程退出清理入口；经 `[rsi]` 调到含 `0x23cefe0` 的函数 |
| #6 | `vodka.exe+0xbef96e` | 宿主 EXE 帧 | — | EXE 侧调用者（本轮未反汇编） |

**回调注册表 API**（同一组函数，经 `.rdata` 接口 vtable `0x61eccf0..0x61ecd18` 暴露，槽值依次 `0x24733d0, 0x2473400, 0x24734c0, 0x2473550, 0x2473560, 0x2473650`）：

- `0x2473400` **注册**：`0x247340d` 读 / `0x2473472` 写 `[0x75ddc1c]`（count），`0x2473421`/`0x2473497` `lea 0x75ddc18`（表），表项拷贝 `0x20` 字节；
- `0x24734c0` **注销**：`0x24734cc` 读 `[0x75ddc1c]`，`0x24734de` `lea 0x75ddc18`，按步长 `0x20` 比较并 `count--`；
- `0x2473550` **清空**：`mov dword ptr [0x75ddc1c], 0 ; ret`；
- `0x2473560` **分发**：`r14=[0x75ddc1c]<<5`，循环 `call qword ptr [rcx+0x18]`（见上表 #1）。

### 4.3 全局 `0x8420810` 的唯一写入者与初始化路径

- 全镜像 RIP 相对引用扫描（`xrefs_fast.py refs 8420810`）：**9 处**引用 = **8 处读取** + **1 处写入**。
  - 读取（8）：`0xbfb840`（故障函数）、`0xfa4309`（fn `0xfa42d0..0xfa4330`）、`0x16dbcfe`（fn `0x16dbb00..0x16dc09c`）、`0x23de57c`（fn `0x23de4e0..0x23de600`）、`0x2660713`（fn `0x26601c0..0x2660e9f`）、`0x325f341`（fn `0x325ed20..0x325f6c0`）、`0x4f572e3` 与 `0x4f575be`（fn `0x4f57030..0x4f57841`）；
  - 写入（1）：**`0x5adb55c: mov qword ptr [rip + 0x29452ad], rdi` → `0x8420810`**，位于函数 **`0x5adb410..0x5adb5d0`**。
- 写入者函数 `0x5adb410`（静态初始化器）：`mov ecx, 0x38; call 0x144f97130` 分配 `0x38` 节点；`0x145540ef0` / `0x141895e90` 构造；写全局 `0x98e6400`、`0x98e6408`、`0x7528e10…0x7528e40`、`0x8562618`、**`0x8420810`** 等；结尾 `call 0x141d6fdc0`（`rcx=[0xabbeef0]`）。
- 调用者：**`0x5ad76b0`** 内 `0x5ad76b9: call 0x145adb410`（前一条 `0x5ad76b4: call 0x145ad7960`，后接同组初始化调用 `0x145ad8e40/…`）。`0x5ad76b0` 无直接 rel32 调用者/RIP 相对引用（0 处）；其地址 `0x145ad76b0` 存于 **`.rdata` 初始化函数指针表 `0x6186918`**（相邻槽：`0x6186910=0x140daefe0`、`0x6186920=0x1421c05d0`、`0x6186928=0`、`0x6186930=0x1421c3b90`、`0x6186938=0x14208db70`、`0x6186940=0x140004380`、`0x6186948=0x1421c3ba0`）。
- 其它读取者的用法（如 `0xfa42d0` 用 `[rcx]`/`[rcx+8]` 做 id 运算、`0x23de4e0` 等）与 `0x5adb55c` 写入 RDI 一致表明 `0x8420810` 是全局上下文对象指针；符号名未恢复（无 PDB）。

### 4.4 结论（RVA 级，只读；未打补丁、未绕过检查）

- **故障点**：`0xbfb84c` 读 `[rax+0xc]`，`rax` 来自 `0xbfb840` 对 `.data` 全局 `0x8420810` 的加载；该全局位于未初始化带、崩溃时为 **NULL**（不是被破坏的指针，而是**从未赋值**）。
- **RAX/全局的唯一赋值**：`0x5adb55c`（在静态初始化器 `0x5adb410` 内）；该初始化器只经 `0x5ad76b0`（`call 0x145adb410` at `0x5ad76b9`）到达，而 `0x5ad76b0` 由 `.rdata` 初始化表项 `0x6186918` 登记。
- **触发面**：E1 在 RT 关闭（RT tier 1.0 → `host ray tracing: off …`）的标题启动期崩溃，栈为退出/清理链：`vodka.exe+0xbef96e → 0x2215ea0 → [rsi]（0x23cefe0）→ 0x23cf210 → 0x23cf4c0 → [rax+0x80]（[0x75de450] → 0x2473560 退出回调分发器）→ 0xbfb0b0 → 0xbfb84c`；即**退出/清理回调 `0xbfb0b0` 在全局上下文对象被初始化之前（或已被销毁后）执行**，属标题静态初始化顺序 / 早退清理路径问题。
- **边界**：以上给出的是 RVA 级故障指令、RAX 定义、调用链、回调注册 API 与初始化路径；**不包含修复**，也未对标题映像做任何修改或绕过。函数/对象的语义角色由引用代码推断，名称未从符号恢复。

---

## 5. 证据索引（均在 `tests/reports/vodka-092-v100-1225-6a53d7bb6f30-m6-retest/`）

| 路径 | 内容 |
|---|---|
| `REPORT.md` | 本报告 |
| `build-info.json`、`summary.json` | 候选/制品/运行的结构化记录（构建校验、退出码、DRED 解析、E1 只读分析结论） |
| `artifact/candidate092.json`、`artifact/SHA256SUMS.txt`、`artifact/BUILD-ID.txt`、`artifact/verification.txt` | 工件元数据与 SHA256 核验（外层/内层/EXE/启动器/着色器/脚本逐一核对） |
| `runs/g4-bvh-build-probe/bvh1/` | `err.txt`（**原始**，315,021 B，含 ANSI 转义，2491 行）、`out.txt`（6,263 B）、`timeline.json`、`bench.csv`（3,688 行）、`bench.cpu.csv`、`gpu.csv`、`gpu-procs.txt`、`harness.log`、`pre-gpu.txt`、`stalls.log`（5 条）、`crashes.log`（原始，268,751 B）、`settings.ini`、`game-window.json`、`vram-observed.json` |
| `evidence/bvh1-keyword-counts.json` | bvh1 关键字计数 |
| `evidence/bvh1-dred-evidence.json` / `.txt` | DRED 结构化解析与可读摘录：86 条 breadcrumbs、停住 list 10 全 31 条管线及与 spilled/raw-memory 集合交集、marker 计数 7013/7428（差 415，配对被拒）、命令 14465..14529 与附近 8 条 `no marker`、list 11–29 未开始、无 page fault |
| `evidence/bvh1-dred-and-builder-lines.txt` | bvh1 全部 builder/DRED/card-wait/stall/freeze/failure 行（带原始行号，185 行；ANSI 已剥离） |
| `evidence/bvh1-crash-block-this-run.txt` | 从 `crashes.log` 按 `process 6728` 筛出的本轮 3 个 block（unix 1798265485，均为 `host GPU failure`） |
| `evidence/extras-bvh1.txt` | BVH 轮 extras 原文（27 项） |
| `evidence/e1-readonly-disassembly.txt` | E1 只读反汇编证据：映像哈希/节/函数数、故障块、RAX→`0x8420810`、调用链各窗口反汇编、回调注册 API、全局唯一写入者与初始化表、结论 |
| `evidence/e1-fn-bfb0b0-annotated-disassembly.txt` | 故障函数 `0xbfb0b0..0xbfbdaa` 完整带注释反汇编 |
| `evidence/e1-crash-block-reference-m5-run.txt` | M5 E1 运行的崩溃 block（pid 28420，同一 DLL sha256） |
| `sha256.txt` | 报告目录内全部文件（除其自身）的 SHA256 清单 |

说明：`runs/…/crashes.log` 来自共享存档副本 `data/7952987A/crashes.log`，**在本次运行前已含更早进程写入的历史条目**（`unix time` 头共 1,049 条：旧进程 20800 274 条、41952 260 条、53204 259 条、43944 250 条、32680/30816/16160 各 1 条 —— 这些是历史记录，不是当轮失败）；**本轮 pid 6728 只有 3 个 block**，已单独筛到 `evidence/bvh1-crash-block-this-run.txt`，内容均为本轮 `host GPU failure` 文本。`stalls.log` 5 条为本轮（同进程）frame 2556/2486/2604×2/3691 的 stall 记录。`evidence/*.txt` 中的日志摘录为去掉终端 ANSI 颜色后的文本；`err.txt`/`out.txt` 保持原始字节。

---

## 6. 限制与判断边界

- **BVH**：本轮只跑 1 次 builder-only（挂死后按要求停止），未重复挂死、无重复样本；**未完成首个世界帧**，因此“原生 builder 能否完成首个世界帧”的答案是**否（本轮未完成）**。DRED 定位到 list 10 的 Dispatch 区间（14465..14529），但**无 page fault VA**，且本轮新增 marker 虽被记录（notes 7428）却因与 runtime SETMARKER 7013 不一致（差 415）**配对被拒**，附近 8 条 Dispatch 全部 `no marker` → 不能断言具体哪个 kernel 导致挂死。builder-only 即使进入世界也只是 builder 探针成功，**不等于 BVH SSGI 集成成功**；本轮未启用 SSGI（`SSGI=0`）、未请求捕获（`FULL_CAPTURE=0`），没有任何回退/clean-miss 被算作成功；目录命中刷新修复的作用无法由 bvh1 日志隔离。
- **E1**：本轮**未重跑**；只读反汇编给出 RVA 级故障点（`0xbfb84c` 读 `[rax+0xc]`，`rax` 来自 `.data 0x8420810`）、RAX 定义（`0xbfb840`）、调用链（`vodka.exe+0xbef96e → 0x2215ea0 → 0x23cefe0 → 0x23cf210 → 0x23cf4c0 → [0x75de450]+0x80 → 0x2473560 → 0xbfb0b0 → 0xbfb84c`）、回调注册 API 与唯一写入者/初始化表（`0x5adb410` ← `0x5ad76b0` ← `.rdata 0x6186918`）。**这是成因定位，不是修复证据**；E1 未启动，**XeSS FG / E2 未测**，E1 能否启动的结论未变（仍不能）。
- 未测 SSGI、未测 TLAS 预算补丁行为、未跑 E2 或其它组、未采截图；画质与可玩性判断留给主人。**未发布任何版本/稳定标签。**
- 本轮目录 `C:\v100-work-m6\g4-bvh-build-probe`、缓存 `C:\v100-caches\g4-bvh-build-probe`、存档副本 `runs/bvh1/data` 互相独立，与 M5 `g3-*` 树/缓存/存档均不共享；EXE/启动器/着色器全部来自本包（EXE `ddb67c17…`、启动器 `2d4616d2…`），未混用旧 EXE/启动器/着色器。全部运行环境变量逐项记录于 `timeline.json.extras`、`evidence/extras-bvh1.txt` 与 `build-info.json`。
