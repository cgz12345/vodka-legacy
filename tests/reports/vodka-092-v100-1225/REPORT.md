# Vodka 0.9.2 Legacy 开发候选 × Tesla V100 — 构建 / 运行 / 性能 / 画质 / 单开关测试报告

- 日期：2026-12-25（UTC 08:34–09:52）
- 性质：源码本地验证记录；**不是发布**。候选未发布，`vodka-patch`/`vodka-dev` 未打 tag、未出安装包。
- 被测对象：`vodka-dev` 分支上的 **0.9.2 Legacy 开发候选**（candidate，not released）；对照物为 **Legacy 0.8.11 稳定包**（`0.8.11-vodka081`）。
- 被测硬件：单机 NVIDIA **Tesla V100-SXM2-16GB**（16 GiB，驱动 582.78）。这是共享桌面/共享 GPU 的主机；**污染情况见 §9**。
- 本目录同时保存报告、原始遥测（`runs/`、`baseline-0811-runs/`）、构建/测试日志（`logs/`、`baseline-0811-logs/`）、截图证据（`evidence/`）。

## 0. 结论摘要（先看这里）

| 维度 | 结论 |
| :--- | :--- |
| **构建** | 通过。0.9.2 候选按 `tools/prepare-vodka092.py` 合成（source tree `a4bd1701…`），release 构建 rc=0，`BUILD-ID 28f5f9b94791-20261225060352`。Rust/JS 测试见 §4：**核心包 1714 + `larp-bin` 316 全过、GPU 回归 3079 passed；launcher（Tauri）单测 642 passed / 4 failed**（4 个设置档相关用例失败，§4.2，未定位根因）。 |
| **稳定性** | **可用（受自动化输入限制）**。17 轮 `vodka.exe` 计时运行（3 轮对比 + 14 个开关）加 1 次抓帧（cap）全部：约 3.4–5.5 s 出标题 → 进入世界 → 预热 45 s + 测量 60 s → `WM_CLOSE` 关闭，退出耗时 2.2–2.3 s，`ReturnCode=0`；无崩溃、无 `DEVICE_REMOVED`、无卡死。标题页几乎不接受纯窗口消息输入，需前台 + 真实按键（自动化侧问题，非游戏缺陷，§5.2）。10 分钟级连跑仅 `soak1` 一份且被共享 GPU 污染（§9），不能作为稳定性背书。 |
| **性能** | **与 0.8.11 持平，无回退也无提升**。三轮交替（V-B-V-B-V-B，各 60 s，帧生成关，同存档/场景/画质/分辨率）：0.9.2 平均 **21.71 fps / 46.10 ms**，0.8.11 平均 **22.10 fps / 45.29 ms**（-1.8%，在轮间波动内）；1% low 18.16 vs 15.82（0.8.11 r3 有一个 321 ms 尖峰）；P95 48.20 vs 49.34 ms，P99 50.41 vs 51.85 ms；本地显存 6417 vs 6308 MiB（+~109 MiB，最大 6512 vs 6437 MiB）；GPU 驱动自报每帧活跃/忙碌 93–94.5%，nvidia-smi 93–98%。 |
| **画质** | **静态场景与 0.8.11 高度一致，未见闪烁、黑路面或明显光照/反射差异**（8 帧连拍亮度波动 ≤0.47/255、匹配静态机位亮度差 ≤1.5/255、逐像素相关 0.977–0.979、暗像素占比同量级）。**未覆盖**：室内、水面/反射、手机 UI（自动化会话只走到序章门廊/街道，未能导航至这些场景），见 §8 的明确口径。 |
| **实验开关** | 14 个 opt-in 单变量测试：**无一个能带来可信收益**。`LARP_MESH_INDIRECT_SPLIT=4/2` 明显回退（-39.6% / -24.8%）；`EMU_CLEAR` -10.4%；`EMU_COMPACT` -5.0%；`EMU_INDEXED=1/2` -3.8/-3.9%；`MESH_FAST=1` +3.0%、`MESH_EMU_SKIP_DRAW=1` 仅平均值好看（1% low 10.89、6 条 hitch，且故意跳过绘制不可用）；其余（HALF_CHUNKS、WIDE=1/2、SCOPED_BARRIERS、ROOT_DELTA、EMULATION）在 V100 上无统计意义变化。**开关默认仍是关闭**（默认运行 runtime 行 `compact=false root_delta=false fast=false`）。 |
| **发布** | **不要发布**。0.9.2 仍是候选（`production_ready=false`）；4 个 launcher 单测失败 + 画质覆盖不全 + 缺少干净的 10 分钟+长稳数据。建议维持 0.8.11 为稳定版。 |

## 1. 身份与版本（全部记录 SHAs / 指纹）

### 1.1 Vodka 0.9.2 候选（`vodka-dev`）

