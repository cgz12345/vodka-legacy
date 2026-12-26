# 维护 8 候选 931933fd（BUILD-ID `931933fd8dc7-20261226075105`）V100 定向复测：BVH builder-only 仍挂死，indexed DRED 上下文未命中

**日期**：2026-12-26（UTC 10:10–10:18 启动与运行，边界见下） · **主机**：Tesla V100-SXM2-16GB（16384 MiB，驱动 582.78，RT tier 1.0，`--console series-s --card-budget 14848`） · **前一份报告**：`tests/reports/vodka-092-v100-1225-6a53d7bb6f30-m6-retest`（commit `43ceb37`）

---

## 0. 结论摘要

| 测试 | 轮次 | 进世界 | 实际退出状态 | 结果 |
|---|---|---|---|---|
| **BVH M8 builder-only**（`LARP_TITLE_BVH_BUILD_PROBE=1`、`FULL_CAPTURE=0`、`SSGI=0`、`RELAXED_SUBMIT=0`、`LARP_D3D12_DRED=hw`、`LARP_TITLE_BVH_DRED_MARKERS=1`、XeSS Balanced、FG off） | **1/1** builder-only 有效测试（`bvh1`；挂死后立即停止、未重复。此前另有一次未带焦点参数的启动 `attempt0`，未进世界也未触发 builder，不是 GPU 挂死，已单独归档披露） | **否** | `rc=2289696773 (0x887A0005)`；移除原因 `0x887A0006` | 首个世界提交（**submission 5238 / graphics fence 5529，30 lists**）GPU 挂起，约 13 s 后 card wait → 设备移除。DRED（硬件 + indexed 上下文）已启用并给出停住 list：**list 13（id 8785），command 11423/15360，op 6 Dispatch**；该 list 的 **33 条 compute** 中 **26 条属于本轮 52 个 spilled builder 哈希**、**19 条属于 21 个 raw-memory 放行哈希**（21 个中 2 个新哈希不在该 list）。本轮 raw-memory 放行 **21**（M6 为 19）、lookup **18 行 7 个唯一哈希**（M6 为 17 行 6 个）、dispatch 记录 **18**；builder CPU 调用 **17** 次仍全部停在 `GPU completion not established`。**marker 仍是记录数 7546 vs runtime 6965（差 581）配对被拒**，且**M7 新增的 indexed DRED builder 上下文 matched = 0**（未把停住命令配对到任何管线）；停住区间 `11360..11424` 中最近 3 条 Dispatch（11419/11421/11423）全为 `no marker`；**无 page fault**。**builder-only 未完成首个世界帧** |

**一句话**：M8（M7 的跨页原始 shader 读写 + indexed DRED 上下文 + 本轮新增的原始表视图地址预检）在本机 V100 上**仍未把原生 BVH builder 送过首个世界提交**；新增 / 观察到的变化是 raw-memory 放行 bind 由 19 → **21**（新增 2 个哈希）、lookup 由 6 → **7** 个唯一哈希、builder CPU 调用由 build 14 + rehydrate 3 变为 **build 16 + rehydrate 1**，但 DRED 侧 **indexed 上下文命中 0**、marker 计数仍不一致（差额由 415 → 581），**仍不能把停住点归因到单条 dispatch / 单个 kernel**。本轮**没有任何 screen-space 回退、清洁 miss 或 builder 回执被当作成功**；M8 的 builder-only 未成功，更不是 BVH SSGI 集成成功。

---

## 1. 候选与制品核验

