# 任务卡：LXJ-491（character · CREATE-004 运行时性别切换/女性预览显示）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`e18a336`（LXJ-490 卡片补记）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果最多 5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

`L_CharMake` PIE 中性别行在侠士/侠女之间切换时，预览**即时显示对应性别的完整部件**：男性库（base + 8 发型 + 8 脸型，发型 6–8 改用新导入的 `m_hair_11/12/13`）与女性库（`CreationPartsW`，base + 8 发型 + 8 脸型，LXJ-490 已导入）同时预置、按 sex 标签只显示当前性别的 17 个部件；两性各自的 6 种持械站姿与身高/体格缩放都作用于两套，且各自脚底不丢；发型/脸型选择按当前性别的 8 项显示正确的一个。面板检查新增性别断言并通过。

## 官方机制三问

1. **官方机制**：已有官方路径不变——分部件 `SetLeaderPoseComponent`（`SkinnedMeshComponent.h:1884`）、单节点动画 `SetAnimation/Play`、`USceneComponent::SetRelativeScale3D`、`AActor::GetActorBounds`；性别切换沿用 UMG 按钮 delegate → `ALXJCharMakeGameMode::ApplyAppearance`，通过 `SetActorHiddenInGame` 只显示当前性别的部件。**不引入平行姿态/动画系统**；不新增 C++ 类成员（文件静态常量与函数）以避免类布局变化。
2. **官方名字**：`USkeletalMeshComponent::SetLeaderPoseComponent`、`UAnimSingleNodeInstance::GetAnimationAsset`、`AActor::SetActorHiddenInGame`、`AActor::GetActorBounds`、`USceneComponent::SetRelativeScale3D`；数据侧 `CreationPreviewSexM/W` 为项目自定义 actor tag（沿用既有 `CreationPreview*` tag 体系）。
3. **与官方差**：当前 `LXJFrontEndModes.cpp` 只 spawn 男性一套 17 个部件（base 默认播男 `SK_CreationBasestand_gum`；发型 6–8 仍指旧 `m_hair06..08`），`SetHairVisible/SetFaceVisible/SetPreviewStance/ApplyPreviewScale` 都不分性别，女性库虽已导入但运行时未使用。本轮按官方机制补两套装配、按 sex 只显示当前套，并把男性发型数组改指 LXJ-490 导入的 `m_hair_11/12/13`。

## 先读

- `Docs/workflow/current.json`、本卡、`Docs/NEXT-SESSION.md` 第 531 节（LXJ-490）。
- `Docs/CREATION-PLAN.md` 的 CREATE-004、`Docs/CHARACTER-ASSETS.md` 第 11 节（两库部件表/路径/动画名）。
- `Source/LingXuJie/LXJFrontEndModes.cpp` 的创建预览段（37–300、348–531、535–563），`Source/LingXuJie/LXJFrontEndModes.h`（只读，不改声明），`Source/LingXuJie/LXJCreationWidget.cpp` 的面板检查段（720–1006），`Source/LingXuJie/LXJCharMakePawn.cpp`（只读，确认相机选可见 target）。
- 资产实际路径：`Content/Moxiang/Skeletal/CreationPartsW/**`、`CreationParts/m_hair_11|m_hair_12|m_hair_13/**`；LXJ-490 读回证据 `Saved/scratch/check_creation_parts_libraries.py` 输出。

## 允许修改

