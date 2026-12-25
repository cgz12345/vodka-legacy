# V100 实机复测 — LMB 候选（新提交 `c019538`，自动 NoMesh）

日期：2026-12-25（UTC 10:51–11:05）  
硬件：NVIDIA Tesla V100-SXM2-16GB（16384 MiB），驱动 582.78（本机无 D3D12 mesh shader / SM 6.6）  
被测版本：`lmb-dev` / `origin/lmb-dev` `a94cf89` 构建出的 LMB 候选

## 1. 版本与构建

| 项 | 值 |
|---|---|
| 候选源码提交 | `c019538480e906eef261c8962c27140c22bc9bef` |
| 源码树 | `4b863d2063202f433da9562c2b8867e6fc76dc2d` |
| 上游提交 / 树 | `eb5ba05611369b495a6cdffde0dd7fe9fd794485` / `52cc80ae81eef6891def36861bb824ea835d0864` |
| 相对上一轮新增 | Stage 40（`shader-normalized-exact-fp.patch`：UNORM 商精确舍入）、Stage 41（`enhanced-nomesh-capability-and-perm-workaround.patch`：增强设备缺原生 mesh 时**自动**选择 direct compute/raster NoMesh 路线 + byte-reverse 选择器改为显式 Ubfe） |
| 构建 | `cargo build --locked --release -p larp` rc=0；`launcher` 的 `larp-launcher` rc=0（日志 `logs/13-build-release.log`） |
| `larp.exe` | 44,655,104 字节，SHA-256 `6bdee8cc9dc92070325f87e8a0ad8bd608c778440a05ebed6042b82033372a83` |
| `larp-launcher.exe` | SHA-256 `f710381eab504c905804209348a4054c407c9b5614c4fe3b52ff93c069bbbe02` |

本轮只做构建 + V100 实机运行；shader/WARP 单测由开发侧 CI 负责，本报告未在本机重跑。

## 2. V100 实机运行（`lmb2`，未设任何 `LMB_NOMESH_*`）

固定条件与上一轮一致：`larp.exe run <GAME_EXE> --execute --console series-s --card-budget 14848`，1920×1080 窗口、帧生成 `off`、`zh-CN`、`LARP_PROMPTS=auto`、`LARP_ADAPTER=V100`、`LARP_ALLOW_NO_RT=1`、独立 `runs/lmb2/data` 与 `cache/`、`LARP_BENCH_CSV`（本轮 LMB 未写出 bench.csv）。真实按键通过 `harness.focus_game()`（成功，前台 = 游戏窗口 `0x450094`）+ `keybd_event` 发送。

### 2.1 关键时刻（UTC）

| 时刻 | 事件 |
|---|---|
| 10:51:15 | 启动（pid 12392） |
| 10:51:19.167 | `host device: mesh shaders supported=false`（仍无原生 mesh，符合 V100） |
| 10:51:20.029 | **`LMB NoMesh: real enhanced compute/raster route selected automatic=true packed=true`**（自动选择生效，未设实验开关） |
| 10:51:24 | 标题出现（1 draw/frame，32.6 fps / 30.6 ms）；随后 60 fps 左右；窗口标题 `Americas \| larp 60 fps 16.7 ms/frame 8 draws/frame` |
| 10:51–10:58 | 标题页“正在编译管线”，进度 **60632 条管线**（10:54 时 58434，10:56 时 58699），期间 UI 为暗色进度条、标题菜单尚未显示；10:58 前完成，标题主视觉与“选择账户 1 PLAYER”出现（截图 `desktop-title2.jpg`、`desktop-after-enter.jpg`，12 draws/frame） |
| 10:58:2x–10:58:5x | 置前 + 发送 Enter（多次）：标题画面切换，随后进入黑色加载画面（**1 draw/frame**，截图 `desktop-enter2.jpg`） |
| 11:02:00.454 | 第一帧世界统计：`2.4 fps, 413.2 ms/frame, 238 draws/frame`（前 19 帧 median 16.7 ms，第 99 百分位/longest **7551.4 ms**） |
| 11:02:07–11:04:39 | 持续 **0.1–0.2 fps、6327–8103 ms/帧、3716–4379 draws/frame**（22 条世界统计全部 >100 draws） |
| 11:02:0x | 截图 `desktop-world.jpg`：**真实游戏世界画面已渲染出**（户外植被、三角梅、棕榈树、天空与电线，画面细节正常），窗口标题 `Americas \| larp 0 fps 7152.4 ms/frame 4081 draws/frame（未响应）` |
| 11:03:09 | 发送 `WM_CLOSE`；**90 s 内未退出**（0.1 fps 下窗口未响应），11:04:46 被 `taskkill /F` 强制结束 |