| 项 | 值 |
| :--- | :--- |
| 仓库 / 分支 / HEAD | `cgz12345/vodka-legacy` · `vodka-dev` · `347b6543b557094524fef865bcf7fb7033f18d19` |
| 上游引脚（v0.9.2） | commit `330ec3044bb28214297d22537148ecd81efd78fd` · tree `f298391192a514a1f11ae6a69754fc774bd2d2e1` |
| Legacy 基线 tree | `3ec96f22c9cd5a36cf7ef46d810ba8e80e87e78f`（pin 的 0.8.1 旧 Legacy 树；0.8.11 稳定包为其后续维护结果） |
| 合成 tree（composite） | `c2771b415c2caa37f93eb91fd61f1e9cae3211e6` |
| 候选 source tree | `a4bd17012f1e7520d36cabfcfbf368966726b31f` |
| 候选 ledger | `vodka-dev/candidate092.json`（`candidate: true`, `production_ready: false`, parts 13, overlay sha256 `12544aea…`） |
| 候选提交 SHA | `28f5f9b94791cf63c09e509f06d41ad1c34eaa81`（"Release candidate 0.9.2 (legacy, not released)"） |
| BUILD-ID | `28f5f9b94791-20261225060352`（实际从 `vodka.exe` 日志回读：`vodka build version="0.9.2" build="VODKA-BUILD-ID:28f5f9b94791-20261225060352;"`） |
| `play/vodka.exe` | 39,554,560 B · sha256 `07873b06ee2e5aa0d7ba83b50a6fa79824c0ff5f2c0ee259d55974783032f8c2` |
| `play/vodka-launcher.exe` | 21,272,064 B · sha256 `d5e184920172a60b8e11ff23327c5da83bf1d1b06cee37caf31045ea82e79719` |
| `play/SDL3.dll` | sha256 `66844f10251cc1c10619ed5d8e4e3224f564900ee6d69ba87d63de782addae40` |
| `play/shader-replace/` | 342 文件 · dir sha256 `e80ae26e12553eb5d4f64b93c25eb6b1cf62ca7e0c84c0fa577d5e2d5f57b78d` |
| `play/xess/`、`play/fsr/` | 5 / 4 文件 · `62a01910…` / `ddb8e103…`（与 0.8.11 相同） |
| 构建 | `scripts/build-release.ps1 -SkipInstaller -CpuBaseline x86-64 -DeveloperSourceKeysOnly`，`CARGO_TARGET_DIR` 独立，`LARP_FFX_DIR=build\ffx-sdk-v240`，产物 `dist\vodka-win64.zip` |

### 1.2 Legacy 0.8.11 稳定基线（`baseline-0811`，独立目录）

| 项 | 值 |
| :--- | :--- |
| `VERSION.txt` | `0.8.11-vodka081` |
| `BUILD-COMMIT.txt` | `30f6f9ee9aa59cc81ccf232e6c65d6b2c34ae79e` |
| `BUILD-ID.txt` | `30f6f9ee9aa5-20261221135413` |
| `SHADER-PACK-SHA256.txt` | `6d4d4df839a79205d2ebaefe2dd984f859742383be055cf9f5645ad7addc678f` |
| `play/vodka.exe` | 37,130,752 B · sha256 `40487b221733f8cc48695cf8469d5ebc0a0f00c2d165e0396d8535cbaf914e45` |
| `play/vodka-launcher.exe` | 19,237,376 B · sha256 `2c75a2bce5898a74fd4e13d2ca92d80e772053bcf5d54bc5137b7ed11d07acea` |
| `play/shader-replace/` | 311 文件 · dir sha256 `10220c3a7dabf3b42299b1020463ce7d0bc45140b995c2115086fbc1f49c7d02` |
| `play/SDL3.dll`、`xess`、`fsr` | 与上表相同的 sha256（`66844f10…`、`62a01910…`、`ddb8e103…`） |

**隔离声明（三个根互不混用）**：`vodka-dev/`、`baseline-0811/`、`lmb-dev/` 各自拥有独立的 `play/`（EXE/启动器/着色器替换）、`cache/`（着色器/管线缓存）、`runs/`（数据副本与日志）。全程**没有**跨根复用 EXE、启动器、shader 或缓存；每次运行前从 `shared/data-master` 重新拷贝一份存档数据到该轮 `runs/<tag>/data`，运行结束后删除该副本。

## 2. 环境与启动参数

| 项 | 值 |
| :--- | :--- |
| GPU | `Tesla V100-SXM2-16GB`（日志 `vendor=0x10de vram_mb=16144`，16384 MiB；无 D3D12 Mesh Shader tier，最高 SM 6.5；Ray Tracing tier 1.0） |
| 驱动 | 582.78（nvidia-smi 02:00 UTC 记录 2594 MiB idle / 25 W / 0%） |
| 工具链 | cargo/rustc **1.98.1**，node **v22.23.4**，pnpm **10.34.10**，Python **3.13.14**（numpy 2.5.5 / Pillow 13.0.0） |
| 游戏构建 | Xbox Series master `b99f876b74d4a77f03af5f878223b27bd647b5c35a79d5decd9f716504239e93`（`out.txt`） |
| 命令行（两套完全相同） | `vodka.exe run --execute --console series-s --card-budget 14848 D:\GTA6.CYBERLEEK\GTA6.Xbox.v1.0.2.1-CYBERLEEK\game_scarlett_master.exe` |
| 分辨率/输出 | 1920×1080 窗口化（`out.txt`: `ui layout output 1920x1080; the title's UI plane as it came: on 1, 3840x2160`） |
| 帧生成 | **关闭**：`LARP_FRAME_GENERATION=off`；`out.txt` 记 `dlss frame generation off at the start`；`bench.csv` 中 `generated_present_ok_total` 全程为 0、`native_present_ok_total` 逐帧 = 帧数 |
| 画质基准 | 存档 data 副本中 title 的原始设置（`frame_rate=60` 由层覆盖为 desired 60、`upscaler=xess balanced`、`reflex=boost`、其余 shadow/lighting/water 等 quality 项未改动；`settings … 52 of 265 options set`） |

