# V100 实机诊断 — 原生 BVH 构建器探针（`vodka-dev` `f7db682`）

日期：2026-12-25（UTC 13:31–13:34 / 本地 21:31–21:34）  
硬件：NVIDIA Tesla V100-SXM2-16GB（16384 MiB，Tier 1、无 mesh shader / SM 6.6），驱动 582.78  
被测版本：`vodka-dev` 提交 `f7db6820c8d5494769db834a5caaf3894bb1b260`（含 `nonrt-native-builder-probe.patch`）构建的独立探针包  
探针运行身份：`probe1`，运行根 `vodka-dev/probe-f7db682/`（独立 `play/`、独立 `cache` 副本、运行数据 `runs/probe1/data` 从 `shared/data-master` 拷贝）

> 本报告只回答任务要求的四个问题：builder pipeline 是否成功编译、原始 build/rehydrate 是否执行、分配记录是否有效、是否有 GPU 错误；**不评价画质**。运行以进程崩溃（`0xC0000005`）结束，按“失败即停止并提交日志”处理，未重试、未放宽条件。

## 0. 结论（先给开发侧的问题清单）

**判定：失败——构建器链路本身跑通，但进入世界后 34 秒进程以访问违例崩溃，不能视为通过。**

| # | 问题 | 证据 |
|---|---|---|
| 1 | **进程崩溃：`0xC0000005` 访问违例**（不是 D3D/GPU 报错） | `harness` 记录 `rc=3221225477 (0xC0000005)`，总时长 187.4 s；WER 在 13:34:07.953 写出 `crash.log`；异常顶层 3 个点：`larp-image-b99f876b74d4a77f.dll+0x4e51965`（read `0xffffffffffffffff`，另 1 次 read `0xbee8c02c`）、`+0x1f1ead`（read `0x100`）、`+0x4e9d265`（read `0xffffffffffffffff`），共享调用链 `+0x50b488d → +0x1649838 → +0x35b6d2c → +0x4eeaa59 → +0x2677819 → +0x256fb83 → +0x221c29c → +0x2215eca → vodka.exe+0xbc76be`。日志共 19 行 first-chance/unhandled exception（10/9）。 |
| 2 | **世界帧循环卡死**：首帧 4.49 s，第二帧 29.67 s 未完成，期间 20 s stall | `bench.csv` 末两行 `frame_us=4491647`（frame 6515）与 `29669820`（frame 6516）；13:33:38.319 `freeze: frame 6515 took 4513 ms`；13:33:58.382 `stall: no frame begun for 20 s (frame 6516)`，`LineWait 17555 ms (thread 24872)`，提交线程 17512.6 ms 无提交；13:34:07.950 `hitch dt_ms=29669.8 gpu_wait_ms=27080.1`，7 ms 后崩溃。 |
| 3 | **世界首帧大量 draw 被丢**：8710 draws/frame，其中 1466 draws/frame 因无 host pipeline 被丢（0 条在编译中） | 13:33:38.281 世界帧摘要；同期 `mesh_emu/frame: direct=1170 indirect=6226 flushes=202 arena_ovf=49`。标题期只预编译了 3136 条（`selective startup for lazy compilation drawn=3136`），世界期第一帧还没编译完。 |
| 4 | **崩溃前的可疑告警（线索，未定性）** | ① 13:33:33.824 `unordered buffer view: the host would refuse it, left null format=39 first=10663776 count=0 stride=0 raw=true width=182452224`（174 MiB，与随后 `indirect execution: dropped ... width=Some(182452224)` 同宽）；② 13:33:33.917/34.091/34.100 共 3 条 `indirect execution: dropped`；③ 崩溃前 10 秒（13:33:56.458–.538）8 条 `WARN larp_gpu::shadow: shader-written bytes at risk: copy 5217/5234: merge of 0x… left, title memory not there kind=5`。 |
| 5 | **内存压力告警（非 GPU 错误）** | 13:33:12.427 `low Windows memory headroom, throttling bulk compile avail_commit_mb=18813 avail_phys_mb=2038 workers=2`；13:33:38.281 `pressure="Critical to Low" ram_free_mb=2109`；freeze 记录最低空闲 RAM 1287 MB。 |

**已确认通过的四项（供开发侧对照）**

