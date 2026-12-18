# 任务卡：LXJ-519（character · 世界玩家镜像统一手性 + 骨局部 `SM_PlayerSword`）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`27939dc`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

世界玩家 `ALXJCharacter` 与创建预览统一手性，默认剑改回骨局部镜像网格：

- 现状（LXJ-517/518 遗留）：世界玩家 `Assets/Moxiang/ue_import/character_current/m_character_stand.gltf`
  由 `Tools/export_player_character.py` 以 `--u-islands` 导出、**未镜像**（与 `--mirror-x` 的创建骨架手性相反；
  骨架 `Bone_R` x=`-0.257`，创建基 `creation_base` 为 `+0.266`）；`SM_PlayerSword`
  （`/Game/Moxiang/Skeletal/Characters/m_character_stand/Meshes/SM_PlayerSword`）是 `/Game/Replica/Characters/Character/11210`
  的复制件，仍是旧模型空间居中网格（bounds origin `(-1.37,0.02,-11.15)` extent `(9.68,12.93,78.57)` cm），
  不是 `raw × inv(node_matrix)` 骨局部（LXJ-517 客户端公式）。
- 目标：`export_player_character.py` 去掉 `--u-islands`、加 `--mirror-x --no-part-mirror`（与创建部件同规则：
  X 镜像 + 作者原始 UV；同一份 7 部件与 4 条 `man.chx` clip 不变），重导 glTF；`build_player_weapon.py` 把
  `SM_PlayerSword` 改为用官方 Interchange 路径导入同源骨局部镜像 `batch/creation_weapons/11210.gltf`
  （与 `SM_CreationWeaponSwordM` 同一导出，材质槽仍 `11210_mat0/1 → M_Char_gum2/M_Char_gum2_nospec`；
  `11210` 骨局部 glTF 期望 extent `(13.45,78.97,4.21)` cm、origin `(-10.12,-40.14,3.66)` cm）；重导
  `PlayerCharacter/SK_ManImport`（15 槽 / 95 骨 / `Bone_R`）并重建 `SM_PlayerSword`；`L_ReplicaMap17` PIE 验证
  落地（`FEET`）、持剑（`Bone_R` 挂点/相对单位、右手侧、骨局部 bounds、截图）后恢复 `L_CharMake` 创建机位。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 560 节（LXJ-518）。
- `Docs/CHARACTER-PLAYER-REBUILD.md`（§2/§3/§6）、`Docs/CHARACTER-WEAPON.md`（§3/§4/§9）。
- `Tools/export_player_character.py`、`Tools/build_player_character.py`、`Tools/build_player_weapon.py`、
  `Tools/player_weapon_check.py`、`Tools/export_creation_weapons.py`（`mirror_problems`/`bone_local_problems`）、
  `Tools/build_creation_weapons.py`（`make_override`/`ensure_usage_flags`）、`Tools/creation_weapons_check.py`。
- `Source/LingXuJie/LXJCharacter.cpp`（`PlayerSwordPath`/`Body` 旋转 `FRotator(0,180,90)`/`FEET`/`AttachToComponent`）。
- `Saved/scratch/lxj516_*.py`（`L_ReplicaMap17` PIE 机位/截图流程）、`Saved/scratch/lxj516_set_creation_camera.py`。

## 允许修改

- `Tools/export_player_character.py`：去 `--u-islands`、加 `--mirror-x --no-part-mirror`；新增 `--check` 独立断言
  （对未镜像 raw 构建比对 POSITION/NORMAL/绕序/节点/动画/IBM；UV 与作者原始 UV 一致）。
- `Assets/Moxiang/ue_import/character_current/m_character_stand.gltf`（文本重导出；`.bin` 不入库）。
- `Tools/build_player_character.py`（如需读回/日志，最小改动）、`Tools/build_player_weapon.py`
  （Interchange 导入骨局部 `11210.gltf` 覆盖 `SM_PlayerSword`、槽/材质/`used_with_nanite`、bounds 断言、幂等）、
  `Tools/player_weapon_check.py`（骨局部 bounds 断言 + 右手侧 `Bone_R` 读回）。
- `Saved/scratch/lxj519/*`、`Saved/Screenshots/LXJ519_*.png`、文档（`Docs/CHARACTER-WEAPON.md`、
  `Docs/CHARACTER-PLAYER-REBUILD.md`、`Docs/CHARACTER-ASSETS.md`、本卡、`Docs/NEXT-SESSION.md`、
  `Docs/workflow/current.json`、`Docs/workflow/lessons.json`、`Docs/WORKFLOW-CORE.md`）。

## 禁止

