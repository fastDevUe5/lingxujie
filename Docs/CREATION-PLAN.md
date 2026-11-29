# 创建角色（CharMake）：按 UE5 官方重构的计划

> 定于 2026-12-01。硬约束见 `AGENTS.md` 0 条：**实现方式一律用 UE5 官方机制**，
> 原作（研究区/截图/客户端源码）**只提供行为、数值和资产**。本文只写"用什么做、怎么验收"。

## 一、结论（先说要做什么）

现有实现是混合体：Canvas 手绘面板 + `IsInputKeyDown` 逐帧轮询 + 脚本生成的 C++ 数组头 + 手搓相机。
**保留已经验证正确的部分，把其余推倒，按官方机制重搭。** 不修旧代码。

## 二、官方机制与本项目对应（每条给源码位置）

| 用途 | 官方机制 | 源码/资产位置 | 现状 |
| --- | --- | --- | --- |
| 面板 UI | **UMG** `UUserWidget` | `UMG/Public/UserWidget.h` | `ULXJCreationWidget` 已按官方建（C++ 构建控件树） |
| 面板在场景里可见/可摆 | **`UWidgetComponent`** | `UMG/Public/Components/WidgetComponent.h:338/:344` | 已用（`EWidgetSpace::World`） |
| 输入 | **Enhanced Input** | `EnhancedInput/Public/EnhancedInputComponent.h`、`InputAction.h`、`InputMappingContext.h` | **未做**（现在轮询） |
| 选项/部件数据 | **`UDataTable` + `FTableRowBase`** | `Engine/Classes/Engine/DataTable.h` | **未做**（现在生成 C++ 头） |
| 分部件（发型/脸/武器） | **`SetLeaderPoseComponent`** | `Engine/Classes/Components/SkinnedMeshComponent.h:1884` | 已用 |
| 场景隔离 | 一图一 GameMode（`AWorldSettings::DefaultGameMode`） | `Engine/Classes/Engine/WorldSettings.h:634` | 已用（`L_CharMake`） |
| 跨场景数据 | `UGameInstanceSubsystem` | `Engine/Classes/Engine/GameInstance.h:440` | 已用（`ULXJFlowSubsystem`） |
| 预览取景 | 独立关卡 + 相机（嵌界面时才 `SceneCaptureComponent2D`） | `SceneCaptureComponent2D.h:80/:288` | 用独立关卡相机 |

**官方示例能直接借的部分**：UE5 自带的 **Third Person 模板**就是"Enhanced Input + GameMode/Pawn/Controller + UMG HUD"
的标准搭法，输入与 UI 的组织方式照它抄（不用它的角色美术）；Epic 没有"创角界面"官方范例，
创角逻辑自己写，但**只写逻辑，框架照模板**。

## 三、目标结构（重搭后）

```
UDataTable (CharMakeOptions)          ← 4 组选项 + 部件清单（行结构 FCharMakeOptionRow）
        │
ULXJFlowSubsystem (GameInstance)      ← 只传 FLXJCharacterDef（纯数据）
        │
ALXJCharMakeGameMode                  ← 生成：身体(leader) + 发型/脸(follower) + 面板(UWidgetComponent)
  ├─ ALXJCharMakeController           ← Enhanced Input：IA_Move/IA_Confirm/IA_Cancel/IA_Rotate/IA_Zoom
  ├─ ALXJCharMakePawn                 ← 相机（官方 CameraComponent + SpringArm，带碰撞/臂长参数）
  └─ ULXJCreationWidget (UMG)         ← 面板：从 DataTable 读选项，输入由 Controller 驱动
```

## 四、分阶段与验收（一次只做一阶段）

**P0 清理（一次性，先做完再动手）**
删除：`LXJCharMakeHUD.*`（Canvas 面板）、`LXJCreation.*`（占位状态机）、`LXJCreationData.h`、
`LXJCharMakeOptionsData.h`（脚本生成的 C++ 头）、`LXJHUD` 里的 creation 分支、`Tools/creation_data.py` 的 C++ 头输出。
保留：`LXJFlowSubsystem.*`、`LXJCharacterDef.h`、`LXJFrontEndModes.*`、`LXJCharMakePawn.*`（改成官方相机写法）、
`LXJCreationWidget.*`、三张前端关卡、`Tools/build_frontend_maps.py`、`Tools/set_scene_views.py`。
验收：`bash Tools/build_all.sh --skip-level` 通过 + `bash Tools/log_scan.sh` = `RESULT: 0`。

**P1 数据（DataTable）**
建 `FCharMakeOptionRow : FTableRowBase`（Group/Value/Label/AssetPath），
用 `Tools/build_charmake_table.py` 从 `Assets/UI/char_make_options.json` **生成 `.csv` 并导入为 `UDataTable`**（官方导入路径）。
验收：`py Tools/build_charmake_table.py --check` 打印行数；面板显示的文字来自表（改表即改界面）。

**P2 输入（Enhanced Input）**
`UInputAction` 资产：Move(2D)/Confirm/Cancel/Rotate/Axis1D(Zoom)；`UInputMappingContext`：↑↓←→、Enter、Esc、
鼠标右键拖拽、滚轮。`ALXJCharMakeController::SetupInputComponent` 用 `UEnhancedInputComponent::BindAction` 绑定。
验收：PIE 里按 ↑↓ 切换选项、Enter 确认、右键拖拽转角色——日志各打一行，`RESULT: 0`。

**P3 面板（UMG 表现）**
`ULXJCreationWidget` 由 DataTable 构建 6 行 + 创建/取消；位置与角色同框（右侧，参照原作比例 251×389，按 1080p 换算）。
验收：编辑器视口里能看到面板与角色（`UWidgetComponent` 世界空间），PIE 里与游戏内视角一致。

**P4 换装（leader pose）**
发型/脸/武器切换 = 换 follower 组件的 `SkeletalMeshAsset`（同一 leader 姿态），武器按原作 6 类挂右手 socket。
验收：切换 4 组选项各有日志 + 截图；提交后 `FLXJCharacterDef` 带进世界仍生效。

## 五、需要人确认的三件事

1. **P0 的删除清单**是否同意（尤其 `LXJCharMakeHUD.*`、`LXJCreation.*`、两个生成头）？
2. **面板放哪**：世界空间放在角色右侧（编辑器可见，B 方案），还是继续屏幕空间（A 方案）？默认按 B。
3. **原作数值**（251×389、42 个选项、缩放 0.9+0.2r）当作参照直接采用，不再逐项核对，对吗？
