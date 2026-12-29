# 新客户端最小原型设计（2026-12-30）

> **路线已作废（2026-12-30，D32/LXJ-694）**：本文件记录的“原创占位资产 + 全新自产资产管线”路线不再用于本轮复刻。当前路线是以原版 `.mod/.anm/.tga/.chx/.bin` 为唯一资产真源直接消费，不使用自产资产替换；本文仅作 LXJ-692/693 工程验证历史记录，不得作为复刻交付或验收依据。见 `Docs/reports/LXJ-694-original-client-replica-route.md`。

> 性质：**设计文档（含实施状态更新）**。LXJ-692 完成静态骨架；LXJ-693 在 owner 本次明确授权下完成最小可玩原型闭环（编译、headless 运行、本地存档、可重复资产管线）。
> 依据：owner 2026-12-30 原决定（只走复刻客户端路线 A；先做新客户端最小原型与全新资产管线）；随后 owner 在总目标中明确授权补齐运行时与存档闭环，并要求全部验收完成前持续执行。
> 配套：[`FORMAT-BEHAVIOR-REFERENCE.md`](FORMAT-BEHAVIOR-REFERENCE.md)（格式与行为参考规范）、[`NEW-ASSET-PIPELINE.md`](NEW-ASSET-PIPELINE.md)（全新资产管线）。
> 关系：沿用本仓库的 UE 5.8.4 工程与既有工作流门禁（`Tools/preflight.py`、`handoff.py` 等）；**不依赖、不复用**既有复刻原型的玩法类与 `/Game/Replica/**`、`/Game/Moxiang/**` 等原型内容。旧原型保留，不删除。

---

## 1. 目标与边界

**一句话**：用原创占位资产 + 全新资产管线，跑通「一个角色在一个原创小场景里打一个木桩」的最小离线闭环，证明**新客户端 + 新管线**端到端成立。

| 在范围内 | 不在范围内（本期） |
| --- | --- |
| 原创场景 1 个、原创角色 1 个、原创目标 1 个、1 个攻击动作 | 复刻 103 场景、角色创建、时装/宠物/泰坦 |
| 移动 + 攻击 + 目标扣血/被击败/重生 + 计数 | 背包/掉落/经验/升级/任务/商店 |
| UMG HUD（生命值 + 操作提示 + 计数） | 6 块 UI 全套、对话、社交 |
| 离线、单机、无登录/无联网/无服务器 | 任何联网、账号、协议、热更新、服务端 |
| 全新资产管线产物（glTF/PNG/WAV → UE 资产） | 发行/原型之外任意原作素材进包 |
| 运行时验证：移动/攻击/击败/重生/反击/计数/本地存档（headless 自动自测） | 视觉像素级回归、Shipping 打包与真启动 |

**成功定义（最小，LXJ-693 口径）**：新客户端能以原创占位资产完成一次「移动 → 攻击 → 目标被击败 → 计数 +1 → 目标重生 → 反击扣血 → 保存 → 改动 → 读取 → 重置并删除存档」；资产可从源文件重复生成、校验并全量导入。**本轮不验证 Shipping 包**，不存在“已发行/法律零风险”的结论。

---

## 2. 技术基线（遵守 AGENTS.md 的官方优先）

| 维度 | 选择 | 出处/理由 |
| --- | --- | --- |
| 引擎 | UE 5.8.4（本机 `C:\Program Files\Epic Games\UE_5.8`） | 工程环境事实 |
| 逻辑 | C++ 为主 | D13：玩法逻辑不写蓝图，蓝图只做胶水 |
| 界面 | **UMG**（`UUserWidget`） | AGENTS.md 硬规则 0：不用 `AHUD` Canvas 手绘 |
| 输入 | **Enhanced Input**（`UInputAction` + `UInputMappingContext` + `UEnhancedInputComponent`） | 同上；不再逐帧 `IsInputKeyDown` |
| 数据 | **`UPrimaryDataAsset` / `UDataAsset`**（必要时 `UDataTable`） | 同上；不生成 C++ 数组头 |
| 资产导入 | 引擎官方 **Interchange**（`AssetImportTask` 不钉 factory，glTF 走 Interchange）+ 官方 `UTextureFactory` / `USoundFactory` | 既有 `MOD-TO-UE-PIPELINE.md`、`REPLICA-ASSETS.md` 的官方路径记录 |
| 关卡/流程 | 一图一 `AGameModeBase` + `UGameInstanceSubsystem` | AGENTS.md 已认可的既有做法 |
| 离线 | 不创建任何联网/账号/服务端依赖 | owner 范围 |

