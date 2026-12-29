# LXJ-693 报告：LXJNewClient 最小可玩客户端闭环

> 状态：完成；初版交付见 `Docs/NEXT-SESSION.md` 第 737 节，实机演示与 G/L 键修复见第 738 节。
> 一句话：在独立模块 `LXJNewClient`、独立内容区 `/Game/NewClient/`、独立原创占位源 `SourceArt/NewClient/` 中，完成能移动/攻击/击败目标/计数/保存/读取/重置的最小可玩闭环，并把「源校验 → manifest → headless 导入 → 占位来源门禁」做成可重复执行的命令；全部 22 条资产为原创程序占位，不是发行美术，也未联网或使用原客户端。

## 1. 范围与性质

- 用户任务：构建 LXJNewClient 最小可玩客户端的**完整复刻原型**（非逐字节还原、非联网原客户端），要求完整闭环、本地存档保存/读取玩家状态与计数、新资产管线可重复执行且源校验/manifest/导入/占位资产全部过门禁，并为每项留下可复现命令、报告、任务卡、`current.json`、`NEXT-SESSION.md`。
- 不是：对旧 `LingXuJie` 工程玩法类的复制；与旧工程共享的只有构建链与输入/存档插件；未修改 `/Game/Replica/` 或旧 `Source/LingXuJie/` 的运行时。
- 设计文档：[`Docs/NEW-CLIENT-MINIMAL-PROTOTYPE.md`](../NEW-CLIENT-MINIMAL-PROTOTYPE.md)、[`Docs/NEW-ASSET-PIPELINE.md`](../NEW-ASSET-PIPELINE.md)；任务卡：[`Docs/tasks/LXJ-693-new-client-playable.md`](../tasks/LXJ-693-new-client-playable.md)。

## 2. 交付物

### 2.1 运行时（`Source/LXJNewClient/`）

| 文件 | 职责 |
| --- | --- |
| `LXJNewClient.Build.cs` | 模块依赖：Core/CoreUObject/Engine/InputCore/EnhancedInput/UMG/Slate/SlateCore；不依赖旧 `LingXuJie` 模块 |
| `NXJPlayerData.h` / `NXJTargetData.h` | `UPrimaryDataAsset` 子类，读取 `/Game/NewClient/Data/DA_PlayerConfig`、`DA_TargetConfig` |
| `NXJHealthComponent.*` | 生命值、受伤事件、死亡事件（用 `OnHealthChanged` 广播给 HUD/控制器） |
| `NXJCombatComponent.*` | 攻击间隔、范围、伤害；通过接口/委托对目标造成伤害，不引入 GAS |
| `NXJTarget.*` | 可被击败目标；击败后延迟 2s 重生，重生后满血 |
| `NXJCharacter.*` | `ACharacter` + `UCharacterMovementComponent` + `UEnhancedInputComponent`；移动/攻击/保存/读取/重置动作；保存玩家 HP、位置、朝向与 `Defeats/Deaths` 计数；初始/重置位置来自关卡配置 |
| `NXJPlayerController.*` | 创建 `UNXJHUDWidget`，绑定输入映射上下文，向 HUD 推送状态，提供自测用的输入注入与快照 |
| `NXJHUDWidget.*` | C++ `UUserWidget`（通过 `CreateWidget` 创建），显示 HP/击败/死亡/操作提示；官方路径为 UMG |
| `NXJSaveGame.h` | `USaveGame` 子类，槽位 `NXJ_Prototype_Save`；存储 HP、位置、朝向、Defeats、Deaths，写版本号 |
| `NXJGameMode.*` | 默认 Pawn/Controller/HUD 设置；创建目标与地面，使用官方 `UGameInstanceSubsystem` 管理存档/计数生命周期；含 headless `-NXJSelfTest` 自动闭环（仅自测使用，正常游戏不走） |
| `NXJGameSubsystem.*` | `UGameInstanceSubsystem`：读写档、重置、计数；在 `NXJGameMode` 与 `NXJCharacter` 之间传状态 |

输入：5 个 `UInputAction` 资产（`IA_NXJ_Move`/`IA_NXJ_Attack`/`IA_NXJ_Save`/`IA_NXJ_Load`/`IA_NXJ_Reset`）与 1 个 `UInputMappingContext`（`IMC_NXJ_Default`，内含 9 条按键映射：W/A/S/D、鼠标左键、空格、`G` 保存、`L` 读取、`R` 重置）存 `/Game/NewClient/Input/`。HUD 用 UMG `UUserWidget`（C++ 构造控件树，官方推荐 API，不用 `AHUD::DrawHUD` Canvas 绘制）。

