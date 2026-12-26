# 隔离 MVFG 2–6x 研究候选 60a058be（BUILD-ID `60a058be9f9c-20261226073919`）V100 验证：2x 稳态未持续，4x/6x 有真实生成 Present 但实际倍率仅 2.96x/3.50x

**日期**：2026-12-26（UTC 10:33–11:13，各轮启动时间见 §2） · **主机**：Tesla V100-SXM2-16GB（16384 MiB，驱动 582.78，RT tier 1.0，`--console series-s --card-budget 14848`） · **独立工作根**：`C:\v100-work-mvfg\mvfg-092` · **不发布、不上传游戏文件**

---

## 0. 结论摘要

| 轮次 | 配置（XeSS Balanced 1080p，NoMesh，BVH/实验光照全关） | 正式 40 s 窗口内计数（native / generated） | 原生 FPS | 呈现 FPS（native+generated） | 实际倍率 | 1% low | 结论 |
|---|---|---|---|---|---|---|---|
| `fg0b`（正式基线） | FG off，热缓存 | 891 / 0（39.943 s） | 22.31 | 22.31 | 1.000x | 20.16 FPS | 基线；无失败 Present，窗口内 0 条 hitch |
| `mvfg2x` | `LARP_FRAME_GENERATOR=mvfg`、`LARP_FRAME_GENERATION=2x` | 888 / **0**（39.924 s） | 22.24 | 22.24 | **1.000x** | 17.21 FPS | **稳态未达标**：真实成功生成 Present 只在世界切换附近短暂出现 **69** 个（bench t≈35.13–40.75 s），正式窗口内为 0 |
| `mvfg4x` | mvfg、4x（日志 `3 generated ... (4x)`） | 1018 / **1998**（39.936 s） | 25.49 | 75.52 | **2.963x**（请求 4x） | 6.14 FPS | **有真实持续生成 Present，但未达申请倍率**；末段生成速率明显下降，出现 838.5 ms 慢帧 |
| `mvfg6x` | mvfg、6x（日志 `5 generated ... (6x)`） | 860 / **2150**（39.973 s） | 21.52 | 75.30 | **3.500x**（请求 6x） | 15.70 FPS | **有真实持续生成 Present，但未达申请倍率**；稳态恒为 110 native + 275 generated / 5 s，48 % 帧 >60 ms，无 >100 ms 帧 |
| `fg0`（冷启动附录） | FG off，冷缓存 | 1302 / 0（39.937 s） | 32.60 | 32.60 | 1.000x | 3.02 FPS | 冷启动加载期出现 2032.9 ms / 1814.6 ms 慢帧；**只作冷启动附录，不作基线** |

**一句话**：这个 MVFG 研究包在本机 V100 上**能真正提交并呈现生成帧**（`generated_present_ok_total` 实际递增、`present_nonzero_total=0`），但 **2x 只在进入世界前后短暂呈现 69 个生成帧、稳态回到 0**，**4x/6x 虽持续有生成帧，实际成功呈现倍率分别只有 2.963x 和 3.500x，均不等于申请倍率**。全程 **12 次 harness 启动全部 rc=0、无设备移除/panic/fatal、无失败 Present**；采样到的 960×540 静帧未观察到明显重影，但静帧不能证明动态无残影。**本报告不宣称 2x 稳态通过，也不宣称 4x/6x 达到申请倍率；这不是可发布版本**。

**关键顺序披露（必须与用户要求对照阅读）**：
1. 第一轮 `fg0`（10:33:58Z）为冷缓存 FG off 基线，因冷启动进入世界用 `+157.0 s`、加载慢帧 2032.9 ms，判定不干净，**改为只作附录**，随后重跑热缓存 `fg0b` 作为正式基线。
2. 实际执行顺序为：`fg0`（冷，10:33:58Z）→ **`mvfg2x`（10:38:01Z）** → `fg0b`（热基线，10:49:27Z）→ `mvfg4x`（10:52:15Z）→ `mvfg6x`（10:55:00Z）→ 6 次截图轮次（10:57–11:13Z）。即 **2x 先于正式热基线 fg0b 运行**，4x/6x 在 2x 之后、fg0b 之后运行。
3. 2x 确实出现了 **69 个真实成功生成 Present**（不是仅凭开关/申请倍率判断），所以“确认能产生真实生成 Present”这一点成立；但它**只在世界切换的约 4.6 s 内出现，正式稳态窗口为 0**。4x/6x 是在此观察后继续做的**探索**，**不等于 2x 稳态达标，也不等于 4x/6x 成功**。
4. 4x、6x 各自只有 1 次正式 40 s 运行；截图轮次为短时 (measure 12 s) 且带截帧开销，只用于图像证据，不作为性能结论。

---

## 1. 候选与制品核验