结论（进入世界）：**V100 现在能真正进入并渲染世界**（上一轮在标题即被 `host pipeline: none for this pipeline, the host GPU has no mesh shaders` 拒绝、707 条 `refused 0x80070057`；本轮自动 NoMesh 路线下标题、菜单、世界画面都渲染出来了）。但启动链路极慢（标题编译 6 万多条管线约 6.5 分钟 + 进入加载约 3.5 分钟，启动到首帧世界共 **10 分 45 秒**），且**世界内 0.1–0.2 fps（每帧 6.4–8.1 秒）完全不可用**。

### 2.2 仍然存在的拒绝（关键阻塞）

日志共 23,853 行（`err-clean.txt.gz`，去 ANSI）：

- `NoMesh raster link refused`：**20,026 条**，覆盖 **3,160 个不同 hash**：
  - `GFX10 code at 0x0: unsupported unpack component type is not supported`：**19,684 条**（98.3%，主导原因）
  - `GFX10 code at 0x…: no input row left for emulated mesh corner is not supported`：其余 342 条（偏移 `0xe5c`/`0xc2c`/`0x2b64`/`0x68d4` 等）
- `host pipeline: refused error=参数错误 (0x80070057)`：**1,258 条**（上一轮 707；其中 10:51–10:52 约 709 条在标题编译期，10:58:4x 进入时新增 349 条）
- `host pipeline: none for this pipeline`：**0 条**（旧的 mesh 硬门槛分支不再出现）
- `NoMesh packed sibling refuses title pixel side effects or incompatible views`：仍有警告（标题像素副作用/不兼容视图）
- `host device: mesh shaders supported=false`：1 条（硬件事实，未被伪造）

### 2.3 速度与 GPU 观测

- 标题/管线编译阶段 `gpu-title-phase.csv`（84 个 3 s 采样，覆盖到约 10:55:40Z）：**GPU 利用率均值 5.9%（0–8%）**，显存最高 3487 MiB → 6 万条管线编译与标题阶段并非 GPU 受限，更像 CPU 侧翻译/编译受限。
- 世界阶段没有 GPU 采样（采样线程随先前死亡的 harness 于 ~10:55:40Z 停止，后由人工置前+Enter 推进），世界内 GPU 利用率**未测量**，不能断言 0.1 fps 的原因归属；但 4000+ draws/frame × 6–8 s 与 2 万条 NoMesh link 拒绝同时出现，应先排查被拒绝管线/软件路径。

### 2.4 判读与下一步

- **对“V100 能否真正进入世界”的回答：能。** 自动 NoMesh（`packed=true`）路线在无原生 mesh 的 V100 上确实把标题、菜单和世界画面渲染出来了，这是上一轮没有达到的里程碑。
- **但不能算“修好”**：世界帧时间 6.4–8.1 s（0.1–0.2 fps），窗口 3 秒级未响应、`WM_CLOSE` 无法退出只能强杀；启动到世界 10m45s；仍有 20,026 条 NoMesh raster link 拒绝（98.3% 是 `unsupported unpack component type`）与 1,258 条 host pipeline 0x80070057。
- 需要开发侧先修：① `NoMesh raster link refused` 的 `unsupported unpack component type`（3,160 个 hash 中的绝大多数）；② `no input row left for emulated mesh corner`；③ 世界 draw 数量与每帧 6–8 s 的根因（含这些被拒管线的回退行为）。修完后重跑 V100：确认标题编译时间、世界 fps、`WM_CLOSE` 能否干净退出；在此之前 LMB **性能/画质与 0.8.11 的对照没有意义**，不建议发布。

## 3. 本目录内容

- `REPORT.md`、`build-info.json`、`lmb-candidate.json`
- `logs/13-build-release.log`
- `lmb2/`：`timeline.json`、`out.txt`、`err-clean.txt.gz`（完整去 ANSI 日志）、`err-clean-head.txt`（前 60 行）、`gpu-title-phase.csv`、5 张桌面截图（`desktop-title.jpg` 编译进度、`desktop-title2.jpg` 标题菜单、`desktop-after-enter.jpg` 标题主视觉、`desktop-enter2.jpg` 黑色加载、`desktop-world.jpg` 世界画面）
