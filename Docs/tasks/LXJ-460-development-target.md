# 任务卡：LXJ-460（修 Development 游戏 target 编译）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`ready`；基线提交：`c004eeb`。派发依据：LXJ-459 的发现 3，owner 2026-12-12
> “ok, 同意，继续”（同意按建议顺序先修它）。
> 交接预算：默认不超过 15 行，完整证据写磁盘并给路径。

## 唯一目标

让 **`LingXuJie` 的 Development 游戏 target 编得过**：
`Build.bat LingXuJie Win64 Development` exit 0（当前在
`Private/Tests/LXJUpperBodySkinningDiagnostic.cpp` 失败），且 Editor target 行为不变
（Live Coding 仍成功、测试仍存在）。

## 先读

- `Saved/Logs/package_build_game.log`（LXJ-459 第一次 Development 打包失败的完整报错）。
- `Docs/tasks/LXJ-459-shipping-package-verify.md` 结果节「发现 3」。
- `Source/LingXuJie/Private/Tests/LXJUpperBodySkinningDiagnostic.cpp`。

## 官方 UE 机制三问（实现前必须按官方做）

1. **官方机制/源码位置**：`USkeletalMesh::GetImportedModel()` 在
   `Engine/Classes/Engine/SkeletalMesh.h:704`，整段在 `#if WITH_EDITORONLY_DATA`（`:699-720`）里；
   `FSkeletalMeshModel` / `FSkeletalMeshLODModel` 同属编辑器专用数据。
   非编辑器 target（Development/Shipping game）`WITH_EDITORONLY_DATA=0`，所以这些类型/方法**不存在**。
2. **官方叫什么**：`WITH_EDITORONLY_DATA` / `WITH_EDITOR`；自动化测试用 `WITH_DEV_AUTOMATION_TESTS` 包住，
   但**还需要** `WITH_EDITOR` 才能用编辑器专用数据。官方写法是两者同时判。
3. **我们与官方的差**：本文件只写了 `#if WITH_DEV_AUTOMATION_TESTS`（第 20 行），没有判
   `WITH_EDITOR`；Editor target 能过（`WITH_EDITOR=1`），Development game target 就炸在
   `C2039 GetImportedModel` + 一串 `C2027 undefined FSkeletalMeshModel`，
   后面还有级联的 `Printf C7595`（类型推不出来）。

## 允许修改

- `Source/LingXuJie/Private/Tests/LXJUpperBodySkinningDiagnostic.cpp`：**只改条件编译 guard**，
  不改测试逻辑、不改输出 JSON、不改调用。
- 文档：本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/UE5-Gotchas.md`。

## 禁止

- 不删测试、不把它挪出模块、不改 `Build.cs` 的模块依赖；不用 `#if 0` 之类的临时屏蔽。
- 不改 LXJ-459 的 Shipping 包与 Source 里其它文件；不关编辑器（本次验证不需要）。
- 不把“能编”写成“测试跑过”——本卡只验证编译。

## 执行步骤

1. 把文件顶部的 guard 从 `#if WITH_DEV_AUTOMATION_TESTS` 改成
   `#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR`（文件尾 `#endif` 注释同步），
   并在注释里写明原因与失败报错。
2. 验证 Development game target：
   `Build.bat LingXuJie Win64 Development -Project=... -WaitMutex -NoHotReloadFromIDE` → `Result: Succeeded`。
   （实测：编辑器开着、空闲时也能编；`-WaitMutex` 等的是 UBT 单实例不是编辑器，见 gotcha #161。）
3. 验证 Editor target 不变：`powershell -File Tools\live_compile.ps1` → `Live coding succeeded`。
4. 收尾：写本卡结果 + `NEXT-SESSION` 第 481 节 + `current.json`，`git commit`。

## 验收命令与期望

```bash
py Tools/preflight.py                     # PREFLIGHT: ready
& "C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\Build.bat" LingXuJie Win64 Development `
    "-Project=C:\Users\tk\Desktop\lingxujie\LingXuJie.uproject" -WaitMutex -NoHotReloadFromIDE
# [1/4] Compile LXJUpperBodySkinningDiagnostic.cpp ... [4/4] WriteMetadata LingXuJie.target
# Result: Succeeded        （约 30 s）
powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1
# Live coding succeeded     （编辑器 target 仍能编，测试仍在）
```

## 覆盖范围与盲区

- 覆盖：Development 游戏 target 的**编译**（之前 0 个成功记录），Editor target 的 Live Coding 编译。
- 盲区：不证明 Development **包**能 cook/打包（本次没跑 Package.ps1 -Config Development）；
  不证明该诊断测试能跑通（运行它要 editor + 资产，超出本卡）；不覆盖 Shipping（LXJ-459 已验证）。

## 止损

同一问题两轮没有新证据就停，保留 `Saved/Logs/` 里的构建日志与报错行，写卡点报告。
不得用删测试/改 Build.cs 依赖掩盖。

## 交接

- 完成后更新 `Docs/NEXT-SESSION.md` 最新节 + `Docs/workflow/current.json`，再 `git commit`；
  未提交不算完成。
- 只返回：提交号、改动文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（2026-12-12 完成）

**状态：完成（Development 游戏 target `Result: Succeeded`；Editor target Live Coding 仍成功）。**

改动只有**条件编译 guard**：文件第 20 行 `#if WITH_DEV_AUTOMATION_TESTS` →
`#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR`（尾部 `#endif` 注释同步），并加 4 行注释写明
`GetImportedModel`/`FSkeletalMeshModel` 属于 `WITH_EDITORONLY_DATA` 与 2026-12-12 的失败报错。
测试逻辑、输出 JSON、调用一律未动。

### 实测（可复制）

```bash
& "C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\Build.bat" LingXuJie Win64 Development `
    "-Project=C:\Users\tk\Desktop\lingxujie\LingXuJie.uproject" -WaitMutex -NoHotReloadFromIDE
# [1/4] Compile [x64] LXJUpperBodySkinningDiagnostic.cpp
# [2/4] Compile [x64] Module.LingXuJie.cpp
# [3/4] Link [x64] LingXuJie.exe
# [4/4] WriteMetadata LingXuJie.target
# Output binary: ...\Binaries\Win64\LingXuJie.exe
# Result: Succeeded          Total execution time: 29.43 seconds

powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1
# [16:45:09] requesting LiveCoding.Compile
# Live coding succeeded      （module mtime 未变，符合 Live Coding 只在内存打补丁）
```

### 与卡片的偏差

- 无功能偏差；额外加了 4 行注释（卡允许改 guard，注释用于说明为什么必须判 `WITH_EDITOR`）。
- **编辑器全程没关**：`-WaitMutex` 等的是 UBT 单实例，不是编辑器（`GlobalOptions.cs:75` /
  `UnrealBuildTool.cs:447`）；实测编辑器开着、空闲时 29 s 编过。此结论已记 gotcha #161，
  但**只适用于编译**，cook/打包是否能在编辑器开着时跑没有验证。

### 覆盖与盲区

- 覆盖：Development 游戏 target 从“编不过”到 `Result: Succeeded`；Editor target 仍能 Live Coding。
- 盲区：没跑 `Package.ps1 -Config Development`（不证明 Development 包能 cook/打包）；
  没运行该诊断测试本身（要 editor + 资产）；Shipping 由 LXJ-459 单独覆盖。

