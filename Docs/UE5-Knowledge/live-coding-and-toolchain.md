# Live Coding 与工具链排障（Kimi 会话经验，2026-12-09 源码复核）

> **状态：现行**｜引擎 5.8.4｜来源：Kimi Code 2026-12-01/02 会话（`Saved/scratch/kimi_assistant.md`）
> + 本仓库 2026-12-09 源码复核（`Docs/UE5-Gotchas.md` #159、`Docs/NEXT-SESSION.md` §411/§450）。
> 只收「能直接照着做」的条目；每条都写清出处和验证命令。

## 一句话结论

**Live Coding 不要模拟按键，直接发异步控制台命令 `LiveCoding.Compile`；编译错只在隐藏的
Live Coding 控制台窗口里，读不到就等于瞎猜。**

## 1．Ctrl+Alt+F11 是 RawInput 热键，合成键永远无效

- **机制**：热键监听是 `HWND_MESSAGE` 窗口 + `RegisterRawInputDevices`
  （`Engine/Source/Developer/Windows/LiveCoding/Private/LiveCodingModule2.cpp:119-139`）。
  `keybd_event` / `SendInput` 是合成事件，不产生 `WM_INPUT`，监听窗口收不到。
  **这和前台被谁占着无关**——「焦点问题」只解释用户按键去哪。
- **官方入口**：模块自己注册了异步命令 `LiveCoding.Compile`
  （`LiveCodingModule.cpp:430-435`）。
  ```python
  unreal.SystemLibrary.execute_console_command(world, "LiveCoding.Compile")
  ```
- **不要用** `LiveCoding.CompileSync`（同文件 `:437`）：它阻塞游戏线程等补丁 apply，编辑器会卡住。
- **工具**：`bash Tools/live_compile.sh`（`live_compile.ps1` 只是转发器）。
- **验证**：
  ```bash
  bash Tools/live_compile.sh
  # 期望：requesting LiveCoding.Compile (async) → Starting Live Coding compile. → Live coding succeeded；exit 0
  # 实测 11–14 s，DLL 时间戳不变（Live Coding 只改内存）
  ```
- **判据是日志行，不是 DLL 时间戳。**

## 2．编译失败时，真错误只在 Live Coding 控制台窗口里

- **现象**：日志只有 `Live coding failed, please see Live console for more information`，
  真正的 C++ 错误（例如 `FMath::IsInfinite` 不存在、`FQuat` 二义）在控制台窗口里。
- **读法（2026-12-12 起入库）**：`powershell -ExecutionPolicy Bypass -File Tools\live_coding_console.ps1`
  —— 先 attach 到 `LiveCodingConsole` 的控制台把屏幕缓冲读成**文本**（可直接 grep `error C`），
  再用 `PrintWindow` 存一张 PNG；`SW_SHOWNA` 显示、**不抢焦点**。
  输出：`PROCESS pid=…` / `TEXT_LINES n` + 文本 / `SAVED …png`。
- **更快的单文件验证**：`.lc.rsp` 里的参数 + `cl.exe` 单文件编译
  （`Saved/scratch/compile_lc_test2.bat`，仍在 Saved，未入库），几分钟一轮，不用等编辑器。
- **纪律**：连续两次同一条 Live Coding 失败 → 停下来读窗口，不要继续改代码重试。

## 3．「编辑器无声退出」要分清是外部终止还是崩溃

Kimi 2026-12-01 的判定链（可复用）：

1. 日志最后一行是什么？有 `LogExit` 吗？
2. `Saved/Crashes/` 有新目录吗？
3. Windows 事件日志有 WER 记录吗？

**三条都没有 = 进程被外部终止**（人关了 / 被别的程序杀），**不是崩溃**。
当时的结论就是「人在机器上操作、手动关了编辑器」。写进文档时要写「未查明/外部终止」，
不要写成「崩溃」——这决定下一步是查 bug 还是问人。

## 4．编辑器里跑动画/蒙皮的已知限制

