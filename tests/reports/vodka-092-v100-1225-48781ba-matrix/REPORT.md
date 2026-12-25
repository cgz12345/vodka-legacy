# vodka-dev@48781ba on Tesla V100 — A/B/C/D/E matrix (+F reflection confidence), build and regression report

日期：2026-12-25 至 2026-12-26（本地时间，UTC+8）
主机：本地 Windows 测试机，Tesla V100-SXM2-16GB（驱动 582.78，DXR tier 1.0，不支持 mesh shader / DXR 1.1）
状态：**仅提交测试报告，未做任何发布 / release / 安装包发布。**

画质优劣不在本报告中下结论：所有性能数字、日志回执、同镜头截图只作为主人实玩判断的素材（见 §7）。

---

## 1. 被测包、构建与回归

### 1.1 被测提交与源码树

| 项目 | 值 |
|---|---|
| 拉取分支 | `cgz12345/vodka-legacy` `vodka-dev` |
| 被测提交（固定） | `48781ba0291b5df13038c95b5fe5bb5511f4238e`（"Verify native TLAS CPU inputs before builder and at submission"；拉取快照时 `origin/vodka-dev` 的 head） |
| 重建工作流 | `.github/workflows/vodka-092-dev.yml` |
| 重建后源码 commit | `5bacd545fc9f19fe84fd05e839cb7153f9684a85` |
| 重建后源码树（实测） | **`2a0348b98be14bae03a85ac560e6e0e6fec7fd49`**（与要求的源码树一致，`prepare-48781ba.log` 末行） |
| post_patches | 110 个，`tools/vodka092_candidate/manifest.json`，`compact_experiment=True` |
| 重建源码树 CLI 输出 | `Candidate source 5bacd545fc9f19fe84fd05e839cb7153f9684a85, tree 2a0348b98be14bae03a85ac560e6e0e6fec7fd49` |

重建包（完整便携包，含同版本新启动器 / 342 个 shader / EXE，未混用旧版本或发布版本文件）：

| 产物 | BUILD-ID / 哈希 |
|---|---|
| `dist/vodka-win64.zip`（v0.9.2，342 shader files） | BUILD-ID `5bacd545fc9f-20261225165707`；31,848,992 B；sha256 `87c4a8fca10f70260265d6436abf7d1a249fe301ca634a827ef38da1d42f6741` |
| `vodka.exe` | 39,858,176 B；sha256 `8ca04e41b6511c47293c2c0078078704b4e78f1b3ef9c2ca58b15822b6fc4c97` |
| `vodka-launcher.exe` | 21,179,904 B；sha256 `55cb19062e6c744d27ea4da0f28a39982dafe15e39c8cafd6e14dd2ab5f61c97` |
| `vodka.pdb`（release 构建） | sha256 `60050dc21ecbe2d93473f472dc1f523f6ecc87061b54fbb2871ebb2540c04da7`；CodeView GUID `82944b56-16e3-4865-ad51-7f7803121b2b` age 1（`logs/build/vodka-symbols-48781ba.json`） |

对照基准（A 组）为官方发布包 **v0.9.2-a**：

| 项目 | 值 |
|---|---|
| release | `v0.9.2-a`；`vodka-win64.zip` sha256 `5a38f4dae3e701000c687716b3de4021cbfe59ef7f9f655bb1a3d7700d619213` |
| 包内 BUILD-ID | `65a06186a950-20261225110622` |
| 官方 `SOURCE-LEDGER.json` 源码树 | `be48b3d2fdb3f4bc73703fc9635e1c273f430572`（上游 commit `330ec304...`） |
| `vodka.exe` | 39,858,176 B；sha256 `d6f5f3dadb72b83b13fa7e206fb50b464778d4e1b8e0fd56737584a9aabda08c` |
| `vodka-launcher.exe` | sha256 `9b5874d0ae9753c0033990cc17e8623470121d89dbff611426ac2afb74050729` |

### 1.2 工作流步骤与结果（日志均在 `logs/build/`）

| 步骤 | 结果 | 日志 |
|---|---|---|
| prepare worktree + 110 个 post patch | 通过，tree `2a0348b...` | `prepare-48781ba.log`, `candidate48781ba.json` |
| coherence 测试 | OK（Ran 13 tests） | `pre-coherence.log` |
| package-guard 测试 | OK（Ran 3 tests） | `pre-package-guard.log` |
| symbols 测试 | OK（Ran 3 tests） | `pre-symbols.log` |
| fetch-ffx（FidelityFX SDK v2.4.0，13 files，commit `7539ae8b...`） | 通过；其自检（verified-cache / retry / integrity）通过 | `fetch-ffx.log`, `pre-fetch-ffx-test.log` |
| `cargo check` | 通过 | `pre-cargo-check.log` |
| release 打包测试 | 通过（"Release packaging checks passed."） | `pre-build-release-test.log` |
| shader-dependencies 测试 | 通过 | `pre-shader-dependencies-test.log` |
| **release 构建**（`-SkipInstaller -CpuBaseline x86-64 -DeveloperSourceKeysOnly`） | 通过，写出 `dist/vodka-win64.zip` 与 `SHA256SUMS.txt`（v0.9.2, build `5bacd545fc9f-20261225165707`, 342 shader files） | `build-48781ba.log` |
| distant-shadow contract 测试 | `1 passed; 0 failed`（3244 filtered out） | `ci-distant-shadow-contract.log` |
| diagnostics typecheck | `Finished dev profile`，通过 | `ci-typecheck-diagnostics.log` |
| 运行时回归 `core10`（larp-shader 等） | 通过：416 passed + 39 passed | `reg-core10.log` |
| 运行时回归 `gpu-batches` | 通过：3245 enumerated / 3154 passed / 91 ignored / **0 failed batches** | `reg-gpu-batches.log` |
| 运行时回归 `larp-bin` | 通过：304 + 8 + 3 + 1 passed | `reg-larp-bin.log` |
| 兼容性测试 `v072-compat` | 首次 rc=101（**磁盘写满 `os error 112`**，非测试失败）；清理 debug target 后重跑 **rc=0**（1 passed） | `reg-v072-compat.log`, `reg-v072-compat-retry.log` |
| 兼容性测试 `legacy-compat` | 同上：首次 rc=101（`os error 112`），清理后重跑 **rc=0**（1 passed） | `reg-legacy-compat.log`, `reg-legacy-compat-retry.log` |
| launcher：install / test / build / cargo-test | 全部 rc=0；`LAUNCHER-DONE`；`test rc=0`、`build rc=0`、`cargo-test rc=0` | `reg-launcher-*.log`, `reg-launcher-summary.txt` |
| package coherence（`--stage unpacked`） | `Verified matching launcher/runtime build 5bacd545fc9f-20261225165707 and 342 shader files` | `verify-coherence-48781ba.log` |
| `verify-vodka-symbols.py` | 通过（codeview_guid / exe sha / pdb sha 见 `vodka-symbols-48781ba.json`） | `verify-symbols-48781ba.log` |