| 项 | 期望 / 研究记录 | 实际 | 一致 |
|---|---|---|---|
| CI run | `51915962701`（full portable workflow，`conclusion=success`；focused run `51915962342` success） | portable artifact `17901041181`，symbols artifact `17901098712`（**未下载**） | 是 |
| 外层制品 | artifact `17901041181` | `artifact-mvfg.zip`，**59,760,408 B**，SHA256 `ea298a18d07d172a8e660426e71d0a6da862430fd015705441651c6109f4e67e`，3 项（`vodka-candidate/dist/vodka-win64.zip`、`vodka-candidate/dist/SHA256SUMS.txt`、`candidate092.json`） | 是 |
| 内层 ZIP | `f82789a5…6cf94`（研究 README 记录） | `vodka-win64.zip`，**59,864,763 B**，360 项，解压 **104,448,256 B**，SHA256 `f82789a550a3c304f1c7fffb7f7bb7796663e090ceaeb6ec0470847be126cf94`；与包内 `SHA256SUMS.txt` 一致 | 是 |
| BUILD-ID | `60a058be9f9c-20261226073919` | `play/BUILD-ID.txt` 逐字一致 | 是 |
| 源码 / 阶段 | source tree `e6ad8ab9dc650d1cac86363263a39a6999ae9644` | `candidate092.json`：`source_commit=60a058be9f9ca1e4f7052d9ded9c3523dea03a7a`、`maintenance_stage=isolated-mvfg-092-research`、`hardware_test_base=df46c44f2014e4a85d68f020f70ad486f50be48d`（维护 5 tree）、`hardware_test_wrapper=c7fe23eff1c6d22aa45e91d062dd57e102c8a48c`、`candidate=true`、`production_ready=false`、`shader_cache_identity=source-only`、`post_patches=126`（末项 `maintenance-mvfg277-rebased.patch`，sha256 `593dbcae…892e`） | 是 |
| EXE | 39,946,752 B，`e249cb16…3d23d` | 实测一致；研究 README 记录 PDB GUID/Age `9741e82d-929f-4603-a861-b7c74f0cb2aa/1` 与 EXE 匹配（PDB 未下载） | 是 |
| 启动器 | `f86fcc65…b95f` | 实测一致 | 是 |
| 脚本 | `scripts/get-runtimes.ps1` | 16,210 B 同模板，SHA256 `3acfcedc49a78e6fd018aab5b19c3323dcbcc6accb43fe3faeab0591547e7954`；已先运行下载第三方运行时 DLL（D3D12、DLSS、Streamline、MFG、FSR、XeSS、SDL3 等），未混用旧模板 | 是 |
| 着色器 | 342 文件 | `shader-replace/` **342** 文件 | 是 |
| 研究说明 | `research/mvfg-multiframe-092/README.md` | 明确写有 “No real 2–6x generated frame evidence yet”“A high requested multiplier is not proof of successful or useful presentation”；本报告正是补这一硬件证据，结论与该提醒一致：**有真实生成 Present，但 2x 不稳、4x/6x 未达申请倍率，且图像质量只做了采样式检查** | 说明 |

**补丁要点（研究补丁 `mvfg277-rebased.patch`，从 `origin/vodka-dev` 的 `research/mvfg-multiframe-092/mvfg277-rebased.patch.gz` 解压，本地副本 `C:\v100-work-mvfg\mvfg277.patch`，1,974 行）**：
- `dlssfg/live.rs` 增加实际成功生成 Present 计数 `GENERATED_PRESENTED`：仅当 `hr.0 == 0 && matches!(shown, Shown::Generated(_))` 时递增；`OBSERVED.shown(backend, generated + 1)` 记录实际进入 Present 的生成图。
- 多生成图使用 `schedule(interval, each, previous)` 以 `interval/(each+1)` 间隔排队；晚到的 kept 图会 `catch_up`，其中 `Shown::Generated(_)` 可被丢弃并计 `DROPPED`，kept 保留。**这意味着申请倍率 ≠ 实际成功呈现倍率；pacer/cadence 可以跳过生成帧。**
- 日志：`dlssfg::switch` 在启动时打印 `MVFG frame generation: on, N generated to each frame of the title (Mx) generated_each=N`；`mvfg` 打印 `8 passes compiled ms=...`；`dlssfg::make_feature` 打印 `context made`。
- **只读参考的本地 `test-1225/vodka-dev/new-candidate` 不是交付制品的精确源码树**：其 `settings.rs` 文案仍写 MVFG 2x/最多 4x，而交付包实际接受并打印 `5 generated ... (6x)`；本报告一律以 `candidate092.json`、解压后的研究补丁与制品自身日志为准，仅把 `new-candidate` 用于核对 `benchmark.rs` 计数语义。

详见 `build-info.json`、`artifact/verification.txt`、`artifact/*`。

---

## 2. 隔离、环境与运行顺序

- **独立目录**：`C:\v100-work-mvfg\mvfg-092`（`play/`= 本包解压 + 运行时；`runs/<tag>/`= 每轮独立 `bench.csv/err.txt/out.txt/timeline.json/gpu.csv/gpu-procs.txt` 与存档副本 `data/`；`cache` 为 junction → `C:\v100-caches\mvfg-092` 空目录；`logs/`、`capture/`）。**不在** `D:\GTA6.CYBERLEEK\test-1225` 下，未与 M8 的 `C:\v100-work-m8\bvh-m8` 共享任何 `play/`、`runs/`、`logs/`、`cache/`。
- **原游戏目录只读**：`D:\GTA6.CYBERLEEK\GTA6.Xbox.v1.0.2.1-CYBERLEEK` 仅作为 `GAME_DIR`/目标 exe 路径，未写入；每轮由 `harness2.py` 把只读共享主本 `test-1225/shared/data-master` 复制为 `runs/<tag>/data`；未改用户设置/存档。
- **公共启动**：`C:\v100-work-mvfg\mvfg-092\play\vodka.exe run --execute --console series-s --card-budget 14848 "D:\GTA6.CYBERLEEK\GTA6.Xbox.v1.0.2.1-CYBERLEEK\game_scarlett_master.exe"`；`harness2.py` 先清空父进程全部 `LARP_*`/`LMB_*`，再设 `LARP_HOME=<rundir>`、`LARP_DATA_DIR=<rundir>\data`、`LARP_GAME_DIR=<原游戏目录>`、`LARP_CACHE_DIR=<root>\cache`、`LARP_SHADER_REPLACE=<root>\play\shader-replace`、`LARP_XESS_PATH`、`LARP_FSR_PATH`、`LARP_ADAPTER=V100`、`LARP_ALLOW_NO_RT=1`、`LARP_SKIP_SHADOW_MESH=0`、`LARP_PROMPTS=auto`、`LARP_DSP_REVERB=1`、`LARP_LANGUAGE=zh-CN`、`LARP_LAZY_PIPELINES=1`、`LARP_DISPLAY_MODE=windowed`、`LARP_BENCH_CSV=runs\<tag>\bench.csv`、`LARP_LOG=info`；`LARP_FRAME_GENERATION=off` 为默认，再被每轮 `--extras` 覆盖。
- **公共 NoMesh/关闭实验光照/关闭 BVH extras（所有 11 个归档轮次完全一致，`--extras` 无额外偏差）**：`LARP_RT=off; LARP_RT_MISS=1; LARP_ALLOW_NO_RT=1; LARP_AMBIENT_{EXACT_DEPTH,WORLD_VISIBILITY,WORLD_DIFFUSE,WORLD_CACHE,SSGI_BITMASK,SSGI_BVH_REQUESTS,HISTORY,ONCE,STABLE,TINTED_FILL,REFLECTION_CONFIDENCE}=0; LARP_TITLE_BVH_SSGI=0; LARP_TITLE_BVH_BUILD_PROBE=0; LARP_TITLE_BVH_FULL_CAPTURE=0; LARP_TITLE_BVH_QUERY_STATS=0; LARP_TITLE_BVH_HEADER_PROBE=0; LARP_TITLE_BVH_RELAXED_SUBMIT=0; LARP_SOFTWARE_BVH_CAPTURE_STATS=0; LARP_RESOLUTION=1920x1080; LARP_UPSCALER=xess; LARP_UPSCALER_SCALE=balanced;` + 每轮 `LARP_FRAME_GENERATION=off|2x|4x|6x`，生成轮另设 `LARP_FRAME_GENERATOR=mvfg`。**全部 11 轮均无 `LARP_XESS_FG`**（父 env 已清空且未设置），未设 `LARP_BENCH_CPU`；`settings.ini` 的 `frame_generation=xess` 被 env 覆盖，mvfg 轮日志确认 `MVFG frame generation: on ...`。逐项原文见 `evidence/extras-all.txt`。
- **正式轮次**：`--warmup 20 --measure 40 --start-timeout 600 --focus`（`--focus` 在 `post_key(0x0D)` 之外再 `SetForegroundWindow` + `keybd_event(0x0D)`；各轮 `timeline.json` 记录 `foreground_ok=true`）。**截图轮次**：`--warmup 0 --measure 12 --start-timeout 600 --focus`。
- **顺序（严格串行，不并行）与实际启动**：

