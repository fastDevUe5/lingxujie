# 任务卡：LXJ-516（character · 世界玩家角色 stand/walk/run 动画源换回 man.chx 第 1/2/3 槽）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`79d4761`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

LXJ-515 已查明创建预览误用 `Titan.pak` 的 `stand_*` 动作族（放大版泰坦模型动作：布条骨键与 96 骨绑定差
136–141°/max 180°、根骨平移带 ±1.4 m 泰坦坐标偏移）。**世界玩家角色同一问题未修**：
`Assets/Moxiang/ue_import/character_current/m_character_stand.gltf`（→ `/Game/.../PlayerCharacter/SK_ManImport/.../SK_Man`）
的 4 条动画里：
- `stand_default` 源 = `Saved/CharacterExtraction/.../creation_motion_sources/stand_default.anm`（Titan.pak）；
- `walk_default` / `run_default` 源 = 研究区 `extracted/Titan/walk_default.anm` / `run_default.anm`（Titan 家族，`lxj_sources` 解析为 None，只能走研究区 fallback）；
- `m_gum_01` 源 = `character_motion_sources/m_gum_01.anm`（Character.pak，man.chx 第 282 槽，角色自己的动作 ✓）。

三根 Titan 根骨动画平移 ≈ `(…, …, -1.40)`（glTF 米；角色自己的 `m_gum_01` 是 `(0.001, 0.177, -0.045)`），
世界玩家实际靠 C++ `FEET ONCE`（LXJ-487 日志 delta -104.6 cm）兜着落地；且世界角色以后若穿含布条骨的装备（23000 等）
同样会被翻折。本卡把这三条换回角色自己的动作表 `man.chx` 第 1/2/3 槽（`Character.pak` #2813/#2814/#2815，
已实测：`m001` 站姿 1.97 s 80 tracks；`m002` 行走 0.77 s 79 tracks 双脚交替（与武器 walk `m010..15` 同构）；
`m003` 奔跑 0.73 s 83 tracks 抬腿跑；三者在提取目录 `motion_sources/` 已有且 sha 与 pak 一致）：
- `Tools/extract_character_sources.py`：`CHARACTER_MOTION_ANMS` 加 `m002.anm`、`m003.anm`（m001 已在），跑一次写
  `Assets/Moxiang/client_sources/anm/`（不进 git）。
- `Tools/export_player_character.py`：`CLIPS` 逻辑名不变（`stand_default, walk_default, run_default, m_gum_01`），
  源映射 `stand_default→m001`、`walk_default→m002`、`run_default→m003`、`m_gum_01→m_gum_01`（用
  `lxj_sources.sources.anm(stem)` 解析，不再走 `clip_path` 的 Titan/研究区 fallback）；导出命令加
  `--clip-names stand_default,walk_default,run_default,m_gum_01`（UE 资产名 `SK_Man<clip>` 不变）；导出后读回
  glTF 断言动画名 == CLIPS 且 4 源文件 basename == 映射槽位名，打印 `clip <name> <stem> <path>`。
- 重导：`py Tools/export_player_character.py` → `bash Tools/uepy.sh Tools/build_player_character.py`
  （`PLAYER_CHARACTER_BUILD: PASS`，slots=15 bad_material=0 bones=95 Bone_R=True；不改 C++、不改材质/网格/武器）。
- 验证：新旧 `m_character_stand.gltf` 对比只有 animations 变（nodes/meshes/skins/materials/IBM 同）；编辑器读回三条新
  AnimSequence 长度（1.97 / 0.77 / 0.73 s，`m_gum_01` 不变）与根骨平移（≈ 0，不再 -1.4 m）；`L_ReplicaMap17` PIE
  （`StartPIE {"options":{}}`）：`Tools/player_weapon_check.py` → `PLAYER_SWORD: PASS`；日志 `FEET:`/`FEET ONCE:` 脚底
  在胶囊底附近（|delta| 小于旧 -104.6 cm 或落地正确）；`LingXuJie.AutoDrive 1` → 日志出现 `CLIP -> Run` /
  `CLIP -> Sword` / 结束后 `CLIP -> Stand`；HighResShot 截图 `LXJ516_player_stand.png` / `LXJ516_player_run.png` /
  `LXJ516_player_sword.png` 查看站立/奔跑持剑姿态与落地（脚在地面、无 1.4 m 偏移）；`StopPIE` 后重新打开
  `L_CharMake` 并把编辑器视口相机恢复到创建机位 `2624, -1853, 156, yaw 0.3, pitch -6.4`，`charmake_scene_check.py`
  `CHARMAKE_SCENE: PASS failures=0`、`Status.ps1` 65 actors / camera / windows none。

## 允许修改