**编译错误记录**：唯一的编译/测试错误是上面 `v072-compat` / `legacy-compat` 首次运行时的 rc=101，原因是 D 盘 100%（`os error 112`，debug target 17 GB），不是代码或测试失败；删除 `new-candidate/target/debug` 后两者重跑 rc=0。其余步骤无编译错误。

### 1.3 运行时与环境

- 运行时（`scripts/get-runtimes.ps1` 的固定版本，A 组与候选模板逐文件 SHA-256 校验一致）：D3D12 Agility 1.620.2、DLSS 310.9.16、Streamline 2.14.16、MFG 1.7.3、FSR 2.4.0（含 loader/upscaler/framegeneration）、XeSS SDK 3.0.2（`libxess.dll` / `libxess_fg.dll` / `libxell.dll`）、SDL3 3.4.20。
- 每组独立目录（`grp-*`）：独立 `play/`（从 `new-play-template` 复制）、独立 `cache/`（junction 到 `C:\v100-caches\<group>`，先由本组 w0 暖缓存）、独立 `runs/<tag>/data`（每次运行从 `shared/data-master` 拷贝的同一份存档副本）。
- `settings.ini` 每组一致（52 项）：`upscaler=xess, upscaler_mode=balanced, frame_generation=2x, frame_generator=xess, resolution=1920x1080, frame_rate=60, reflex=boost`；harness 基础 env 设 `LARP_FRAME_GENERATION=off`（E2 除外，显式改回 2x）。实际运行日志确认 `upscaler="XeSS" max_render=1120x624 max_upscale=1920x1080`，世界内走 XeSS balanced 1080p 输出。
- harness 基础 env（所有组相同）：`LARP_HOME=rund`、`LARP_DATA_DIR=rund/data`、`LARP_CACHE_DIR=<group>/cache`、`LARP_SHADER_REPLACE=play/shader-replace`、`LARP_XESS_PATH=play/xess`、`LARP_FSR_PATH=play/fsr`、`LARP_ADAPTER=V100`、`LARP_ALLOW_NO_RT=1`、`LARP_SKIP_SHADOW_MESH=0`、`LARP_PROMPTS=auto`、`LARP_DSP_REVERB=1`、`LARP_LANGUAGE=zh-CN`、`LARP_LAZY_PIPELINES=1`、`LARP_FRAME_GENERATION=off`、`LARP_DISPLAY_MODE=windowed`、`LARP_LOG=info`。argv：`vodka.exe run --execute --console series-s --card-budget 14848 <game exe>`。
- V100 侧日志确认（A/B/C/F/E3 各轮）：`automatic GPU compatibility profile mesh=Some(false) barycentrics=Some(false) mesh_emulation=true`、`host device: mesh shaders supported=false`、`LARP_RT=off: ray tracing is off...`、`host ray tracing: the device's ray-tracing tier tier=1.0`。**没有设置任何 `LARP_MESH_*`**，沿用 V100 mesh 模拟剖面。

---

## 2. 矩阵定义（`build-info.json`、`logs/plans/`）

COMMON（所有组；实验光照开关全部显式关闭，仅各组的 `base_extra` 覆盖相应项；`LARP_TITLE_BVH_RELAXED_SUBMIT=0`，未开启放松 BVH 同步的实验开关）：

```
LARP_RT=off;LARP_RT_MISS=1;LARP_ALLOW_NO_RT=1;
LARP_AMBIENT_EXACT_DEPTH=0;LARP_AMBIENT_WORLD_VISIBILITY=0;LARP_AMBIENT_WORLD_DIFFUSE=0;
LARP_AMBIENT_WORLD_CACHE=0;LARP_AMBIENT_SSGI_BITMASK=0;LARP_AMBIENT_SSGI_BVH_REQUESTS=0;
LARP_AMBIENT_HISTORY=0;LARP_AMBIENT_ONCE=0;LARP_AMBIENT_STABLE=0;LARP_AMBIENT_TINTED_FILL=0;
LARP_AMBIENT_REFLECTION_CONFIDENCE=0;LARP_TITLE_BVH_SSGI=0;LARP_TITLE_BVH_QUERY_STATS=0;
LARP_TITLE_BVH_BUILD_PROBE=0;LARP_TITLE_BVH_HEADER_PROBE=0;LARP_SOFTWARE_BVH_CAPTURE_STATS=0;
LARP_TITLE_BVH_RELAXED_SUBMIT=0;LARP_BENCH_CPU=1
```

