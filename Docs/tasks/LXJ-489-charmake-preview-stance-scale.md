# 任务卡：LXJ-489（character · CREATE-004 预览联动：身高/体格缩放 + 武器行 6 种持械站姿）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`d4e685f`（LXJ-488 收尾）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果最多 5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

`L_CharMake` PIE 中，面板的**身高/体格滑块实时缩放预览部件**（本地 Y 乘 `HeightScale`、本地 X/Z 乘 `BuildScale`，脚底世界 Z 不变），**武器行切换 6 种持械站姿**：剑 `stand_gum` / 拳 `stand_kwon` / 刀 `stand_do` / 枪 `stand_chang` / 弓 `stand_gung` / 暗器 `stand_amki`（默认武器 0 = `stand_gum`）；发型/脸型可见性仍走 Leader Pose。只改预览的缩放/站姿与必要的导出/导入工具；不改玩家角色、女性、其他关卡或流程。

## 官方机制三问

1. **官方机制**：同一骨架的动画切换用 `USkeletalMeshComponent::SetAnimationMode(EAnimationMode::AnimationSingleNode)` + `SetAnimation(UAnimSequence)` + `Play(true)`；缩放用 `USceneComponent::SetRelativeScale3D`（`SceneComponent.h`），包围盒用 `AActor::GetActorBounds`；glTF 多动画由官方 Interchange 导入（`UAssetImportTask`，`Tools/build_creation_parts.py` 既有路径）；多部件共姿态继续用 `SetLeaderPoseComponent`（`SkinnedMeshComponent.h:1884`）。
2. **官方名字**：`USkeletalMeshComponent::SetAnimationMode/SetAnimation/Play`、`FSingleAnimationPlayData::AnimToPlay`（`Engine/Public/SingleAnimationPlayData.h`）、`USceneComponent::SetRelativeScale3D`、`AActor::GetActorBounds`、`EAnimationMode::AnimationSingleNode`。
3. **与官方差**：现在预览 base 只播 `SK_CreationBase_Anim`（单一 stand_default），`ApplyAppearance` 只切发型/脸型可见性；身高/体格滑块不缩放预览、武器行只改标签。按官方把 base 的 glTF 导出 7 条 clip 并导入，在 `ApplyAppearance` 切站姿、按定义缩放部件，滑块回调也通知预览。

## 先读

- `Docs/workflow/current.json`、本卡、`Docs/NEXT-SESSION.md` 第 529 节（最新）。
- `Docs/CREATION-PLAN.md`（CREATE-004）、`Docs/CREATION-UI-ORIGINAL.md`（武器行只改动作 `eMotion_Battle_Gum_Standard + index`；身高/体格 `0.9 + rate*0.2`）。
- `Source/LingXuJie/LXJFrontEndModes.cpp`（`SpawnPreviewCharacter` / `ApplyAppearance` / `SpawnPart`）、`LXJCreationWidget.cpp`（`OnHeightChanged/OnBuildChanged` 与 `ApplyToPreview`）、`LXJCharacter.cpp`（玩家 `ApplyCreationDef` 的本地 Y=身高、X/Z=体格先例）。
- `Tools/export_creation_parts.py`、`Tools/build_creation_parts.py`、`Tools/export_mod_anim_gltf.py`（支持逗号分隔多 clip）、`Tools/lxj_sources.py`。
- 站姿源：`stand_default/stand_gum` 在 `Saved/CharacterExtraction/20261208-162400/creation_motion_sources/`；`stand_kwon/do/chang/gung/amki` 在研究区 `extracted/Titan/`（只读）。

## 允许修改