| 检查项 | 结果 |
|---|---|
| 探针是否装上 | 是。13:31:04.320 `WARN larp_gpu::bvh: experimental native title BVH builder probe: original calls and allocations preserved; raw rendering walkers disabled`；`probe_refused=0`。 |
| builder pipeline 是否成功编译 | **是**。13:31:07.854–.858 入队 53 条 `native title BVH builder probe: queued spilled compute pipeline`（52 个唯一 shader）；13:33:33.897–13:33:34.217 共 18 次 `native BVH pipeline lookup`，涉及 6 个 hash（`3cea4534bbc15632`、`f6e47efa50226beb`、`4b5aedc0e96b0770`、`6f6a359d1166bb27`、`3b90165a77d95cdf`、`28918b7150a7aad5`），**18/18 `ready=true`**，且 6 个 hash 全部在入队集合内；无编译失败、无 `refused`、无 `none for this pipeline`、无 `world wait expired`。 |
| 原始 build/rehydrate 是否执行 | **是**。13:33:33.828516–.829838（1.32 ms 内）共 17 条 `native title builder CPU call returned; GPU completion not established`：**15 次 `kind="build"` + 2 次 `kind="rehydrate"`**（`call=1..15` build，`call=16` 与 `call=32` rehydrate）。GPU 完成状态按探针设计未建立（无 fence 等待），日志自身如此标注。 |
| 分配记录是否有效 | **是（CPU 账本有效）**。17 次调用全部 `allocation_count=8 allocation_epoch=8 ledger_invalid=false`；16 次 `software BVH metadata sample`（15 build + 1 rehydrate，13:33:33.828–.829）合计 `records=254`、`allocated_headers=238`、`omitted_records=0`、`truncated=0`、`invalid=0`、`instance_claim=0`、`examined=563`、`dynamic=101`、`claimed_triangles=320724`、`plain_candidates=0`、`packed_positions=306`、`packed_indices=377`、`nonopaque=29`、`top=0`/`bottom=254`。其中 15 条 build 样本中 14 条为 `count=records=allocated_headers=16`，第 15 条为 `14`；rehydrate 样本（`call=16`，`rehydrated=true`）`count=16`、`allocated_headers=0`、`claimed_triangles=121119`（其 `bottom=16`）。 |
| 是否有 GPU 错误 | **无 GPU 设备层错误**：全日志 `ERROR` 0 条，无 device removed / hung / reset / lost、无 `DXGI_ERROR`、无 out of memory。但进程以 CPU 访问违例 `0xC0000005` 终止（见问题 1）。 |

## 1. 构建与来源

| 项 | 值 |
|---|---|
| 仓库提交 | `f7db6820c8d5494769db834a5caaf3894bb1b260`（树 `68ea48f90bce809e12ebd83597209513504a6ebb`，2026-12-25 21:09 +08，主题 “Gated original title BVH builder and allocation lifecycle probe; add native-format and reflection GPU fixtures”） |
| 准备方式 | `repo-f7db682` 工作树执行 `tools/prepare-vodka092.py --vodka base --out probe-candidate --ledger probe-candidate.json`（93 个 post patch，最后一个 `nonrt-native-builder-probe.patch`） |
| 候选标识 | `source_commit=ec214126a067844b9c9a39e03199146456daa42e`，`source_tree=8dfdce219d2f287aaa5887f102f1d14af1b6c0db`，`base_source_tree=af3624ddb9559623e741c2d1e8fb37b852901709`（清单 `probe-ledger.json`） |
| 构建 | `scripts/build-release.ps1 -TargetDir <vodka-dev>/target-cache -SkipInstaller -CpuBaseline x86-64 -DeveloperSourceKeysOnly`，rc=0，342 个 shader 文件（日志 `logs/probe-build-release2.log`） |
| BUILD-ID | `ec214126a067-20261225132143`（`play/BUILD-ID.txt` 与日志 `Wrote … build ec214126a067-20261225132143` 一致） |
| `vodka.exe` | 39,651,840 B，SHA-256 `442de854ec1c4b820c6d6705d03a65d5ef89ea5766f0dc4231ba9dce02a655e5` |
| `vodka-launcher.exe` | 21,271,552 B，SHA-256 `c128f1b0c31f5129a17b1aa921271f172145a8244cebe735faff24a4f9dd8493` |
| `dist/vodka-win64.zip` | 31,774,443 B，SHA-256 `f55a62cbf54dacf918991814835e3bfd0592ad312f4e05c19984fa53d43eb649`（与 `dist/SHA256SUMS.txt` 一致） |

