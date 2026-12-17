# 任务卡：LXJ-509（character · 创建预览默认武器「剑」挂右手并随性别/武器行显隐）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`d48d3e0`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

创建预览默认是剑姿（`stand_gum`）却空手。按固定客户端 `AppearanceManager::ShowWeapon`（`WEAPON_ATTACH_BONENAME_R="Bone_R"`，无额外偏移）与玩家角色 LXJ-487 的已验证做法，把默认武器 **剑（12050 → 11210.mod，复用既有 `SM_PlayerSword` + `M_Char_gum2`/`_nospec`）** 以静态网格组件 `CreationWeapon` 挂到两性创建 base 的 `Bone_R` 骨骼（相对变换单位）；仅在 `Weapon == 0` 且为当前性别时可见（武器行 1–5 的模型本卡未导入 → 隐藏剑，后续卡补）；取消/切性别/切回剑恢复正确显隐。验收：`CHARMAKE_PANEL: PASS failures=0`（含武器组件断言）；浮窗 PIE 截图 `Saved/Screenshots/LXJ509_charmake_sword.png` 可见右手持剑；独立 uepy 探针读回组件父组件/socket/网格/可见性。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 550 节。
- `Docs/CHARACTER-WEAPON.md`（11210/gum2 身份、挂点 `Bone_R`、玩家 `PlayerSword` 做法、`Tools/build_player_weapon.py`）。
- `Saved/scratch/research/AppearanceManager.cpp` 的 `ShowWeapon`（剑/刀/枪 → `Bone_R`；弓 → `Bone_L`；拳 → `Bone_R`+`_L`→`Bone_L`；暗器 → `_R`/`_L` → `Bip01 R/L Forearm`）。
- `Source/LingXuJie/LXJCharacter.cpp:229-246`（玩家剑：`NewObject<UStaticMeshComponent>` + `RegisterComponent` + `AttachToComponent(Body, KeepRelativeTransform, "Bone_R")`）。
- `Source/LingXuJie/LXJFrontEndModes.cpp`（`SpawnPreviewCharacter`、`SetPreviewStance`、`ApplyAppearance`、`ApplyPreviewScale`、`FindPreviewBase`）、`Source/LingXuJie/LXJCreationWidget.cpp` 的 `LingXuJie.CharMakePanelCheck`（默认/性别/武器/取消段）。

## 允许修改

- `Source/LingXuJie/LXJFrontEndModes.cpp`：新增 `CREATION_SWORD_PATH` 常量；匿名命名空间 `SetPreviewWeaponVisible(UWorld*, int32 Sex, int32 Weapon)`；`SpawnPreviewCharacter` 在每性 base 上创建 `CreationWeapon`（`UStaticMeshComponent`，`AddInstanceComponent`+`RegisterComponent`+`AttachToComponent(BasePose, KeepRelativeTransform, "Bone_R")`，无碰撞/无导航）；`ApplyAppearance` 调 `SetPreviewWeaponVisible`；补头文件包含。
- `Source/LingXuJie/LXJCreationWidget.cpp`：仅 `LingXuJie.CharMakePanelCheck` 增加武器组件断言（默认男可见挂在 `Bone_R`、`SM_PlayerSword`；性别右切 → 女可见男隐藏；武器右切 → 隐藏；Cancel → 男可见）。
- `Saved/scratch/*`（PIE 探针/截图脚本）、`Saved/Screenshots/LXJ509_*.png`。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`、`Docs/CREATION-PLAN.md`、`Docs/CHARACTER-WEAPON.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。

## 禁止