| 组 | 根目录 | 包 / 配置（在 COMMON 之上的 extra） |
|---|---|---|
| A | `grp-a-official092a` | 官方 v0.9.2-a，FG off，基准 |
| B | `grp-b-default` | 48781ba 默认（XeSS balanced、1920x1080），FG off，实验光照开关全关 |
| C | `grp-c-ssgi-bitmask` | B + `LARP_AMBIENT_SSGI_BITMASK=1`（仅屏幕空间 SSGI，8x32 sector bitmask） |
| D | `grp-d-title-bvh` | B + `LARP_TITLE_BVH_SSGI=1`（自动启用 bitmask 与 SSGI，strict：`LARP_TITLE_BVH_RELAXED_SUBMIT=0`；`LARP_RT=off;LARP_RT_MISS=1;LARP_ALLOW_NO_RT=1`） |
| E1 | `grp-e1-taa` | `LARP_UPSCALER=off`（Game Default TAAU）+ FG off |
| E2 | `grp-e2-taa-xessfg` | `LARP_UPSCALER=off;LARP_FRAME_GENERATION=2x;LARP_FRAME_GENERATOR=xess`（独立目录/独立缓存/独立存档副本，重启进程生效） |
| E3 | `grp-e3-xess` | `LARP_UPSCALER=xess`（原 XeSS 超分 balanced）+ FG off |
| F（ad-hoc 附加） | `grp-f-reflection-confidence` | B + `LARP_AMBIENT_REFLECTION_CONFIDENCE=1`（单独测试，不与其它变量混测） |

每组的性能轮次：`w0`（暖缓存 30 s 预热 + 20 s 测量，不计入统计表）→ `r1,r2,r3`（45 s 预热 + 60 s 测量，暖缓存后连续 3 轮）。A/B/C/D/F 每轮独立进程、独立存档副本、相同画质与分辨率。D 额外短跑 `stats1`（`LARP_TITLE_BVH_QUERY_STATS=1`，15 s / 45 s，不用于性能计时）。E 的 `e1/e2/e3` 各有 `eK-w`(20/15) + `eK-r1..r3`(45/60)，互不共享目录。
测量窗口：`bench.csv` 逐帧 `frame_us`（µs），窗口= 世界开始后 `warmup..warmup+measure` 秒，约 1280–1350 帧/轮（≈22 fps × 60 s）。

指标定义：**真实 FPS** = 窗口内平均帧时间的倒数；**1% low** = 最慢⌈N/1%⌉帧的平均帧时间倒数；**P95/P99** 来自窗口内 `frame_us` 分布（P99 列为 µs→本文换算成 ms）；**实际插帧倍率** = `bench.csv` 累计 `native_present_ok_total` / `generated_present_ok_total` 在窗口内的增量比 `(native+generated)/native`（应用提交给 swap-chain 的 present，不等于显示器合成 FPS）。`hitch` 各列是 `LARP_BENCH_CPU=1` 时每秒累计 µs（置为 ms/s；10 ms/s ≈ 占帧时间 1%）；`cpu_phases` 来自 `bench.cpu.csv`（`ns_delta/calls_delta`→每帧耗时，`ns_delta/每秒`→ms/s）。主分析脚本 `analyze_48781ba.py` 的 JSON 在 `runs/<group>/<tag>/analysis.json`，汇总在 `summary.md` / `summary.json`。

---

## 3. 可测组性能结果（A / B / C / F / E3）

### 3.1 主表（r1–r3 中位数；括号内为三轮范围）

| 组 | 配置 | 有效轮 | 真实 FPS | 1% low | 中位帧 ms | P95 ms | P99 ms | 最大 ms | ≥50 ms 帧合计 | ≥100 ms 帧合计 |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 官方 v0.9.2-a，FG off | 3/3 | 22.09 (21.89..22.48) | 20.51 (19.54..20.93) | 45.21 (44.44..45.67) | 46.68 (46.08..47.33) | 47.73 (47.01..48.25) | 53.45 (49.68..78.95) | 2 | 0 |
| B | 48781ba 默认，FG off | 3/3 | 22.18 (22.06..22.18) | 20.44 (19.97..20.63) | 45.08 (45.03..45.32) | 46.66 (46.65..46.79) | 47.79 (47.57..48.13) | 51.63 (50.64..62.46) | 6 | 0 |
| C | B + `LARP_AMBIENT_SSGI_BITMASK=1` | 3/3 | 22.16 (22.09..22.38) | 20.50 (20.27..20.50) | 45.03 (44.55..45.19) | 46.68 (46.23..47.45) | 47.76 (47.34..48.37) | 55.83 (51.05..61.30) | 4 | 0 |
| D | B + `LARP_TITLE_BVH_SSGI=1` | **0/3** | - | - | - | - | - | - | - | - |
| F | B + `LARP_AMBIENT_REFLECTION_CONFIDENCE=1` | 3/3 | 21.83 (21.61..22.29) | 20.08 (19.89..20.56) | 45.72 (44.83..46.24) | 47.55 (46.40..47.98) | 49.11 (47.87..49.23) | 50.62 (49.62..51.10) | 11 | 0 |
| E1 | Game Default TAAU + FG off | **0/3** | - | - | - | - | - | - | - | - |
| E2 | Game Default TAAU + XeSS 2x FG | **0/3** | - | - | - | - | - | - | - | - |
| E3 | 原 XeSS 超分 balanced + FG off | 3/3 | 22.08 (22.01..22.48) | 19.87 (19.24..20.11) | 45.16 (44.38..45.41) | 47.09 (46.30..47.22) | 48.91 (48.29..49.57) | 52.12 (52.03..79.73) | 13 | 0 |

- 可测组真实 FPS 均为 ~21.6–22.5（~44.4–45.7 ms/帧），组间差异与轮间波动同量级（单轮极差 ~±0.4 fps），日志层面不能区分优劣；性能对比结论留给进一步实玩。
- 全部可测组 **没有** 任何 `freeze: frame ... took` / `stall: no frame begun` / `LineWait` 日志行；60 s 窗口内 ≥100 ms 帧=0，≥50 ms 帧 0–7 帧/轮，最大单帧 49.6–79.7 ms。w0（暖缓存）同样无 freeze 行。

### 3.2 显存 / GPU / 插帧接收（r1–r3 中位数）