说明：本轮只做探针构建 + 一次实机运行，**没有跑 cargo/pnpm 回归**；构建分两次（第一次后台任务 10 分钟超时中断，第二次续跑完成），两份原始日志均保留为 UTF-8 转写：`logs/probe-build-release1.log`（中断，363 行）、`logs/probe-build-release2.log`（完成，793 行，末尾 `Wrote dist/vodka-win64.zip … build ec214126a067-20261225132143 (342 shader files)`）。

## 2. 运行条件与时间线

启动参数（与既定 V100 口径一致，仅加探针变量）：  
`vodka.exe run --execute --console series-s --card-budget 14848 <正式版目录>\game_scarlett_master.exe`，窗口模式 1920×1080、`zh-CN`、`LARP_ADAPTER=V100`、`LARP_ALLOW_NO_RT=1`、`LARP_LAZY_PIPELINES=1`、`LARP_FRAME_GENERATION=off`；**附加** `LARP_TITLE_BVH_BUILD_PROBE=1`、`LARP_SOFTWARE_BVH_CAPTURE_STATS=1`、`LARP_RT=off`、`LARP_RT_MISS=1`；驱动脚本 `tools/harness.py --root vodka-dev/probe-f7db682 --tag probe1 --warmup 10 --measure 30 --start-timeout 900 --focus`。

| UTC 时间 | 事件 |
|---|---|
| 13:31:03 | 进程启动（pid 10672），+6.4 s 标题窗口出现并置前 |
| 13:31:04.320 | 探针安装：`experimental native title BVH builder probe: original calls and allocations preserved; raw rendering walkers disabled` |
| 13:31:07.854–.858 | 53 条 builder compute 管线入队（spilled） |
| 13:31:08–13:33:33 | 标题期 lazy 管线编译（`drawn=3136`），GPU 仅 3–8%（CPU 受限非 GPU 受限）；13:33:12 低内存节流告警 |
| 13:33:33.791 | `native actions: trigger minigame context switched`（进入世界） |
| 13:33:33.824 | `unordered buffer view … left null … width=182452224` |
| 13:33:33.828–.829 | 15 次 build + 2 次 rehydrate CPU 调用全部返回，16 次元数据采样 |
| 13:33:33.897–13:33:34.217 | 18 次 builder 管线查询，全部 `ready=true` |
| 13:33:38.281–.319 | 世界首帧：0.4 fps / 2254.6 ms/frame、8710 draws/frame、1466 draws/frame 无 host pipeline 被丢、frame 6515 耗时 4513 ms |
| 13:33:58.382 | `stall: no frame begun for 20 s (frame 6516)`，`LineWait 17555 ms (thread 24872)`，`freeze: frame 6516 has not ended after 20061 ms` |
| 13:34:07.948–.950 | `hitch dt_ms=29669.8 … gpu_wait_ms=27080.1` |
| 13:34:07.953 | `WER - Saving t:\game_scarlett_master-20261225-213407-10672.crash.log - 2447 bytes`，附到崩溃转储（运行数据 `data/7952987A/temp/` 下的副本为 2554 B，已复制为 `probe1/crash-log.txt`） |
| 13:34:10 左右 | 进程退出，`rc=3221225477 (0xC0000005)`，总时长 187.4 s；`harness` 记录 `process exited early` |

崩溃时的游戏内状态（`probe1/crash-log.txt`）：运行 0h:2m:26s，`Frame: 797`，`Conole Type: Lockhart`，`Version: 930.048.020-vb_sub_story`，`Camera Position: <-3321.087646, -6718.544434, 3.704035>`，`Player Position: <-3318.724854, -6646.318848, 2.349549>`，`TileHeap used 2472Mb / total 3977Mb`，`POOLS` 正常（BUILDING 3413/22500、PED 44/600、OBJECT 2865/27500、INSTANCE_LIST 6069/45000）。

## 3. 帧与 GPU 观测

- `bench.csv` 6515 帧记录，elapsed 0–179.58 s；帧时间中位数 16.67 ms（标题 60 fps 限幅），最大 29669.82 ms；≥500 ms 的帧 6 个：`587 / 960 / 709 / 2004 / 4492 / 29670 ms`；最后 3 行 `present_ok_total=6515→6516`，`dropped_draws_total` 由 0 跳到 2540（世界两帧）。
- 显存（`bench` 与 `gpu.csv`）：标题期 nvidia-smi 3789–3975 MiB、GPU 利用 3–8%、功耗 ~42 W、37–41 °C；入世界瞬间冲到 8787–9060 MiB（14–16% 利用）、52.8 W；崩溃后回落 2779 MiB。本地显存（bench）6575595520 B ≈ 6271 MiB，共享 1075396608 B ≈ 1025 MiB（预算 15376 MiB）。**GPU 全程未饱和，不能归因于 GPU 算力/显存不足。**
- 探针按设计禁用 raw rendering walkers，因此 RT 相关日志属预期：26 条 `a dispatch over structures nothing has built is dropped`（26 个 hash 各 1 条）、7 条 `a program with query sites runs with its walks`、`LARP_RT=off: ray tracing is off`；这些**不算渲染缺陷**。全日志 93 条 WARN、0 条 ERROR。