- 不导入新资产、不建材质、不改 `SM_PlayerSword`/玩家角色/其他关卡；不碰 `creation_base` 网格/动画/材质（LXJ-508 状态保持）。
- 不新增 UPROPERTY/UFUNCTION/UCLASS 成员（类布局不变 → Live Coding）；武器组件按名字 `CreationWeapon` 在 base actor 的组件里查找，不缓存成员。
- 不改武器 1–5 的站姿切换/面板/数据表/登录条/场景机位；不为武器 1–5 生成占位几何。
- 不碰研究区；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/` 二进制。

## 执行步骤

1. 先停 PIE。按卡改 `LXJFrontEndModes.cpp`：`SpawnPreviewCharacter` 在两性 base 上各建 `CreationWeapon` 静态网格组件并 `AttachToComponent(..., TEXT("Bone_R"))`；`ApplyAppearance` 调 `SetPreviewWeaponVisible(World, Sex, Weapon)`（`Sex == 当前性别 && Weapon == 0`）。
2. `LXJCreationWidget.cpp` 的 `CharMakePanelCheck` 增加武器断言 + `INFO weapon` 报告行（默认/性别切换/武器 3/取消 四处）。
3. `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` → `Live coding succeeded`。
4. 浮窗 PIE：`bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`（含 weapon 行）；独立探针 `Saved/scratch/lxj509_probe_weapon.py` 读回两性 `CreationWeapon` 的父组件=`SkeletalMeshComponent0`、attach socket=`Bone_R`、mesh=`SM_PlayerSword`、可见性（默认男 True/女 False）；SlateInspector Screenshot → `Saved/Screenshots/LXJ509_charmake_sword.png`（右手持剑、剑在 `Bone_R` 上朝向正确）；`StopPIE`；编辑器留 `L_CharMake` 创建视角、`windows: none`。
5. 文档 + 门禁（`log_scan`/`preflight`/`audit_tooling`/`audit_data`/`retro`）+ 提交 + `handoff.py`。

## 验收命令与期望

```bash
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：result: Live coding succeeded
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE 中
# 期望：CHARMAKE_PANEL: PASS failures=0（INFO weapon: 默认男可见 Bone_R/SM_PlayerSword，女隐藏；武器行 3 隐藏；Cancel 恢复）
bash Tools/uepy.sh Saved/scratch/lxj509_probe_weapon.py    # 浮窗 PIE 中
# 期望：LXJ509: PASS ...（CreationWeapon 父组件/socket=Bone_R/mesh=SM_PlayerSword/visible 男True 女False）
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/audit_tooling.sh
# 期望：RESULT: clean
py Tools/audit_data.py
# 期望：skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：默认剑在两性 base 上挂 `Bone_R`（相对单位）与显隐状态机（默认/性别/武器行/Cancel）经 C++ 面板检查与独立 uepy 探针读回；PIE 截图目视剑在右手；日志/数据/工作流/教训门禁。
- 盲区：武器行 1–5（拳/刀/枪/弓/暗器）模型未导入（映射已用固定客户端 ItemList col32→ModList 解出：13210/15210/17250/19210/21210 + w 版；挂点按 `ShowWeapon`：拳 Bone_R+`_L`→Bone_L、弓 Bone_L、暗器 `_R`/`_L`→`Bip01 R/L Forearm`）——选这些行时剑隐藏、空手；剑在 `Bone_R` 上的朝向/缩放未与固定客户端同机位像素对照（沿用玩家 LXJ-487 同骨架同挂点实测）；只测 1286×760 浮窗；C++ 只走 Live Coding（磁盘模块仍 12:33），未跑 `run_tests.sh`。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 NEXT-SESSION 第 551 节；验收：PASS（`Live coding succeeded`；`CHARMAKE_PANEL: PASS failures=0` 含 `INFO weapon: male socket Bone_R parent SkeletalMeshComponent0 mesh SM_PlayerSword, cancel male=1 female=0`；`LXJ509_PIE: PASS bases=2 weapons=2 male_visible=True female_visible=False problems=0`）。
- 偏差与风险：武器 1–5 模型未导入（选拳/刀/枪/弓/暗器时剑隐藏）；剑朝向未与客户端像素对照；Python 探针读不到 attach parent/socket（由 C++ 断言覆盖）；C++ 仅 Live Coding（磁盘模块仍 12:33）；未跑 run_tests。
- 完整证据：`Docs/NEXT-SESSION.md` 第 551 节 / `Docs/CREATION-SCENE-RESEARCH.md` 第 10 节 / `Docs/CHARACTER-WEAPON.md` 第 7 节 / `Saved/Screenshots/LXJ509_charmake_sword.png`