| 项 | 期望 / 要求 | 实际 | 一致 |
|---|---|---|---|
| Wrapper commit | `8f21481dfc429dc97237f858666f6529f37919e8` | `candidate092.json`：`hardware_test_wrapper=8f21481d…9e8`（Full Windows CI run `51917293559`，workflow “Isolated maintenance 8 raw table address preflight”，`conclusion=success`，headSha `5a41080f70452f4cb357f91c532d139e6c1ddca6`） | 是 |
| Artifact | `17900628519` | 外层 `artifact-m8.zip`，**59,747,834 B**，SHA256 `58de50c868f9684b0b31f2b8245bd4706fce6416843e76fdd0cc946b8244514b`（3 项：`vodka-candidate/dist/vodka-win64.zip`、`vodka-candidate/dist/SHA256SUMS.txt`、`candidate092.json`） | 是 |
| 内部 ZIP SHA256 | `8626c31eeb88b102add1ddceb265160e37dc29c25de9cb59d3d86a535d367afc` | `vodka-win64.zip`，**59,851,133 B**，360 项，解压 104,394,496 B，SHA256 `8626c31e…7afc`；与包内 `SHA256SUMS.txt` 行 `8626c31e…7afc  vodka-win64.zip` 一致 | 是 |
| BUILD-ID | `931933fd8dc7-20261226075105` | 包内 `BUILD-ID.txt`（28 B，sha256 `1cc4b4af…3a55`）与已解压 `play/BUILD-ID.txt` 逐字一致 | 是 |
| 源码树 / 提交 | tree `9e78da08bfc59d64ca428cf7a873a1d50e777b2e` | `candidate092.json`：`source_tree=9e78da08…b2e`、`source_commit=931933fd8dc7db7d8b3e9175a50a2891277a6b95`、`maintenance_stage=isolated-v100-retest-raw-table-address`、`hardware_test_base=672fe976891266f8ba6cb09692e0de0b544d7167`（即 M7 tree）、`base_source_tree=af3624dd…`、`upstream_commit=330ec304…`、`composite_tree=c2771b41…`、`overlay_sha256=12544aea…`、`uncompressed_sha256=8c42606e…`、`parts=13`、`candidate=true`、`production_ready=false`、`shader_cache_identity=source-only`、`post_patches=129` | 是 |
| EXE | 39,964,672 B，`d54b01e9c511d4eef688b0286e6afcf10a231bfc24309c1c0f5d399f560e5112` | 实测一致；README 记录 PDB GUID/Age `a6f85975-2348-4b32-9b73-ac882f6ab3fc/1` 与 EXE 匹配 | 是 |
| 启动器 | 21,387,776 B，`ab0b9238fa292114a177cb66ec6e710369f0911428637a42bd8b8daafdec8c72` | 实测一致 | 是 |
| 着色器 | 342 文件 | `shader-replace/` **342**（258 `.dxil`、7 `.interface`、64 `.views`、3 `.cbvs`、3 `.srvs`、3 `.tsrvs`、4 `.tuavs`；子目录 `heap-2097152` 98、`no-ray` 28、`no-ray64` 26、`wave64` 6、`nvidia-od` 2），全部来自本包 | 是 |
| 脚本 | `scripts/get-runtimes.ps1` 16,210 B | `3acfcedc…7954`（与 M6 模板逐字节相同） | 是 |
| 包内说明 | `README.md` | sha256 `e2a066dc19f1f03f61ecd6549ca1c4abec463225ec30e8d88bec5f3329a0339d` | 说明 |
| 符号制品 | `17900758583`（27,554,672 B） | **未下载**；PDB 哈希/GUID 取自 `research/maintenance-7/README.md` 记录 | 说明 |

**本候选的补丁构成**（`candidate092.json` `post_patches` 末 4 条，129 = M6 的 126 + 3）：`maintenance-directory-and-builder-marker.patch`（M6 已含）、**`maintenance-indexed-context.patch`**（M7：indexed DRED 1.2 上下文串 + `pair_dred_markers` 路径）、**`maintenance-raw-page-crossing.patch`**（M7：跨页原始 shader 读写）、**`maintenance-raw-table-view.patch`**（M8 新增：原始表视图地址预检）。M8 相对 M7（tree `672fe976…`）只多最后一项；M7 的旧包（run `51916128544`）已被取代，**本轮未重复**。

`maintenance-raw-table-view.patch`（`research/raw-table-view-preflight/raw-table-view.patch.gz`，解压 9,794 B）要点：`draw.rs` 的 `State::memory_ready` 增加 `user_data` 参数，用 `memory::capture_view_addresses(user_data, |slot, dword| self.raw_view_address(...))` 按 `USER_VIEW_ADDRESS` 精确请求抓取 `(slot, table dword)` 快照并传给 `memory::ready`；`raw_view_address` 把 `Root::Table(table)` 的 `table + dword*4` 改为 `checked_add`；原始绑定命中 `Ready::view_address` 后高/低 dword 均取自同一快照，不再重读可变描述符表。**补丁中没有任何新增日志语句**（无 `warn!`/`info!`/`error!`/`trace!`），因此 M8 的这项改动在 `err.txt` 中**没有专属可观察行**，只能由 raw-memory 放行行数/哈希集合与挂死行为间接观察；`once!(…)` 的旧告警 `buffer view address: a shader takes it of a view that is not there, it reads 0` 本轮出现 **1 次**（10:18:17.294Z，`slot=1 dword=8 view=Some(Shader(0, Some([0, 11, 5768, 0, 1541936640, 9, 0, 0, 0, 0])))`，位于 builder 调用之后、挂死之前），本轮无法判断它是否与表视图预检有关。

`means`：外层/内层/EXE/启动器/着色器/BUILD-ID 全部来自本包；第三方运行时 DLL（D3D12 Agility、dlss、fsr、mfg、streamline、xess、SDL3.dll、`bindings.ini`）由本包 `scripts/get-runtimes.ps1` 自行拉取并验签（D3D12 1.620.2、DLSS 310.9.16、Streamline 2.14.16、MFG-Unlocker 1.7.3、FidelityFX SDK 2.4.0、XeSS SDK 3.0.2、SDL3 3.4.20），未混用旧模板。详见 `build-info.json`、`artifact/verification.txt`、`artifact/candidate092.json`。

---

## 2. 隔离与方法