### 2.2 资产与管线

- `Assets/NewClient/manifest.json`：`schema_version=1`，`assets` 数组共 22 条，字段为 `id/kind/source/source_sha256/ue_path/importer/license{code,holder,proof}/origin/replace_status/params`；每条 `origin=original_placeholder`、`replace_status=placeholder`、`license.code=ORIGINAL-PROJECT-PLACEHOLDER`，`proof` 指向 `SourceArt/NewClient/Licenses/ORIGINAL-PLACEHOLDER.txt`。
- `SourceArt/NewClient/`：`Textures/*.png` 4、`Meshes/*.gltf` 4（另有被 `.gitignore` 忽略的 `.bin` 4）、`Audio/*.wav` 1（被忽略、可重生成）、`Materials/*.json` 4、`Data/*.json` 2、`Input/*.json` 6、`Maps/L_NewClient_Arena.json` 1、`Licenses/ORIGINAL-PLACEHOLDER.txt` 1；全部由 `Tools/newclient/gen_placeholders.py` 原创程序生成，不含任何原客户端素材。
- 22 条导入结果均落 `/Game/NewClient/`：`Textures/` 4、`Materials/` 4（材质定义由生成器写为 JSON 参数，导入器用 `MaterialEditingLibrary` 生成 `UMaterial`）、`Meshes/` 4、`Audio/` 1、`Data/` 2、`Input/` 6（5 个 `UInputAction` + 1 个 `UInputMappingContext`）、`Maps/L_NewClient_Arena` 1。映射表见 manifest 的 `ue_package`。

## 3. 可复现命令与实测结果（2026-12-30）

### 3.1 一键资产管线

```bash
bash Tools/newclient/run_asset_pipeline.sh
```

实测输出（片段，退出码 0）：

```text
GEN: manifest entries = 22
NEWCLIENT SOURCES: PASS (22 assets)
NEWCLIENT SELF-TEST: PASS (positive 1 + negative 7/7)
IMPORT GATE mode=full expected=22 processed=22 passed=22 failed=0
RESULT: PASS
PLACEHOLDER GATE: PASS (22 placeholder assets, 8 kinds; NOT release art)
NEWCLIENT PIPELINE: PASS
```

分步命令（同样可独立复制）：

```bash
py Tools/newclient/gen_placeholders.py
py Tools/newclient/validate_sources.py
py Tools/newclient/validate_sources.py --self-test
bash Tools/newclient/import_assets.sh pilot
bash Tools/newclient/import_assets.sh full
py Tools/newclient/check_placeholders.py
```

- 源校验（`validate_sources.py`）：检查 manifest 所有必填字段、许可 code/holder/proof、source 存在且在 `SourceArt/NewClient/`、sha256/size 与文件逐字节一致、ID/包路径唯一、PNG/glTF/WAV/JSON 能按对应格式解析。自测 `--self-test`：1 条正样本 PASS + 7/7 负样本按预期拒绝（缺字段/坏 sha/许可缺失/proof 不存在/越界路径/重复 ID/坏 JSON/格式错）。
- 导入（`import_assets.sh full` → headless `UnrealEditor-Cmd.exe -run=pythonscript -script=Tools/newclient/ue_import_assets.py -unattended -nop4 -nosplash -nullrhi -NoSound`，禁止 GUI 编辑器批量保存）：先 pilot 12 条再 full 22 条（>12 资产规则），两次均幂等重跑得到 22/22；`AssetImportTask`/Interchange 导入网格、对应 official factory 导入贴图/音频/数据资产/Enhanced Input，材质用 `UMaterialFactoryNew` + `MaterialEditingLibrary`，地图用 `LevelEditorSubsystem.new_level`/`save_current_level` 与 `UnrealEditorSubsystem.set_world_settings` 写 `DefaultGameMode`；报告 `Saved/newclient/import_full_report.json`（每项 `ok/asset_class/asset_path/error` 等）。`check_import.py` 与 `validate_sources` 同一清单对账 `passed=22 failed=0`。
- 占位来源门（`check_placeholders.py`）：要求全部 22 条仍标记 `original_placeholder`/`placeholder`/`ORIGINAL-PROJECT-PLACEHOLDER`、proof 文件存在、8 类最低数量满足、导入报告 22/22 且 `asset_class` 非空；明确打印 `NOT release art`，防止把占位美术当发行资产。