固定环境（两套逐项一致；`harness.py` 先清空所有继承的 `LARP_*`/`LMB_*` 再注入）：

```
LARP_HOME=<root>/runs/<tag>          LARP_DATA_DIR=<root>/runs/<tag>/data
LARP_CACHE_DIR=<root>/cache          LARP_GAME_DIR=<GAME_EXE>
LARP_SHADER_REPLACE=<root>/play/shader-replace
LARP_XESS_PATH=<root>/play/xess      LARP_FSR_PATH=<root>/play/fsr
LARP_ADAPTER=V100                    LARP_ALLOW_NO_RT=1
LARP_SKIP_SHADOW_MESH=0              LARP_PROMPTS=auto
LARP_DSP_REVERB=1                    LARP_LANGUAGE=zh-CN
LARP_LAZY_PIPELINES=1                LARP_FRAME_GENERATION=off
LARP_DISPLAY_MODE=windowed           LARP_BENCH_CSV=<root>/runs/<tag>/bench.csv
LARP_LOG=info                        LARP_AMBIENT_STABLE=1
LARP_AMBIENT_TINTED_FILL=1
```

计时口径：进入世界（`world_elapsed_us`）后先 **预热 45 s**，再取 **60 s** 连续窗口（`window_s`）计算全部首帧级指标；单开关测试同口径。预热与测量均依赖 `LARP_BENCH_CSV` 逐帧记录，计时运行不带抓帧（抓帧为单独一次 `cap` 运行，不计入性能表）。

## 3. 目录与文件清单

| 路径 | 内容 |
| :--- | :--- |
| `logs/` | 01–20 构建与测试日志、`batch-summary.json`、`batch-summary-13.json`、各轮 `*-harness.log`、`cap-watch.log` |
| `runs/<tag>/` | `bench.csv`（逐帧遥测）、`timeline.json`（启动/标题/进世界/关闭/rc 时间线）、`gpu.csv`（nvidia-smi 3 s 采样）、`gpu-procs.txt`（launch/READY/end 时刻 GPU 计算进程快照）、`err.txt`/`out.txt`（引擎 stdout/stderr）、`analysis.json`（由 `tools/analyze.py` 从上述文件算出的指标） |
| `baseline-0811-runs/<tag>/`、`baseline-0811-logs/` | 0.8.11 对照轮的同一套文件 |
| `evidence/` | 截图证据：`sheet-vodka-cap.jpg`、`sheet-baseline-0811-cap.jpg`、`pair-vodka1554-vs-0811-4098-and-2353-4996.jpg`、`vodka-frame-1554.jpg`、`vodka-frame-1960.jpg`、`baseline-0811-frame-4098.jpg`、`baseline-0811-frame-4594.jpg`、`sheet-misc-desktop.jpg` |
| `collect.json`／`fingerprints.json` | 全部轮次的汇总指标与所有被测二进制/目录指纹 |

## 4. 构建与测试（全部测试都实际执行）

### 4.1 Vodka 0.9.2 候选 — 构建/检查/测试总表

| # | 步骤 | 结果 |
| :--- | :--- | :--- |
| 02 | `check-runtime` | rc=0 |
| 03 | `check-runtime-features` | rc=0 |
| 04 | 核心包单测 `test-core-pkgs`（按 crate 跑） | 合计 **1714 passed / 0 failed** |
| 05 | GPU 回归 | rc=0；3170 enumerated、**3079 passed、91 ignored、0 failed** |
| 06 | `larp-bin` 单测 | **316 passed / 0 failed** |
| 07 | v072 缓存兼容 | 1 passed |
| 08 | legacy 缓存兼容 | 1 passed |
| 10/11/12 | launcher `pnpm install` / `pnpm test` / `pnpm build` | 均 rc=0 |
| 13 | launcher（Tauri）单测 | **642 passed / 4 failed / 11 ignored，rc=101**（见 §4.2） |
| 20 | release 构建（`dist\vodka-win64.zip`） | rc=0 |

说明：04–08、13 是实际在 V100 主机、独立 `CARGO_TARGET_DIR`、独立缓存下跑出来的结果，不是 CI 推断。日志全文在 `logs/04-…` 至 `logs/20-…`。

### 4.2 失败单测（未修复，如实记录）
测试目标 `larp-launcher`（Tauri）的 4 个设置档（profiles）用例失败，rc=101；干净环境重跑、单线程重跑均复现，**根因尚未定位**：

| 用例 | 位置 |
| :--- | :--- |
| `profiles::tests::controller_settings_alone_leave_default_chosen`（"the config is not written again"） | `launcher/src/…/profiles.rs:1504` |
| `profiles::tests::leaving_default_keeps_changes_made_in_game` | `profiles.rs:712` |
| `profiles::tests::names_are_trimmed_unique_and_default_is_protected` | `profiles.rs:1044` |
| `profiles::tests::round_trips_custom_profiles_without_overwriting_existing_profiles` | `profiles.rs:893` |

这些失败不阻塞运行时/安装器构建，但 **是 0.9.2 不能发布的明确阻断项**。

### 4.3 另需注意

- 测试启动器 `sync` 过程与 game 输入自动化无关，`profiles.rs` 的失败也没有被“跳过”或“标绿”。
- 候选 `candidate.json` 自述 `production_ready=false`；与 §0 的判断一致。

## 5. 稳定性：启动、进入世界、长时间运行、退出

### 5.1 汇总表（vodka 17 轮 + baseline 3 轮，全部到达世界并干净退出）