- **独立目录**：`C:\v100-work-m8\bvh-m8`（`play/` 为本包解压 + 运行时；`runs/bvh1/` 正式运行；`logs/`；**不在** `D:\GTA6.CYBERLEEK\test-1225` 下，未与 M6 的 `C:\v100-work-m6\g4-bvh-build-probe` 共享 `play/`、`runs/`、`logs/`、`cache/`）。
- **独立缓存**：`bvh-m8\cache` 为 junction，指向 `C:\v100-caches\m8-bvh-m8`（新目录）。
- **独立存档副本**：`harness2.py`（由 `test-1225/tools/harness.py` 复制，仅把 `root = os.path.join(BASE, args.root)` 改为 `root = args.root` 以支持绝对隔离根）把共享只读主本 `test-1225/shared/data-master` 复制为本轮自己的 `runs/bvh1/data`（`7952987A`）；**原游戏目录与共享存档未写入**。
- **启动与公共环境**（`harness2.py` 固定）：`C:\v100-work-m8\bvh-m8\play\vodka.exe run --execute --console series-s --card-budget 14848 <GTA6.Xbox.v1.0.2.1-CYBERLEEK>\game_scarlett_master.exe`；清除父进程全部 `LARP_*`/`LMB_*` 后设 `LARP_HOME`、`LARP_DATA_DIR`、`LARP_GAME_DIR`、`LARP_CACHE_DIR=<root>\cache`、`LARP_SHADER_REPLACE=<root>\play\shader-replace`、`LARP_XESS_PATH`、`LARP_FSR_PATH`、`LARP_ADAPTER=V100`、`LARP_ALLOW_NO_RT=1`、`LARP_SKIP_SHADOW_MESH=0`、`LARP_PROMPTS=auto`、`LARP_DSP_REVERB=1`、`LARP_LANGUAGE=zh-CN`、`LARP_LAZY_PIPELINES=1`、`LARP_FRAME_GENERATION=off`、`LARP_DISPLAY_MODE=windowed`、`LARP_BENCH_CSV=runs\<tag>\bench.csv`、`LARP_LOG=info`；带 `--focus`（启动后置前窗并补发 Enter）。
- **BVH 轮 extras**（`timeline.json.extras` 原文，共 27 项，逐项见 `evidence/extras-bvh1.txt`）：
  `LARP_RT=off; LARP_RT_MISS=1; LARP_ALLOW_NO_RT=1; LARP_AMBIENT_{EXACT_DEPTH,WORLD_VISIBILITY,WORLD_DIFFUSE,WORLD_CACHE,SSGI_BITMASK,SSGI_BVH_REQUESTS,HISTORY,ONCE,STABLE,TINTED_FILL,REFLECTION_CONFIDENCE}=0; LARP_TITLE_BVH_SSGI=0; LARP_TITLE_BVH_QUERY_STATS=0; LARP_TITLE_BVH_BUILD_PROBE=1; LARP_TITLE_BVH_FULL_CAPTURE=0; LARP_TITLE_BVH_HEADER_PROBE=0; LARP_TITLE_BVH_RELAXED_SUBMIT=0; LARP_SOFTWARE_BVH_CAPTURE_STATS=0; LARP_D3D12_DRED=hw; LARP_TITLE_BVH_DRED_MARKERS=1; LARP_UPSCALER=xess; LARP_FRAME_GENERATION=off; LARP_BENCH_CPU=1`
  —— 与要求逐项一致（沿用 M6 的 V100 NoMesh 环境，另加 `BUILD_PROBE=1`、`FULL_CAPTURE=0`、`SSGI=0`、`DRED=hw`、`DRED_MARKERS=1`、XeSS Balanced、FG off）。日志确认 `settings.ini` 的 `upscaler_mode=balanced` 生效（`settings … frame_generation=off (LARP_FRAME_GENERATION)`、`upscaler=xess (LARP_UPSCALER)`）；未设 `LARP_XESS_FG`、未设 `RELAXED_SUBMIT`/`HEADER_PROBE`/`FULL_CAPTURE` 等放宽开关（`LARP_RT=off` 与 `LARP_ALLOW_NO_RT=1` 是 V100 无 RT 硬件的固定运行前提，与 M6 相同；`AMBIENT_*=0` 与 `SSGI=0` 是关闭实验光照的固定集合）。日志出现 `sendprep bypass refused; using strict retirement path`。