| 组 | 本地显存中位 MiB | 本地显存峰值 MiB | 共享内存峰值 MiB | GPU 利用均值 % | 功耗均值 W | 温度峰值 °C | 原生 present fps | 生成 fps | 实际输出 fps | 实际倍率 |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 6520.3 | 6549.2 | 1192.2 | 97.4 | 99.1 | 52 | 22.09 | 0.00 | 22.09 | 1.000 |
| B | 6510.8 | 6558.5 | 1202.2 | 97.4 | 99.2 | 52 | 22.18 | 0.00 | 22.18 | 1.000 |
| C | 6439.6 | 6535.8 | 1195.1 | 97.5 | 97.8 | 52 | 22.16 | 0.00 | 22.16 | 1.000 |
| F | 6527.3 | 6575.0 | 1218.9 | 97.5 | 98.4 | 52 | 21.83 | 0.00 | 21.83 | 1.000 |
| E3 | 6554.8 | 6621.3 | 1199.7 | 97.2 | 99.6 | 52 | 22.08 | 0.00 | 22.08 | 1.000 |

卡预算 `--card-budget 14848`，日志预算 `card memory ... of 15376 MiB`；本地显存中位约 6.4 GiB，GPU 利用均值 97.2–97.5%，功耗 97.8–99.6 W，峰值温度 52 °C。
**插帧实际倍率**：全部可测轮次生成帧=0，实际倍率 1.000（FG off 的预期）；每轮 `native_present_ok_total` 增量与窗口帧数一致（e.g. B r1 窗口内 2474→3822 = 1348 presents / 59.954 s = 22.48 fps）。A 组 w0：本地显存中位 6505.4 MiB / 峰值 6513.8 MiB、共享峰值 1208.5 MiB、GPU 97.6%、功耗 97.7 W、50 °C。

### 3.3 GPU / Thin wait 等每帧等待（hitch 列，ms/s 中位数；10 ms/s≈1% 帧时间）

| 组 | submission_prepare | submission_pre_prepare | submission_wait | present_call | framegen_call | **thin_wait** | **reflex_wait** | pacer_wait | heapfeed | pso_wait |
|---|---|---|---|---|---|---|---|---|---|---|
| A | 2.71 | 0.40 | 0.00 | 0.46 | 0.00 | 8.25 | 33.32 | 0.14 | 0.29 | 0.01 |
| B | 2.61 | 0.40 | 0.00 | 0.44 | 0.00 | 8.70 | 33.66 | 0.06 | 0.26 | 0.00 |
| C | 2.72 | 0.43 | 0.00 | 0.50 | 0.00 | 8.56 | 33.05 | 0.00 | 0.28 | 0.02 |
| F | 2.67 | 0.40 | 0.00 | 0.45 | 0.00 | 8.60 | 34.13 | 0.09 | 0.28 | 0.01 |
| E3 | 2.82 | 0.42 | 0.00 | 0.48 | 0.00 | 9.33 | 32.53 | 0.00 | 0.31 | 0.01 |

（列名后缀 `_us` 为 `bench.csv` 原始列名；framegen_call=0 与 FG off 一致。`submission_wait`=0；pso_wait 中位数 0.00–0.02 ms/s，单次最大见 analysis.json。）

### 3.4 CPU 阶段（`bench.cpu.csv`，ms/s 中位数；主线程窗口内累计）

| 组 | submission | plan_card_order | late_blocked | copyback_record | mesh_batch_record | heap_upload_send | descriptor_sweep | sendprep_plan | list_recycle | mip_maintenance | heap_pick_pass | tile_order_submit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 87.97 | 0.44 | 0.03 | 3.97 | 475.99 | 25.77 | 2.77 | 0.00 | 37.57 | 0.14 | 24.47 | 0.00 |
| B | 85.72 | 0.45 | 0.03 | 3.91 | 459.62 | 24.79 | 2.55 | 0.00 | 37.75 | 0.14 | 24.71 | 0.00 |
| C | 90.37 | 0.45 | 0.03 | 4.01 | 484.31 | 25.94 | 2.81 | 0.00 | 38.34 | 0.14 | 24.93 | 0.00 |
| F | 87.00 | 0.44 | 0.03 | 3.88 | 367.52 | 24.91 | 2.54 | 0.00 | 36.54 | 0.14 | 23.93 | 0.00 |
| E3 | 93.64 | 0.49 | 0.03 | 4.29 | 493.93 | 27.07 | 2.86 | 0.00 | 39.98 | 0.16 | 26.20 | 0.01 |

换算每帧：submission ≈ 0.39–0.41 ms/frame、mesh_batch_record ≈ 0.08 ms/frame、heap_upload_send ≈ 0.17–0.18 ms/frame、list_recycle ≈ 0.16–0.17 ms/frame（完整 `cpu_phase_ms_per_frame` 在 `summary.json`）。F 组 mesh_batch_record 中位数 367.52 受 r3（窗口内变化）影响，其 r1/r2 值见 analysis.json，不作结论。

### 3.5 逐轮明细（可测组）