## 4. 需开发侧处理（按优先级）

1. **定位并修复 `0xC0000005`**：用 `f7db682` 的 `larp-image-*.pdb` 符号化 `+0x4e51965`、`+0x1f1ead`、`+0x4e9d265` 及公共调用链（`+0x50b488d`、`+0x1649838`、`+0x35b6d2c`、`+0x4eeaa59`、`+0x2677819`、`+0x256fb83`、`+0x221c29c`、`+0x2215eca`、`vodka.exe+0xbc76be`）；确认是否与探针“保留原始调用 + 禁用 raw rendering walkers”后的悬空资源/释放次序有关，还是世界渲染自身的空指针。`crash-log.txt` 与完整日志已附。
2. **查 `LineWait 17555 ms (thread 24872)`**：frame 6516 起卡在此等待直到崩溃（`freeze` 明细给出 `LineWait at 0x8`、等待项 `LineWait/WideWait`），需要确认该线程在等什么（管线编译、读回、descriptor 还是 BVH builder 的 GPU 完成）。同时说明 frame 6515 的 4.49 s 与 1466 draws/frame 缺 pipeline 的原因：世界首帧时 lazy PSO 尚未编译完。
3. **核 `unordered buffer view … left null width=182452224 raw=true`**（13:33:33.824，format=39、first=10663776、count=0）与同宽的 `indirect execution: dropped`。174 MiB 的 buffer view 被 host 拒绝后置空，是否就是世界帧卡死/崩溃前的那张资源。
4. **核 13:33:56 的 8 条 `shader-written bytes at risk … title memory not there kind=5`**（copy 5217/5234），发生在崩溃前 10 秒、世界帧推进受阻期间。
5. **内存余量**：标题期 `avail_phys_mb=2038` 触发 bulk compile 降到 2 workers，世界首帧 `pressure="Critical to Low"`、最低空闲 1287 MB；如果 world 内 pipeline 编译依赖大临时分配，需确认此压力是否让首帧管线编译饿死进而放大卡顿。
6. **完成 GPU 侧闭环后再复测**：本轮探针日志明确标注 `GPU completion not established`，所以“build/rehydrate 在 GPU 上是否真正完成并产出有效 BVH 数据”**本轮没有被证实**；需要在修掉崩溃后，用能建立 fence/读回校验的探针版本复测本机 V100。

## 5. 未做与边界

- 未评价画质（按要求）；未运行正式版目录：运行结束后核对 `GTA6.Xbox.v1.0.2.1-CYBERLEEK`（110 文件）与 `test-1225/shared/data-master`（21 文件）在 21:25 之后均 **0 个文件被改动**；运行数据为独立拷贝 `probe-f7db682/runs/probe1/data`。
- 只跑了 `probe1` 一次；未重试、未放宽条件、未改注册表、未绕开探针开关。
- 未发布、未打 tag、未构建安装器、未提交游戏资产；本报告只提交到 `vodka-dev` 分支。
- 框架层 `LARP_BENCH_CSV` 的 `submission_*/present_call_us/…` 列仍为空，本报告未用其推断 GPU 等待。

## 6. 本目录内容

- `REPORT.md`、`build-info.json`、`probe-ledger.json`（`prepare-vodka092.py` 清单）
- `probe1/`：`err-clean.txt.gz`（去 ANSI 的完整 stderr，268,265 B 清洗后 / 36,572 B gz）、`out.txt`、`bench.csv`、`gpu.csv`、`gpu-procs.txt`、`timeline.json`、`analysis.json`、`crash-log.txt`（WER 崩溃信息副本）
- `logs/`：`probe-build-release1.log`、`probe-build-release2.log`（UTF-8 转写）、`probe1-harness.log`、`prepare-probe-f7db682.log`
- `sha256.txt`（本目录文件与关键二进制/原始日志的校验和）