- **两次启动的如实披露**（`launches`，详见 `evidence/attempt0-title-only.md`）：
  1. **`attempt0-title-only`（2026-12-26T10:10:27Z，pid 5392，非 compose 计数）**：首次调用 `harness2.py` 时**漏带 `--focus`**，Enter 只以 `PostMessage` 发送（`enters=95`），标题窗口未接收按键；`show` 记录中**没有 `foreground_ok`**。整段 400 s 停在标题画面（标题 +7.3 s 到达；`bench.csv` 22,743 帧标题/加载期帧），**从未进入世界、从未触发 builder 调用路径**（仅启动期 53 条 `queued spilled compute pipeline`，**0** 条 `native BVH pipeline lookup`、**0** 条 raw-memory 放行、**0** 条 `device removed`/DRED）；`--start-timeout 400` 超时后由 `taskkill` 结束（`rc=None`，`total_seconds=405.2`）。**这不是 GPU 挂死，也不是 builder 测试**，日志完整归档在 `C:\v100-work-m8\bvh-m8\logs\attempt0-title-only\`。
  2. **`bvh1`（2026-12-26T10:17:32Z，pid 36576）**：带 `--focus` 的唯一一次 builder-only 有效测试，`foreground_ok=true`、`enters=11`，进入世界加载并在首个世界提交上挂死。**挂死后立即停止，未重试**（builder-only 有效轮次 = 1/1）。
- **GPU 检查（不杀训练、不并行、不占其它 GPU）**：`pre-gpu.txt`（UTC `2026-12-26T10:10:19Z`，测试前）：`Tesla V100-SXM2-16GB, 88 MiB, 16384 MiB, 0 %`；compute apps 仅 PID 2252 `EpicGamesLauncher.exe`、PID 3620 `EOSOverlayRenderer-Win64-Shipping.exe`（均 `[N/A]`）→ **无量化/计算训练占用**，按指示继续，未终止任何进程；`gpu-procs.txt` 在 launch/end 采样均为同样两个进程。`gpu.csv` 26 采样：显存峰值 **6623 MiB**（挂起段 util 100%、功耗峰值 62.18 W、温度 45 °C；空载 30.72 W），进程退出后回到 **88 MiB**。
- **停止规则与顺序**：先做 M8（本报告），**未与 MVFG 并行**、未同时启动两个包；未运行 E1/E2（按要求不重跑此前失败且未修改的 E1/E2）；未发布任何版本/标签；未上传游戏文件。轮次参数 `--warmup 10 --measure 30`（仅影响进世界后的测量，本轮未进世界）。

---

## 3. BVH builder-only 探针（`bvh-m8/runs/bvh1`）

### 3.1 运行时间线与实际退出状态

| 时刻 (UTC) | 事件 |
|---|---|
| 10:10:19 | 测试前 GPU 进程/显存采样（`pre-gpu.txt`；无量化训练） |
| 10:10:27 → 10:17:2x | **attempt0（无 `--focus`，未进世界、未触发 builder，非挂死）**：400 s 超时结束，归档见 `evidence/attempt0-title-only.md` |
| 10:17:32 | **bvh1 启动**（`launch_time=2026-12-26T10:17:32Z`，pid 36576；`--focus`，`foreground_ok=true`） |
| 10:17:33.284135 | `WARN larp_gpu::bvh: experimental native title BVH builder probe: original calls and allocations preserved; raw rendering walkers disabled`（探针启用） |
| 10:17:33.292533 | `INFO larp_gpu::host: DRED indexed builder breadcrumb contexts requested`（**M7 indexed 上下文已请求**） |
| 10:17:33.292543 | `INFO larp_gpu::host: device-removed data (DRED) on (LARP_D3D12_DRED): auto-breadcrumbs and page faults are recorded…`（DRED 硬件已启用；无 “not a switch word” 警告） |
| 10:17:37.10 起 | 53 条 `native title BVH builder probe: queued spilled compute pipeline shader=…`（52 唯一） |
| 标题 +6.7 s | 标题画面到达（`title_seconds=6.7`，`title_elapsed_us=1061893`）；之后 11 次 Enter（`enters=11`） |
| 10:18:14.947332 – 10:18:15.127677 | builder 调用集中完成：`native BVH pipeline lookup … ready=true` 18 行（7 唯一哈希）、`direct compute dispatch recorded=true reason="recorded"` 18 行、`verified spilled builder raw-memory bind allowed …` 21 行、`native title builder CPU call returned; GPU completion not established` 17 行（**0.180 s 内全部返回**，但无 GPU 完成回执） |
| 10:18:17.294555 | 1 条旧告警 `buffer view address: a shader takes it of a view that is not there, it reads 0 slot=1 dword=8 view=Some(Shader(0, …))`（一次性 `once!`） |
| 10:18:23.539334 | `native title BVH: sendprep bypass refused; using strict retirement path`（严格路径在位） |
| 10:18:34.974554 | `stall: no frame begun; every thread's stack follows (said once)`；`stall: no frame begun for 20 s (frame 1309); probing_driver_cache=false; the submitting thread is between submissions (of 0 lists) for 3613.1 ms; 2 threads of ours noted a wait…`（线程 `36164 "larp-relay"` `CardWait 0x0 3612 ms`、`36108 ""` `LineWait 0xa 3612 ms`） |
| 10:18:34.974815 | `freeze: frame 1309 has not ended after 20065 ms; … CardWait 3612 ms, LineWait 3612 ms, PipelineWait 2607 ms ×7 (larp-list-0..7); pipelines waiting: most 186; card memory 6444 MB used of 15376 MB; free RAM at the least 1548 MB` |
| 10:18:36.363939 | `card wait 1: the relay not finished after 5 s; it waits for the graphics queue to reach 5529; graphics queue reached 5528 of 5529 wanted; compute queue reached 0 of 0 wanted; copy queue reached 1666 of 1666 wanted; last cross-queue waits: graphics for compute 0, compute for graphics 0; submissions started 5238, finished 5237` |
| 10:18:36.363951 | `card wait: graphics queue copy dependency at first blocked sample: fence 1666 (reached 1666)` |
| 10:18:46.929943 | `ERROR larp_gpu::host: device removal: collecting DRED data` |
| 10:18:46.931534 | `ERROR larp_gpu::host: host GPU device removed while waiting for the relay; breadcrumbs (done/count, list) [**87** 项]; a list stopped at command **11423** of **15360** (op 6 Dispatch), current list **13**, id **8785**, pipelines [**33** 条 compute], marker count mismatch (**6965** runtime, **7546** recorded), indexed DRED builder contexts matched: **0**, commands **11360..11424** between its barriers: …` |
| 10:18:46.9316 | 30 条 `in the line at the failure, submission 5238 (graphics queue, fence 5529), list N of 30 as they run: pipelines […]`（N=0..29） |
| 10:18:46.93 | 进程退出（`harness.log`：`process exited early rc=2289696773`；`done rc=2289696773 total=80.0s`），`total_seconds=80.0`，`world_seconds` 缺失 |

