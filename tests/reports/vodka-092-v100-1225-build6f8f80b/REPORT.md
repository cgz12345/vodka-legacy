# V100 实机复测 — Vodka 0.9.2 候选（新提交 `6f8f80b`）

日期：2026-12-25（UTC 11:12–11:15）  
硬件：NVIDIA Tesla V100-SXM2-16GB（16384 MiB），驱动 582.78  
被测版本：`vodka-dev` / `origin/vodka-dev` `21abdff` 构建出的 0.9.2 候选

## 1. 版本与构建

| 项 | 值 |
|---|---|
| 候选源码提交 | `6f8f80b655985403f19ef0e38acb220dfe54bf73` |
| 源码树 | `95ee9554150bdeebcdf7cfa404bd0eb84f3d307b` |
| 上游提交 / 树 | `330ec3044bb28214297d22537148ecd81efd78fd` / `f298391192a514a1f11ae6a69754fc774bd2d2e1` |
| 相对上一轮新增补丁 | CI66–CI73（mesh OM inline lazy、HWM 已知下限/读回增量、低预算 ring 重试、compact 分配重试、fast 观测覆盖）＋ `launcher-core-discovery-test-isolation.patch` |
| 构建 | `scripts/build-release.ps1 -SkipInstaller -CpuBaseline x86-64 -DeveloperSourceKeysOnly`，rc=0（日志 `logs/21-build-release.log`） |
| BUILD-ID | `6f8f80b65598-20261225110459`（与运行时日志 `VODKA-BUILD-ID` 一致） |
| `vodka.exe` | 39,607,296 字节，SHA-256 `3fea1e56582e600eb581f02403c3768170031158eaf04c19286a35a9176db138` |
| `vodka-launcher.exe` | SHA-256 `9c0608566114b7a6d493f89ccd696c7f90fe9c9e9af5b90407b4ea7f6c387782` |
| `dist/vodka-win64.zip` | 31,753,740 字节，SHA-256 `4b261699f1b79cb6c1c10c2494ec06c1fac2f68190c53099298ec6a45d3d6040`（`SHA256SUMS.txt` 与之一致，342 个 shader 文件） |

说明：本轮只做构建 + V100 实机运行，**没有在 V100 上重跑完整 cargo/pnpm 回归**；四项启动器测试修复与 Windows 类型检查由开发侧提交与 CI 负责，本报告不为其背书。

## 2. V100 实机运行（`v2-r1`）

固定条件：1920×1080 窗口模式、帧生成 `off`、`zh-CN`、`LARP_PROMPTS=auto`、`LARP_LAZY_PIPELINES=1`、`LARP_ADAPTER=V100`、`LARP_ALLOW_NO_RT=1`、`--card-budget 14848`、每轮独立 `runs/v2-r1/data`（从 `shared/data-master` 拷贝）、沿用独立 `vodka-dev/cache`、`LARP_BENCH_CSV` 逐帧遥测。自动化：`tools/harness.py --root vodka-dev --tag v2-r1 --warmup 45 --measure 60 --focus`。

### 2.1 启动 / 稳定性

| 项 | 结果 |
|---|---|
| 进程启动 → 标题页 | +5.8 s（`elapsed_us=1,040,837`） |
| 窗口 | style `0x14CF0000`，可见，`foreground_ok=true` |
| 标题 → 进入世界 | +41.1 s（期间 9 次 Enter，`in world at +41.1s, elapsed_us=36,340,760`） |
| 测量窗口 | elapsed 81.34–141.34 s，59.952 s，**1320 帧** |
| 关闭 | `WM_CLOSE`，**2.3 s** 退出，`returncode=0` |
| 崩溃/设备丢失/卡死 | 无 |

### 2.2 性能、显存、GPU