### 3.2 编译与 headless 玩法闭环

```bash
bash Tools/build_all.sh --skip-level
bash Tools/newclient/run_selftest.sh
```

实测（退出码均为 0）：

```text
Result: Succeeded
build exit code: 0
INPUT bound move=1 attack=1 save=1 load=1 reset=1
HUD created class=NXJHUDWidget
SELFTEST begin targetHp=72
SELFTEST move dist=140.2 elapsed=0.41 pos=V(X=140.18, Z=90.15)
ATTACK hit damage=24 target_hp=48
COUNTER damage=8 player_hp=112
ATTACK hit damage=24 target_hp=24
COUNT defeats=1 deaths=0
SAVE ok hp=112
SELFTEST save-load dist=0.0 defeats=1
SELFTEST reset defeats=0 deaths=0 hp=120 dist=0.0 saveGone=1
SELFTEST PASS counts-and-save-loop defeats=0 deaths=0
SELFTEST RESULT: PASS
```

- `run_selftest.sh` 启动 `UnrealEditor-Cmd.exe <uproject> -game -nullrhi -NoSound /Game/NewClient/Maps/L_NewClient_Arena -NXJSelfTest`，`check_selftest.py` 读取 `Saved/Logs` 与 stdout 日志，写出 `Saved/newclient/runtime_selftest_report.json`；验证：Enhanced Input 5 个动作均绑定；HUD 由 `UUserWidget` 创建；真实输入注入（每帧 `InputAxisMoveForward` + `StartAttack`）下位移 140.2cm（阈值 ≥80cm）；攻击 24 伤害、目标 72→48→24、击败计数 `defeats=1`；反击 8 伤害、玩家 HP 120→112；保存后移动并读取，位置回到存档点（距离 0.0）、HP=112、`defeats=1` 保持；重置后 HP=120、`deaths=0`、`defeats=0` 且存档槽被删除（`saveGone=1`）。下一次重置后的 `SELFTEST PASS` 行再验证计数已清零。
- 编译走 official UnrealBuildTool（`Tools/build_all.sh --skip-level`），故意不重建关卡；结果 `Result: Succeeded`，退出 0。

### 3.3 手动窗口游玩（2026-12-30 实机验证）

```bash
bash Tools/newclient/run_play.sh
```

启动命令：`bash Tools/newclient/run_play.sh`（等待窗口就绪后再操作；脚本只做前置检查后启动 `-game /Game/NewClient/Maps/L_NewClient_Arena -windowed -ResX=1280 -ResY=720`）。

2026-12-30 通过 CUA 对实际窗口做了一轮演示（后台键鼠输入）：HUD 正常创建并显示 `HP 120/120`、`Target HP 72/72`、`Defeats 0 Deaths 0`、`Status: NEW GAME`；`W` 接近后按 `Space` 三次，日志 `ATTACK hit ... target_hp=48/24/0`、`COUNT defeats=1`、`TARGET defeated respawn=2.0s`，HUD 显示 `Target: respawning...`、`Defeats 1`、`Status: SAVED`；后退后目标重生 `Target HP 72/72`，按 `L` 后画面回到存档点、`Status: LOADED`（`LOAD applied hp=72 pos=V(X=185.04, Z=90.15) defeats=1 deaths=0`）；先按 `G` 得到 `Status: SAVED`（HP 120/120），后退到 HP 88/120 后按 `L` 恢复 HP 120/120、`Status: LOADED`；最后按 `R` 得到 `Status: RESET`、`HP 120/120`、`Defeats 0 Deaths 0`、目标 72/72、位置回出生点（`RESET done pos=V(Z=100.00)`）。

窗口截图证据（本地 `Saved/`，不入库）：`Saved/AgentScratch/newclient_demo/00_saved_with_G.png`、`01_new_game.png`、`02_before_load_hp64.png`、`03_defeat_respawning.png`、`04_loaded.png`、`05_reset.png`。以上验证基础闭环与 HUD 文案；未做像素级字体/版式、手感/帧率或长时稳定性验收。