- **实际退出状态**：`rc=2289696773`（`0x887A0005`，`DXGI_ERROR_DEVICE_REMOVED`）；移除原因 `device removed: GPU 不响应更多的命令，最为可能的原因是调用应用程序传递了无效的命令。 (0x887A0006)`。`err.txt` 末 `larp: host GPU failure: host GPU device removed while waiting for the relay; …` 行随 `crashes.log` 记录本轮 pid 36576 的 **3 个 block**（unix `1798280326`，见 `evidence/bvh1-crash-block-this-run.txt`）。
- **没有进入世界**：`world_seconds` 为空、无世界内 FPS/显存/截图；`bench.csv` **1,301 条数据行**全部为标题/加载期帧（末行 `native_present_ok_total=1302`、`generated_present_ok_total=0`、`present_nonzero_total=0`），**不作为性能结论**。
- **无异常类崩溃**：`unhandled exception` 0 条、无 DRED fault 行；`stalls.log` 5 条（frame 2556 20 s、2486 20 s、2604 20 s、2604 **60 s / 50185.9 ms**、1309 20 s / 3613.1 ms）。

### 3.2 builder 活动（严格退休路径，探针生效）

| 日志事件 | 行数（唯一值） |
|---|---|
| `native title BVH builder probe: queued spilled compute pipeline shader=…` | 53（**52** 唯一） |
| `native title BVH: verified spilled builder raw-memory bind allowed; ordinary walker guards retained hash="…"` | **21**（21 唯一，**21 ⊆ 52 spilled**）；其中 **19 个**同时是停住 list 的管线，**2 个新哈希** `5062bc7a48e842f8`、`5279ae36796c31fc` **不在**停住 list 的 33 条管线内（M6：19 个、19/19 全在停住 list） |
| `native BVH pipeline lookup; … ready=true` | **18**（**7 个唯一哈希**：`162216b9cfd91aaf`、`28918b7150a7aad5`、`3b90165a77d95cdf`、`3cea4534bbc15632`、`caa78b8ca62bc3d6`、`cb9647e77864cb3a`、`f6e47efa50226beb`；`count` 1,2,…,8,16,…,8192、`ready=true`；全部 ⊆ spilled）（M6：17 行 6 唯一） |
| `native title BVH direct compute dispatch recorded=true` | **18**（`reason="recorded"`）（M6：17） |
| `native title builder CPU call returned; GPU completion not established` | **17**：`kind="build"` **16** 次（call 1–15 各 `count=16`，call 16 `count=5`）+ `kind="rehydrate"` **1** 次（call 32，`count=16`）；全部 `allocation_count=8 allocation_epoch=8 ledger_invalid=false`（M6：build 14 + rehydrate 3） |
| `native title BVH: sendprep bypass refused; using strict retirement path` | 1 |
| `native title BVH exact CPU TLAS input receipt` / `native title BVH submission landed` / `native BVH SSGI exact diffuse trace receipts` / `scene_ready` / `known_opaque_hits` / `SSGI partial native BVH opaque occlusion dispatched` / `native BVH SSGI query GPU readback` | 0 / 0 / 0 / 0 / 0 / 0 / 0 |
| `buffer view address: a shader takes it of a view that is not there, it reads 0` | 1（10:18:17.294Z，见 §1 说明） |