| 组 | 轮 | rc | world s | 总 s | 帧数 | 真实 FPS | 1% low | 中位 ms | P95 | P99 | 最大 | ≥50 ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | r1 | 0 | 37.6 | 145.2 | 1313 | 21.89 | 19.54 | 45.67 | 47.33 | 48.25 | 78.95 | 1 |
| A | r2 | 0 | 39.3 | 146.9 | 1349 | 22.48 | 20.93 | 44.44 | 46.08 | 47.01 | 49.68 | 0 |
| A | r3 | 0 | 39.1 | 146.5 | 1325 | 22.09 | 20.51 | 45.21 | 46.68 | 47.73 | 53.45 | 1 |
| B | r1 | 0 | 39.0 | 147.0 | 1331 | 22.18 | 19.97 | 45.08 | 46.79 | 48.13 | 62.46 | 2 |
| B | r2 | 0 | 39.0 | 147.2 | 1330 | 22.18 | 20.63 | 45.03 | 46.65 | 47.57 | 50.64 | 1 |
| B | r3 | 0 | 37.6 | 145.1 | 1324 | 22.06 | 20.44 | 45.32 | 46.66 | 47.79 | 51.63 | 3 |
| C | r1 | 0 | 36.9 | 145.1 | 1330 | 22.16 | 20.50 | 45.03 | 46.68 | 47.76 | 51.05 | 2 |
| C | r2 | 0 | 39.7 | 147.7 | 1325 | 22.09 | 20.27 | 45.19 | 47.45 | 48.37 | 55.83 | 1 |
| C | r3 | 0 | 36.9 | 144.3 | 1343 | 22.38 | 20.50 | 44.55 | 46.23 | 47.34 | 61.30 | 1 |
| F | r1 | 0 | 36.9 | 144.5 | 1310 | 21.83 | 20.08 | 45.72 | 47.55 | 49.23 | 50.62 | 4 |
| F | r2 | 0 | 37.0 | 144.6 | 1296 | 21.61 | 19.89 | 46.24 | 47.98 | 49.11 | 51.10 | 7 |
| F | r3 | 0 | 40.6 | 148.2 | 1337 | 22.29 | 20.56 | 44.83 | 46.40 | 47.87 | 49.62 | 0 |
| E3 | e3-r1 | 0 | 42.2 | 149.9 | 1349 | 22.48 | 19.24 | 44.38 | 46.30 | 48.29 | 79.73 | 3 |
| E3 | e3-r2 | 0 | 37.6 | 145.0 | 1321 | 22.02 | 20.11 | 45.41 | 47.22 | 48.91 | 52.12 | 4 |
| E3 | e3-r3 | 0 | 37.6 | 145.3 | 1324 | 22.08 | 19.87 | 45.16 | 47.09 | 49.57 | 52.03 | 6 |

（`world s` 为从进程启动到世界首帧的秒数；总时长含 title、预热、测量、关闭窗口。≥100 ms 帧全部为 0。）

---

## 4. D 组（`LARP_TITLE_BVH_SSGI=1`）

### 4.1 全部运行崩溃，从未进入世界

5 次运行（`w0`、`r1`、`r2`、`r3`、`stats1`）全部 `rc=3221225477 (0xC0000005)`，timeline 均无 `world_seconds`：

| run | rc | 崩溃块数（crashes.log 新块） | #0 崩溃点（larp-image-b99f876b74d4a77f.dll 偏移） | 崩溃前 freeze / stall | 世界 |
|---|---|---|---|---|---|
| w0 | 3221225477 | 6 | `+0x8f92a`（另见 `+0x1649443`/`+0x4e51965`/`+0x1f1ead`） | `freeze: frame 3883 took 5516 ms; longest waits: PipelineWait 101 ms, PipelineMake 101 ms`；`frame 3884 has not ended after 20066 ms; LineWait 20066 ms`；`stall: no frame begun for 20 s (frame 3884)` | 未进入 |
| r1 | 3221225477 | 5 | `+0x1f1ead`（#1 `+0x50b488d`；另见 `+0x4e51965`/`+0x8f92a`） | `freeze: frame 1260 took 4314 ms; ... PipelineMake 101 ms, PipelineWait 101 ms`；`frame 1261 has not ended after 20064 ms; LineWait 20064 ms, WideWait 401 ms`；`stall: no frame begun for 20 s (frame 1261)` | 未进入 |
| r2 | 3221225477 | 6 | `+0x1649443` → #1 `+0x35b6d2c` → #2 `+0x4eeaa59` → `+0x2677819` → `+0x256fb83` → `+0x221c29c` → `+0x2215eca` → `vodka.exe+0xbeaafe` | `freeze: frame 1222 took 4514 ms; ... PipelineMake 100 ms, PipelineWait 100 ms`；`frame 1223 has not ended after 20066 ms; LineWait 20066 ms`；`stall: no frame begun for 20 s (frame 1223)` | 未进入 |
| r3 | 3221225477 | 8 | `+0x1649443` → #1 `+0x35b6d2c` → `+0x4eeaa59` ...（另有 `+0x4e51965` 块） | `freeze: frame 1238 took 4514 ms`；`frame 1239 has not ended after 20068 ms; LineWait 20068 ms`；`stall: no frame begun for 20 s (frame 1239)` | 未进入 |
| stats1 | 3221225477 | 5 | `+0x4e9d265`（#1 `+0x1f1bf9`；另有 `+0x4e51965` → `+0x1f1bf9`，以及 `+0x1f1c37` read 0x100030025） | `freeze: frame 1236 took 5716 ms; longest waits: CardWait 101 ms`；`frame 1237 has not ended after 20073 ms; LineWait 20073 ms`；`stall: no frame begun for 20 s (frame 1237)` | 未进入 |

每次崩溃 WER 均挂载 `/ attaching ...crash.log`（`err-tail.txt` / `crash-blocks.txt`）。崩溃族与上一轮 `f7db682` 原生 BVH 构建器探针一致（`+0x4eeaa59 → +0x2677819 → +0x256fb83 → +0x221c29c → +0x2215eca → vodka.exe+0xbeaafe`）。

### 4.2 实际发出的回执

D 组确实启用了实验开关并装载了 builder 探针（每次运行一致）：