## 4. 实施过程中发现并修复的问题（可追溯证据）

1. **glTF 单位换算（100 倍）**：首版生成器把厘米直接写进 glTF，Interchange 按米解释导致网格放大 100 倍；角色移动时被 100 倍地面拦截（`pendingInput=X=1.0`、`accel=X=1800` 但 `vel=0`）。根因证据：自制诊断 `Sweep Start: hit StaticMeshActor_4 StartPenetrating=1 Normal=-Z`、角色胶囊一半埋进地面；`write_gltf` 改为位置 `cm * 0.01` 写入 glTF 并重新导入（源/清单同步重算 sha）后，地面厚度/位置正常，自测位移 140.2cm。结论：本管线 glTF 按米、UE 资产按厘米；必须保持 `0.01` 换算并靠 source 门校验。
2. **Interchange 嵌套子目录**：`AssetImportTask` 首次导入把 StaticMesh 放到 `/Game/NewClient/Meshes/SM_NXJ_Player/StaticMeshes/...`；按官方 `InterchangeGenericAssetsPipeline` 配置 `use_source_name_for_asset=True`、`asset_name=""`、`scene_name_sub_folder=False`、`asset_type_sub_folders=False`、`material_pipeline.import_materials=False`、`common_meshes_properties.recompute_normals=False`，并清理旧嵌套目录后，资产精确落在 manifest 的 `ue_package`。pilot 12/12 后 full 22/22。
3. **清单字段名与旧占位不一致**：首次 full 因 manifest 中 `type` 旧名（`NXJPlayerConfig` 等）与导入器期望的类名映射不匹配导致 3 条失败；`gen_placeholders.py` 重生成后使用 `texture/material/static_mesh/sound/data_asset/input_action/input_mapping/map` 类型和正确 `asset_class`；源校验与导入报告对账通过。
4. **地图默认 GameMode 对账误报**：full 检查用 `str(actual).split(".")[0].endswith(expected)`，实际与期望均解析为 `/Script/LXJNewClient.NXJGameMode` 却因前缀路径判定为 false；改为规范化路径后 22/22（地图项真实 `DefaultGameMode` 已写入并保存）。
5. **自测初始 0 位移**：除了单位 100 倍问题外，起始把输入注入放在 20Hz 定时器且角色在极小 dt 下位移判定；改为 `SetTimerForNextTick` 每帧注入（仅自测路径），修复后移动通过。未修改角色运动参数（Speed=520、Accel=1800、Braking=1400）来“凑”测试。
6. **手动 F5 与 UE 调试视图快捷键冲突**：实机演示按 `F5` 时 HUD 显示 `Status: SAVED`（保存成功），但整个画面被切换为 ShaderComplexity 调试视图（棋盘格/绿色柱体，底栏 `MaxShaderComplexityCount=2000`）；按 `F3` 才回到 Lit 画面。结论：Development `-game` 窗口下不能用 F5/F9 作为手动存档键。修复：`gen_placeholders.py` 的 `INPUT_MAPPING` 把 `IA_NXJ_Save` 从 `F5` 改为 `G`、`IA_NXJ_Load` 从 `F9` 改为 `L`；同步重生成 `Assets/NewClient/manifest.json`、`SourceArt/NewClient/Input/IMC_NXJ_Default.json`，并更新 `NXJHUDWidget.cpp` 的操作提示、`run_play.sh` 注释和文档。重跑管线（22/22 PASS）、编译（`Result: Succeeded`）、headless 自测（`SELFTEST RESULT: PASS`）后重启窗口，实测 `G` 保存、`L` 读取均保持在 Lit 画面且无调试视图切换；`R` 重置正常。
7. **门禁日志说明**：`run_play.sh` 的 `-game` 进程会执行 `Content/Python/init_unreal.py` 的编辑器注册钩子，最新游戏日志自带 `ToolsetDefinition`/`AgentSkill`/`PythonTestRunner` 缺失与 editor-data-storage 警告；它们不是本次改键引入的，也不在本次改动范围内。收尾按项目流程重跑只编译 `build_all.sh --skip-level` 刷新门禁读取的最新日志后，`py Tools/preflight.py` 输出 `PREFLIGHT: ready`。未改 `init_unreal.py`，该编辑器工具链问题留待另卡处理。

## 5. 五项验收对照