- 21 个 raw-memory 放行哈希中 **4 个**（`162216b9…`、`3cea4534…`、`cb9647e7…`、`f6e47efa…`）出现在 7 个 lookup 唯一哈希里，**17 个没有 lookup 行**；lookup 有 **3 个**哈希不在 raw-memory 集（`28918b7150a7aad5`、`3b90165a77d95cdf`、`caa78b8ca62bc3d6`，均为 spilled 成员）。
- 17 次 builder CPU 调用全部只走到 “CPU call returned; **GPU completion not established**”，**没有任何完成回执**；`SSGI=0`、`FULL_CAPTURE=0`，因此不存在 TLAS 源/预算、diffuse 或 scene_ready 证据。
- **与 M6 相比的可见差异**：raw-memory 放行 19 → **21**（新增 `5062bc7a48e842f8`、`5279ae36796c31fc`，原 19 个一个不少）；lookup 唯一哈希 6 → **7**（新出现 `162216b9cfd91aaf`、`caa78b8ca62bc3d6`、`cb9647e77864cb3a`；不再出现 `198f6dfd2b81bcea`、`4b5aedc0e96b0770`）；CPU 调用组合由 build 14 + rehydrate 3 → **build 16 + rehydrate 1**。这些差异来自 M7/M8 三项新补丁与不同停住点（list 10→13、提交 14766→5238）的**共同作用**；由于 M7/M8 补丁无日志语句、且只跑了一次，**无法把任一差异单独归给表视图预检**。

### 3.3 DRED 证据（原文行见 `evidence/bvh1-builder-dred-lines.txt`，结构化见 `evidence/bvh1-builder-dred-evidence.json`）

1. **DRED breadcrumbs**：设备移除行携带 **87** 条 `done/count, list` 节点。唯一被点名为“停住”的 list 是：
   `; a list stopped at command 11423 of 15360 (op 6 Dispatch), current list 13, id 8785, pipelines ["[compute ced45910ad577dcb]", …, 共 33 条 compute], …`
   - 这 33 条 compute 中：**26 条属于本轮 52 个 spilled builder 哈希**；**19 条属于本轮 21 个 raw-memory 放行哈希（19/21）**；**7 条不属于 spilled 集**：`ced45910ad577dcb`、`e06a21f3cea46973`、`3cf39f4495b908d0`、`8f9eb68d0c6dd5cf`、`dd24ff46af3ae6ee`、`969c1cef8b783b39`、`e30970f1727063fd`。
   - `in the line at the failure` 的 list 13（14 of 30）管线表与上述 33 条一致。
2. **marker 记录、配对拒绝与 indexed 上下文未命中（M7/M8 核心新证据）**：
   - `notes` 已记录：停住 list 13 共 **7546 条 note**；该 list 末尾的 `list 13 of 30, of its 7546: native-list direct dispatch [compute e30970f1727063fd] group_base=0 groups=1x1x1 builder=false [recording=8785]` 在两条失败摘要中各出现 6 次（共 12 次，同一内容）。
   - runtime DRED 历史中 SETMARKER 计数为 **6965**（`markers_runtime_history=6965` vs `markers_recorded_notes=7546`，**delta=581**，M6 为 7013/7428/415），`pair_dred_markers` 仍返回不一致 → 外层打印 `, marker count mismatch (6965 runtime, 7546 recorded), commands 11360..11424 between its barriers: …`。
   - **M7 新增的 indexed DRED 1.2 builder 上下文串在本轮 `matched: 0`**：日志两处（设备移除行与末尾 `larp: host GPU failure` 行）均为 `indexed DRED builder contexts matched: 0`；即 DRED 实际报告的 GPU 侧上下文串**没有**与本轮 `note_builder_dispatch` 记录匹配上，无法把停住的 Dispatch 关联到任何记录中的 builder 管线/调用。`DRED indexed builder breadcrumb contexts requested` 行存在（请求已发出），失败在“命中”而非“请求”。
   - 因此停住区间附近可展示的 **3 条 Dispatch（11419、11421、11423）全部为 `op 6 Dispatch: no marker`**（M6 展示 8 条、同样全 `no marker`）→ **无法把停住点归因到某一条 dispatch / 某个 builder kernel**。581 条差额的来源与 indexed 上下文未命中的原因，本轮未做额外复测，不作断言。
