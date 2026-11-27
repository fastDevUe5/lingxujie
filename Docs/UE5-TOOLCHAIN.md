# UE5 工具链审计（2026-11-27）

> 上一份 `UE5-PRACTICES-AUDIT.md` 看的是"引擎功能用没用对"；这一份看的是**迭代方式**：
> 我们每天重复的动作里，哪些是官方有更好做法的。只列能量化的。

## 0. 结论

| 项 | 状态 |
| --- | --- |
| **导入缓存** | ✅ 已落地：重建 **150 s → 22 s** |
| 证据截图 | 官方有现成 API（`AutomationLibrary`），我们还在用临时视口截图 |
| 诊断 | `UnrealInsights.exe` 在本机，一次没用过；Game 6.53 ms 还没拆 |
| 脚本收敛 | `Tools/` 有 **417 个 .py**，其中 `write_*` 55 / `link_*` 35 / `add_*` 28 / `mark_*` 18 —— 一次性脚本占大头 |
| 无头验证 | `BuildAll` 已是 commandlet + Python；可以再加 `-nullrhi` 做纯 CPU 验收 |

---

## 1. 已落地：导入缓存（150 s → 22 s）

**改之前**：每次重建都删掉重导 **96 个 OBJ + 95 张贴图 + 95 个材质实例**。
日志时间戳：`MX: cleared` 07:16:57 → `MX: city ...` 07:19:05 = **125 s**，全花在"没变的东西重新做一遍"。

**改法**（`Tools/build_moxiang_map.py`）：
- 每个资产记一个签名：`CACHE_VERSION | 源文件大小 | mtime | 文件名`
- 签名一致且资产存在 → 直接 `load_asset`，不删不导
- 主材质也纳入缓存 —— 见下面的坑

**实测**：

| 场景 | 用时 |
| --- | --- |
| 首次（建缓存） | 150.5 s |
| 第二次（全部命中） | **23.3 s** |
| 版本 bump 后首次 | 150.5 s |
| 再次 | **22.0 s** |

日志 `removed the previous` 从 96 条降到 **0 条**；截图材质正常（红顶、石墙、木构都在）。

**代价**：改导入参数 / 材质逻辑时必须 bump `CACHE_VERSION`，否则引擎会用旧结果。

### 踩到的坑（值得记住）

缓存本身没问题，**依赖关系**才是问题：主材质 `M_Moxiang_Building` 每次重建都被删掉重建，而 95 个材质实例被缓存留着 —— 实例的父材质变成空，整座城变灰。
修法：主材质也走签名缓存。**缓存一个资产时，要连同它的上游一起缓存。**

---

## 2. 证据截图：官方有现成 API

实测存在（`run_python` 查的）：

```
AutomationLibrary.take_high_res_screenshot
AutomationLibrary.take_automation_screenshot
AutomationLibrary.take_automation_screenshot_at_camera
AutomationLibrary.get_default_screenshot_options_for_rendering
```

- **现在**：MCP `CaptureViewport`，1180×688，带编辑器标签和网格，机位靠手填
- **官方做法**：`take_high_res_screenshot` 指定分辨率，`take_automation_screenshot_at_camera` 指定机位 —— 这是自动化测试框架用来做截图对比的 API
- **用在哪**：A1 收尾的"6 机位对照截图"；以及每次重建后的固定证据图

**⚠️ 试过没成（2026-11-27）**：
- 控制台 `HighResShot 1920x1080`：日志里只有 `Cmd: HighResShot 1920x1080`，**没有落盘文件**
- `AutomationLibrary.take_high_res_screenshot(1280,720,"Saved/Screenshots/api_shot.png",...)`：返回了 `AutomationEditorTask`，但同样**没有文件**（可能需要 PIE / latent 完成回调）
- 结论：**用法要选对世界上下文**——PIE 里调 `HighResShot` 立即出图（`Saved/Screenshots/WindowsEditor/HighresScreenshotNNNNN.png`，1280×720），编辑器世界里调没有视口可拍。编辑器视口的截图走 `EditorShot` 那一路（未验证）。
- 另有两条编辑器默认偏差（活动视口非实时、后台 3 fps 节流）记在第 93 节，改之前要人点头。

---

## 3. 诊断：Unreal Insights 就在本机

`C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealInsights.exe`（存在，未用过）。

- 基线里 **Game 6.53 ms** 是当前最大项，继续靠 `stat unit` 只能看到总和
- 官方拆分方式：`-trace=cpu,gpu,frame` 录 trace → Insights 看 Game 线程热点
- 轻量替代：`stat game` / `stat scenerendering` / CSV Profiler（控制台）

---

## 4. 工具集收敛：417 个脚本

| 前缀 | 数量 | 性质 |
| --- | --- | --- |
| `write_*` | 55 | 一次性写文档/日志 |
| `link_*` | 35 | 一次性改索引 |
| `add_*` | 28 | 一次性追加 gotcha |
| `mark_*` | 18 | 一次性打勾 |
| `diag_*` | 19 | 一次性诊断 |

**问题**：这些脚本完成任务后仍然留在 `Tools/`，看起来像"工具"，实际是一次性操作；真正的工具（build/rebuild/status/mcp）混在里面，找起来费劲。

**官方模式**：少量参数化工具 + Toolset 暴露给 MCP（我们已经有 `rebuild_level` / `reset_view` / `get_view` / `list_actors` / `read_log` / `run_python` / `reload_tools`）。

**建议**：
- 会重复用的才留 `Tools/`；一次性的挪 `Saved/scratch/` 或删掉（它们已经完成使命）
- 高频查询做成工具：`level_stats()`（actor/三角形/材质/碰撞/Nanite）、`screenshot(camera)`、`asset_report()`

---

## 5. 无头验证

- `BuildAll.ps1` 已经是 `Build.bat` + `UnrealEditor-Cmd -run=pythonscript`，路线正确
- 还能更省：`-nullrhi` 跳过渲染初始化，纯逻辑验收更快；`-ExecCmds="Automation RunTests ..."` 把测试也塞进同一次启动
- 目标：一条 `Tools/Verify.ps1`（编译 → 生成关卡 → 跑测试 → 出结论），人不在也能判断"这次改动有没有弄坏"

---

## 6. 资产校验

Data Validation 插件可以在导入后校验命名/材质/碰撞；现在这些问题是"截图时才发现"（灰城、缺头、白材质）。
成本低、收益中等，等 A2 角色接完再做。