| 组 | 轮次 | 标题出现 | 进世界耗时 | 退出耗时 | rc | 备注 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 0.9.2 | r1 | +3.4 s | +234.4 s（55 次 Enter） | 2.2 s | 0 | 早期桌面前台被任务管理器抢占，进世界慢（自动化侧） |
| 0.9.2 | r2 | +4.9 s | +157.9 s（38 次） | 2.3 s | 0 | 同上 |
| 0.9.2 | r3 | +4.6 s | +39.1 s（9 次） | 2.3 s | 0 | 前台自动化生效后正常速度 |
| 0.8.11 | r1 | +4.0 s | +319.1 s（76 次） | 2.3 s | 0 | 同样受前台争抢 |
| 0.8.11 | r2 | +4.9 s | +40.3 s（9 次） | 2.2 s | 0 | — |
| 0.8.11 | r3 | +5.2 s | +40.3 s（9 次） | 2.3 s | 0 | — |
| 0.9.2 开关 ×14 | sw-* | +3.4–5.5 s | +36.4–42.1 s（8–9 次）；`sw-clear` +111.2 s（27 次，前台争抢） | 2.2–2.3 s | 0（14/14） | 逐项详见 §7 |
| 0.9.2 抓帧 | cap | — | — | — | 0 | 仅抓帧，不计性能 |
| 0.9.2 长跑 | soak1 | — | — | — | exit=0（见 `runs/soak1/exit.txt`） | 见 §5.3，受污染 |

- **启动**：所有 20 轮都在 3.4–5.5 s 出现标题画面；0.9.2 全部按 `BUILD-ID` 自报版本一致；0.8.11 包同样正常。
- **进入世界**：0.9.2 候选与 0.8.11 都能在真实按键 Enter 后 8–9 次内进入世界（世界判别：窗口标题变为 `Americas | VODKA nn fps … draws/frame`，`frame_us` 从标题的 ≈16.7 ms 跳到 30–130 ms，`draws/frame` 从 8 升到 5300–7000，`local_used` 升到 ~6.2–6.7 GiB，`sessionwatch` 日志不再报 `no second of it in the world`）。没有出现“能进标题但进不了世界”的 0.9.2 缺陷。
- **退出**：全部通过 `WM_CLOSE` 关闭，2.2–2.3 s 退出，`returncode=0`；没有一次用强杀收尾，没有 `DEVICE_REMOVED` / `DEVICE_HUNG` / 0x887A0005 类失败；所有 17 轮都完成了 45+60 s 的计时。

### 5.2 输入自动化的真实情况（影响“进世界耗时”，不是游戏问题）

- 0.9.2 的 `mnk.rs`/`gameinput.rs` 读**物理键态**（`GetAsyncKeyState`）；仅用 `PostMessage(WM_KEYDOWN/WM_CHAR)` 不能把 0.9.2 从标题推进到世界（r1 首次尝试时卡在标题）。0.8.11 走 `PostMessage` 可以。
- 最终有效做法：先把游戏窗口变为**前台**（`GetForegroundWindow()==hwnd`；桌面被提权任务管理器占用时 `AttachThreadInput`/`SetForegroundWindow` 失败，改用 `SPI_SETFOREGROUNDLOCKTIMEOUT=0` 或“最小化再还原”，实测 0.6 s 内前台切到游戏），然后发送**真实 `keybd_event(Enter)`**。此后 8–9 次 Enter 即进入世界。
- 共享桌面会话的早期几轮（vodka r1/r2、baseline r1、sw-clear）因为前台反复被抢走而等待 2–5 分钟，这是环境因素而非启动回归；`--focus` 模式下后续轮次 `foreground_ok=true`。
- 另外发现 `harness.py` 的 `soak1` 轮曾因脚本自身参数名错误（`args.world_elapsed_us`）在进世界后立即抛异常退出——日志见 `baseline-0811-logs/soak1-harness.log`；所以 `soak1` 的数据由另一条采集链（`bench.csv` + `summary-world600.json`）提供，而不是 `timeline.json`。

### 5.3 长时间运行（唯一的一次，仅作观察，不作结论）

| 项 | 0.9.2 `soak1` | 0.8.11 `soak1` |
| :--- | :--- | :--- |
| 时长 / 帧数 | 1316.5 s（≈22 min）/ 50,816 帧 | 658.9 s（≈11 min）/ 21,164 帧 |
| 退出 | 脚本外部关闭，`exit=0`（`exit.txt`） | 无 rc 文件；结束时用桌面截图确认窗口仍在 |
| 600 s 窗口（699–1299 s） | 平均 17.3 fps / 57.8 ms，P95 116.7 ms，P99 124.3 ms，最大单帧 13.1 s（t=715 s），另有 0.54 s、0.61 s 各一次 | 未形成同口径 600 s 窗口；仅记录：整段最大单帧 12.7 s 出现在 t=242 s（标题/加载阶段） |
| 可用性 | **不可用：该段 V100 被 `python.exe scripts/r19a_train.py --variant ft`（pid 25772，CUDA）+ `strata.exe` 共用（nvidia-smi 74–78%）** | 未共用报告的尾段，但样本太短且脚本中途报错 |

因此：**10 分钟以上的干净长跑在 0.9.2 候选上尚未获得**（唯一一次 `soak1` 受污染）；稳定性结论只基于 17 轮短跑（每轮 45 s 预热 + 60 s 测量 + 关闭）。建议发布前补一次无其他 GPU 负载的 ≥30 min 连长跑。