- `Tools/extract_character_sources.py`（仅 `CHARACTER_MOTION_ANMS` 追加 m002/m003）、`Tools/export_player_character.py`。
- `Assets/Moxiang/ue_import/character_current/m_character_stand.gltf`（重导产物；`.bin` 不入库）、
  `Assets/Moxiang/client_sources/anm/m002.anm`、`m003.anm`（不入库）、`Saved/scratch/*`、`Saved/Screenshots/LXJ516_*.png`。
- 文档：`Docs/CHARACTER-PLAYER-REBUILD.md`（动画源更新）、`Docs/CHARACTER-ASSETS.md` / `Docs/CREATION-SCENE-RESEARCH.md`（§17）、
  `Docs/CREATION-PLAN.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`、
  `Docs/WORKFLOW-CORE.md`（retro 生成）。
- 不新增/不改 C++（动画资产名与路径不变；无需编译、无需重启编辑器）。

## 禁止

- 不改 C++、UMG、武器/材质/贴图/网格/骨架/皮肤权重/UV；不改 `m_gum_01` 源；不改旧 `m_character_stand`（旧 namespace 保留作材质来源/回滚）；
  不改其它 6 个部件 glTF 或创建部件库。
- 不改世界图（`L_ReplicaMap17` / `LingXuJie`）内容、不动 `ApplyCreationDef`（世界外观仍暂停）；不跑 `RunGame.ps1`；
  不改窗口尺寸/位置；不提交 `Content/` 或 `.bin`/`.anm` 二进制；不碰研究区；不重启编辑器。
- 不编造：`man.chx` 第 2/3 槽 = 默认 walk/run 由步态实测（foot 交替）+ 与武器 walk/run 组同构推出，写进盲区。

## 执行步骤

1. `extract_character_sources.py` 加 m002/m003 → `py Tools/extract_character_sources.py`（written anm 18）→
   `py Tools/extract_character_sources.py --check` 期望 `RESULT: store complete`；确认 `lxj_sources.anm("m002"/"m003")` 有路径。
2. 改 `export_player_character.py`（源映射 + `--clip-names` + 读回断言）→ `py Tools/export_player_character.py`
   期望末行 `PLAYER_CHARACTER_EXPORT: PASS …`，clip 行 `stand_default m001` / `walk_default m002` / `run_default m003` / `m_gum_01 m_gum_01`；
   新旧 gltf 对比（scratch 脚本）：nodes/meshes/skins/materials 同、仅 animations 变、根骨平移不再 -1.4。
3. `bash Tools/uepy.sh Tools/build_player_character.py` → `PLAYER_CHARACTER_BUILD: PASS`；scratch 读回 4 条
   AnimSequence 的 `get_play_length()`（实测 stand 2.000 / walk 0.800 / run 0.767 / m_gum_01 2.033 s；导出器 time=ticks/4800）与根骨节点平移。
4. 打开世界图并 PIE：`unreal.EditorLoadingAndSavingUtils.load_map("/Game/Maps/L_ReplicaMap17")` →
   `StartPIE` `{"options":{}}` → `bash Tools/uepy.sh Tools/player_weapon_check.py`（`PLAYER_SWORD: PASS`）→
   读日志 `FEET:` / `FEET ONCE:`；`HighResShot` 截 stand（`LXJ516_player_stand.png`）→ `LingXuJie.AutoDrive 1` 1.2 s
   截 run（`LXJ516_player_run.png`）→ 2.9 s 截 sword（`LXJ516_player_sword.png`，`anim_state=Sword`）→ `AutoDrive 0`。
5. `StopPIE` → `load_map("/Game/Maps/L_CharMake")` → 设视口相机 `(2624, -1853, 156, yaw 0.3, pitch -6.4)` →
   `bash Tools/uepy.sh Tools/charmake_scene_check.py`（`CHARMAKE_SCENE: PASS failures=0`）→ `Status.ps1`
   （`level L_CharMake 65 actors`、`camera 2624, -1853, 156`、`windows none`）。
6. 文档（`CHARACTER-PLAYER-REBUILD.md`、`CHARACTER-ASSETS.md`、`CREATION-SCENE-RESEARCH.md` §17、`CREATION-PLAN.md`）→
   retro 教训 → 门禁（`log_scan` RESULT 0、`preflight` ready、`audit_tooling` clean、`audit_data` matches、`harvest_skill --check`、
   `retro check`）→ commit → `handoff.py`。

## 验收命令与期望