| 序号 | tag | 启动（UTC） | 配置 | 进入世界 | 总时长 | rc | 窗口内失败 Present (`present_nonzero`) |
|---|---|---|---|---|---|---|---|
| 1 | `fg0` | 10:33:58Z | FG off，冷缓存 | +157.0 s（bench 150.45 s） | 219.9 s | 0 | 0 |
| 2 | `mvfg2x` | 10:38:01Z | MVFG 2x | +41.8 s（bench 36.14 s） | 104.3 s | 0 | 0 |
| 3 | `fg0b` | 10:49:27Z | FG off，热缓存（正式基线） | +41.2 s（bench 35.68 s） | 104.4 s | 0 | 0 |
| 4 | `mvfg4x` | 10:52:15Z | MVFG 4x | +46.5 s（bench 40.51 s） | 109.3 s | 0 | 0 |
| 5 | `mvfg6x` | 10:55:00Z | MVFG 6x | +40.4 s（bench 34.88 s） | 103.0 s | 0 | 0 |
| 6 | `mvfg4x_cap` | 10:57:39Z | MVFG 4x + scene-plane 截帧 | +38.5 s | 53.3 s | 0 | 0 |
| 7 | `mvfg6x_cap` | 10:59:23Z | MVFG 6x + scene-plane 截帧 | +37.9 s | 52.7 s | 0 | 0 |
| 8 | `mvfg6x_bb`（第 1 次） | 11:06:21Z | MVFG 6x + back-buffer 截帧 | +37.3 s | 51.6 s | 0 | 0（日志已被下一次同名轮覆盖，见下） |
| 9 | `mvfg6x_bb`（第 2 次，归档） | 11:07:41Z | 同上 | +42.9 s | 57.6 s | 0 | 0 |
| 10 | `mvfg6x_bb2` | 11:09:06Z | 同上 | +37.5 s | 52.2 s | 0 | 0 |
| 11 | `mvfg6x_bb3` | 11:11:15Z | 同上 | +37.5 s | 52.3 s | 0 | 0 |
| 12 | `mvfg4x_bb` | 11:12:32Z | MVFG 4x + back-buffer 截帧 | +37.0 s | 51.9 s | 0 | 0 |

> `mvfg6x_bb` 实际启动了两次（同一 tag）：第一次触发脚本在 harness 启动前已超时，未发生任何按需截帧；该次的 harness 日志被第二次同名输出覆盖，本报告只把它列为“已发生且 rc=0、总 51.6 s、进世界 +37.3 s”的启动记录，不当作归档轮次。归档的 `runs/mvfg6x_bb` 及其它 10 个目录合计 11 个，全部 `returncode=0`，全部 `present_nonzero_total=0`。mvfg6x_bb 两次截帧失败原因见 §6。

- **GPU 与进程**：测试前 `pre-gpu.txt`（UTC 10:33:49Z）`Tesla V100-SXM2-16GB, 88 MiB, 16384 MiB, 0 %`，compute apps 仅 EpicGamesLauncher / EOSOverlay `[N/A]` → 无量化/训练任务占用，按指示继续、**未终止任何进程**。全部 MVFG 轮次结束后 `tasklist` 无 Vodka 残留进程；收尾复查时（约 11:15Z 之后）GPU 显示 13674 MiB / 77 %，compute apps 为第三方 `strata.exe`（PID 38456，`AppData\Local\Strata` CUDA engine），**与本轮 MVFG 测试无关**，未对其进行任何操作。M8 报告（`tests/reports/vodka-092-v100-1225-931933fd-m8-retest`）在 MVFG 之前单独完成，两者未并行。**未发布版本/标签，未上传游戏文件，未重跑 E1/E2。**

---

## 3. 计数口径与指标定义

- 统计取自每轮 `bench.csv`（`LARP_BENCH_CSV`），列 `native_present_ok_total`、`generated_present_ok_total`、`present_nonzero_total`、`elapsed_us`、`frame_us`。按 `test-1225/vodka-dev/new-candidate/crates/larp-gpu/src/benchmark.rs` 只读核对：
  - `present_result(generated, result)`：`result != 0` → `FAILED_PRESENT` 并计入 `present_nonzero_total`；`result == 0` 时 `generated == true` → `GENERATED_PRESENT`，否则 `NATIVE_PRESENT`。两类成功计数互斥，且都只在 Present 返回 0 时递增。**因此 `generated_present_ok_total` 的增量就是真实成功进入 Present 的生成帧数，不是申请倍率或生成尝试数。**
  - CSV 中 `present_nonzero_total` 即失败/非零 Present 累计；本次所有轮次恒为 **0**。