| 指标 | 新一轮 `v2-r1` | 上一轮候选 r1–r3 | 对照 0.8.11 r1–r3 |
|---|---|---|---|
| 平均 FPS | **22.02** | 22.01 / 21.66 / 21.46 | 22.52 / 21.79 / 21.99 |
| 平均帧时间 | **45.45 ms** | 45.46 / 46.20 / 46.64 | 44.44 / 45.93 / 45.50 |
| 1% low FPS | **19.61** | 19.79 / 15.95 / 18.74 | 18.14 / 18.84 / 10.48 |
| P95 / P99 帧时间 | **47.18 / 49.10 ms** | 47.60/49.1、48.09/50.52、48.91/51.6 | 48.89/52.04、49.96/51.43、49.18/52.06 |
| 最大帧时间 | **64.16 ms** | 61.2 / 197.8 / 64.2 | 58.6 / 59.6 / 321.7 |
| >50 ms / >100 ms 帧占比 | **0.38% / 0.00%** | — | — |
| 本地显存均值 / 峰值 | **6468.0 / 6518.6 MiB** | 6401 / 6490 / 6358 | 6103 / 6416 / 6404 |
| 共享显存均值 | **1245.2 MiB** | 1349 / 1258 / 1249 | 1102 / 1215 / 1225 |
| `dropped_draws_total` 窗口内增量 | 9234 | 9236 / 9108 / 9003 | 9444 / 9143 / 9220 |
| 驱动自报 GPU active/帧（窗口内） | **93.8%** | 93–94% | 93–94%（0.8.11 日志措辞为 busy） |
| nvidia-smi 窗口内利用 | **96.8% 均值（96–98%）**，显存 9060 MiB，91.5 W，48.7 °C | — | — |
| 帧循环前 CPU 休眠（pacer）均值 | **32.85 ms** | 32.6–32.8 | 30.8–32.6 |
| 窗口内 hitch / warn 行 | **0 / 1** | — | — |

GPU 等待口径同前：`LARP_BENCH_CSV` 的 `submission_wait_us / present_call_us / …` 仍为空列，改用（a）驱动自报 GPU active 93.8%、（b）nvidia-smi 96.8%（功率 91.5 W）、（c）pacer 每帧休眠 32.85 ms 三项旁证；结论与上一轮相同：**GPU 受限 + pacer 节流**。`gpu-procs.txt` 显示本轮无训练进程（仅 Epic/EOS/Steam/Strata 常驻），属干净测量。

### 2.3 判读

- 新提交候选在 V100 上**可以构建、进入世界、正常退出**；单轮 22.02 fps / 45.45 ms 与上一轮同一候选的 r1（22.01 / 45.46）几乎逐位一致，处于旧三轮波动区间（21.46–22.01）内，相对 0.8.11 均值（22.10）约 -0.4%，**本轮未见性能回退也未见收益**。
- 本地显存比上一轮候选均值（6417 MiB）高约 51 MiB（6468 MiB），但落在旧轮 6358–6490 的区间内；`dropped_draws` 增量与上一轮同量级。
- 局限：**仅 1 轮测量**（未做三轮交替），未抓画质帧、未做室内/水面/手机 UI 对照、未做 ≥30 分钟长稳；完整回归测试未在本机重跑。因此本报告只证明“新提交能在 V100 构建并正常运行、性能与上一版持平”，**不足以作为发布签署**；0.9.2 是否可发布仍需等开发侧完整回归结果并补齐长稳/画质覆盖。

## 3. 本目录内容

- `REPORT.md`、`build-info.json`、`candidate092.json`
- `v2-r1/`：`bench.csv`、`gpu.csv`、`gpu-procs.txt`、`timeline.json`、`out.txt`、`err.txt`、`analysis.json`
- `logs/`：`21-build-release.log`（UTF-8 转写）、`v2-r1-harness.log`

## 4. 附录：非 RT 研究产物 —— 软件 BVH 独立测试本机复跑（2026-12-25 20:56）

- 来源：GitHub Actions run 51787720606（workflow `Non-RT lighting research fixtures`，head `vodka-dev`/`40f4897`），artifact `17849219411`（`nonrt-lighting-research-results`）。
- 本机 V100 运行 `.\software_bvh_warp.exe software-bvh.dxil V100`（显式匹配硬件适配器，不回落到 WARP）：
  - `Adapter: NVIDIA Tesla V100-SXM2-16GB (RainCandy Technology)`
  - `WARP software BVH E2E PASS: 4109 GPU results, analytic + random closest/occlusion + refit + invalid metadata; SM6.0 compute only.`，`exit=0`
- 该测试只覆盖合成几何（4,109 项求交/遮挡/refit/元数据校验），**不是游戏集成，也不是本候选（6f8f80b）的性能或画质证据**；同一 run 的 SSGI/stale history 步骤（`frame_pipeline.exe --ambient`）在 CI 失败，`reflection-confidence.dxil` 无独立测试程序，本机未能复跑。
- 完整说明与原始日志见 `../vodka-092-v100-1225-software-bvh/`。