## 6. 性能：0.9.2 候选 vs 0.8.11（交替三轮，各 60 s）

顺序：**V r1 (08:34) → B r1 (08:40) → V r2 (08:48) → B r2 (08:52) → V r3 (08:55) → B r3 (08:57)**，严格交替；每轮前 45 s 预热，同一存档 data 副本、同一场景（序章门廊外，角色可活动）、同一画质、1920×1080 窗口、FG 关。`LARP_CACHE_DIR` 各根独立，预热轮次即缓存预热。

| 指标（60 s 窗口） | 0.9.2 r1 | 0.9.2 r2 | 0.9.2 r3 | 0.9.2 均值 | 0.8.11 r1 | 0.8.11 r2 | 0.8.11 r3 | 0.8.11 均值 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 帧数 | 1320 | 1298 | 1287 | 1301.7 | 1350 | 1307 | 1318 | 1325.0 |
| 平均 FPS | 22.01 | 21.66 | 21.46 | **21.71** | 22.52 | 21.79 | 21.99 | **22.10** |
| 1% low FPS（最慢 1% 帧均值的倒数） | 19.79 | 15.95 | 18.74 | **18.16** | 18.14 | 18.84 | 10.48 | **15.82** |
| 平均帧时间 ms | 45.46 | 46.20 | 46.64 | **46.10** | 44.44 | 45.93 | 45.50 | **45.29** |
| P50 ms | 45.37 | 46.09 | 46.46 | 45.97 | 44.40 | 45.86 | 44.98 | 45.08 |
| P95 ms | 47.60 | 48.09 | 48.91 | **48.20** | 48.89 | 49.96 | 49.18 | **49.34** |
| P99 ms | 49.10 | 50.52 | 51.60 | **50.41** | 52.04 | 51.43 | 52.06 | **51.85** |
| 最大单帧 ms | 61.15 | 197.80 | 64.15 | — | 58.60 | 59.64 | 321.67 | — |
| >50 ms 帧占比 | 0.38% | 1.54% | 2.56% | 1.49% | 2.37% | 4.74% | 3.26% | 3.46% |
| >100 ms 帧占比 | 0.00% | 0.08% | 0.00% | 0.03% | 0.00% | 0.00% | 0.23% | 0.08% |
| 本地显存均值 / 最大（MiB） | 6401 / 6422 | 6491 / 6512 | 6358 / 6365 | **6417 / 6433** | 6103 / 6124 | 6416 / 6437 | 6404 / 6430 | **6308 / 6330** |
| 共享显存均值 / 最大（MiB） | 1349 / 1358 | 1258 / 1268 | 1249 / 1252 | **1285 / 1293** | 1102 / 1109 | 1215 / 1224 | 1225 / 1234 | **1181 / 1222** |
| nvidia-smi 利用率均值（窗口内，min–max） | 96.4% (94–98) | 93.5% (37–98)※ | 96.8% (91–98) | 95.6% | 96.2% (93–98) | 95.1% (93–96) | 94.4% (93–97) | 95.2% |
| GPU 自报每帧活跃/忙碌（日志均值） | 93.0% | 93.6% | 94.5% | 93.7% | ~93–94%† | — | — | — |
| 帧循环前 CPU 休眠（pacer）均值 ms | 32.72 | 32.73 | 32.42 | 32.6 | 30.19 | 31.77 | 30.48 | 30.8 |

**GPU 等待结论**：两边在测量窗口内 GPU 自报 93–94% 活跃/忙碌、nvidia-smi 93–98% 利用率；CPU 端 pacer 每帧睡 ~30–33 ms，说明是 **GPU 受限 + pacer 节流**，GPU 空闲等待几乎不存在。

※ 0.9.2 r2 窗口内有一条 nvidia-smi 采样读到 37%（其余 94–98%）；同窗口 `bench.csv` 只出现 1 帧 197.8 ms 的长帧（见 `runs/r2/bench.csv`），与采样毛刺一致，帧时间分布未见 3 s 级别的塌陷。记录在案，不剔除。
† 0.8.11 的 Reflex 行措辞为 `the GPU NN% busy by the driver's reports`（Vodka 0.9.2 为 `mean driver GPU active/frame time NN%`），两套的窗口内读数均落在 93–94%；`analyze.py` 只解析了 0.9.2 的措辞，0.8.11 由同窗口原始日志人工核对（`baseline-0811-runs/r1/err.txt` 08:46:59–08:47:29 各行）。

**口径说明（GPU 等待）**：`LARP_BENCH_CSV` 里的 `submission_prepare_us / submission_pre_prepare_us / submission_wait_us / present_call_us / framegen_call_us / thin_wait_us / reflex_wait_us / pacer_wait_us / heapfeed_us / pso_wait_us` 在本轮**全部 24 份 `bench.csv`（vodka-dev 19 份 + baseline-0811 5 份）的每一行中均为空字符串**（列存在、无数据），因此逐提交 GPU 等待不可用；上表改用（a）驱动自报每帧 GPU active/busy、（b）nvidia-smi 采样、（c）CPU pacer 休眠三项旁证。`bench.csv` 的其他计数列（`local_used_bytes`、`shared_used_bytes`、`*_draws_total`、`native/generated_present_ok_total` 等）完整可用，VRAM 由 `local_used_bytes` 取得。