- **原生 FPS** = `native_present_ok_total` 增量 / 窗口秒数；**生成 FPS** = `generated_present_ok_total` 增量 / 窗口秒数；**呈现 FPS** = `(native + generated) 增量 / 窗口秒数`（应用层 swap-chain present，不是显示器刷新/合成器 FPS）。
- **实际倍率** = `(native_delta + generated_delta) / native_delta`。
- **1% low**：取窗口内最慢 `ceil(n/100)` 个 `frame_us` 的均值，再取倒数。`frame_us` 是标题逻辑帧间隔，**它的倒数不是呈现 FPS**；本报告所有 1% low 均按此定义从 `frame_us` 计算。
- **窗口**：`timeline.json` 的 `world_elapsed_us/1e6 + warmup` 到 `+ measure`；正式轮次 40 s，截图轮次 12 s。窗口前最后一行作为计数器基线。
- **日志 5 秒报告**：`benchmark::report_presents` 仅当 `generated != 0 || nonzero != 0 || generated_each() != 0` 时打印 `application swap-chain presents (not compositor/display FPS) ...` 行；FG off 基线不打印这类行，但 `bench.csv` 计数完整可用于相同口径计算。

---

## 4. 逐轮结果（正式轮次）

### 4.1 `fg0b`：FG off 热缓存基线（正式基线）

- 启动 10:49:27Z，热缓存，`LARP_FRAME_GENERATION=off`，无 `LARP_FRAME_GENERATOR`；`in world +41.2 s`；总 104.4 s，`rc=0`。
- 全程 `native_present_ok_total=2598`、`generated_present_ok_total=0`、`present_nonzero_total=0`；日志中无 MVFG 行。
- 正式窗口 bench `[55.681, 95.681]`（39.943 s）：`native_delta=891`，`generated_delta=0`，`present_nonzero_delta=0`；原生 = 呈现 FPS = **22.307**（按 `frame_us` 周期计 22.282）；实际倍率 1.000。
- 帧时间：p50 **44.842 ms**，p95 46.348 ms，p99 48.209 ms，max **54.386 ms**；**1% low = 20.157 FPS**；最小 42.67 ms；窗口内 **0** 条 >60 ms 慢帧、**0** 条 hitch；VRAM（local used）6449.3–6507.9 MiB。
- Reflex 日志：稳态每 5 s 报告 `mean driver GPU active/frame time 95–96%`、`ticks without a sleep 0`、`frames that kept the sleep ... ~114–115`。窗口内无 WARN hitch。

### 4.2 `fg0`：FG off 冷缓存附录（不作基线）

- 冷缓存首次启动，进入世界 `+157.0 s`（bench 150.45 s），总 219.9 s，`rc=0`；全程 native 7619 / gen 0 / nonzero 0。
- 正式窗口 bench `[170.455, 210.455]`（39.937 s）：native 1302，原生 = 呈现 FPS **32.601**（周期计 32.566），1.000x；p50 22.655 ms、p95 47.659、p99 50.632、max **2032.929 ms**；1% low **3.022**。
- 失败原因：冷启动/加载期出现巨大慢帧，窗口内 6 条 hitch（`dt_ms` 66.5–**2032.9**，其中 76.2、74.9、128.6、1814.6 等）及 `reflex_ms` 62.5–110.2、`thin_wait_ms` 6.8–92.7；不反映稳态。该轮仅保留作冷启动与冷缓存对照，**所有倍率结论以 `fg0b` 为基线**。

### 4.3 `mvfg2x`：MVFG 2x（稳态未达标）

- 启动 10:38:01Z，`LARP_FRAME_GENERATION=2x; LARP_FRAME_GENERATOR=mvfg`；`in world +41.8 s`（bench 36.139 s）；总 104.3 s，`rc=0`。
- 启动/上下文日志：
  - `10:38:06.811Z ... MVFG frame generation: on, 1 generated to each frame of the title (2x) generated_each=1`
  - `10:38:42.103Z ... MVFG frame generation: 8 passes compiled ms=375`
  - `10:38:42.107Z ... MVFG frame generation: context made`
- **真实计数**：全程 `native_present_ok_total=2738`、`generated_present_ok_total=69`、`present_nonzero_total=0`。但 69 个生成成功 Present 全部集中在 bench t **35.131–40.745 s**（每秒增量 `35s:15、36s:18、37s:18、38s:2、39s:3、40s:13`），即**从 bench 进世界标记 36.139 s 前约 1.0 s 开始、到进入后约 4.6 s 结束**；第一个生成成功 Present 行 `frame_us=465.5 ms`（过渡慢帧），最后一个在 40.745 s（`frame_us=55.2 ms`）。**此后直到结束（约 56 s）生成计数不再增加。**
- 日志 5 s 报告同样只在这两段出现生成：`10:38:43.117` native 210 / generated **18** / app 41.6 FPS；`10:38:48.785` native 88 / generated **51** / app 24.5 FPS（两份合计 18+51=69）；`10:38:53.919` 起直到 `10:39:40.208` 的每份报告 `generated_present_ok=0`、`application_present_fps` 回到 20.3–33.1。
- **正式窗口 bench `[56.139, 96.139]`（39.924 s，墙面约 10:39:02–10:39:42）**：`native_delta=888`、**`generated_delta=0`**、`present_nonzero_delta=0`；原生 = 呈现 FPS = **22.242**（周期计 22.217）；**实际倍率 1.000x（请求 2x）**；p50 44.890 ms、p95 48.512、p99 51.529、max 90.336 ms；**1% low 17.207 FPS**；窗口内 >60 ms 帧 1 个（90.3 ms，对应 1 条 hitch：dt 90.3、dlssfg 0.0、thin_wait 5.0、reflex 45.6 ms）；VRAM 6494.8–6580.3 MiB。
- **结论**：2x 不是可用的稳态帧生成结果。它确实有 69 个真实成功生成 Present，但只在世界切换的 4.6 s 内，稳态 40 s 窗口生成数为 0，呈现表现与 FG off 基线基本一致（22.24 vs 22.31 FPS）。**日志限制**：release 构建 `CAP=INFO`、本轮无 DEBUG 行（`debug_lines=0`），看不到补丁中的 `FSR presentation outcomes`/每帧回退/丢弃计数器，**无法断言 2x 停止生成的确切内部原因**（可能涉及相机/输入/失败/pacer 降级路径，但无证据，不作归因）。