- `WARN larp_gpu::bvh: experimental native title BVH builder probe: original calls and allocations preserved; raw rendering walkers disabled`
- `native title BVH builder probe: queued spilled compute pipeline` × **53**（每轮）
- `INFO larp_gpu::ambient: ambient SSGI: sparse BVH request planner; traversal requires verified native scene native_query_requested=true`
- `INFO larp_gpu::ambient: ambient SSGI: experimental visibility bitmask requested (8x32 sectors)`（`LARP_TITLE_BVH_SSGI=1` 隐含启用）
- 世界首帧附近的压力日志（各轮 `err.txt`，`INFO larp_gpu::host`）：r1 `0.7 fps, 1448.5 ms/frame, 3041 draws/frame; dropped per frame: 1519 without a host pipeline (0 being made), 2288 indirect executions`；r2 `0.4 fps, 2249.0 ms/frame, 4568 draws/frame; dropped per frame: 2405 ...`；r3 `6.6 fps, 150.5 ms/frame, 578 draws/frame; dropped per frame: 77 ...`；w0 `5.7 fps, 176.3 ms/frame, 197 draws/frame; dropped per frame: 146 without a host pipeline (70 being made)`；stats1 `3.2 fps, 315.4 ms/frame, 955 draws/frame; dropped per frame: 122 ...`；r1 `mesh_emu/frame: direct=322 (batch 320, imm 2), indirect=2215 (batch 2215, imm 0), flushes=74 (avg_batch=34.1, arena_ovf=11), hwm_seen=14 ...`；随后 freeze（frame 1260/1222/1238/3883/1236 took 4314–5716 ms）并进入 LineWait 20 s。

**`native title BVH exact CPU TLAS input receipt`**（每轮 6 行，全部为负面事件；完整台账 `crashes/D-tlas-receipts.txt`）：

| run | 事件（count=1 / count=2） |
|---|---|
| w0 | `PreflightNoCopy` 1,2；`BudgetRefused` 1,2；`NoMatchingPreflight` 1,2 |
| r1 | `PreflightNoCpuSource` 1,2；`BudgetRefused` 1,2；`NoMatchingPreflight` 1,2 |
| r2 | `PreflightNoCopy` 1；`PreflightNoCpuSource` 1；`BudgetRefused` 1,2；`NoMatchingPreflight` 1,2 |
| r3 | `PreflightNoCopy` 1,2；`BudgetRefused` 1,2；`NoMatchingPreflight` 1,2 |
| stats1 | `PreflightNoCopy` 1,2；`BudgetRefused` 1,2；`NoMatchingPreflight` 1,2 |

另外（stats1 与各轮 err 中可见，`crashes/` 与 `evidence/keyword-counts.json`）：

- `INFO larp_gpu::rt: native BVH bounded GPU header readback; complete scene coverage NOT proven nonzero_words=0 root_kind=0 possible_absolute=false`
- `INFO larp_gpu::rt: native BVH snapshot rejected: stale receipt, uncovered/malformed node or memory cap`
- `INFO larp_gpu::ambient: NoMesh ambient dispatch coverage vendor=Nvidia radiance_recorded=0 radiance_skipped=0 diffuse_recorded=0 diffuse_skipped=1 view_rejected=0 pipeline_pending=1 pipeline_failed=0 prerequisite_unavailable=0 depth_free_recorded=0`

### 4.3 结论：**BVH 路径未被覆盖**

对 D 组全部 5 次运行（含 `stats1`）的 `err.txt` 做关键字计数（`evidence/keyword-counts.json`）：

| 关键字 | 5 次合计 |
|---|---|
| `native BVH SSGI exact diffuse trace receipts` | **0** |
| `scene_ready`（回执字段） | **0** |
| `known_opaque_hits`（query readback 字段） | **0** |
| `native BVH SSGI query GPU readback` | **0** |
| `SSGI partial native BVH opaque occlusion dispatched` | **0** |
| `native title BVH submission landed` | **0** |
| `no validated game scene snapshot yet`（屏幕回退提示） | **0** |
| `native title BVH exact CPU TLAS input receipt` | 30（6 行 × 5 次，均为负面事件） |
| `native BVH bounded GPU header readback` | 30（`nonzero_words=0`） |
| `native BVH snapshot rejected` | 20 |
| `native title BVH builder probe: queued spilled compute pipeline` | 265（53 × 5） |

因此：**从未出现有效游戏场景（无 `scene_ready`、无 `known_opaque_hits`、无 head readback 有效字），也从未产生一次原生 BVH SSGI 的 diffuse trace 回执；同样没有屏幕空间回退被记录的运行（回退提示行也没有出现）。D 组的 BVH 路径没有覆盖，不能把任何东西（包括屏幕空间路径）当作 BVH 成功。** D 组也没有可用的性能/显存/插帧数据与截图。日志只能说明：builder 探针装载并排队了 53 条 spilled compute 管线、发出了 6 条负面 TLAS 输入回执（`PreflightNoCopy`/`PreflightNoCpuSource`、`BudgetRefused`、`NoMatchingPreflight`），随后世界首帧 freeze 并进入 LineWait 20 s 死锁，进程以 `0xC0000005` 多条异常结束。

---

## 5. E 组：TAAU + XeSS 2x 插帧比较

### 5.1 E1 / E2：全部启动期崩溃（4/4 每次），无 `input_receipts` / 生成帧 / `history resets`

| 配置 | 运行 | rc | 崩溃点 | 结果 |
|---|---|---|---|---|
| E1 `LARP_UPSCALER=off`（Game Default TAAU），FG off | e1-w, e1-r1, e1-r2, e1-r3 | 3221225477（4/4） | `larp-image-...dll+0xbfb84c (read 0xc)`；栈 `+0xbfb84c ← +0x24735e1 ← +0x23cf580 ← +0x23cf2d3 ← +0x23cf104 ← +0x2215eca ← vodka.exe+0xbeaafe` | 进程仅存活 ~2.2 s，标题 1280x720 切换到 1920x1080 render scale 后立即崩溃（最后业务日志 `upscaler: the title's own renders at 1920x1080 of a 1920x1080 output (the render scale set; the title's own would be 1280x720)`），未到世界，无 `input_receipts`、`history resets`、生成帧 |
| E2 `LARP_UPSCALER=off;LARP_FRAME_GENERATION=2x;LARP_FRAME_GENERATOR=xess` | e2-w, e2-r1, e2-r2, e2-r3 | 3221225477（4/4） | 同一 `+0xbfb84c` 与同一栈 | 进程仅存活 ~2.2 s；崩溃前 XeSS FG 已初始化：`XeSS FG: initialization flags flags=1 observed=4294967295`、`INFO larp_gpu::xefg: XeSS frame generation: its swap chain presents version="1.3.1" asked=2 most=2 multiplier=2`、`TAAU XeSS FG: native camera source available=true`、`ambient lighting title viewport source (independent of upscaler) available=true`；随后在同一点崩溃，**没有一行 `input_receipts`、没有实际生成帧、没有 `history resets`**（未到 5 s 打印间隔，也未到世界） |

