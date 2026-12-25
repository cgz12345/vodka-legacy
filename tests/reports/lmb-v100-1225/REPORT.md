# LMB 开发候选 × Tesla V100 — 构建 / 测试 / 运行层硬件门槛报告

- 日期：2026-12-25（UTC 09:35–09:39 运行尝试；构建/测试 05:41–06:04 UTC）
- 性质：源码本地验证记录；**不是发布**。LMB 候选未发布。
- 被测对象：`lmb-dev` 分支上的 LMB 开发候选（`lmb-candidate.json` 自述 `candidate: true`, `production_ready: false`）。
- 本目录：`REPORT.md`、`logs/`（01–12 构建/测试日志 + `lmb1-run.log`）、`lmb1/`（`err.txt` 原始带 ANSI、`err-clean.txt` 去 ANSI、`out.txt`、`timeline.json`）、`fingerprints.json`、`lmb-candidate.json`。

## 0. 结论摘要（先看这里）

| 维度 | 结论 |
| :--- | :--- |
| **源码/构建** | **通过**。从 pinned upstream `v0.8.1`（`82a3657a…`）合成候选 source tree `171c6f7c…`；`cargo check`、`cargo build --locked --release -p larp`、`larp-launcher` release 构建均 rc=0（Rust 1.98.1 pinned 工具链）。 |
| **单元测试** | **2 个 GPU 硬件数值用例失败**（`larp-shader` 库 802 passed / 2 failed / 9 ignored，rc=101，`LMB_REQUIRE_DXIL_VALIDATOR=1`）：`0x3c40c0c2` vs 期望 `0x3c40c0c1` 的 8-bit normalized 加载舍入差；`perm_b32` 常量/动态选择器硬件结果 `0x04050607` vs 期望 `0x04050801`（十进制 83051012 vs 83051137）。其余：`gpu-nomesh` 11 passed、`clean-miss` 3 passed、`legacy-adapter` 13 passed、`legacy-queue` 1 passed、`larp-hle` 863 passed / 0 failed / 7 ignored、launcher check rc=0、launcher settings 11 passed。 |
| **运行（V100）** | **未进入世界**。能够启动并稳定停留在标题画面（约 30 fps / 33.3 ms/frame、8 draws/frame，本地显存约 872 MiB / 共享 412 MiB），但**运行层硬件门槛在 V100 上直接拒绝管线**：`host device: mesh shaders supported=false` → `host pipeline: none for this pipeline, the host GPU has no mesh shaders (or no shader model 6.6)`，随后 **707 条** `host pipeline: refused error=参数错误 (0x80070057)`，前台 + 4 次真实 Enter 后仍在标题；`WM_CLOSE` 关闭，`rc=1`，无 `bench.csv`。**没有用 `LMB_NOMESH_*` 实验开关绕过检查，也没有伪造“进入世界”。** |
| **稳定性/性能/画质** | **不适用**（未进入世界，无世界帧数据）。 |
| **发布** | **不要发布**。V100 不满足 LMB 的运行层硬件前提（D3D12 Mesh Shader tier 缺失 / 无 SM 6.6），2 个 GPU 单测失败也需处理；LMB 候选仍处于“编译可通过、硬件未解锁”的状态。 |

## 1. 身份与版本

| 项 | 值 |
| :--- | :--- |
| 仓库 / 分支 / HEAD | `cgz12345/vodka-legacy` · `lmb-dev` · `b9639cddc2a8e14b0a239586ccb0c63c9bd77099` |
| 上游引脚（LMB 基线 = 上游 `v0.8.1`） | commit `82a3657af3d76bd4daaa305663344a59ff32d8b5` · tree `52cc80ae81eef6891def36861bb824ea835d0864` |
| 候选 source tree | `171c6f7cf208ede1c450cee84b67e15f36de6742` |
| 候选 ledger | `lmb-candidate.json`（`candidate: true`, `production_ready: false`；准备命令 `python tools/prepare-lmb081.py --out ../lmb-candidate`） |
| 候选提交 SHA | `fc76edc4305d913d65cd0d36356d6903ca537801` |
| `play/larp.exe` | 44,525,056 B · sha256 `565879e436a42bf23a16f589cd363f8fe438b877e6ae03ccb02a2db994eec4df` |
| 构建链 | Rust `1.98.1-x86_64-pc-windows-msvc`（pinned）；`cargo build --locked --release -p larp`；`launcher/` 的 `larp-launcher` |
| 硬件 | Tesla V100-SXM2-16GB（`vram_mb=16144`），驱动 582.78；**D3D12 Mesh Shader tier 不支持，最高 shader model 6.5** |