> 以上「官方做法」在实装前须按硬规则 0 再核一次本机引擎源码（设计阶段未改代码）。

---

## 3. 隔离与命名空间（暂定，owner 可改）

- **新模块**：`Source/LXJNewClient/`（运行时模块 `LXJNewClient`），独立于既有 `LingXuJie` 主模块；类前缀 `NXJ`。
  - 备选：若 owner 不愿加模块，可降级为既有模块内 `Source/LingXuJie/NewClient/` 子目录，但**禁止**引用任何 `LXJ*` 旧玩法类。
- **内容根**：`/Game/NewClient/`（`Characters/`、`Environment/`、`Audio/`、`Anim/`、`Data/`、`UI/`、`Maps/`）。**与 `/Game/Replica/**`、`/Game/Moxiang/**`、`/Characters/Replica/**` 零引用。**
- **源工作区**：`SourceArt/NewClient/`（源资产与导出中间物，只提交文本；二进制按 `.gitignore` 规则处理）。
- **新资产清单**：`Assets/NewClient/manifest.json`（每资产一条：ID、类型、源文件、SHA-256、许可、替换状态）。
- **配置**：`Config/DefaultInput.ini`、`Config/DefaultGame.ini` 仅追加 `NewClient` 所需段落，不动旧配置。

---

## 4. 最小内容集（M1 交付物）

| 类别 | 内容 | 数量 | 来源 |
| --- | --- | ---: | --- |
| 场景 | `L_NewClient_Arena`：原创小庭院/空地（地面、2–3 个静态摆件、1 盏定向光 + 天空光） | 1 | 全新管线原创/占位（暂用引擎基础几何或自建占位网格） |
| 角色 | 原创占位角色 `SK_NXJ_Player`（人形或胶囊+简单网格，带 1 个 idle + 1 个 attack 动画） | 1 | 全新管线或引擎占位（最终替换为原创美术） |
| 目标 | 原创占位木桩 `SK_NXJ_Target` | 1 | 同上 |
| 动画 | `AS_NXJ_Player_Idle`、`AS_NXJ_Player_Attack` | 2 | 原创剪辑；无则先用静态姿态，不阻塞逻辑 |
| 音频 | 命中提示音 `SFX_NXJ_Hit` | 1 | 原创/占位；无则静音占位 |
| 数据 | `DA_NXJ_Player`、`DA_NXJ_Target` | 2 | `UPrimaryDataAsset` |
| 输入 | `IA_Move`、`IA_Attack`、`IMC_Default` | 3 | Enhanced Input 资产 |
| UI | `WBP_NXJ_HUD`（生命、提示、击败计数） | 1 | UMG |
| 关卡流程 | `ANXJGameMode`、`ANXJPlayerController` | 2 类 | C++ |

**数值（初值，可配置，全部在 DataAsset 中）**：角色 HP 100、移速 400 cm/s、攻击伤害 25、攻击间隔 0.6 s、目标 HP 100、目标重生延迟 2.0 s。**这些是新客户端自己的产品决定，不是对原作的复刻数值**。

---

## 5. 类与职责（最小闭环）