**读法**：0.9.2 与 0.8.11 的平均 FPS 差 -1.8%（22.10 → 21.71），低于轮间自然波动（0.9.2 自身 21.46–22.01，0.8.11 自身 21.79–22.52）；P95 反而 0.9.2 低 1.1 ms、P99 低 1.4 ms（在一个 60 s 窗口、单场景下的噪声内）；1% low 0.9.2 更稳（0.8.11 r3 有 321.7 ms 尖峰）；代价是本地显存 +~109 MiB、共享显存 +~105 MiB。**结论：性能持平，无回退，也无收益。**

## 7. 新增实验开关：默认关闭 + 逐个单变量测试

### 7.1 默认状态核对

- 默认基线运行（r1/r2/r3）的日志 `larp_gpu::mesh_emu: mesh emulation runtime buffers ready` 行：`arenas=4 arena_mb=112 output_mb=32 compact_kb=64 ring=64 pool_mb=460 adaptive_wide=true max_group_cap=4096 batch=true batch_limit=64 compact=false root_delta=false fast=false wide_fast=false out_va_range=0x398600000..0x3b6600000`。即 **所有 opt-in 实验开关默认关闭**；`adaptive_wide/batch/wide_fast` 为既有默认行为（ON），不在“新增 opt-in 开关”清单内。
- 每个开关单独运行（一次只设一个环境变量，不与其他开关混合），其余环境与 §2 完全相同。14 个开关 run 的 runtime 行中只有目标字段发生变化（或按设计无变化，见逐项说明），运行日志均保存在 `runs/sw-*/err.txt`。

### 7.2 单变量结果表（对照 = 0.9.2 默认均值 21.71 fps / 46.10 ms）

| tag | 环境变量 | runtime 行证据 | 平均 FPS（Δ） | 1% low | 平均/ P95 / P99 ms | 最大 ms | 本地显存 MiB | 共享 MiB | nvidia 利用率 | hitch 行 / dropped | 判定 |
| :--- | :--- | :--- | ---: | ---: | :--- | ---: | ---: | ---: | ---: | :--- | :--- |
| sw-split4 | `LARP_MESH_INDIRECT_SPLIT=4` | 无字段变化（仅 split） | **13.12（-39.6%）** | 12.21 | 76.32 / 78.06 / 78.95 | 99.5 | 6502 | 1416 | 96.0% | 785 / 5496 | **显著回退，不采用** |
| sw-split2 | `LARP_MESH_INDIRECT_SPLIT=2` | 同上 | **16.32（-24.8%）** | 12.84 | 61.36 / 64.51 / 65.99 | 126.5 | 6470 | 1294 | 95.3% | 24 / 6840 | **显著回退，不采用** |
| sw-half | `LARP_MESH_HALF_CHUNKS=1` | 无字段变化 | 21.79（+0.4%） | 19.82 | 45.93 / 47.90 / 49.12 | 56.6 | 6401 | 1232 | 97.2% | 0 / 9158 | 无变化 |
| sw-wide1 | `LARP_MESH_WIDE=1` | 无字段变化 | 21.68（-0.1%） | 19.72 | 46.15 / 48.39 / 49.77 | 52.5 | 6326 | 1249 | 97.1% | 0 / 9094 | 无变化（默认 split 下不满足生效前提，见下） |
| sw-wide2 | `LARP_MESH_WIDE=2` | 无字段变化 | 22.10（+1.8%） | 20.29 | 45.29 / 47.10 / 48.43 | 51.9 | 6513 | 1152 | 97.1% | 0 / 9262 | 噪声内（同上，未生效） |
| sw-scoped | `LARP_MESH_SCOPED_BARRIERS=1` | 计数生效：窗口内 `mesh_scoped_barriers_total` 增量 295,322（末值 526,239） | 21.85（+0.6%） | 19.56 | 45.80 / 47.66 / 49.93 | 54.8 | 6127 | 1095 | 96.3% | 0 / 9164 | 生效且零成本，无收益 |
| sw-rootdelta | `LARP_MESH_ROOT_DELTA=1` | `root_delta=true` | 21.56（-0.7%） | 19.37 | 46.43 / 48.59 / 50.26 | 53.9 | 6546 | 1244 | 96.9% | 0 / 9038 | 无收益 |
| sw-fast | `LARP_MESH_FAST=1` | `fast=true compact_kb=2048 pool_mb=584` | 22.36（+3.0%） | 20.61 | 44.76 / 46.59 / 48.13 | 49.6 | 6549 | 1233 | 96.3% | 0 / 9374 | 唯一略正向（+3.0%，波动最小），但仍未超过 0.8.11 的 22.10 均值；**不构成确认收益**，可候选复测 |
| sw-compact | `LARP_MESH_EMU_COMPACT=1` | `compact=true compact_kb=2048 pool_mb=584` | 20.62（-5.0%） | 18.96 | 48.55 / 50.48 / 52.12 | 53.6 | 6599 | 1277 | 96.2% | 0 / 8646 | 回退，不采用 |
| sw-indexed1 | `LARP_MESH_EMU_INDEXED=1` | `compact_kb=2048 pool_mb=584`（INDEXED 不改变该行） | 20.88（-3.8%） | 19.20 | 47.92 / 49.73 / 51.14 | 54.7 | 6590 | 1401 | 96.1% | 0 / 8758 | 回退，不采用 |
| sw-indexed2 | `LARP_MESH_EMU_INDEXED=2` | 同 indexed1 | 20.87（-3.9%） | 19.29 | 47.97 / 49.68 / 51.36 | 52.6 | 6575 | 1264 | 95.6% | 0 / 8751 | 回退，不采用 |
| sw-clear | `LARP_MESH_EMU_CLEAR=1` | 无字段变化（仅 =1 时生效） | **19.45（-10.4%）** | 17.17 | 51.45 / 55.06 / 57.13 | 59.6 | 6512 | 1261 | 97.3% | 0 / 8156 | **回退，不采用** |
| sw-skipdraw | `LARP_MESH_EMU_SKIP_DRAW=1` | 无字段变化（跳过绘制） | 23.03（+6.1%）※ | **10.89** | 43.46 / 45.09 / 47.74 | 189.9 | 6455 | 1233 | 96.9% | **6** / 9654 | **不采用**：平均值高只是跳过绘制（画面不完整），1% low 10.89、6 条 hitch 日志、最大 190 ms |
| sw-emu | `LARP_MESH_EMULATION=1` | 无字段变化（V100 默认即走模拟路径） | 21.73（+0.1%） | 19.57 | 46.04 / 48.07 / 49.95 | 57.1 | 6324 | 1234 | 97.2% | 0 / 9115 | 无变化 |