3. **list 状态**：设备移除摘要中停住 list 之后的条目原始计数 **30**（同一份 DRED 摘要在 `host GPU device removed…` 行与末尾 `larp: host GPU failure…` 行各打印一次，故为 2×15），**去重后 15 项**：list **14**（id 8928，0/2）、**15**（id 8876，0/5）、**16**（id 8929，0/2）、**17**（id 8877，0/21）、**18**（id 8930，0/2）、**19**（id 8878，0/4）、**20**（id 8931，0/2）、**21**（id 8880，0/45）、一条 **`no matching command list metadata`**（0/3）、**24**（id 8882，0/61）、**25**（id 8933，0/2）、**26**（id 8868，0/399）、**27**（id 8934，0/2）、**28**（id 8787，0/999）、**29**（id 8935，0/2）；**摘要中未出现 list 22、23 的元数据**。这 15 项全部 `no completed breadcrumbs (0/N, first op op 46 BeginCommandList), execution unconfirmed`，即尚未开始；**list 13 是唯一开始后停住的 list**（11423/15360，14/30）。由此**推断**：submission 5238 的 list 0–12 已完成，**最后完成的 list 是 list 12**；DRED 自身只点名停住 list 13 与未开始的后续条目。
4. **page fault**：DRED 报告中 **0 条** `DRED fault` / `page fault at 0x…` 行；`page fault` 一词只出现在 DRED 启用说明中。本次移除是 GPU 挂死（`0x887A0006`）而非 GPU 访问违例，**DRED 没有给出故障 VA / 分配归属**。
5. **队列 fence / card wait**：
   - `graphics queue reached 5528 of 5529 wanted; compute 0 of 0; copy 1666 of 1666; submissions started 5238, finished 5237`
   - `graphics queue copy dependency at first blocked sample: fence 1666 (reached 1666)`
   - `stall … the submitting thread is between submissions (of 0 lists) for 3613.1 ms`；`freeze: frame 1309 has not ended after 20065 ms`（frame 1309 与 builder 调用同在 10:18:14.9 开始）
   - 首个世界提交 = **submission 5238（graphics queue，fence 5529，30 lists）**；`in the line at the failure` 30 条全部为该提交的 list 0–29；停住的是 **list 13（id 8785）**。
6. **其它 list 的管线集合**（完整表见 `evidence/bvh1-builder-dred-evidence.json` 的 `in_line_at_failure` / `lists_after_stop_detail`）：list 15 含 `dede4add85d1b300`、`565cc0b38920b229`；list 17 含 `e060e18427b8cf33`、`bfad8c6743ac5977` 等 11 条 compute；list 21 含 `5af5bbc0c3267799`、`0e90505eff274aa4` 等；list 26/28 以大量 mesh/pixel 管线为主（摘要行分别有 `and 7 more` / `and 47 more` 截断，**只有 list 13 携带 26/52 spilled 与 19/21 raw-memory**，其余以普通 compute/mesh 为主）。

**判断边界**：DRED 把挂死位置收敛到世界首帧提交 5238 的 **list 13 内部一组连续 Dispatch（11360..11424 区间）**，而该 list 的 compute 管线集合覆盖 26/52 个 spilled builder 管线与 19/21 个 raw-memory 放行管线（**2 个新放行哈希不在该 list**）——这是目前最强的定位证据。但 DRED 在这段命令上 **marker 配对被拒**、**indexed builder 上下文 matched=0**、**无 page-fault VA**，同一 list 还含 7 条不属于 spilled 集合的 compute，因此**仍不能断言某个具体 builder kernel 导致了挂死**。**builder-only 未完成首个世界帧：无 builder 成功回执，更不是 BVH SSGI 集成成功。**

### 3.4 与 M5 / M6 bvh1 对照

| 项 | M5 f8f73b34 bvh1 | M6 6a53d7bb bvh1 | **M8 931933fd bvh1（本轮）** |
|---|---|---|---|
| 进世界 | 否 | 否 | **否** |
| 退出 | `0x887A0005` / 原因 `0x887A0006` | 同 | 同（`rc=2289696773`） |
| 标题到达 / 总时长 | 7.0 s / 117.8 s | 7.4 s / 123.5 s | **6.7 s / 80.0 s** |
| DRED breadcrumbs | 85 条 | 86 条 | **87 条**（+ index builder 上下文请求 1 条） |
| 停住 list | list 13（id 26081）4157/9017（14/30） | list 10（id 25549）14518/15360（11/30） | **list 13（id 8785）11423/15360（14/30）** |
| 停住 list 管线 | 26/52 spilled、19/19 raw-memory、5 条 not_spilled | 同构 26/52、19/19、5 条 | **26/52 spilled、19/21 raw-memory、7 条 not_spilled**（33 条 compute） |
| marker | 无 marker 机制 | notes 7428 / runtime 7013，差 415，配对被拒；附近 8 条 `no marker` | **notes 7546 / runtime 6965，差 581，配对被拒；附近 3 条 `no marker`；indexed DRED builder contexts matched=0** |
| page fault VA | 0 | 0 | **0** |
| 挂起提交 | 15070（fence 15375） | 14766（fence 15060） | **5238（fence 5529）** |
| `queued spilled compute pipeline` | 53 / 52 唯一 | 53 / 52 唯一 | **53 / 52 唯一** |
| raw-memory 放行 | 19 | 19 | **21（19 ⊆ 停住 list，2 个新哈希不在）** |
| lookup / dispatch recorded / builder CPU call | 17 / 17 / 17 | 17（6 唯一）/ 17 / 17（build 14 + rehydrate 3） | **18（7 唯一）/ 18 / 17（build 16 + rehydrate 1）** |
| `sendprep bypass refused` | 1 | 1 | **1** |
| TLAS 回执 / landed / diffuse / scene_ready / readback | 0 / 0 / 0 / 0 / 0 | 同 | **0 / 0 / 0 / 0 / 0** |
| 额外启动 | — | — | **attempt0 无 `--focus` 未进世界未触发 builder（非挂死），已归档披露** |