| 类 | 基类 | 职责 |
| --- | --- | --- |
| `ANXJGameMode` | `AGameModeBase` | 指定默认 `ANXJCharacter` 与 `ANXJPlayerController`；提供 `ANXJTarget` 的生成点 |
| `ANXJPlayerController` | `APlayerController` | 添加 `IMC_Default`；创建并添加 `WBP_NXJ_HUD`；订阅会话状态；处理重新开始（可选） |
| `ANXJCharacter` | `ACharacter` | 读取 `UNXJPlayerData`（速度/HP）；绑定 `IA_Move`/`IA_Attack`；通过 `UNXJCombatComponent` 发起攻击 |
| `UNXJCombatComponent` | `UActorComponent` | 攻击间隔、命中判定（前向短距 trace 或范围）、调用目标的 `UNXJHealthComponent::ApplyDamage` |
| `UNXJHealthComponent` | `UActorComponent` | 当前/最大 HP、`ApplyDamage`、死亡广播 `OnDied` |
| `ANXJTarget` | `AActor`（或 `ACharacter`） | 持有 `UNXJHealthComponent`；死亡后隐藏/禁用碰撞，按 `UNXJTargetData` 延迟重生 |
| `ANXJGameSubsystem` | `UGameInstanceSubsystem` | 会话状态：击败计数、死亡计数；通过 `USaveGame` 槽位 `NXJ_Prototype_Save` 保存/读取；不联网 |
| `UNXJPlayerData` | `UPrimaryDataAsset` | `MaxHealth`、`MoveSpeed`、`AttackDamage`、`AttackInterval`、`AttackRange`、`Mesh`、`AnimIdle`、`AnimAttack` |
| `UNXJTargetData` | `UPrimaryDataAsset` | `MaxHealth`、`RespawnDelay`、`Mesh` |
| `UNXJHUDWidget` | `UUserWidget` | 绑定 `UNXJHealthComponent`（玩家）与 `ANXJGameSubsystem`（计数）；显示提示文本 |

**数据流**：`Input → ANXJCharacter/Combat → Target Health → OnDied → ANXJTarget respawn + Subsystem count++ → HUD 刷新（属性绑定/事件）`。

**明确不引入**：`UGameplayAbilitySystem`、联网复制、对象池、复杂状态机。实际实现另加 `ANXJSaveGame`（`USaveGame`）与 `UNXJHUDWidget`（C++ 构造的 `UUserWidget`，运行时不依赖蓝图资产）；存档只覆盖本原型玩家 HP/位置/朝向/计数，不等于完整游戏存档体系。

---

## 6. 资产与目录约定（与管线一致）

```
SourceArt/NewClient/
  Characters/…  Environment/…  Audio/…  Anim/…  UI/…  Data/
Assets/NewClient/manifest.json
Content/NewClient/
  Characters/  Environment/  Audio/  Anim/  Data/  UI/  Maps/
Source/LXJNewClient/          # C++（NXJ*）
Saved/NewClient/…             # 本地清单/导入日志（不入库）
```

- 源格式：Mesh/骨架/动画 **glTF 2.0（.gltf + .bin 或 .glb）**；贴图 **PNG（2K 上限）**；音频 **WAV（16-bit PCM）**；数据 **JSON/CSV → `UPrimaryDataAsset` 或 `UDataTable`**。
- 命名：`<类别前缀>_NXJ_<语义>_<变体>`（例：`SK_NXJ_Player`、`T_NXJ_Player_BaseColor`、`AS_NXJ_Player_Attack`、`IA_NXJ_Move`）。禁止以原作名、原作 basename、原作 ID 命名新资产。
- 资产路径与清单一一对应；不在编辑器中手工另存（会绕过清单与导入器）。

---

## 7. 里程碑与验收（LXJ-693 实施后状态）