**隔离**：`lmb-dev/` 使用独立 `play/`、`cache/`、`target-cache/`、`runs/`，没有拷贝 Vodka 的 EXE、启动器或 shader 缓存。运行时 `lmb-dev/play/` 只有 `larp.exe`（无 xess/fsr/dittosr，`out.txt` 记 `dlss: neither DLSS, FSR nor DittoSR is there`；未拷 SDL3.dll 到该目录）。工作区里的 `lmb-dev/repo/lmb-upstream/`（约 70 MB 的未跟踪上游源码树）**没有提交**。

## 2. 环境与启动参数

- 环境记录见 `logs/01-env.txt`：cargo/rustc 1.98.1、node v22.23.4、pnpm 10.34.10、Tesla V100-SXM2-16GB / 582.78 / 16384 MiB、`lmb-dev` HEAD `b9639cd…`。
- 启动（`lmb1/timeline.json`）：pid 38060，09:35:38Z 启动；
  `argv = larp.exe run D:\GTA6.CYBERLEEK\GTA6.Xbox.v1.0.2.1-CYBERLEEK\game_scarlett_master.exe --execute --console series-s --card-budget 14848`
- 环境：清空继承的 `LMB_*`/`LARP_*`，**未设置任何 `LMB_NOMESH_*` 实验开关**；`LARP_FRAME_GENERATION=off`、`LARP_DISPLAY_MODE=windowed`、`LARP_LANGUAGE=zh-CN`、`LARP_PROMPTS=auto`、`LARP_HOME=runs/lmb1`、`LARP_DATA_DIR=runs/lmb1/data`（从 `shared/data-master` 新拷）、`LARP_CACHE_DIR=lmb-dev/cache`，`analysis/out.txt` 回显 `seeded by the environment: language=zh-CN (LARP_LANGUAGE), frame_generation=off (LARP_FRAME_GENERATION)`。
- `out.txt`：`settings … resolution=1920x1080, frame_rate=60, upscaler=xess, upscaler_mode=balanced, … frame_generation=2x (ini 原值，环境覆盖为 off)`；`resolution the title's output size this run: 1920x1080`。`title 7952987A`、`console Xbox Series S`、`bound game_scarlett_master.exe: 98 hle, 417 host, 72 title, 0 missing`。

## 3. 构建与测试结果（全部来自 `logs/`）

| # | 步骤 | 结果 |
| :--- | :--- | :--- |
| 02 | workspace `cargo check` | rc=0 |
| 03 | GPU diagnostics `cargo check` | rc=0 |
| 04 | `LMB_REQUIRE_DXIL_VALIDATOR=1 cargo test -p larp-shader --lib` | **802 passed / 2 failed / 9 ignored，rc=101** |
| 05 | `gpu-nomesh` 测试集 | 11 passed / 0 failed |
| 06 | `clean-miss` 测试集 | 3 passed / 0 failed |
| 07 | `legacy-adapter` 测试集 | 13 passed / 0 failed |
| 08 | `legacy-queue` 测试集 | 1 passed / 0 failed |
| 09 | `larp-hle` 测试 | 863 passed / 0 failed / 7 ignored |
| 10 | launcher `cargo check` | rc=0 |
| 11 | launcher settings 测试 | 11 passed |
| 12 | release 构建（larp、larp-launcher） | 两者 rc=0 |

### 3.1 两个失败用例（未修复，如实记录）