逐项细则：
- **`LARP_MESH_INDIRECT_SPLIT=4/2`**：不仅慢，还带来大量 `hitch` 级日志（split4 785 条/60 s，等于每帧都触发），说明分片数增加直接放大间接绘制路径开销；V100 上不可用。
- **`LARP_MESH_WIDE=1/2`**：代码前置条件要求 `indirect_chunk_limit()==4 && !half_chunks()`（即需 split=4 且未开 HALF_CHUNKS；默认 split=1 时 WIDE 不生效）。因此 wide1/wide2 的 runtime 行与默认逐字段相同，差值 +1.8%/-0.1% 为噪声。由于 split=4 本身 -39.6%，按“不混合变量”原则**没有**再测 split4+WIDE 组合；即便组合能挽回 WIDE 的价格，也只会落在 split4 的回退里，不值得推进。
- **`LARP_MESH_SCOPED_BARRIERS=1`**：唯一能看到明确计数变化（窗口内 295,322 次 scoped barrier，pipeline 未拒绝）且无任何帧时间代价的开关；功能上正确、性能中性，可作为诊断开关保留，默认继续关闭。
- **`LARP_MESH_FAST=1`**：V100 默认 `fast=false`（非 AMD / 非 wave64 路径不启用）；强制 `fast=true` 后 22.36 fps / 1% low 20.61 / 最大 49.6 ms，是 14 个里唯一同时“数值正向 + 帧时间低波动”的；但 +3.0% 与 0.8.11 的 22.10 均值基本同档，且单轮 60 s 样本不足以证明；且它同时把 `compact_kb=2048 pool_mb=584` 拉高（显存 6549 MiB）。**保持默认关闭**，如要继续评估需要多轮重复 + 更广场景。
- **`EMU_COMPACT/INDEXED/CLEAR`** 三个共用/相关模拟开关都回退，且 `compact`/`indexed` 并没有省显存（反而 6575–6599 MiB），与设计预期相悖，记录在案。
- **`LARP_MESH_EMU_SKIP_DRAW=1`** 的“+6.1%”是假象：61 s 里 dropped draw 计数 9654、6 条 hitch，画面缺件；直接判不可用。

### 7.3 开关结论

在 V100 上，**14 个 opt-in 开关没有一个值得默认打开**；`MESH_FAST=1` 与 `SCOPED_BARRIERS=1` 是仅有的两个“安全/中性”选项（前者可选做后续复测，后者纯诊断）。`INDIRECT_SPLIT`、`EMU_CLEAR`、`EMU_COMPACT/INDEXED` 与 `SKIP_DRAW` 应保持默认关闭并避免玩家开启。

## 8. 画质检查（对照 0.8.11，截图见 `evidence/`）

### 8.1 方法与覆盖范围

- 工具：Vodka 内置帧捕获 `LARP_CAPTURE=<folder>`（`crates/larp-gpu/src/capture.rs`），默认半尺寸 960×540 PNG、每触发连拍 8 帧；配合 `capwatch` 在每个根上按同一脚本节拍触发：**基准 → 按住 Up 0.25 s 后 → 按住 W 1.5 s 后**，另存桌面截屏 jpg。抓帧是独立运行（`runs/cap`），不混入计时轮。
- 0.9.2 非空帧：**80 帧 / 10 组连拍（frame 1464–2360）**；0.8.11 非空帧：**88 帧 / 11 组连拍（frame 3999–5003）**。空帧（纯换缓冲/加载的 1.5 KB PNG）已剔除。
- 两套捕获的分辨率、缩放（半尺寸）、保存时刻的节拍一致；两边同看序章门廊外景（长椅 → 站起 → 走动 → 走近门）。

### 8.2 逐项检查结果