| 里程碑 | 内容 | 验收（本轮可做与否） |
| --- | --- | --- |
| **M0 设计冻结** | 本三份文档 + 任务卡 + handoff | 本轮：`py Tools/preflight.py` → `PREFLIGHT: ready`；`bash Tools/log_scan.sh` → `RESULT: 0`；`bash Tools/audit_tooling.sh` → `RESULT: clean`；**不编译/不运行** |
| **M1 新管线落地** | 新模块、Enhanced Input、UMG HUD、占位原创资产与 manifest | **已完成（LXJ-692/693）**：22 条占位资产（贴图/材质/网格/音频/DataAsset/输入/地图）；`validate_sources.py` PASS；占位来源门 PASS |
| **M2 场景与内容导入** | `L_NewClient_Arena`、导入器、占位资产生成器 | **已完成（LXJ-693）**：`bash Tools/newclient/run_asset_pipeline.sh` 全量 22/22 PASS；地图 `DefaultGameMode` 写入 `ANXJGameMode`；旧 `/Game/Replica` 不在本次原型路径中 |
| **M3 运行时闭环验证** | 移动、攻击、击败 + 计数 + 重生、反击、HUD 创建、本地存档保存/读取/重置 | **headless 已验（LXJ-693）**：`bash Tools/newclient/run_selftest.sh` → `SELFTEST RESULT: PASS`。HUD 仅验证类被创建与状态订阅日志，未做像素/截图验收；Shipping 真启动未验证 |
| **M4 原创美术替换** | 占位 → 原创美术/音频；许可登记齐全 | 清单中全部 `replaced`；发行门禁通过；无占位外未登记素材 |

**已实装命令（全部在 LXJ-693 实测）**：

```powershell
py Tools/newclient/validate_sources.py              # 期望：NEWCLIENT SOURCES: PASS (22 assets)
py Tools/newclient/validate_sources.py --self-test   # 期望：NEWCLIENT SELF-TEST: PASS (positive 1 + negative 7/7)
py Tools/newclient/check_placeholders.py             # 期望：PLACEHOLDER GATE: PASS (22 placeholder assets, 8 kinds; NOT release art)
bash Tools/newclient/run_asset_pipeline.sh           # 期望：NEWCLIENT PIPELINE: PASS
bash Tools/newclient/run_selftest.sh                 # 期望：SELFTEST RESULT: PASS
bash Tools/newclient/run_play.sh                     # 手动可玩启动（窗口模式）；⚠️ 未自动化验证
```

**M3 验收口径（待放行后写）**：一次运行给出 `run_id`、被测对象（新客户端）、启动方式、资产清单哈希、输入脚本、证据路径；通过判据 = 循环可重复（目标被击败 → 计数 +1 → 目标重生）且玩家 HP 可被目标/环境验证（若目标不反击则只验证玩家攻击侧）。**不把复刻侧结果说成原作语义。**

---

## 8. 风险与未决

| 项 | 现状 | 处置 |
| --- | --- | --- |
| 原创美术/建模工具与人力 | 未确认本机是否有 Blender 等；本轮未核查 | 先用引擎基础几何+占位；原创美术另立项 |
| 新模块加入工程 | 编译通过（`bash Tools/build_all.sh --skip-level` → Result: Succeeded） | 保持独立模块 `LXJNewClient`，不改旧玩法类 |
| 旧工程可编译性 | 历史记录 Development target 有编译问题（见 `REPLICA-ASSETS.md` §5） | 新模块不依赖旧玩法类；编译问题单列，不在本轮修 |
| 运行时验证门 | owner 本次明确授权；headless 自测 PASS | 仍需人工窗口试玩与 Shipping 打包验证（未做） |
| 命名空间与模块名 | 暂定 `LXJNewClient` / `NXJ` | owner 可以改；改后同步本设计 |
| 原作行为语义 | 全部未证（见格式规范 §4） | 新客户端按产品决定实现，不声称一致 |

---

## 9. 与旧原型的关系

- 旧原型（103 场景、角色创建、复制素材原型、`/Game/Replica/**` 导入等）**保留不动**，作为既有资产参考与工具记录。
- 新客户端最小原型**不继承**旧原型代码、不加载旧内容、不依赖旧地图；两者只共享引擎工程、官方导入路径经验与工作流门禁。
- 是否将旧原型内容迁移进新管线（重导为原创/可替换资产）另立任务卡，**本轮不做**。