### 4.4 `mvfg4x`：MVFG 4x（真实生成 Present，实际 2.963x，未达 4x）

- 启动 10:52:15Z，`LARP_FRAME_GENERATION=4x; LARP_FRAME_GENERATOR=mvfg`；`in world +46.5 s`（bench 40.506 s）；总 109.3 s，`rc=0`。
- 日志：`10:52:21.111Z ... MVFG frame generation: on, 3 generated to each frame of the title (4x) generated_each=3`；`10:53:01.394Z ... 8 passes compiled ms=211`；`10:53:01.399Z ... context made`（上下文创建时出现一条 281.4 ms hitch，其中 `dlssfg_ms=226.0`、`gpu_wait_ms=10.9`、`pso_wait_ms=0`）。
- **真实计数**：全程 `native=3004`、`generated=2978`、`present_nonzero=0`（生成成功 Present 从 bench t=40.123 s 持续到 100.475 s）；日志无 device removed/fatal/panic/give_up。
- **正式窗口 bench `[60.506, 100.506]`（39.936 s，墙面约 10:53:21–10:54:01）**：
  - `native_delta=1018`、`generated_delta=1998`、`present_nonzero_delta=0`；
  - 原生 **25.490/s**、生成 **50.029/s**、呈现 **75.519/s**（应用层 5 s 报告显示即时 app fps 在 41.9–120.5 间波动）；
  - **实际倍率 = 2996/1018 = 2.9627x（请求 4x，差 1.04x）**；
  - 帧时间：p50 **34.403 ms**、p95 55.617、p99 63.477、min 3.294、**max 838.507 ms**；**1% low = 6.138 FPS**；
  - 慢帧：窗口内 **15** 帧 >60 ms、**3** 帧 >100 ms、**1** 帧 >200 ms（838.5 ms 在 bench t=98.788 s，另有 158.1 ms@91.86 s、181.1 ms@96.04 s）；10 条 WARN hitch（dt 均值 172.8 ms，最小 68.1、最大 838.5；其中 dlssfg_ms 均值 0.41、最大 2.1；gpu_wait 均值 1.56、最大 15.6；thin_wait 均值 26.85、最大 57.1；reflex 均值 16.77、最大 77.9；fg_present 均值 0.74、最大 3.7）；
  - VRAM（local used）6588.7–6675.9 MiB；window 内 `dropped_draws_delta=7040`（背景，不作 FG 证据）。
- **5 s 呈现报告（按 bench 时间换算，测窗 60.5–100.5 s 对应约 10:53:21–10:54:01Z）**：窗口内的报告显示倍率并非恒定：
  - `10:53:23.495`（覆盖约 bench 57.4–62.5，部分在窗内）：126 native / 354 gen，app 93.2 FPS，合计约 3.81x；
  - `10:53:28.615`：102 / 297，app 77.9，约 3.91x；
  - `10:53:33.686`：105 / 291，app 78.1，约 3.77x；
  - `10:53:38.790`：163 / 452，app 120.5，约 3.77x；
  - `10:53:43.901`：153 / 368，app 101.9，约 3.41x；
  - **`10:53:49.029`：101 / 126，app 44.3，约 2.25x；**
  - **`10:53:54.132`：107 / 107，app 41.9，约 2.00x；**
  - **`10:53:59.206`：179 / 127，app 60.3，约 1.71x**（覆盖 bench 93.1–98.2，仍在测窗内；其前后出现 838.5 ms 慢帧）。
  即中段一度接近 3.4–3.9x，但**末段生成 Present 明显下滑，整个 40 s 平均只有 2.963x**；申请 4x 未兑现。
- Reflex 5 s 报告：测窗内 `mean driver GPU active/frame time` 波动大（约 30%–96%，中段多数 73–96%），`frames that kept the sleep: frame generation or a limit` 约 101–179；`reflex_ms` 有 5 条 >1 ms（最大 77.9）——仅作旁证，不是延迟分布（见 §5）。

### 4.5 `mvfg6x`：MVFG 6x（真实生成 Present，实际 3.500x，未达 6x）

- 启动 10:55:00Z，`LARP_FRAME_GENERATION=6x; LARP_FRAME_GENERATOR=mvfg`；`in world +40.4 s`（bench 34.880 s）；总 103.0 s，`rc=0`。
- 日志：`10:55:05.974Z ... MVFG frame generation: on, 5 generated to each frame of the title (6x) generated_each=5`；`10:55:39.190Z ... 8 passes compiled ms=202`；`10:55:39.193Z ... context made`。
- **真实计数**：全程 `native=2724`、`generated=3204`、`present_nonzero=0`；生成成功 Present 从 bench t=33.051 s 到 96.259 s 持续递增；无 device removed/fatal/panic。
- **正式窗口 bench `[54.880, 94.880]`（39.973 s，墙面约 10:56:00–10:56:40）**：
  - `native_delta=860`、`generated_delta=2150`、`present_nonzero_delta=0`；
  - 原生 **21.515/s**、生成 **53.787/s**、呈现 **75.302/s**；
  - **实际倍率 = (860+2150)/860 = 3.5000x（请求 6x，仅 58.3% 的申请倍率）**；
  - 帧时间：p50 **59.226 ms**、p95 62.699、p99 63.373、min 29.487、max **64.084 ms**；**1% low = 15.696 FPS**；
  - 慢帧：窗口内 **415/860（48.3%）**帧 >60 ms，**0** 帧 >100 ms、>200 ms；
  - VRAM（local used）6432.7–6497.0 MiB；`dropped_draws_delta=6021`（背景）。
