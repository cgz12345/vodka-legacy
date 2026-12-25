# 软件 BVH 独立测试产物 —— 本机 V100 复跑（2026-12-25）

- 时间：2026-12-25 20:54–20:57（+08:00）
- 机器：Windows，Tesla V100-SXM2-16GB，驱动 582.78（与 `REPORT.md` 同一台机器）
- 结论：**软件 BVH 第一阶段在本机 V100 上实测通过**（4,109 项 PASS，exit 0），路径为 SM6.0 compute only，不依赖 mesh shader / SM6.6；测的是合成几何，不是游戏集成，也不是性能/画质证据。

## 1. 来源

| 项 | 值 |
|---|---|
| Actions run | [51787720606](https://github.com/cgz12345/vodka-legacy/actions/runs/51787720606) |
| workflow | Non-RT lighting research fixtures |
| head branch / sha | `vodka-dev` / `40f4897` |
| artifact | id `17849219411`，名称 `nonrt-lighting-research-results`，192,332 B |
| 下载命令 | `gh run download 51787720606 -R cgz12345/vodka-legacy -D .` |
| 展开目录 | `test-1225/bvh-warp/nonrt-lighting-research-results/` |

artifact 内含：`software_bvh_warp.exe`、`software-bvh.dxil`、`reflection-confidence.dxil`、`candidate092.json`（校验和见 `sha256.txt`）。

## 2. 本机复跑（PowerShell）

```powershell
Set-Location D:\GTA6.CYBERLEEK\test-1225\bvh-warp\nonrt-lighting-research-results
.\software_bvh_warp.exe software-bvh.dxil V100
```

输出（原文见 `local-run.txt`）：

```
Adapter: NVIDIA Tesla V100-SXM2-16GB (RainCandy Technology)
WARP software BVH E2E PASS: 4109 GPU results, analytic + random closest/occlusion + refit + invalid metadata; SM6.0 compute only.
exit=0
```

适配器选择说明：程序按适配器名称子串显式匹配，找不到即失败、不静默回落到 WARP（源码 `research/nonrt-lighting/software-bvh/WARP_AND_CAPTURE.md` 与 exe 内报错字符串均可证）。本次传入 `V100` 后选中的是真实的 Tesla V100-SXM2-16GB（RainCandy Technology），即**在物理 V100 的 D3D12 compute 路径上运行**；输出里的 “WARP” 是 fixture 自身的命名。若省略适配器参数则走 WARP（CI 的做法），本次未跑该变体。

## 3. 覆盖范围（fixture 文档自述）

- 4,109 项 GPU 结果：analytic + random 最近交点 / 遮挡（closest-hit / any-hit）、确定性 tie、source exclude、self-hit、bounded/parallel ray、invalid ray、empty hierarchy、malformed traversal metadata、refit 前后；CPU 对照为**穷举搜索（不走 BVH）+ 解析期望值**。
- 资源与同步：descriptor-table SRV/UAV 显式长度 + root CBV，GPU 输出为 default UAV + transition + readback，60 秒 fence 超时退出。
- 文档明确写的边界：**synthetic geometry, not game integration**（合成几何，非游戏集成），且“no native RT and no title assets”。

## 4. 同 run 其余步骤状态

| job / step | 结果 |
|---|---|
| job `cpu`（Reproduce original synthetic experiments） | success |
| job `d3d12` · Compile independent reflection and software BVH kernels | success |
| job `d3d12` · Build native D3D12 synthetic frame harness | success |
| job `d3d12` · **WARP standalone software BVH vs exhaustive CPU** | **success** |
| job `d3d12` · Run actions/upload-artifact@v4 | success |
| job `d3d12` · **WARP depth-step SSGI and stale history rejection** | **failure**（`frame_pipeline.exe --ambient` 打印 `ambient turning hold bounds` 后 exit 1；见 `ci-run-51787720606-failed-step.log`） |
| job `d3d12` · WARP exact ambient path, lamp leaves the view | skipped |

因此：

- 软件 BVH 求交 / refit 这部分：CI 已过，本机 V100 硬件 compute 复跑也过。
- `reflection-confidence.dxil` 只在 artifact 里随附，**没有配套可执行测试程序**，本机无法独立复跑；对应 CI 步骤目前是失败状态，需开发侧修复后再验。

## 5. 判读与边界

- 支持“软件 BVH 第一阶段跑通了”的说法：本机物理 V100 上 4,109 项求交/遮挡/refit/元数据校验全部 PASS，exit 0。
- `SM6.0 compute only` 意味着此路线绕开了 mesh shader / SM6.6 门槛（与 LMB 在 V100 上被 `mesh_shaders supported=false` 挡住是不同层次的问题）；但**不能**据此推断 LMB 已修好、游戏内软件 BVH 已接通、或性能/画质有任何变化 —— 本次只验证了独立 fixture。
- 未覆盖：游戏内集成与数据接入（真实 BLAS/TLAS 来源、覆盖度、每帧耗时）、性能、画质、长稳。

## 6. 本目录文件

- `REPORT.md`（本文件）
- `local-run.txt` — 本机复跑的命令与原始输出
- `sha256.txt` — artifact 四个文件的 SHA-256
- `ci-run-51787720606-failed-step.log` — `gh run view --log-failed` 原始日志（失败步骤：SSGI/stale history）