```bash
py Tools/extract_character_sources.py --check
# 期望：RESULT: store complete
py Tools/export_player_character.py
# 期望：clip stand_default m001 …；clip walk_default m002 …；clip run_default m003 …；clip m_gum_01 m_gum_01 …；
#       PLAYER_CHARACTER_EXPORT: PASS (...character_current/m_character_stand.gltf)
bash Tools/uepy.sh Tools/build_player_character.py
# 期望：mesh=.../PlayerCharacter/.../SK_Man slots=15 bad_material=0 bones=95 Bone_R=True；PLAYER_CHARACTER_BUILD: PASS
bash Tools/uepy.sh Tools/player_weapon_check.py   # L_ReplicaMap17 浮窗/视口 PIE 中
# 期望：PLAYER_SWORD: PASS materials=2 socket=Bone_R mesh=SM_PlayerSword
bash Tools/uepy.sh Tools/charmake_scene_check.py  # 回到 L_CharMake 后
# 期望：CHARMAKE_SCENE: PASS failures=0（actors=65 base_slots=7 preview=True）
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

- 覆盖：`lxj_sources` 解析到的 m002/m003/m001/m_gum_01 源路径与 sha（提取自 Character.pak）；导出 glTF 动画名与
  源 basename；新旧 glTF 结构对比（只 animations 变）；UE 重导读回（4 条 AnimSequence 长度/根骨平移）；世界图 PIE
  `PLAYER_SWORD`、FEET 日志、AutoDrive `CLIP` 状态切换、HighResShot 截图（站/跑/剑）落地与姿态；恢复 `L_CharMake`
  场景检查与相机；日志/工作流/数据/教训门禁。
- 盲区：`man.chx` 第 2/3 槽 = `walk_default`/`run_default` 由步态实测 + 槽位排法（1..3 = 默认 stand/walk/run，4..9 = 六武器站姿，
  10..15 = 六武器 walk，16..21 = 六武器 run）推出，无客户端源码枚举数值；世界角色持剑站立/跑用的是默认（非持械）动作
  （客户端持械会用 `walk_gum` 等，C++ 状态机只引入 4 条 clip，未改）；未逐帧对照客户端 walk/run 速度与步频（未改
  `PlayAnimation` 播放速率）；世界外观（性别/发型/脸型）仍未应用。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 558 节；验收：PASS（`PLAYER_CHARACTER_EXPORT: PASS`（clip stand_default m001 / walk_default m002 / run_default m003 / m_gum_01 m_gum_01）；`PLAYER_CHARACTER_BUILD: PASS`（slots=15 bad_material=0 bones=95 Bone_R=True）；`L_ReplicaMap17` PIE `PLAYER_SWORD: PASS materials=2 socket=Bone_R mesh=SM_PlayerSword`、`FEET ONCE delta +21.5`（旧 -104.6）、`CLIP -> Run/Walk/Sword/Stand`；`StopPIE` 后 `L_CharMake` `CHARMAKE_SCENE: PASS failures=0`；`log_scan RESULT 0`、`preflight ready`）。
- 修改：`extract_character_sources.py` 加 m002/m003（store 16 anm）；`export_player_character.py` 改 `CLIP_MOTIONS` 映射 m001/m002/m003/m_gum_01 + `--clip-names` + 导出后读回断言；重导 `character_current/m_character_stand.gltf`（新旧对比 nodes/meshes/skins/materials/scenes 同、仅 animations 变 48/44/49/91→96/92/99/91，根骨平移 delta 由 -1.40 m 变为 -0.05/-0.015/-0.105 m）；编辑器读回 4 条 AnimSequence 2.000/0.800/0.767/2.033 s。
- 偏差：导出器 time=ticks/4800，故 UE 时长比 `(maxt-160)/4800` 多 0.033 s（2.000/0.800/0.767，非预估 1.97/0.77/0.73）；`m001/m002/m003` 带 `Bone_R`/`Bone_L` 挂点轨（m001 把 `Bone_R` 放肩后 → PIE 中剑横在肩后，属角色原动作数据）；PIE `L_ReplicaMap17` 期间 `Status.ps1` 显示 level unknown（play mode），结束后正常。
- 盲区：`man.chx` 第 2/3 槽 = walk/run 由步态实测 + 槽位排法推出（无客户端源码枚举数值）；世界角色持剑用默认（非持械）clip（C++ 状态机只 4 条 clip 未改）；未逐帧对照客户端步频；世界外观（性别/发型/脸型）仍未应用；m001 肩后横剑位未做客户端像素对照；未跑 `run_tests.sh`（无 C++ 改动）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 558 节 / `Docs/CHARACTER-PLAYER-REBUILD.md` §6 / `Docs/CREATION-SCENE-RESEARCH.md` §17 / `Saved/Screenshots/LXJ516_player_stand.png`、`LXJ516_player_run.png`、`LXJ516_player_sword.png`