| 检查项 | 结果 | 依据 |
| :--- | :--- | :--- |
| **闪烁** | 未观察到。0.9.2 每组 8 帧连拍内平均亮度极差 ≤0.47/255（如 76.86–77.00、91.69–92.16），逐帧差与角色动作一致、无周期性跳变。 | `analysis` 脚本对 20 组连拍逐帧统计；0.8.11 多数连拍同样平稳（一组因动作 98.49–101.46，属运动不是闪烁） |
| **室内外光照** | 一致。同一座机（0.9.2 frame-1554 vs 0.8.11 frame-4098，以及 1471/4006、1643/4183、1733/4275、1822/4367）平均亮度差 ≤1.5/255、RGB 三通道均值差 ≤1.7/255、逐像素相关 **0.977–0.979**、MAD 3.4–4.5。阳光/廊下阴影方向、天空、车身漆面、地面明暗关系一致；无过曝或死黑。 | `pair-…jpg`、`sheet-vodka-cap.jpg`、`sheet-baseline-0811-cap.jpg`、各 `analysis` 数值 |
| **黑色道路** | 未观察到（序章只有门廊与街边沥青/人行道）。暗像素（亮度<12）占比 0.9.2 0.07–4.87%（均值 1.84%），0.8.11 0.02–4.85%（均值 1.23%）；静态匹配机位上两边同为 0.08–0.10%，沥青/人行道纹理、阴影与标线在两边都正常存在，没有整块发黑或纹理丢失区域。 | 全帧暗像素统计（80 vs 88 帧）；截图证据 |
| **水面 / 反射** | **本次未验证**。自动化会话进入的序章范围没有水面/镜面反射场景；也未到达可下水的区域。 | 见 §8.3 口径 |
| **手机 UI** | **本次未验证**。序章内未出现手机/地图/暂停菜单；自动化只驱动“移动/Enter/关闭窗口”，没有触发 UI 的按键序列。 | 同上 |
| **室内场景** | **未验证**（只拍到门廊外与门口，角色未进入室内）。 | 同上 |
| **帧构成/其它** | 0.9.2 捕获到的帧渲染完整：角色、NPC/车辆、电线杆、远景山坡、栅栏、远景云层及 `Sorry we're CLOSED` 招牌均正常显示；未见明显几何缺失、错位、负片或条纹。 | 全 80 帧目视 + 接触表 |

### 8.3 口径与限制（必须如实看待）

- 画质结论只覆盖 **序章门廊/街边外景的白天光照 + 角色移动中的动态展示**；**室内、水面/反射、手机 UI 没有本次证据**，不能写“全部通过”。发布前必须由人工用既有存档进入室内/水域/手机菜单补拍对照。
- 两组后期连拍（如 0.9.2 frame-2353 vs 0.8.11 frame-4996）机位不同（0.9.2 更近、角色姿态不同），所以均值亮度差 13/255 是**机位差异**不是渲染差异，报告不拿它们做像素质控；机位匹配的 5 组静态帧才是等价性依据。
- 抓帧不是全分辨率（960×540 半尺寸）、非 HDR 量化，对细小亮斑/1 像素级锯齿不敏感。

## 9. 共享主机污染声明

- 早前一轮 `vodka-dev soak1` 的后段，V100 被 `python.exe scripts/r19a_train.py --variant ft`（pid 25772，CPU+CUDA）与 `strata.exe`（pid 2056）占用，nvidia-smi 74–78% / 170–240 W；`runs/soak1` 的数据因此**受污染**，只列不用于任何比较结论。
- 08:31 UTC 复查后（`nvidia-smi`: 0% / 2594 MiB / 25 W / 38 °C，compute apps 只剩 Epic/EOS/Steam/Strata，训练进程不在列表），**本轮 r1–r3、14 个开关、cap 全部在干净窗口内采集**：窗口内利用率 93–98%，每轮 `gpu-procs.txt` 均无训练进程，`gpu_window` 统计见 `collect.json`。
- 除 `soak1` 外，未发现任何其他轮次的 GPU 共用迹象。
- 我在自动化测试期间还观察到 `nvidia-smi` 在 Git Bash 直连时偶发无输出（PowerShell 调用正常），与本报告数据无关；记录以免他人复现时困惑。

## 10. 复现

1. 按 `docs/DEVELOPING_VODKA_092.md` 用 `tools/prepare-vodka092.py --vodka ../base --out ../candidate --ledger ../candidate092.json` 还原候选，`scripts/build-release.ps1 -SkipInstaller -CpuBaseline x86-64 -DeveloperSourceKeysOnly` 构建，并核对 `fingerprints.json` 的 sha256。
2. 工具在提交目录之外（工作副本 `test-1225/tools/`）：`harness.py`（启动/环境/计时/窗口关闭、`--focus`）、`batch.py`（按 `plan_switches.json` 逐个开关）、`analyze.py`（`bench.csv`→指标）、`collect.py`（汇总）、`capture.py`/`capwatch.py`（抓帧）。
3. 单轮示例：`python harness.py --root vodka-dev --tag r1 --warmup 45 --measure 60 --start-timeout 600 --focus`；单开关示例：`python batch.py --root vodka-dev --plan plan_switches.json --warmup 45 --measure 60 --focus`。
4. 图表/表格重建：`python collect.py`（读 `runs/*`）→ `collect.json` → `table.py`。

## 11. 发布状态与建议

- 0.9.2 候选 **不要发布**：先修 4 个 launcher `profiles` 单测失败；补一次不受 GPU 共用的 ≥30 min 长稳；补室内/水面反射/手机 UI 的画质对照。
- `MESH_FAST=1` 是唯一值得继续复测的开关（多轮、多场景），其余 opt-in 开关保持关闭。
- 当前用户可用的稳定版本保持 **Legacy 0.8.11**；0.9.2 在 V100 上性能与 0.8.11 持平，没有升级收益，只有候选验证价值。
- 本报告及日志/截图不含任何游戏资产、存档内容或用户数据；未创建安装包、未打 tag、未推送 `vodka-patch`。