- `Source/LingXuJie/LXJFrontEndModes.cpp`（创建预览常量/辅助：两套 base/hair/face/stance 路径、sex tag、SpawnPreviewCharacter、SpawnPart 默认站姿参数、SetHairVisible/SetFaceVisible/SetPreviewStance/ApplyPreviewScale/ApplyAppearance、lift 定时器、调试命令的 sex 适配）。
- `Source/LingXuJie/LXJCreationWidget.cpp`（仅 `LingXuJie.CharMakePanelCheck` 的断言与辅助：sex 感知的 base/hairstyle/face 查询、性别切换/女性站姿/缩放/脚底/34 部件/Cancel 断言）。
- 本卡、`Docs/CREATION-PLAN.md`（CREATE-004 状态）、`Docs/CHARACTER-ASSETS.md`（第 11 节材质 usage 备注与运行时验证状态）、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Saved/scratch/` 下的验证脚本/截图/日志。
- 验证用的临时 PIE 启动/交互脚本、`Saved/Screenshots/LXJ491_*.png`。
- `Tools/build_character.py`：仅补材质 usage 设置（`used_with_skeletal_mesh=True`）。LXJ-490 的官方 commandlet 新建材质没有该 flag，PIE 报 `missing usage flag SkeletalMesh! Default Material will be used in game`，女性显示灰模；现有受影响的 18 个材质用一个 scratch 修复脚本只置位并保存（不改网格/动画/贴图/材质图）。
- `Assets/Map/log_allowlist.json`：仅为 3 个已查明来源且无引用的遗留实验材质（`M_Char_m_moomyung_dds`、`M_LowSet_Armor_rot90`、`M_LowSet_Armor_uvswap`）的 `Failed to compile Material` 警告加带原因/日期/count=1 的条目；来源分别是 `Saved/scratch/{moomyung_dds,rot90_test,uvswap_test}.py`，AssetRegistry 无 referencers，仅被材质扫描加载。不改其他条目。
- 不改 `LXJFrontEndModes.h`、`LXJCharMakePawn.*`、`LXJCreationWidget.h` 或其他 C++（如面板检查需要新成员，停下报告而不是扩类）。

## 禁止

- 除上面允许的 `Tools/build_character.py` usage 设置与现有材质仅 `used_with_skeletal_mesh` 置位外，不改资产/工具/材质（`Tools/**`、`Assets/**`、`Content/**`）；不改玩家角色/地图/UI 字体/流程；不删除旧 `m_hair06..08`。
- 不改 `.h` 或新增 UPROPERTY/UFUNCTION/UCLASS 成员（本轮应保持类布局不变，优先 Live Coding）。
- 不跑 `RunGame.ps1`；不擅自用 `taskkill`/`Stop-Process`/`EditorGuard restart` 关编辑器；需要落盘 UBT 时只用 `py Tools/editor_restart.py --action close --reason "..."` 且先看 `py Tools/editor_restart.py --status` 的 1 小时限额。
- 不靠改阈值/删测试/白名单掩盖失败；每步结束恢复 `L_ReplicaMap17` 默认机位。

## 执行步骤

1. 编辑 `LXJFrontEndModes.cpp`：新增 `PART_BASE_MESHES[2]`、`PART_BASE_STANCE_CLIPS[2][6]`、`PART_HAIR_MESHES[2][8]`（男性 6–8 改 `m_hair_11/12/13`）、`PART_FACE_MESHES[2][8]`、`PREVIEW_SEX_TAGS[2]`；`SpawnPreviewCharacter` 同时 spawn 两套（base+8+8），各自 `SetActorHiddenInGame`/sex tag；`SetPreviewSexVisible`、sex 感知的 `SetHairVisible/SetFaceVisible`；`SetPreviewStance` 对两套 base 用各自性别 clip；`ApplyPreviewScale` 对两套各自缩放并各自脚底补偿；lift 定时器按 sex 分组抬到 FloorZ；`SpawnPart` 的 base 默认 clip 参数按性别传；`ApplyAppearance` 传 sex。男性 new hair 资源路径 `/Game/Moxiang/Skeletal/CreationParts/m_hair_11/m_hair_11/SkeletalMeshes/SK_CreationMHair11.SK_CreationMHair11` 等。
2. Live Coding 编译：`powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1` → 日志 `Live coding succeeded`（失败先记录，不盲关编辑器）。
3. PIE `L_CharMake`（`Saved/scratch/pie_start_panel.json`），跑 `bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py` → 期望 `CHARMAKE_PANEL: PASS failures=0`（含新性别断言）；日志含两套 spawn、`stance sex 0/1`、`scale ...`、`parts -> sex 0/1`。
4. 真实 Slate 交互截图：侠女默认（sex 1、hair 0、face 0、武器 0）与侠女换发型/脸/武器/身高（例如 发型晴空长发/脸慈祥/武器弓/身高 0.18）各一张，存 `Saved/Screenshots/LXJ491_female_default.png`、`LXJ491_female_changed.png`；日志确认 `parts -> sex 1 ...`、`stance sex 1 weapon ...`。
5. 收尾前跑 `bash Tools/run_tests.sh`（期望 `completed=23 failed=0 / ALL TESTS PASSED`）；若需落盘 UBT，用 `py Tools/editor_restart.py --action close --reason "final UBT for LXJ-491 C++ module"` → `bash Tools/build_all.sh --skip-level` → 重开编辑器/布局/恢复关卡与默认机位，再跑面板检查确认。
6. 门禁与收尾：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/harvest_skill.py --check`；卡改 done、提交、handoff。

## 验收命令与期望

```bash
powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1
# 期望：日志含 "Live coding succeeded"；若落盘 UBT 则改为：
bash Tools/build_all.sh --skip-level
# 期望：Result: Succeeded

bash Tools/run_tests.sh
# 期望：completed=23 failed=0 / ALL TESTS PASSED

# PIE L_CharMake 后：
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py
# 期望：CHARMAKE_PANEL: PASS failures=0（新断言：default sex0 男显示/女隐藏；
#       sex1 女显示/男隐藏 + SK_CreationWHair01/Face01 + 女 base stance SK_CreationBaseWstand_gum；
#       hair1 -> WHair02；face1 -> WFace02；weapon3 -> 女 SK_CreationBaseWstand_chang；
#       height .25/build .75 -> 两套 scale (1.050,0.950,1.050)、各自脚底 ≤0.5 cm、34 部件缩放；
#       Cancel -> 男显示/女隐藏、两套 stand_gum、scale 1）

bash Tools/log_scan.sh
# 期望：RESULT: 0
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：两性 17+17 部件 spawn 与显隐、sex tag、男性 new hair 6–8 路径、两性各自 6 站姿切换、两性各自缩放/脚底、面板检查的性别断言、真实 Slate 截图、run_tests 与日志/工作流门禁。
- 盲区（未验证不得声称）：女性/男性外观贴图观感、`w_face07/08` 与发型的逐项语义正确性、女性站姿动作与客户端逐帧一致、武器网格不挂预览（原作只换动作）、103 场景、UI 图集/字体、CREATE-005 闭环；相机在性别切换后的取景/脚底与地面接触未做逐帧量化（只验证组件脚底）。

## 止损

同一问题两轮没有新证据就停，写卡点报告（官方路径、命令、证据、怀疑原因 A/B/C）；不得用改阈值/删测试/白名单或猜资产掩盖。Live Coding 若因 add/remove 成员类布局失败，停下说明，不擅自扩类；需要关闭编辑器时先看 restart 限额。

## 交接

- 完成后：结果写进 `Docs/NEXT-SESSION.md` 新节（`handoff.py` 的 `session.body_file`），再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作 `54a948e`（handoff 指针 `a942586`）；验收：final UBT `Result: Succeeded`、`run_tests` `completed=23 failed=0 / ALL TESTS PASSED`、PIE `CHARMAKE_PANEL: PASS failures=0`（含两性 default/性别切换/发型 5–7 新资产/站姿/34 部件缩放/脚底/Cancel）；截图 `LXJ491_female_default.png`、`LXJ491_female_changed.png`。
- 偏差与风险：LXJ-490 的 commandlet 新建材质缺少 `used_with_skeletal_mesh`，PIE 女性显示灰模（18 条 usage 警告）；已修 `Tools/build_character.py` 以后新建材质置位，并用 scratch 脚本给 28 个现有 `M_Char_*` 材质只置位保存（重跑 `changed=0`），最终 PIE 无该警告；女性外观/站姿未与客户端逐项对照，武器网格/103 场景/UI/字体/完整闭环仍未做。
- 完整证据：`Docs/NEXT-SESSION.md` 第 532 节 / `Saved/scratch/`。