---

## 4. 限制与判断边界

- **BVH**：有效 builder-only 只跑 **1 次**（挂死后按要求立即停止，未重复挂死；`attempt0` 是漏带 `--focus` 的标题页空转，未触发 builder、不是 GPU 挂死，已如实归档）。**未完成首个世界帧**，答案是**否**。DRED 将挂死位置收敛到 submission 5238 的 list 13（11360..11424 Dispatch 区间），但 **marker 配对被拒（6965 vs 7546，差 581）**、**indexed builder 上下文 matched=0**、**无 page fault VA**，附近 3 条 Dispatch 全 `no marker`，且 list 13 还含 7 条非 spilled compute、2 个新 raw-memory 放行哈希不在该 list → **不能断言具体哪个 kernel 导致挂死**。
- **M7/M8 新改动的可观察性**：`maintenance-raw-table-view.patch`（M8 唯一新增）**不含任何日志语句**；`maintenance-indexed-context.patch` / `maintenance-raw-page-crossing.patch`（M7）在日志中只体现为 `DRED indexed builder breadcrumb contexts requested`（1 条）与 `indexed DRED builder contexts matched: 0`。raw-memory 放行 19→21、lookup 6→7、build/rehydrate 组合变化与不同停住点同时出现，**不能单独归因于表视图预检**；表视图预检是否修复了“表派生指针落到缺失目录页”的机制，本轮**既没有被证实也没有被证伪**。
- builder-only 即使进入世界也只是 builder 探针成功，**不等于 BVH SSGI 集成成功**；本轮 `SSGI=0`、`FULL_CAPTURE=0`，没有任何 screen-space 回退 / clean miss / 回执被算作成功；未采截图、未测世界画面与性能。
- 未跑 E1/E2、未重跑 M7 旧包（run `51916128544` 已被 M8 取代）、未发布任何版本/标签、未上传游戏文件；全部运行落在 `C:\v100-work-m8\bvh-m8` 与其独立缓存 `C:\v100-caches\m8-bvh-m8`，原游戏目录与共享存档只读。

---

## 5. 证据索引（均在 `tests/reports/vodka-092-v100-1225-931933fd-m8-retest/`）

| 路径 | 内容 |
|---|---|
| `REPORT.md` | 本报告 |
| `build-info.json`、`summary.json` | 候选/制品/两次启动/DRED 结构化记录 |
| `artifact/candidate092.json`、`artifact/SHA256SUMS.txt`、`artifact/BUILD-ID.txt`、`artifact/verification.txt` | 工件元数据与 SHA256 核验（外层/内层/EXE/启动器/着色器/脚本逐项） |
| `runs/bvh1/` | `err.txt`（**原始**，338,687 B，2,567 行）、`out.txt`、`timeline.json`、`bench.csv`（1,301 行，仅标题/加载期帧）、`bench.cpu.csv`、`gpu.csv`（26 采样）、`gpu-procs.txt`、`harness.log`、`pre-gpu.txt`、`stalls.log`（5 条）、`crashes.log`（原始 266,866 B，含历史条目）、`settings.ini`、`game-window.json`、`vram-observed.json` |
| `evidence/bvh1-builder-dred-evidence.json` | bvh1 builder/DRED 结构化抽取（spilled/lookup/rawmem 哈希集、CPU 调用、停住 list 全 33 条管线、去重后的 15 条后续 list、fence/card wait、时间线） |
| `evidence/bvh1-builder-dred-lines.txt` | bvh1 全部 builder/DRED/card-wait/stall/freeze/failure 行（带原始行号，319 行；ANSI 已剥离） |
| `evidence/bvh1-keyword-counts.json` | bvh1 关键字计数 |
| `evidence/bvh1-crash-block-this-run.txt` | 从 `crashes.log` 按 `process 36576` 筛出的本轮 3 个 block（unix 1798280326） |
| `evidence/extras-bvh1.txt` | BVH 轮 extras 原文（27 项） |
| `evidence/attempt0-title-only.md` | 首次启动（无 `--focus`）未进世界、未触发 builder、非 GPU 挂死的归档说明（pid 5392、400 s 超时、`rc=None`） |
| `sha256.txt` | 报告目录内全部文件（除其自身）的 SHA256 清单 |

说明：`runs/bvh1/crashes.log` 来自共享存档副本 `data/7952987A/crashes.log`，**运行前已含更早进程写入的历史条目**（`unix time` 头多 PID：20800×274、41952×260、53204×259、43944×250、32680/30816/16160 各 1 等；这些是历史记录，不是当轮失败）；**本轮 pid 36576 只有 3 个 block**，已单独筛到 `evidence/bvh1-crash-block-this-run.txt`。`stalls.log` 5 条为本轮 pid 36576 的 stall 记录。`evidence/*.txt` 为去掉终端 ANSI 颜色后的摘录；`err.txt`/`out.txt` 保持原始字节。