E1/E2 的 `timeline.json`、`err.txt.gz`、`err-tail.txt`、`crash-blocks.txt` 在 `crashes/grp-e1-taa/` 与 `crashes/grp-e2-taa-xessfg/`。

### 5.2 E3：原 XeSS 超分（balanced）+ FG off，可测

| 轮 | rc | 真实 FPS | 1% low | P99 ms | 最大 ms | ≥50 ms | 原生 present fps | 生成 fps | 实际倍率 | `history resets` 行 | XeSS FG 行 / `input_receipts` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| e3-r1 | 0 | 22.48 | 19.24 | 48.29 | 79.73 | 3 | 22.48 | 0.00 | 1.000 | 3 | 0 / 0 |
| e3-r2 | 0 | 22.02 | 20.11 | 48.91 | 52.12 | 4 | 22.02 | 0.00 | 1.000 | 2 | 0 / 0 |
| e3-r3 | 0 | 22.08 | 19.87 | 49.57 | 52.03 | 6 | 22.08 | 0.00 | 1.000 | 3 | 0 / 0 |
| e3-w（暖缓存） | 0 | 21.82 | 20.42 | 48.22 | - | 0 | 21.82 | 0.00 | 1.000 | 2 | 0 / 0 |

E3 的 `history resets` 行示例（`upscaler temporal history resets backend="XeSS" dispatches=120 requested_or_invalid_time=.. initial_or_invalidated=.. frame_gap=.. output_changed=0 render_changed=0`）：

```
e3-r1: initial_or_invalidated=1 frame_gap=1 → requested_or_invalid_time=1 frame_gap=3 → frame_gap=1
B  r1: initial_or_invalidated=1 frame_gap=1 → requested_or_invalid_time=1 frame_gap=2 → frame_gap=1 → frame_gap=2
```

### 5.3 结论

- **E2 的实际插帧倍率无法测得**：XeSS FG 只完成了 swap-chain 初始化（日志回执 `asked=2 most=2 multiplier=2`），进程随即在 `+0xbfb84c` 崩溃；没有 `input_receipts`、没有实际生成帧、没有 `history resets`。不能声称 2x 插帧已生效或可用。
- **E1（Game Default TAAU + FG off）同样无法测得**（4/4 同一崩溃点），未获得任何 TAAU 性能/画质数据。
- E3（原 XeSS 超分 + FG off）可测：真实 FPS 22.02–22.48、1% low 19.24–20.11、生成帧 0、**实际倍率 1.000**、无 freeze/stall、`history resets` 每轮 2–3 行（`requested_or_invalid_time` 在进入世界初期的 1–3 个间隔内出现 1，`initial_or_invalidated` 1 次）。因此 E 组能给出的比较只有 E3 单组数据；E1/E2 的 TAAU、XeSS 2x 插帧比较未完成。

---

## 6. 实验开关日志回执（C / F）

| 组 | 开关 | 每轮回执行数 | 原文（每条恰 1 次/轮） | B/A 对照 |
|---|---|---|---|---|
| C | `LARP_AMBIENT_SSGI_BITMASK=1` | 1（w0/r1/r2/r3 全部 1） | `INFO larp_gpu::ambient: ambient SSGI: experimental visibility bitmask requested (8x32 sectors)` | B、A 均为 0 |
| F | `LARP_AMBIENT_REFLECTION_CONFIDENCE=1` | 1（w0/r1/r2/r3 全部 1） | `INFO larp_gpu::ambient: depth-compatible bounded neutral reflection on verified opaque half-resolution depth` | B、A 均为 0 |

C 与 F 的 `err.txt` 中没有任何 BVH / `TLAS input receipt` / diffuse / query readback / fallback 行（`evidence/keyword-counts.json` 全 0），说明 C 是仅屏幕空间 SSGI、F 仅开启反射置信度开关，均不触发原生 BVH 路径。C 的性能与 B 一致（22.16 vs 22.18 fps 中位），F 21.83 与 B 22.18 相差在轮间波动范围内（F r3 22.29）。

---

## 7. 相同镜头截图（`screenshots/`）

采集方式（A/B/C/F/E3 五组完全相同的脚本与输入，均从世界入口同一存档同一位置开始）：

- 运行参数：与性能轮次同一 harness / 同一组 env（COMMON + 各组 extra），追加 `LARP_CAPTURE=<runs/cap/frames>;LARP_CAPTURE_SCENE=1;LARP_CAPTURE_FRAMES=4`，`--warmup 5 --measure 80`。
- 镜头脚本：进入世界后稳定 8 s → `base-1..3`（三次按需触发，间隔 4 s）→ 聚焦窗口、`hold Up(↑) 0.25 s` → 等 2 s → `up-1..3` → `hold W 1.5 s` → 等 1.5 s → `w-1..3`。按需触发通过向 capture 目录写 `now` 文件实现（游戏侧 `frame-<n>.png` 连续 4 帧，取首帧；`LARP_CAPTURE_SCENE=1` 读取渲染 scene plane 直接回读，960x540 PNG）。
- 同时刻对游戏窗口做桌面截图（PIL ImageGrab，1568x912 JPG），存于 `screenshots/<group>/desktop/`。
- 每次截图的帧号与文件对应见 `logs/plans/` 之外的 `runs/cap`（本报告 `screenshots/<group>/` 已保存 `base/up/w-1..3` 的 JPEG（quality 95, 4:4:4）；每阶段 `-2`（稳定帧）额外保留原始 PNG；桌面 JPG 全 9 张保留）。