| 用例 | 位置 | 现象 |
| :--- | :--- | :--- |
| `emit::buffer_tests::gpu::normalized_buffer_formats_load_correctly_rounded_quotients` | `crates/larp-shader/.../buffer_tests.rs:1565` | 硬件 8-bit unsigned normalized `0x3` 加载为 `0x3c40c0c2`，期望 `0x3c40c0c1`（left 1010876610 vs right 1010876609） |
| `emit::lower::perm::tests::gpu::perm_b32_constant_and_dynamic_selectors_match_rdna2` | `crates/larp-shader/.../perm.rs:752` | 硬件字面量 `0x04050607`，期望 RDNA2 选择器结果 `0x04050801`（left 83051012 vs right 83051137） |

判断：两条都是 V100 硬件数值/舍入行为与 RDNA2 参考预期不一致的 GPU 侧用例；不影响本次 release 构建通过，但属于候选尚不能放行的测试红灯；需要维护者决定是修实现还是明确 V100 不在这两条用例的适用硬件范围内（**未擅自改测试期望值**）。

## 4. 运行层：V100 上的真实阻塞点（未绕过）

### 4.1 日志证据（`lmb1/err-clean.txt`，去 ANSI 后可读版；原始为 `err.txt`；行数 1451）

按时间顺序（09:35:38Z 启动）：

1. `WARN larp::nvprofile: NVIDIA shader heap (DRS 0x001ABC0F) for larp.exe: not set, the driver default 512 MiB; …`
   `!!! REQUIRED NVIDIA SETUP MISSING -- BUILD WILL NOT WORK PROPERLY WITHOUT THIS !!!`
   建议管理员执行 `.\larp.exe nv-profile --mb 2048 --heap-only`；随后 `WARN … shader heap is below 2048 MiB; skipping interactive prompt due to bypass condition reason=BenchEnv`。**未执行、未改注册表。**
2. `advisor WARNING: NVIDIA driver 582.78 … is below 621.01`（可防止崩溃/着色器失败的推荐版本）
3. `09:35:41.091Z INFO larp_gpu::host: host device: selected high-performance adapter adapter=NVIDIA Tesla V100-SXM2-16GB (RainCandy Technology) vendor=0x10de vram_mb=16144`
4. `09:35:41.093Z INFO larp_gpu::shader_replace: host device: shader model 6.10 (triangle corners from the structure) supported=false replacements_at_6_10=0`
5. **`09:35:41.951Z INFO larp_gpu::host: host device: mesh shaders supported=false`**
6. **`09:35:45.454Z WARN larp_gpu::pipeline::host: host pipeline: none for this pipeline, the host GPU has no mesh shaders (or no shader model 6.6) shaders=[mesh f5267481806849cf, pixel 61d47169dce53a3b]`**
7. `09:35:45.458Z WARN larp_gpu::pipeline::host: host pipeline: refused error=参数错误。 (0x80070057) shaders=[vertex 5e124ccacb2c4d64, pixel 59b32256ab61be31]` —— **此类 `host pipeline: refused … 0x80070057` 共 707 条**（多组 vertex+pixel 哈希）；`host device: rpcrt4.dll outside the host policy` 被拒、`SetBackgroundProcessingMode(DISABLE_BACKGROUND_WORK) refused (0x887A002D)` 各 1 条。

即：**运行层在创建管线时即判定 V100 不具备 mesh shader / SM 6.6 能力并拒绝（`refuse(...)`），游戏停留在标题、无法进入世界。** 这与硬件事实一致，属于设计内的硬件门槛，不是偶发失败，也不应通过改环境变量强推。

### 4.2 代码位置（定位）

| 位置 | 内容 |
| :--- | :--- |
| `crates/larp-gpu/src/host.rs:11091` | `Host::mesh_shaders()`：检查 `D3D12_OPTIONS7.MeshShaderTier != NOT_SUPPORTED` 且 `HighestShaderModel >= SM 6_6`；V100 返回 false（对应日志 `host device: mesh shaders supported=false`） |
| `crates/larp-gpu/src/pipeline/host.rs:1815` | `if mesh.is_some() && !host()?.mesh_shaders() { return refuse("the host GPU has no mesh shaders (or no shader model 6.6)", shaders) }`（对应 `host pipeline: none …`） |
| 同文件 1900 / 1978 / 2453 | 其它同源 mesh-shader 前置检查（同类拒绝路径） |
| 源码中存在的 opt-in 实验开关 | `LMB_NOMESH_DIRECT_EXPERIMENT=1`、`LMB_NOMESH_MULTI_EXPERIMENT=1`（需同时开 DIRECT）、`LMB_NOMESH_BARY_EXPERIMENT=1`（需 DIRECT 且 pixel）。**本次一个都没有设置**，没有绕过门槛。 |