- **5 秒呈现报告**：世界稳态从 `10:55:57.391` 到 `10:56:38.346` 共 8 份报告，**每一份都恰好是 `native_present_ok=110`、`generated_present_ok=275`**（约 5.1 s，app fps 74.4–75.7），即每 110 个原生 Present 配 275 个生成 Present = **2.5 个生成/原生**，而请求是 `generated_each=5`（5 个生成/标题帧）→ 实际合计倍率恒为 **3.50x**；其中 7 份完全落在正式测窗内。更细的 bench 每秒生成增量在稳态为 21–22/s（与原生 ~21.5/s 匹配，约 2.5 倍），并非 5 倍。
- **hitch 日志**：全程 69 条 WARN hitch，**全部发生在 `10:55:35–10:55:49`**（进入世界加载、上下文创建及进入后最初约 7 s）；`dt_ms` 均值 87.82、最小 65.2、最大 546.7（加载期 546.7/228.5/146.4/141.7/114.3 ms；上下文创建 `dlssfg_ms=215.8`；进入后最初若干帧 dt 73–88 ms，其中 `dlssfg_ms≈14–20`、`gpu_wait_ms≈22–31`、`fg_present_ms≈2–3`、`reflex_ms≈0`）。**正式测窗 10:56:00–10:56:40 内 0 条 WARN hitch**——稳态帧时间 59–64 ms 恰好低于 WARN 阈值（约 65 ms），所以“没有 WARN”不等于帧时间短：窗口内仍有 48.3% 帧 >60 ms，p50 59.2 ms。`thin_wait_ms` 的 414.5 ms 最大值发生在加载期。
- Reflex 5 s 报告：稳态 `mean driver GPU active/frame time 98%`（27–28/27–28 readings），`ticks without a sleep 0`，`frames that kept the sleep: frame generation or a limit 110`（与每 5 s 110 native 一致）。
- **结论**：6x 有真实、稳定持续的生成 Present（稳态严格 3.50x），说明 MVFG 多生成路径能工作；但**实际成功呈现仅为请求 6x 的 3.50x**，且帧时间整体抬高到 ~59 ms（48% 帧 >60 ms）并伴随加载期 200+ ms hitch；不能报 6x 成功，更不能报 6x 性能达标。

---

## 5. 延迟证据：正式逐提交延迟缺失，只有 WARN hitch 与 Reflex 旁证

- **`bench.csv` 10 个延迟列在全部 11 个归档轮次中全部为空**（每个轮次 `bench_rows` 行中每列非空值均为 0）：`submission_prepare_us, submission_pre_prepare_us, submission_wait_us, present_call_us, framegen_call_us, thin_wait_us, reflex_wait_us, pacer_wait_us, heapfeed_us, pso_wait_us`。**无法给出提交/呈现/等待各阶段延迟的均值、分位或逐帧序列。**
- 可用的只有：
  1. `WARN larp_gpu::host: hitch: frame interval exceeded threshold ...`（**超阈值才打印**，不是连续逐帧延迟）；
  2. `INFO larp_gpu::reflex: Reflex auto since the last line ...`（约 5 s 一次的 GPU active/frame time 百分比、sleep ticks 计数）；
  3. 5 s `application swap-chain presents` 报告（只有计数）。
- 正式窗口内可提取的 hitch（`dt_ms / dlssfg_ms / gpu_wait_ms / thin_wait_ms / reflex_ms / frame_wait_ms / pso_wait_ms / fg_*`）汇总：

| 轮次 | 窗口内 hitch 条数 | dt_ms 均值 / 最小 / 最大 | 其中 >100 ms | dlssfg_ms 均值 / 最大 | gpu_wait_ms 均值 / 最大 | thin_wait_ms 均值 / 最大 | reflex_ms 均值 / 最大 |
|---|---|---|---|---|---|---|---|
| `fg0b` | 0 | — | 0 | — | — | — | — |
| `fg0`（冷，附录） | 6 | 699.0 / 66.5 / 2032.9 | 3 | 0 / 0 | 0 / 0 | 31.2 / 92.7 | 73.6 / 110.2 |
| `mvfg2x` | 1 | 90.3 / 90.3 / 90.3 | 0 | 0 / 0 | 0 / 0 | 5.0 / 5.0 | 45.6 / 45.6 |
| `mvfg4x` | 10 | 172.8 / 68.1 / 838.5 | 3 | 0.41 / 2.1 | 1.56 / 15.6 | 26.85 / 57.1 | 16.77 / 77.9 |
| `mvfg6x` | 0（69 条全在 10:55:35–49 加载/启动段） | — | 0 | — | — | — | — |

- 全部 hitch 行（含启动/加载期）的最大值：`mvfg2x` 12 条（dt 最大 909.5；context creation dlssfg 385.4）；`mvfg4x` 22 条（dt 最大 1312.1/838.5；context dlssfg 226.0；进入后最初 dlssfg 10.0 ×2）；`mvfg6x` 69 条（见 §4.5）；`fg0b` 5 条（全部在启动/加载，dt 最大 655.9、thin_wait 最大 518.3、reflex 最大 42.3，**均在正式窗口之前**）。
- **结论**：延迟数据不足，不能给出“4x/6x 延迟达标/劣化多少”的定量结论；只能观察到：6x 稳态帧间隔稳定在 59–64 ms 且 Reflex 的 GPU active/frame 98%，4x 有 838.5/181.1/158.1 ms 慢帧且 GPU active/frame 波动更大，2x 与 FG off 基线的稳态帧时间/Reflex 表现接近。逐条原始 hitch/reflex 行在 `evidence/all_evidence.json` 与各轮 `runs/<tag>/err.txt`。

---

## 6. 残影/图像截图证据（采样式静帧，不能证明无残影）

**机制**（`test-1225/vodka-dev/new-candidate/crates/larp-gpu/src/capture.rs` 只读核对，交付制品行为以实际 PNG 为准）：
- `LARP_CAPTURE=<folder>`：2 的幂帧自动保存；在 capture 目录写名为 `now` 的文件，会在帧 n 时消费并请求帧 n+2 保存；**默认输出半分辨率 960×540 PNG**。
- `LARP_CAPTURE_SCENE=1`：读回渲染 scene plane（避开 swap-chain 遮挡）；**不设该变量**时读 swap-chain back buffer（Present 到屏幕的内容）。可用 `LARP_CAPTURE_WORLD`/`LARP_CAPTURE_WORLD_EVERY` 等控制世界内序列，但本轮只用了 `now` 触发与 2 的幂帧。
- **触发时序**：`now` 触发需要 n+2 帧后才保存；若触发过密会在目标帧到来前覆盖 `NOW`，导致前一次请求被跳过。因此 0.35 s（scene-plane 轮）与 0.30 s（back-buffer 有效轮）间隔可稳定落帧，0.10 s 间隔只在最后一次触发成功（见下）。