| 组 | base-1..3 帧 | up-1..3 帧 | w-1..3 帧 | 备注 |
|---|---|---|---|---|
| A | 1529*, 1529, 1603 | 1727, 1796, 1865 | 1999, 2069, 2141 | 首触发（frame 1429–1432）scene 回读全黑（桌面 base-1 正常），base-1 回退用 base-2 帧 |
| B | 1531*, 1531, 1605 | 1726, 1793, 1863 | 1995, 2063, 2133 | 首触发（1435–1438）scene 回读全黑，同 A |
| C | 1484, 1560, 1634 | 1756, 1825, 1894 | 2026, 2095, 2164 | 首触发第 4 帧非黑（1484） |
| F | 1523*, 1523, 1596 | 1716, 1783, 1851 | 1982, 2051, 2120 | 首触发全黑，同 A |
| E3 | 1521*, 1521, 1595 | 1719, 1788, 1859 | 1995, 2066, 2138 | 首触发全黑，同 A |

（* 表示 base-1 图像来自 base-2 帧的二进制副本；`runs/cap` 的原始 PNG 帧未全部入库，仅保留每组选定 9 张 JPEG + 每阶段 `-2` 原始 PNG + 桌面 JPG；原始 `frames/` 目录在测试机 `D:\GTA6.CYBERLEEK\test-1225\grp-*\runs\cap\frames`。）

对照拼图：`screenshots/contact-base.jpg`、`screenshots/contact-up.jpg`、`screenshots/contact-w.jpg`（每张 5 行=组 A/B/C/F/E3，3 列=shots 1/2/3，统一缩放 640x360）。同一行内 3 张是同一镜头 12 s 间隔的连续帧；跨行是不同配置的同一镜头（角色待机动画相位略有差，位置/朝向/相机一致）。**场景画面的优劣请主人直接查看这些截图并实玩判断，本报告不做画质结论。**

未采集到的观察场景：本次自动脚本路线只覆盖起始门廊（白天、室外、坐姿→起身→前行门前）；主人点名的“家里床发光、移动视角时建筑/窗台不规则亮斑、远处建筑/植被闪烁、夜间室内、湿地反射、黑色地面、手机 UI”不在该固定路线内，本次 **没有** 对应截图；这些需要主人在同包同 env 下实玩对照（D 组与 E1/E2 连世界都未进入，无法采集任何截图）。

---

## 8. 限制、未覆盖与未完成项（明确列出）

1. **D 组 BVH 路径未覆盖**（§4.3）：5/5 崩溃，无 `scene_ready` / `known_opaque_hits` / diffuse trace receipts / query readback；没有任何可用性能、显存、插帧倍率或截图数据。没有任何证据表明原生 BVH SSGI 在 V100 上工作；同时也没有屏幕空间回退记录。
2. **E1（Game Default TAAU + FG off）与 E2（TAAU + XeSS 2x FG）4/4 启动期崩溃**（§5.1）：无性能数据、无生成帧、无 `input_receipts`、无 `history resets`、无截图；XeSS 2x 实际倍率未测得。E3 可测，`multiplier=1.000`（FG off）。
3. 性能轮次未覆盖移动/战斗/夜间等场景；固定 1080p XeSS balanced 起点场景 3 轮；F 仅为单独附加测试（未与其他变量混测）。
4. 同镜头截图在 scene plane（不含 HUD）与桌面窗口两路采集；首触发 scene 回读在 A/B/F/E3 出现全黑瞬态（桌面截图正常），已用同阶段下一张非黑帧替代并在表中标注。
5. 报告未对画质优劣下结论（按指示留给主人实玩判断）。

---

## 9. 文件清单（本目录）

```
REPORT.md                  本报告
summary.md / summary.json  A–F/E1–E3 汇总表与全部逐轮数值（中位数、hitch、cpu 阶段、presents）
build-info.json            提交/源码树/BUILD-ID/哈希/主机/COMMON env/组定义/E 配置
sha256.txt                 候选包、官方包、EXE、启动器、PDB 的 SHA-256
logs/build/                工作流构建与回归日志（prepare/build/verify/reg-*/ci-*/pre-*/candidate json）
logs/plans/                各组 run_group.py 计划（每轮 extras、warmup/measure）
runs/<group>/<tag>/        timeline.json, settings.ini, gpu.csv, analysis.json, harness.log, bench.csv.gz, bench.cpu.csv.gz, err.txt.gz
crashes/grp-d-title-bvh/<tag>/    D 的 crash-blocks.txt(本次新块), err-tail.txt, err-key-lines.txt, err.txt.gz, timeline.json
crashes/grp-e1-taa|grp-e2-taa-xessfg/<tag>/  E1/E2 同上
crashes/D-tlas-receipts.txt      D 全部 30 行 TLAS input receipt 台账
evidence/receipts.txt            各组 switch/XeSS FG/history resets 回执原文
evidence/keyword-counts.json     全组×全轮×关键字 计数矩阵
screenshots/<A|B|C|F|E3>/         base/up/w-1..3.jpg, -2.png, desktop/*.jpg
screenshots/contact-{base,up,w}.jpg  五组三阶段对照拼图
```

复现命令（测试机 `D:\GTA6.CYBERLEEK\test-1225`）：`python tools/run_group.py --group A --kind perf`（各组 B/C/D/F 同理；`--group E` 跑 e1/e2/e3）；`python tools/run_step.sh`、`tools/prune_and_analyze.sh <root> <tags...>`、`python tools/summary_48781ba.py`、`python tools/cap_48781ba.py --group <A|B|C|F|E --ecfg e3>`、`python tools/assemble_report.py`。截图/性能轮次目录均由 harness 独立创建，不使用旧版本文件。
