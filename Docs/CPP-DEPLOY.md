# 改 C++ 之后怎么部署（官方路径 + 本工程实测的边界）

> 结论先说：**Live Coding 就是官方"不重启"路径，而且它自己就能部署**——
> 但有两个前提我踩过：**① 跑 Live Coding 之前不能先跑 UBT；② PIE 必须停**。
> 只有"类布局变化"（新增/删除 UCLASS / UPROPERTY / UFUNCTION）才必须关编辑器重编。

## 1. 官方给的两条路

| 路径 | 官方来源 | 能不能不重启 | 限制 |
| --- | --- | --- | --- |
| **Live Coding**（编辑器内热补丁，快捷键 `Ctrl+Alt+F11`） | 引擎 `LiveCoding` 模块；本工程封装为 `Tools/live_compile.ps1` | **能** | ① 不能改类布局（新增/删除反射成员或 UCLASS）；② 不能改 `Build.cs`；③ **PIE 运行时会拒绝编译**；④ 补丁只对"本次编译判定的改动函数"生效 |
| 关编辑器 → UBT → 重启 | `Tools/editor_restart.py --action close` + `Tools/build_all.sh` + `Tools/EditorGuard.ps1 -Action restart` | 不能 | 代价是世界/相机/PIE 全丢；`editor_restart.py` 有 1 小时 3 次限流 |

`Tools/EditorGuard.ps1 -Action restart` **只在编辑器没在跑（崩溃后）时才真重启**；
健康编辑器它只清模态框——所以"重启"必须走 `editor_restart.py --action close|restart`。

## 2. 本工程实测出的两个前提（都有日志证据）

1. **Live Coding 之前先跑过 UBT ⇒ 补丁可能是空的**
   实测（2026-12-01 01:02）：先 `bash Tools/build_all.sh --skip-level`（编译成功、只差写 DLL），
   再 `live_compile` → 日志 `Live coding succeeded`，但随后 PIE **仍执行旧代码**。
   原因：UBT 已经把 obj 编好，Live Coding 再跑一次判定"没有改动"，补丁为空却照样打印成功。
   **改法**：改完代码直接 `live_compile`，**不要**先跑 `build_all.sh`。
2. **Live Coding 期间必须停 PIE**
   实测（2026-11-30 23:48 / 00:14 两次）：PIE 开着时 `live_compile` 只会在
   `Saved/Logs/LingXuJie.log` 留一行 `LogUtils: The Editor is currently in a play mode.`，
   `live_compile.ps1` 等到超时、**不报错**。所以顺序永远是 `StopPIE` → `live_compile`。

## 3. 什么时候必须重启（唯一合法的情况）

- 新增/删除 **UCLASS**（例如这次新增 `ALXJLoginHUD`、三个前端 GameMode、`LXJFlowSubsystem`）；
- 新增/删除 **UPROPERTY / UFUNCTION**（类布局变化）；
- 改 **`Build.cs`**（模块依赖）；
- 打包、跑 commandlet / 自动化测试的独立进程。

除上述以外，**只改函数体/常量/日志** → 一律 `live_compile`，不重启。

## 4. 复查清单（每次改完 C++）

```bash
py Tools/mcp.py --toolset 'EditorToolset.EditorAppToolset' --tool IsPIERunning     # 期望 false
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1                    # 期望 "Live coding succeeded"
# 然后 PIE，确认行为**变了**（日志里出现新文案），而不是只看 "succeeded"
```

**判据**：只有"新行为出现"才算部署成功；`Live coding succeeded` 本身不够（见第 2 节第 1 条）。