**实际截图轮（均 measure 12 s，带截帧开销，倍率与尾延迟不作性能结论）**：

| 轮次 | 模式 | 触发 | 世界内有效按需 PNG | 采样式检查 |
|---|---|---|---|---|
| `mvfg4x_cap`（10:57:39Z，4x） | scene plane | context made 后 8 s、每 0.35 s 写 `now` | 1429,1435,…,1548 共 **21** 张（另有 11 张 2^k 标题/加载帧） | 查看 1429/1447/1500：Key Lento 路牌、三角梅、海豚雕像、天空；未在静帧看到明显双影 |
| `mvfg6x_cap`（10:59:23Z，6x） | scene plane | 同上 | 1400,1406,…,1520 共 **21** 张（另有 11 张 2^k） | 查看 1400/1430/1507：同一场景，未见明显重影 |
| `mvfg4x_bb`（11:12:32Z，4x） | **back buffer** | context made 后 8 s、每 0.30 s 写 `now`（24 次触发） | 1360,1365,…,1471 共 **22** 张有效世界内帧（1476 过渡、1481 关闭空帧） | 查看 1365/1444：Key Lento 路牌+HUD 提示框，画面连贯，未见明显残影 |
| `mvfg6x_bb3`（11:11:15Z，6x） | **back buffer** | context made 后 8 s、每 0.30 s 写 `now`（24 次触发） | 1336,1342,…,1447 共 **22** 张有效世界内帧（1452 过渡、1457 关闭空帧） | 查看 1336/1384/1421/1447：画面随相机缓慢移动，路牌/花/海豚/天空边缘清晰，未见明显残影或重影 |
| `mvfg6x_bb2`（11:09:06Z，6x） | back buffer | 0.10 s 间隔、5 s | 仅 1472 一张有效世界内帧 | 查看 1472：有效世界内 back-buffer，无异常；仅单帧 |
| `mvfg6x_bb`（11:06/11:07Z，6x） | back buffer | 第 1 次触发器在 harness 前超时；第 2 次因复用旧 tag 立即命中上一次的 `context made` | **无世界内按需帧**（仅 2^k 标题帧；`mvfg6x_bb2` 前的失败尝试，已归档说明） | 不算证据 |

- 截图轮真实计数（12 s 窗口，仅供参考，含截帧开销）：`mvfg4x_cap` 301 native + 463 gen → 2.538x，`p95=133.8 ms`；`mvfg6x_cap` 298 + 447 → 2.500x，`p95=129.8 ms`；`mvfg4x_bb` 303 + 453 → 2.495x，`p95=129.3 ms`；`mvfg6x_bb3` 301 + 411 → 2.365x，`p95=116.1 ms`；`mvfg6x_bb2` 288 + 430 → 2.493x；`mvfg6x_bb`（第 2 次）297 + 474 → 2.596x。全部 `present_nonzero=0`、`rc=0`、无崩溃。可见**截帧本身把实际倍率压到约 2.4–2.6x、p95 抬到 ~116–134 ms**，因此这些轮次的图像不代表无截帧稳态。
- **能下的结论**：在本次采样到的少量 960×540 静帧（4x/6x、scene-plane 与 back-buffer 两种来源）中，**未观察到明显残影/双影/帧混合鬼影**，场景内容与 HUD 清晰；`mvfg6x_bb3` 的 22 张帧间可见相机缓慢运动但相邻采样帧未出现拖影残留。
- **不能下的结论**：
  - 静帧是稀疏采样（约每 5–6 帧 1 张）、半分辨率、无视频/无自动帧差分析，且无法从 PNG 判断该帧是原生帧还是生成帧；**不能据此认定动态下完全无残影**，也不能量化残影严重程度。
  - 截帧改变了节奏（见上），可能掩盖或引入残影表现；无截帧稳态的动态质量尚未验证。
  - 全分辨率（`LARP_CAPTURE_FULLRES`）与视频证据未采集。

选择的 8 张 PNG 已放入 `screenshots/`（文件名即来源）；完整列表见 `evidence/captures.md` 与 `logs/triggers/`。

---

## 7. 崩溃/稳定性

- 12 次 harness 启动（11 个归档轮次 + `mvfg6x_bb` 第 1 次）全部 `rc=0`；11 个归档轮次的 `present_nonzero_total` 全部为 **0**（无失败/非零 Present）；日志中 `device removed|DXGI_ERROR_DEVICE|device lost|DEVICE_HUNG` 命中 **0**、`panic|fatal` 命中 **0**、`give_up|FAILED|STEPPED_ASIDE|NO_INPUTS|NO_CAMERA` 命中 **0**（按行匹配，见 `evidence/all_evidence.json` 的 `log_checks`）。
- 所有运行均正常进入世界并正常 `WM_CLOSE` 退出；未出现设备移除、TDR、进程残留（测试后 `tasklist` 无 Vodka 进程，GPU 88 MiB / 0%）。
- 唯一异常是**帧时间/节奏层面**（§4、§5）：4x 的 838.5 ms 慢帧与末段生成下滑、6x 稳态 59–64 ms 的偏高帧间隔，以及截图轮次截帧带来的节奏扰动；它们不是崩溃。

---

## 8. 限制与不可断言事项

1. **不能宣称 2x 成功**：稳态 40 s 窗口生成 Present=0、实际倍率 1.000x；69 个生成 Present 只是切换期暂态。
2. **不能宣称 4x/6x 达到申请倍率或“可用”**：实际 2.963x/3.500x < 4x/6x；4x 末段下滑并有 838.5 ms 慢帧；6x 约一半帧 >60 ms。只能陈述“有真实持续的生成 Present 且未失败”。
3. **无逐提交延迟**：`bench.csv` 延迟列全空；WARN hitch 是阈值触发而非全量，Reflex 是 5 s 聚合，二者不足以给出延迟均值/分位或判定延迟是否达标。
4. **无 DEBUG 计数**：release `CAP=INFO`，`debug_lines=0`；对 2x 稳态为何停止生成、4x/6x 为何只呈现少于申请的生成帧，**只能陈述观测结果**（pacer/catch_up 可丢弃 `Shown::Generated` 是补丁中已知机制，但不能证明本次每一帧的丢弃原因）。
5. **静态采样不能证明无残影**；也无动态视频。
6. **单机单次**：V100 SXM2 16GB、4x/6x 各 1 次正式 40 s；未做多轮统计；截图轮次短且受截帧影响。
7. **不是发布**：`production_ready=false`、`candidate=true`（研究候选）；未发布版本，未上传游戏文件。