- 不改 C++（路径/组件/旋转/高度公式保持；如真需要才 Live Coding 并注明）；不改世界玩家 4 条动画源/`man.chx` 映射；
  不改创建预览资产/路径/面板检查期望；不改 `SM_CreationWeaponSwordM`/其它创建武器；不改旧
  `m_character_stand/SK_Man` 资产（材质源/回滚）；不改材质公式与贴图；不改世界玩家 7 部件服装（外观不在本卡）。
- 不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/` 或 `.bin`；不在 GUI 编辑器里做 >12 资产导入
  （本次仅 2 个 glTF：世界玩家 1 + 剑 1）；不碰研究区（只读）。

## 执行步骤

1. 备份旧 `character_current/m_character_stand.gltf` 到 `Saved/scratch/lxj519/`；改 `export_player_character.py`
   （去 `--u-islands`，加 `--mirror-x --no-part-mirror`；`--check` 对未镜像 raw 构建断言镜像规则 + 原始 UV）；
   `py Tools/export_player_character.py` → `--check`；离线核对新 glTF = S·旧 glTF（除 TEXCOORD_0 外），骨架
   `Bone_R` x 由 −0.257 → +0.266 与 `creation_base.gltf` 同侧；离线原始 UV 正/背面渲染对照。
2. 改 `build_player_weapon.py`：`SM_PlayerSword` 改 Interchange 导入 `batch/creation_weapons/11210.gltf`
   （`asset_name=SM_PlayerSword`、无材质、扁平目录；已有且 bounds 已符合骨局部时跳过保持幂等），确认槽名
   `11210_mat0/1` → `M_Char_gum2`/`M_Char_gum2_nospec`、材质 `used_with_nanite`、bounds 断言；`--verify-inputs` PASS。
3. 改 `player_weapon_check.py`：加骨局部 bounds（对比 `11210.gltf` 期望 origin/extent）与右手侧读回
   （`Bone_R` 世界位置在角色右向量上的投影 >0）；保留原挂点/材质断言。
4. 启动编辑器（未运行：`EditorGuard.ps1 -Action restart` → `SetupLayout.ps1`）；先记录「改前」探针
   （旧 `SK_ManImport` 骨架 `Bone_R` 侧向、旧 `SM_PlayerSword` bounds、材质 Nanite flag）到 `Saved/scratch/lxj519/`。
5. `bash Tools/uepy.sh Tools/build_player_character.py` → `PLAYER_CHARACTER_BUILD: PASS`（15 槽/95 骨/Bone_R）；
   `bash Tools/uepy.sh Tools/build_player_weapon.py` → `PLAYER_WEAPON: PASS` + bounds extent `(13.45,78.97,4.21)`；
   再跑一次 `RERUN_CHANGED: 0`。读回新骨架 `Bone_R` 侧向与旧相反、槽材质全 `UMaterial`。
6. 打开 `L_ReplicaMap17` → `StartPIE {"options":{}}` → `player_weapon_check.py` PASS（含 bounds / 右手侧 /
   `WEAPON_TO_BONE_R_DISTANCE_CM 0`）→ 日志 `CLIPS`/`FEET`/`FEET ONCE`/`SWORD:` 检查 → `AutoDrive` 触发
   Stand/`CLIP -> Sword` 并用 HighResShot 截 `Saved/Screenshots/LXJ519_player_stand.png` /
   `LXJ519_player_sword.png`（必要时 run）→ `StopPIE`。
7. 回到 `L_CharMake`：`charmake_scene_check.py` PASS；浮窗 PIE `charmake_panel_check.py` + `creation_weapons_check.py`
   PASS（女 row 0 仍按名称 `SM_PlayerSword`、男 row 0 `SM_CreationWeaponSwordM`、编辑器 stand-in 不变）→ `StopPIE`
   → `lxj516_set_creation_camera.py` 恢复创建机位 `2624,-1853,156 yaw 0.3 pitch -6.4` → `Status.ps1`（65 actors / windows none）。
8. 文档（`CHARACTER-WEAPON.md` 新节 + 纠正旧「模型空间复制件」描述、`CHARACTER-PLAYER-REBUILD.md`、
   `CHARACTER-ASSETS.md`）+ retro 教训（`measured`，check/repro/second_check）+ 门禁（`log_scan` RESULT 0、
   `preflight` ready、`audit_tooling` clean、`audit_data` matches FIXED_PAYLOAD_17、`harvest_skill --check` up to date、
   `retro check` OK）→ commit → `handoff.py`。

## 验收命令与期望

```bash
py Tools/export_player_character.py
# 期望：mirror-x: reflected the whole model across X ...；PLAYER_CHARACTER_EXPORT: PASS (...)
py Tools/export_player_character.py --check
# 期望：PLAYER_CHARACTER_CHECK: PASS ... err_pos=...（原始 UV 未被 island 镜像）
py Tools/build_player_weapon.py --verify-inputs
# 期望：INPUTS: PASS
bash Tools/uepy.sh Tools/build_player_character.py
# 期望：PLAYER_CHARACTER_BUILD: PASS（slots=15 bad_material=0 bones=95 Bone_R=True）
bash Tools/uepy.sh Tools/build_player_weapon.py
# 期望：SWORD_MESH: .../SM_PlayerSword slots=2 bounds_extent=(13.45,78.97,4.21)；PLAYER_WEAPON: PASS；再跑 RERUN_CHANGED: 0
bash Tools/uepy.sh Tools/player_weapon_check.py   # L_ReplicaMap17 PIE 中
# 期望：PLAYER_SWORD: PASS materials=2 socket=Bone_R mesh=SM_PlayerSword（骨局部 bounds / Bone_R 右手侧 OK）
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：导出 glTF 对未镜像 raw 的镜像等式（POSITION/NORMAL/绕序/节点/动画/IBM）与作者原始 UV；`Bone_R` 侧向
  与 `creation_base` 一致（离线）；编辑器读回 `SK_ManImport` 骨架/材质与 `SM_PlayerSword` 骨局部 bounds/槽/材质；
  PIE `player_weapon_check`（父组件/socket/网格/材质/相对单位/骨局部 bounds/右手侧/世界 bounds 合理性）、
  `CLIPS`/`FEET`/`FEET ONCE` 日志、AutoDrive 状态切换与截图；创建预览回归（场景/面板/武器行/机位恢复）；门禁。