| 验收 | 证据 | 结果 |
| --- | --- | --- |
| 1. 玩家能移动、接近目标、攻击并击败，计数可见/可结算 | §3.2 自测：move 140.2cm；ATTACK hit 24 → 48/24；COUNT defeats=1；反击 8→112；HUD 创建；§3.3 窗口实机 Space×3 击败并显示 respawning | PASS（headless + 窗口） |
| 2. 多目标/重生与计数闭环 | 目标 72 HP、击败后 2s 重生（`TARGET respawn hp=72`），第 3/4 击 miss、第 5 击再中 `target_hp=48`，`defeats=1`；`run_selftest.sh` 断言 | PASS（单目标、循环重生） |
| 3. 本地存档保存/读取状态与计数 | `SAVE ok hp=112` → 移动 → `LOAD ok hp=112 pos=V(X=190.12, Z=90.15)` → `save-load dist=0.0 defeats=1`；随后重置 `saveGone=1`；§3.3 窗口实机 G 保存 HP120、受伤至 HP88 后 L 恢复 HP120 和位置，`LOAD applied ... defeats=1`；R 重置 | PASS（headless + 窗口） |
| 4. 新资产管线可重复，源校验/manifest/导入/占位资产全部过门 | `run_asset_pipeline.sh` 全 PASS；22 条全占位来源门 `NOT release art`；两次重跑幂等 | PASS |
| 5. 命令/报告/任务卡/current.json/NEXT-SESSION | 本报告、任务卡 `LXJ-693`、`current.json`、`NEXT-SESSION` §737、`Tools/newclient/README.md`、设计文档；命令可复制 | PASS |

## 6. 覆盖范围与盲区

- 覆盖：`LXJNewClient` 模块编译通过；22 条原创占位资产完成「源/清单/格式/sha 校验 → pilot 12 → headless full 22 → 占位来源门」全链路并可重跑；headless `-game` 下 Enhanced Input 绑定、UMG HUD 创建、输入驱动移动、近战攻击/伤害/击败/重生、玩家反击/HP、保存/读取/重置与计数闭环均有日志断言；`check_selftest.py` 报告 exit 0。
- 盲区：① 资产是**占位**（原创程序纹理/网格/音效/JSON），不是成品/发行美术，未做视觉质量验收；② HUD 只验证控件被创建和状态推送，窗口截图仅用于目视/文案核对，没有像素级/字体/排版断言；③ 已做窗口基础闭环演示（§3.3），但未做手感/帧率/分辨率/长时稳定性测试；④ 未做 Shipping 打包与启动器验证，未运行 `Package.ps1`；⑤ 未实现/未运行独立 `audit_content.sh` 内容闭包审计（它是设计文档 §6 的后续目标，不在本卡必须交付；当前以 manifest+import 报告+占位门禁对账）；⑥ 未联网、未登录、无服务器、无多人；旧 `LingXuJie` 玩法/旧存档未做回归（本卡不改它们，但项目整体 BuildAll 未重建关卡，避免触及旧图）；⑦ headless 自测使用 `-nullrhi -NoSound`，不覆盖渲染与音频输出；窗口实机验证了画面与基础输入，但未做长期音频/性能验收。
- 证据级别：编译 `measured`（UBT 输出）；资产门 `measured`（脚本 stdout 退出 0，可重跑）；运行时行为 `measured`（日志断言，单次 headless 运行 + 多次重复修复后 PASS）；“发行包无原作素材”目前仅由占位来源门/无原客户端引用代码证明占位范围，不等同法律意见。

## 7. 后续（不在本卡自动执行）

1. 用原创/可商用资产替换 22 条占位并更新 manifest 的 origin/license/replace_status/proof（需 owner 提供或授权美术来源；替换前保持 `check_placeholders.py` 仅作占位期门禁，替换后改用正式内容审计）。
2. Shipping 打包/启动器验证：关 GUI 编辑器 → `Tools/Package.ps1 -Config Shipping` → 启动器检查 HUD、输入、手感、性能与存档跨进程保持（窗口 `-game` 基础闭环已于 2026-12-30 演示验证，不代表打包验证）。
3. 若需要与旧 `LingXuJie` 地图/玩法接入同一构建，另立任务卡并先跑全项目 `BuildAll.ps1`、`RunTests.ps1`；本卡不重建旧关卡。