---

## 9. 后续建议（如需继续）

- 若要判断 2x 稳态失效原因：需要带 DEBUG 日志（`LARP_LOG=debug` 或包内 `FSR presentation outcomes`/丢弃计数器可见的构建）复测一次，重点在进入世界后 >10 s 的相机/输入切换点；本轮因会扰动复现条件且用户要求先报告，未重跑。
- 若要判断 4x/6x 未达申请倍率原因：需要日志暴露 `DROPPED`/`catch_up`/`FAILED`/`STEPPED_ASIDE`/`NO_INPUTS`/`NO_CAMERA` 计数；申请倍率与实际 Present 倍率必须分开报告。
- 若需要残影结论：应有连续高帧率视频或全分辨率连续帧（不截断节奏的抓取）、动态相机移动段与自动帧差/鬼影评分；本轮只给出采样静帧阴性观察。
- 任何后续测试建议使用新的独立 tag/目录，避免复用陈旧 `err.txt`/`now` 触发状态（本轮 `mvfg6x_bb` 的两次触发器时序问题已披露）。

---

## 10. 报告文件与复现

```
tests/reports/vodka-092-v100-1225-60a058be-mvfg/
├─ REPORT.md                 本报告
├─ summary.json              机器可读：核验/环境/各轮指标/verdict/限制/截图索引
├─ build-info.json           制品与 CI 信息、哈希
├─ artifact/                 BUILD-ID.txt, candidate092.json, SHA256SUMS.txt, verification.txt
├─ evidence/
│   ├─ all_evidence.json     11 轮 metrics + 日志检查 + hitch/reflex 摘要（kb 级，含全部 5 s 段）
│   ├─ extras-all.txt        每轮 argv 与 25–28 项环境变量原文
│   └─ captures.md           截图轮/帧号/有效帧索引
├─ runs/<tag>/               bench.csv, err.txt（完整 INFO 日志）, out.txt, timeline.json, gpu.csv, gpu-procs.txt
│   tags: fg0, fg0b, mvfg2x, mvfg4x, mvfg6x, mvfg4x_cap, mvfg6x_cap,
│         mvfg4x_bb, mvfg6x_bb, mvfg6x_bb2, mvfg6x_bb3
├─ logs/                     各轮 harness 日志、pre-gpu.txt
│   └─ triggers/             截图轮 triggers.txt 原文
├─ screenshots/              8 张代表性 960×540 PNG（4 张 scene-plane、4 张 back-buffer）
└─ sha256.txt                本报告目录内文件的 SHA256 清单
```

- 未纳入仓库的内容：`runs/<tag>/data/`（共享存档的每轮副本）与原始未压缩截图全集（在 `C:\v100-work-mvfg\mvfg-092\capture\`，约 80 MB）；已纳入的 `runs/*` 为关键日志与计数，足以独立复核第 3–7 节所有数字。
- 复现实验轮次的命令模板：
  ```
  python C:/v100-tools/harness2.py --root "C:/v100-work-mvfg/mvfg-092" --tag <tag> \
    --warmup 20 --measure 40 --start-timeout 600 --focus \
    --extras "LARP_RT=off;LARP_RT_MISS=1;LARP_ALLOW_NO_RT=1;
      LARP_AMBIENT_EXACT_DEPTH=0;LARP_AMBIENT_WORLD_VISIBILITY=0;LARP_AMBIENT_WORLD_DIFFUSE=0;
      LARP_AMBIENT_WORLD_CACHE=0;LARP_AMBIENT_SSGI_BITMASK=0;LARP_AMBIENT_SSGI_BVH_REQUESTS=0;
      LARP_AMBIENT_HISTORY=0;LARP_AMBIENT_ONCE=0;LARP_AMBIENT_STABLE=0;LARP_AMBIENT_TINTED_FILL=0;
      LARP_AMBIENT_REFLECTION_CONFIDENCE=0;LARP_TITLE_BVH_SSGI=0;LARP_TITLE_BVH_BUILD_PROBE=0;
      LARP_TITLE_BVH_FULL_CAPTURE=0;LARP_TITLE_BVH_QUERY_STATS=0;LARP_TITLE_BVH_HEADER_PROBE=0;
      LARP_TITLE_BVH_RELAXED_SUBMIT=0;LARP_SOFTWARE_BVH_CAPTURE_STATS=0;
      LARP_RESOLUTION=1920x1080;LARP_UPSCALER=xess;LARP_UPSCALER_SCALE=balanced;
      LARP_FRAME_GENERATION=<off|2x|4x|6x>[;LARP_FRAME_GENERATOR=mvfg][;LARP_CAPTURE=<folder>]"
  ```
  FG off 基线用 `LARP_FRAME_GENERATION=off` 且不设 `LARP_FRAME_GENERATOR`；截图轮加 `LARP_CAPTURE`（需 back buffer 时不加 `LARP_CAPTURE_SCENE=1`，scene-plane 时加 `=1`），并用 `C:/v100-tools/mvfg_capture_trigger.py <harness.log> <err.txt> <capdir> <seconds> <interval>`（有效间隔 0.30–0.35 s）。分析：`python C:/v100-tools/mvfg_evidence.py <run dirs...>`、`python C:/v100-tools/measure_hitches.py`。

**最终状态**：`mvfg6x_bb` 及其余截图轮后无残留 Vodka 进程；稍后复查时 GPU 由第三方 `strata.exe` 占用（与本轮无关）；本报告及关键日志/截图提交到 `vodka-dev` 的 `tests/reports/vodka-092-v100-1225-60a058be-mvfg`；**未发布任何版本，未上传任何游戏文件**。