- 新增 `Tools/export_creation_stance_clips.py` 或改 `Tools/export_creation_parts.py`（base 导出 7 clip；解析 `Saved/CharacterExtraction/.../creation_motion_sources` 与研究区 `extracted/Titan`，打印每个 clip 的来源/数量）。
- `Tools/build_creation_parts.py`（`--only <stem>`；base 导入后读回 7 个动画资产名并断言）。
- `Content/Moxiang/Skeletal/CreationParts/creation_base/**`（只重导 base；旧 `SK_CreationBase_Anim` 保留回滚，内容不入库）。
- `Source/LingXuJie/LXJFrontEndModes.cpp`（站姿/缩放/日志；不改类布局）、`LXJCreationWidget.cpp`（滑块回调通知预览；面板检查命令补断言）。
- `Source/LingXuJie/Private/Tests/LXJCreationStateTests.cpp`（如需要补纯逻辑测试）。
- `Docs/CREATION-PLAN.md`（CREATE-004 状态/事实）、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Saved/scratch/` 验证脚本/截图。

## 禁止

- 不改 `L_ReplicaMap17`/`L_CharMake`/`L_Character` 关卡或相机默认；不改玩家 `ALXJCharacter`、`m_character_stand`/`PlayerCharacter` 资产；不导入女性外观、不建 103 场景、不改 UI 图集/字体、不改创建流程/存档。
- 不把武器模型挂到预览（原作的武器行只换动作；武器网格/装备属后续块）；不做 Canvas/HUD/逐帧轮询；不改 glTF 导出器或导入器行为（除非发现必要 bug 并记录证据）。
- 不关闭/重启编辑器（不改类布局；全部走 Live Coding，最终 UBT 只在确实需要时按卡说明做）；不批量 GUI 保存；不跑 `RunGame.ps1`；不靠改阈值/白名单掩盖错误。

## 执行步骤

1. 冻结输入：核对 7 个 ANM 的来源与 SHA-256；导出 `creation_base` 多 clip glTF 到 `Assets/Moxiang/ue_import/batch/creation/creation_base.gltf`；断言 glTF 动画名 = 7 个 clip。
2. `bash Tools/uepy.sh Tools/build_creation_parts.py --only creation_base`：官方 Interchange 只重导 base，读回并打印 7 个 `AnimSequence` 资产名（预期 `SK_CreationBase<clip>`，以实测为准）；其他 16 个部件/材质不动。
3. `LXJFrontEndModes.cpp`：base 默认播 `stand_gum`；`ApplyAppearance` 中按 `Definition.Weapon` 切 6 个站姿（同一资产才跳过）；对 base/hair/face 全部部件按 `(BuildScale, HeightScale, BuildScale)` 设置组件相对缩放，并用 base 的旧/新包围盒把脚底世界 Z 补偿回原值；日志 `CHARMAKE: stance ...` / `CHARMAKE: scale ...`。
4. `LXJCreationWidget.cpp`：`OnHeightChanged/OnBuildChanged` 末尾调 `ApplyToPreview()`；扩展 `LingXuJie.CharMakePanelCheck`：默认站姿、武器右到 3=stand_chang、滑块 0.25/0.75 后 base 相对缩放 `(1.05,0.95,1.05)` 且脚底 Z 误差 ≤0.5 cm、Cancel 回默认站姿与缩放 1。
5. Live Coding 后 PIE 验证：面板检查 + 截图（默认剑姿势、武器 3 枪姿势、身高/体格两端），确认发型/脸型切换仍在；门禁全跑。
6. 收尾：卡改 done，工作提交，`py Tools/handoff.py --spec Saved/scratch/handoff.json`。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready

py Tools/export_creation_parts.py --only creation_base
# 期望：creation_base ok ... clips=stand_default,stand_gum,stand_kwon,stand_do,stand_chang,stand_gung,stand_amki
# 期望末行：1 of 1 exported

py Tools/export_creation_parts.py --check
# 期望：creation_base clips: stand_default,stand_gum,stand_kwon,stand_do,stand_chang,stand_gung,stand_amki
# 期望末行：17 part glTF(s) present

bash Tools/uepy.sh Tools/import_creation_base.py
# 期望：creation_base ... 8 animation(s): SK_CreationBase_Anim（旧回滚）, SK_CreationBasestand_amki, ..._chang,
#       ..._default, ..._do, ..._gum, ..._gung, ..._kwon；1 of 1 part(s) imported

bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py
# 前置：编辑器停在 L_CharMake 且 PIE 运行中
# 期望：CHARMAKE_PANEL: PASS failures=0（含 stance 与 scale 断言）

bash Tools/run_tests.sh
# 期望：ALL TESTS PASSED

bash Tools/log_scan.sh
# 期望：RESULT: 0

bash Tools/audit_tooling.sh
# 期望：RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：base glTF 的 7 个 clip 导出/导入/读回、PIE 中 6 种站姿的切换（按武器行）、身高/体格缩放与脚底保持、滑块即时联动、默认剑姿、原有发型/脸型切换回归、脚本/日志/自动化门禁。
- 盲区（未验证不得声称）：武器模型网格/装备不挂预览（原作只换动作）；`eMotion_Battle_Gum_Standard + index` 的枚举数值顺序未从固定客户端源码重解，映射依据是文件语义名与选项顺序；站姿动作的时长/循环/与客户端逐帧一致性未对照；女性/103 场景/UI 图集/字体/创建闭环未做；缩放后衣摆穿插未逐件目检；未做 Shipping cook。

## 止损

同一问题两轮没有新证据就停，写卡点报告（官方路径、命令、证据、怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。导入异常不得删资产凑通过；`export_mod_anim_gltf.py` 若需改动先证明确实是 bug 并另行记录。

## 交接

- 完成后：结果写进 `Docs/NEXT-SESSION.md` 新节（由 `handoff.py` 的 `session.body_file` 写入），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交见 `Docs/NEXT-SESSION.md` 第 530 节 / handoff `work_commit`。
- 验收：`py Tools/export_creation_parts.py --only creation_base` → `creation_base ok ... clips=stand_default,stand_gum,stand_kwon,stand_do,stand_chang,stand_gung,stand_amki / 1 of 1 exported`；`py Tools/export_creation_parts.py --check` → `17 part glTF(s) present`；`bash Tools/uepy.sh Tools/import_creation_base.py` → `creation_base 8 animation(s): SK_CreationBase_Anim, SK_CreationBasestand_amki, ..._chang,_default,_do,_gum,_gung,_kwon / 1 of 1 part(s) imported`；PIE `CHARMAKE_PANEL: PASS failures=0`（默认 stand_gum、武器右到 3=stand_chang、height .25/build .75 → 相对缩放 `(1.050,0.950,1.050)`、脚底偏移 ≤0.5 cm、17 个部件全部缩放、Cancel 回默认）；`bash Tools/run_tests.sh` → `completed=23 failed=0 / ALL TESTS PASSED`；真实 Slate 武器行切换日志覆盖 `stand_gum/kwon/do/chang/gung/amki` 全部 6 种；截图 `LXJ489_default_stance.png`、`LXJ489_stance_gung_scale.png`（真实 Slate 操作到武器 4=弓，面板与姿态同时变化，身高滑到 0.18）。
- 偏差与风险：`build_creation_parts.py` 的旧默认目标 `/Game/Moxiang/Skeletal/Creation` 与运行库 `CreationParts` 不一致，首次误把 base 重导入旧 Creation 库（旧 `SK_CreationBase_Anim` 仍保留）；已把默认改为 `CreationParts` 并重导，旧 Creation/creation_base 被同源覆盖（未删）；武器模型不挂预览（原作只换动作）；6 种站姿的枚举顺序按文件语义名与选项顺序，未重解客户端枚举；女性/103 场景/UI 图集/font/闭环未做。
- 完整证据：`Docs/NEXT-SESSION.md` 第 530 节；`Saved/scratch/charmake_panel_check.py`；`Saved/scratch/log_panel.txt`。