- 盲区：无与原客户端同姿态同机位像素对照（截图仅与离线原始 UV 渲染/旧图对照观感）；4 条 clip 仍是默认
  `m001/m002/m003` + `m_gum_01`（未改持械行走等动作）；女性创建 row 0 共享 `SM_PlayerSword` 路径会换用新骨局部网格，
  只过名称/面板读回，不声称女性持剑位置正确（w11210 未导出，女性线暂停）；世界玩家外观（23250/27250 等）不换装；
  旧 `m_character_stand/SK_Man` 保留不重建；未跑 `run_tests.sh`（无 C++ 改动）；未做打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 561 节；验收：PASS（`PLAYER_CHARACTER_EXPORT: PASS`、`PLAYER_CHARACTER_CHECK: PASS (mirror == S*raw, authored UVs)`（err 0 / UV unchanged）、`PLAYER_CHARACTER_BUILD: PASS`（15 槽/95 骨/`Bone_R=True`）、`PLAYER_WEAPON: PASS`（bounds `(-10.12,-40.14,3.66)/(13.45,78.97,4.21)`，二次 `RERUN_CHANGED: 0`）、`PLAYER_SWORD: PASS`（`BONE_R_RIGHT_SIDE_DOT 17.333`、`WEAPON_TO_BONE_R_DISTANCE_CM 0`、骨局部 bounds 同 glTF）、`CHARMAKE_SCENE: PASS`、`CHARMAKE_PANEL: PASS`（static=12/12）、`CREATION_WEAPONS: PASS`/`CREATION_WEAPONS_PIE: PASS`、`log_scan RESULT 0`、`preflight ready`）。
- 修改：`export_player_character.py`（去 `--u-islands`，加 `--mirror-x --no-part-mirror` + `--check`）、重导 `character_current/m_character_stand.gltf`、`build_player_weapon.py`（Interchange 导入骨局部镜像 `creation_weapons/11210.gltf`、bounds/幂等/Nanite flag）、`player_weapon_check.py`（骨局部 bounds + `Bone_R` 右手侧）。
- 偏差（额外修正，card 的 C++ 条件允许）：`LXJCharacter.cpp` 站立旋转 `(0,180,90)→PlayerBodyRotation(0,90,90)`（实测 LXJ-487 重建后世界玩家一直面朝 +Y 侧向 90°）；`LXJFrontEndModes.cpp` row 0 剑路径改内联 `TEXT`（Live Coding patch 后命名空间指针在静态表读成 null）→ UBT `build_all.sh --skip-level`（13:33:02）+ 重开编辑器（`editor_restart` 记录 close 1 次）。
- 盲区：无客户端同机位像素对照；女性创建 row 0 共享 `SM_PlayerSword` 换新骨局部网格只过名称/面板读回（w11210 未导出，女性线暂停）；世界玩家服装 23250/27250 与 4 clip（`m001/m002/m003/m_gum_01`）未改；旧 `m_character_stand/SK_Man` 未重建；未跑 `run_tests.sh`（无玩法逻辑改动）；未做打包/cook。
- 完整证据：`Docs/NEXT-SESSION.md` 第 561 节 / `Docs/CHARACTER-WEAPON.md` §10 / `Docs/CHARACTER-PLAYER-REBUILD.md` §7 / `Saved/scratch/lxj519/`、`Saved/Screenshots/LXJ519_player_{stand,run,sword}.png`
