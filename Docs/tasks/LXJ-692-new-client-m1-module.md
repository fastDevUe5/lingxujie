# 任务卡：LXJ-692（new_client_m1）

> 状态：`done`
> scope：`new_client_m1`；基线提交：`c40e148c`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果最多 5 行，完整证据在 NEXT-SESSION。

## 唯一目标

按 `Docs/NEW-CLIENT-MINIMAL-PROTOTYPE.md` M1（本轮 owner 仅放行：新模块骨架 + 数据资产类 + 源校验/清单脚本 + 编译）落地：新增独立模块 `LXJNewClient`（类前缀 `NXJ`，不引用旧 `LXJ*` 玩法类）、`UNXJPlayerData` / `UNXJTargetData` 两个 `UPrimaryDataAsset` 类、`Tools/newclient/validate_sources.py` 源校验脚本与 `Assets/NewClient/manifest.json` 初始清单，并完成一次 UBT 编译验证。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 735 节
- `Docs/NEW-CLIENT-MINIMAL-PROTOTYPE.md`（§2–§7）、`Docs/NEW-ASSET-PIPELINE.md`（§3–§5）
- `Source/LingXuJie/LingXuJie.Build.cs`、`Source/LingXuJie.Target.cs`、`Source/LingXuJieEditor.Target.cs`、`LingXuJie.uproject`

## 允许修改

- `Source/LXJNewClient/**`（新建）：`LXJNewClient.Build.cs`、`LXJNewClient.cpp`、`NXJPlayerData.{h,cpp}`、`NXJTargetData.{h,cpp}`
- `LingXuJie.uproject`（仅 Modules 增加 `LXJNewClient`）、`Source/LingXuJie.Target.cs`、`Source/LingXuJieEditor.Target.cs`（仅 `ExtraModuleNames`）
- `Assets/NewClient/manifest.json`（新建）、`Tools/newclient/validate_sources.py`（新建）、`Tools/newclient/README.md`
- `Docs/NEW-CLIENT-MINIMAL-PROTOTYPE.md`、`Docs/NEW-ASSET-PIPELINE.md`（只把脚本路径统一为 `Tools/newclient/…` 并记录 M1 实装状态）
- `Docs/tasks/LXJ-692-new-client-m1-module.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（经 `Tools/handoff.py`）

## 禁止

- 不运行 PIE、不启动游戏、不打包、不跑任何运行时测试（owner 未放行运行时测试）。
- 不修改任何旧 `LXJ*` 玩法类、`Content/**`、`Config/**`、旧资产；不删除/迁移 `/Game/Replica/**`。
- 不实现 M1 之外的玩法类（角色/战斗/Health/GameSubsystem/HUD 等留待后续卡）。
- 不擅自启动/关闭编辑器；不执行 `EditorGuard -Action restart`。
- 不把推断写成已验证；各脚本的负样本自检必须真实运行。

## 执行步骤

1. 新增 `Source/LXJNewClient/`：`Build.cs`（模块 `LXJNewClient`，PublicDependency：Core/CoreUObject/Engine）、`LXJNewClient.cpp`（`IMPLEMENT_MODULE(FDefaultModuleImpl, LXJNewClient)`）、`NXJPlayerData.h/.cpp`、`NXJTargetData.h/.cpp`（`UPrimaryDataAsset`，字段按设计文档初值：HP 100 / 移速 400 / 伤害 25 / 间隔 0.6 / 距离 200；目标 HP 100 / 重生 2.0）。
2. 在 `LingXuJie.uproject` 的 `Modules` 与两个 Target 的 `ExtraModuleNames` 注册 `LXJNewClient`。
3. 写 `Tools/newclient/validate_sources.py`（manifest schema、源文件存在与 SHA-256、命名/前缀、`ue_path` 在 `/Game/NewClient/`、kind/importer 白名单、license/proof、origin/replace_status、PNG ≤ 2048、WAV/glTF 基本签名；`--self-test` 用临时目录跑正样本与负样本）与 `Tools/newclient/README.md`；写初始 `Assets/NewClient/manifest.json`（`schema_version: 1`, `assets: []`）。
4. 关闭编辑器状态下跑 `bash Tools/build_all.sh --skip-level` 编译 `LingXuJieEditor Win64 Development`，检查 `Saved/Logs/build.log` 出现 `Result:` 成功、`Binaries/Win64/UnrealEditor-LXJNewClient.dll` 生成。
5. 统一设计文档中的脚本路径；跑门禁、提交、`handoff.py` 交接。

## 验收命令与期望

```bash
py Tools/newclient/validate_sources.py
# 期望：NEWCLIENT SOURCES: PASS (0 assets)   （或资产的实数 N）
py Tools/newclient/validate_sources.py --self-test
# 期望：NEWCLIENT SELF-TEST: PASS (positive 1 + negative 7/7)
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/log_scan.sh
# 期望：RESULT: 0
bash Tools/audit_tooling.sh
# 期望：最后一行为 RESULT: clean
```

编译验收（编辑器关闭；不在自动化里混跑）：

```bash
bash Tools/build_all.sh --skip-level
# 期望 exit 0；Saved/Logs/build.log 含 "Result: Succeeded"；Binaries/Win64/UnrealEditor-LXJNewClient.dll 存在
```

## 覆盖范围与盲区

- 覆盖：模块注册、两个 DataAsset 类的 UHT 反射/编译、清单校验器正负样本、初始清单格式、既有工作流门禁。
- 盲区：未启动编辑器/PIE，**运行时行为（类加载、编辑器内 DataAsset 创建、UMG/输入）未验证**；`gltf/glb` 只做基础签名/JSON 检查，不验证网格内容；未导入任何占位资产（manifest 为空是如实状态）。

## 止损

同一问题两轮无新证据就停，写卡点报告（做了什么/证据/怀疑原因 A/B/C）；编译失败先读 `Saved/Logs/build.log` 的 error 行，不反复重试、不绕过 UBT。

## 交接

- 经 `py Tools/handoff.py --spec <spec>` 写 NEXT-SESSION + `current.json`（工作提交先做、工作区干净）。
- 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。

## 结果（≤5 行）

- 新增 `Source/LXJNewClient/`（模块 + `UNXJPlayerData`/`UNXJTargetData` 两个 `UPrimaryDataAsset`，字段与设计初值一致）；`LingXuJie.uproject` 与两个 Target 的 `ExtraModuleNames` 已注册。
- `Tools/newclient/validate_sources.py` + README + `Assets/NewClient/manifest.json`（schema_version 1、assets []）；期望输出全部命中：`NEWCLIENT SOURCES: PASS (0 assets)`、`NEWCLIENT SELF-TEST: PASS (positive 1 + negative 7/7)`。
- UBT 编译（`build_all.sh --skip-level`）：`Result: Succeeded`、exit 0、`Binaries/Win64/UnrealEditor-LXJNewClient.dll` 生成；`preflight ready`、`log_scan RESULT: 0`、`audit_tooling RESULT: clean`。
- 未运行 PIE / 游戏 / 打包；完整证据见 `Docs/NEXT-SESSION.md` 第 736 节。