- **临时世界跑动画会断言**：`RefreshBoneTransforms()` 走 `GetWorldContext` 路径，
  在自建临时世界里会命中引擎断言（Kimi 实测：断言崩在自己代码第 166 行）。
  → 要在**真实世界**（PIE 或编辑器关卡）里验证，不要在 `NewObject` 的临时世界硬跑。
- **官方 CPU 蒙皮路径**（可离线导出、无需渲染）：
  `USkinnedMeshComponent::GetCurrentRefToLocalMatrices(...)` +
  `ComputeSkinnedPositions(...)`；单节点动画钉在 `t=0`（`playrate=0`、无循环、无 LeaderPose）最稳。
- **数据事实**：UE 5.8.4 的 CPU 蒙皮与离线 glTF 独立采样在 t=0 **一致到亚毫米**
  （Kimi 实测，900 顶点 / 95 骨骼）。所以「绑定对不上」先查**导出器的 IBM**，不要先怀疑引擎。

## 5．蒙皮对账方法（可复用到任何 网格→glTF→UE 链路）

1. **指纹** = 绑定位置 + 影响骨骼集合（UE 骨名空格→连字符规范化），不靠顶点序号；
   实测 glTF 顶点集是 UE render 顶点集的**超集**，1:1 注入，覆盖 900/900。
2. **坐标候选竞争**：排列 × 符号 × 倍率 = 96 种，取**唯一全中**的那个
   （本工程 `(x,z,y)×100`，米→厘米）；用绑定残差做判据，不靠肉眼。
3. **IBM 一定要验仿射性**：本工程 96 个 IBM 末行全是 `(-107.86, 3.01, -4.47, 1)`、
   平移槽全零 → 非仿射齐次乘法**不结合**，`(G×IBM)×b ≠ G×(IBM×b)`（实测差 22 倍）。
   **取仿射部分后**离线蒙皮才和引擎逐顶点一致。
   根因是导出器写出的 IBM 不符合 glTF 规范（缺平移），不是引擎、也不是资产损坏。
4. **权重噪声**：量化后 max diff ~0.002，别把它当映射错误；先配对、后验权重。

## 6．卡点报告格式（人要求的停手方式，照抄）

同一个官方路径失败两次、或诊断不出原因时，停手发一条，包含五段：

1. **官方路径与出处**（源码文件:行 / 文档链接）；
2. **我做了什么**（命令/调用/参数，逐条）；
3. **证据**（日志行、退出码、截图路径）；
4. **原因 2–3 个，按可能性排序**；
5. **建议下一步 A / B**（给推荐）。

2026-12-01 的实例就是靠这个格式转危为安：热键五次无效 → 报告 → 人拍板走 A →
查出真因是代码编译错 + 后来定位 RawInput 机制。

## 7．门禁相关的两条实务

- `py Tools/editor_restart.py --reason "..."` **理由里不能出现 "compile"**（会被拒）；
  重启理由要写真实原因（例：类布局变化、修复验证需要编辑器）。
- Live Coding 不能在 PIE 中打补丁：`live_compile.sh` 已经先 `StopPIE`。

## 反例（不要这样做）

- ❌ 用 `keybd_event`/`SendInput` 模拟 Ctrl+Alt+F11，然后等 180 s —— 永远等不到。
- ❌ 把 `Live coding failed` 当成环境问题，反复重启编辑器 —— 先读控制台窗口。
- ❌ 把「日志戛然而止」写成「崩溃」—— 先查 Crash 目录和 WER。
- ❌ 在临时世界里跑 `RefreshBoneTransforms()` 验证姿态。

## 待复核

- [ ] 引擎升级到 5.9 时复核 `LiveCodingModule2.cpp:119-139` 与 `LiveCodingModule.cpp:430-437` 的行号；
- [x] ~~`unhide_lc_console.ps1` 在 `Saved/` 下会被清理规则删~~ → 2026-12-12 已入库为
      `Tools/live_coding_console.ps1`（owner 同意），并去掉 `ConDump.dll` 依赖；
- [ ] `Tools/live_coding_console.ps1` 的文本/截图路径只用 `cmd`、`explorer` 窗口自测过，
      **还没在真实的 `Live coding failed` 上跑过**（第一次真失败时补这条验证）。