### 4.3 本次运行过程

- 09:35:38Z 启动（pid 38060），标题画面正常出现（窗口 `0x680fcc`）；`out.txt` 显示标题设置已应用（1920×1080、frame_rate 60、FG off），`err.txt` 中 Reflex 行 `present_frames=0`，窗口 30 fps/33.3 ms/frame、8 draws/frame，本地显存约 872 MiB、共享约 412 MiB。
- 标题期对其执行了前台激活（`focus_game(0x680fcc)` 返回成功）并发送 **4 次真实 Enter**（09:36:38Z 附近）。09:36:39Z 之后 `err.txt` 仍全部为 `host pipeline: refused (0x80070057)`，**始终没有进入世界**（无世界帧、无 `bench.csv`）。
- `run_lmb.py --timeout 150` 到点后对窗口 `0x680fcc` 发 `WM_CLOSE`，进程退出、`rc=1`，总耗时 **181.0 s**（`lmb1-run.log`、`lmb1/timeline.json`）。

### 4.4 其他部署层面的偏差（不是进不了世界的主因）

- `lmb-dev/play/` 缺少 upscaler 文件：`out.txt` 记 `dlss: DLSS not there: NGX init refused (0xbad00001 FeatureNotSupported); FSR not there: LARP_FSR_PATH unset; DittoSR not there: no dittosr\…; XeSS not there: no libxess.dll…`；`not used: neither DLSS, FSR nor DittoSR is there`。这与“进不了世界”无关（标题仍正常渲染），但发布测试部署前应补齐。
- `host DLL: outside the host policy, refused dll="rpcrt4.dll"`、`SetBackgroundProcessingMode(DISABLE_BACKGROUND_WORK) refused (0x887A002D)`、driver 582.78 < 621.01、NVIDIA shader heap 为默认 512 MiB（未执行 `nv-profile --mb 2048`）。后两项是主机/NVIDIA 配置层面，**未改动系统**，如实记录。

## 5. 稳定性 / 性能 / 画质

- **稳定性**：仅观测到“可启动并稳定停在标题 ≥150 s”；由于被运行层门槛拒绝、未进入世界，任何世界内稳定性结论都不成立。
- **性能**：无世界内数据（无 `bench.csv`），不做任何 FPS/帧时间/显存对比。
- **画质**：无世界内截图，不做画质对比。
- **发布**：LMB 候选**不要发布**；`lmb-dev` 仍是实验分支（AGENTS.md：`lmb-dev` 为单独授权的实验分支，不属于 Vodka 开发目标）。

## 6. 下一步（给维护者的明确选项，均未擅自执行）

1. 若目标硬件仍是 V100：需要维护者明确决定是否支持“无 mesh shader 的 LMB 运行路径”（源码里的 `LMB_NOMESH_*` opt-in 开关即为此方向，但需单独评估、单变量验证，且本次按要求不绕过门槛）。
2. 若 LMB 以 SM 6.6 + mesh shader 硬件为前提：在真机（如 RTX 20 系及以上 / RDNA 2+ 且驱动达标）上重跑本报告 §4 的运行流程，并在该环境上验证画质与性能。
3. 先处理 §3.1 的两个 GPU 单测红灯；修正 `host pipeline: refused 0x80070057`（707 条）是否属于门槛连带拒绝对所有管线（包括无 mesh 的 vertex+pixel）的影响面，以免在支持硬件上也出现大面积拒绝。
4. 测试部署补齐 `play/` 的 xess/fsr/dittosr 与 SDL3.dll，并按需执行 `nv-profile --mb 2048 --heap-only` 与升级驱动。
