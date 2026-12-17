# 任务卡：LXJ-515（character · 创建预览站姿动作换回角色自己的动作表；修男性角色长袍塌成黑三角）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`11dd9f2`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

owner 反馈「太离谱了，男性角色有弄好么」。**根因（已测）**：创建预览一直播放的是
`Titan.pak` 里的 `stand_default.anm` / `stand_gum.anm` 等 `stand_*` 动作族，它们是**放大版泰坦模型**
（骨骼世界位置约为角色 1.7 倍）的动作；对男性 96 骨骨架的布条辅助骨（`Bone01..Bone27` 等，23000 长袍
22 根 / w23000 21 根被权重引用）其恒定旋转键与 `.mod` 绑定局部旋转差 **mean 136–141° / max 180°**
→ 长袍 12 条垂带骨链被整体翻折，前襟塌成黑色三角、白内衬鼓起。角色自己的动作表在
`man.chx` / `woman.chx`（466 槽，`ChangeMotion(MotionNum)` 取第 N 槽 = 包内
`m###.anm`/`w###.anm`，Character.pak 连续存放 m001=#2813…m009=#2821、w001=#4847…w009=#4855）：
- 第 1 槽 `m001`/`w001` = 默认站姿（`ChangeMotion(1)` 的默认，与参考图 `Docs/reference/charmake_front.png` 同姿）；
- 第 4..9 槽 `m004..m009`/`w004..w009` = `eMotion_Battle_Gum_Standard + 0..5` 六种持械站姿（顺序 = 武器行
  剑/拳/刀/枪/弓/暗器：m005 抱拳架、m009 暗器掷姿；m010..15 为六种 walk、m016..21 为六种 run——同一排法）。
  同一批动作对绑定布条骨的偏差 mean 7.8–15.9° / max 26.0°（男）43.8°（女），量级分离明确。

做法：
1. `Tools/extract_character_sources.py` 的 `PACK_PATTERNS` 加 14 个动作源（`m001/m004..m009`、`w001/w004..w009`），
   跑一次从固定客户端 `Character.pak` 写入 `Assets/Moxiang/client_sources/anm/`（不进 git）。
2. `Tools/export_mod_anim_gltf.py` 新增 `--clip-names a,b,c`（覆盖输出 glTF 动画名；不传时行为不变，仍取 anm 文件 basename）。
3. `Tools/export_creation_parts.py`：`STANCE_CLIPS` 的逻辑名不变（UE 资产名 `SK_CreationBasestand_gum` 等不动），
   但 base 任务（`creation_base`/`creation_base_w`）的动作源改映射 `stand_default→m001/w001`、
   `stand_gum→m004/w004`、`stand_kwon→m005/w005`、`stand_do→m006/w006`、`stand_chang→m007/w007`、
   `stand_gung→m008/w008`、`stand_amki→m009/w009`，用 `--clip-names stand_default,stand_gum,…` 保持 glTF 动画名。
   hair/face 单件任务的 `stand_default` 单片段不动。
4. 新 `Tools/creation_motions_check.py`（纯 stdlib）：① 14 个源文件 sha256 与 man.chx/woman.chx 第 1、4..9 槽一致；
   ② 源动作对两性 base 用到的布条骨（`^Bone\d+$` 且被 base 权重引用）逐键角差 max ≤ 45°；
   ③ 导出后的 `creation_base.gltf` / `creation_base_w.gltf` 7 段动画名齐全、布条骨首键与节点绑定旋转角差 ≤ 45°
   （旧 Titan 源为 ~140–180°）；输出 `CREATION_MOTIONS: PASS …`。
5. `py Tools/export_creation_parts.py --only creation_base,creation_base_w` 重导两性 base → GUI 内
   `bash Tools/uepy.sh Tools/import_creation_base.py` 与 `bash Tools/uepy.sh Saved/scratch/import_creation_base_w.py`
   重导（2 个资产，≤12 pilot）。
6. 浮窗 PIE 验证外观 + 现有面板/武器检查回归 + 截图（男默认剑姿、六行站姿、女默认）+ 门禁/文档/教训/收尾。

## 允许修改

- `Tools/extract_character_sources.py`（仅 `PACK_PATTERNS` 追加动作源）、`Tools/export_mod_anim_gltf.py`（仅 `--clip-names`）、
  `Tools/export_creation_parts.py`、新增 `Tools/creation_motions_check.py`。
- `Assets/Moxiang/ue_import/batch/creation/creation_base.gltf`、`creation_base_w.gltf`（重导产物；`.bin` 不入库）。
- `Assets/Moxiang/client_sources/anm/*.anm`（固定客户端提取，不入库）、`Saved/scratch/*`、`Saved/Screenshots/LXJ515_*.png`。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（新节 §16）、`Docs/CREATION-PLAN.md`、`Docs/CHARACTER-ASSETS.md`（动作来源注记）、
  本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`、`Docs/WORKFLOW-CORE.md`（retro 生成）。
- 不新增/不改 C++（动画资产名不变；无需编译、无需重启编辑器）。

## 禁止

- 不改 C++/UMG/面板/武器资产/23000·27000·w23000·w27000 网格、材质、UV、镜像；不改 `export_creation_parts` 其它 32 个部件 glTF。
- 不手改 glTF/`.bin`；不删/不改 `Assets/Moxiang/client_sources/anm/stand_default.anm`、`stand_gum.anm`（旧 Titan 来源，其它工具/历史资产在用）。
- 不编造动作名或数值：`eMotion_Battle_Gum_Standard` 的**枚举数值**未从客户端源码取得，位置 4..9 是**由数据与排法推出的**
  （写进盲区；若 owner 有原作创建界面截图应复核六行站姿）。
- 不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/` 或 `.bin`/`.anm` 二进制；不碰研究区；不重启编辑器。

## 执行步骤

1. 改 `extract_character_sources.py` `PACK_PATTERNS` → `py Tools/extract_character_sources.py`（写入 14 个 anm；无冲突）→
   `py Tools/extract_character_sources.py --check` 期望 `RESULT: store complete`。
2. 给 `export_mod_anim_gltf.py` 加 `--clip-names`；改 `export_creation_parts.py` 的 base 动作映射。
3. 写 `Tools/creation_motions_check.py` 并跑：
   - 先跑源检查（14 文件 sha、man.chx/woman.chx 槽位、布条骨角差 ≤45°）→ PASS；
   - 重导前旧 glTF 应 FAIL（旧 Titan 动作 ~140–180°），重导后 PASS（说明门禁真能拦住）。
4. `py Tools/export_creation_parts.py --library all --only creation_base,creation_base_w` → 两性 glTF 重写、7 段动画名不变；
   复跑 `py Tools/creation_motions_check.py` → `CREATION_MOTIONS: PASS`；`py Tools/export_creation_parts.py --library all --check` → 34 部件在。
5. 编辑器内（`Status.ps1` 确认 editor/MCP 在）：`bash Tools/uepy.sh Tools/import_creation_base.py`（期望 `CREATION_PARTS_BUILD: PASS (1/1)`）+
   `bash Tools/uepy.sh Saved/scratch/import_creation_base_w.py`（期望 `CREATION_PARTS_BUILD: PASS (1/1)`）。
6. 回归：`bash Tools/uepy.sh Tools/charmake_scene_check.py`（`CHARMAKE_SCENE: PASS failures=0`）、
   `bash Tools/uepy.sh Saved/scratch/check_creation_parts_libraries.py`（`CREATION_PARTS_LIBRARIES: PASS … failures=0`）、
   `bash Tools/uepy.sh Tools/creation_weapons_check.py`（`CREATION_WEAPONS: PASS …`）。
7. 浮窗 PIE（`StartPIE` `PlayMode_InEditorFloating`）：`charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`；
   `creation_weapons_check.py` → `CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0`；截图男默认（剑 m004）与六行、
   女默认（w004）→ `Saved/Screenshots/LXJ515_pie_male_sword.png`、`LXJ515_pie_male_{kwon,do,chang,gung,amki}.png`、
   `LXJ515_pie_female_sword.png`（+ 与离线客户端公式渲染 `Saved/scratch/lxj515/c_m004.png` 对照长袍垂到膝、无黑三角）；
   `StopPIE`；`Status.ps1` 留 `L_CharMake` 65 actors、camera 2624,-1853,156、windows none。
8. 文档（CREATION-SCENE-RESEARCH §16、CREATION-PLAN、CHARACTER-ASSETS）→ retro 教训（measured/reproduced + check +
   second_check）→ `log_scan`（RESULT 0）→ `preflight`（ready）→ `audit_tooling`（clean）→ `audit_data`（matches FIXED_PAYLOAD_17）→
   `harvest_skill --check` → `retro check` → commit → `handoff.py`。

## 验收命令与期望

```bash
py Tools/extract_character_sources.py --check
# 期望：RESULT: store complete
py Tools/creation_motions_check.py
# 期望：CREATION_MOTIONS: PASS sources=14 slots=14 male_cloth_max<=26.0 female_cloth_max<=43.8 gltf_clips=14 gltf_cloth_max<=43.8
py Tools/export_creation_parts.py --library all --check
# 期望：34 part glTF(s) present；creation_base / creation_base_w clips 7 支（stand_default, stand_gum, stand_kwon, stand_do, stand_chang, stand_gung, stand_amki）
bash Tools/uepy.sh Tools/import_creation_base.py
# 期望：CREATION_PARTS_BUILD: PASS (1/1)（creation_base … 8 slot(s)）
bash Tools/uepy.sh Saved/scratch/import_creation_base_w.py
# 期望：CREATION_PARTS_BUILD: PASS (1/1)（creation_base_w … 3 slot(s)）
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（actors=65 base_slots=7 preview=True）
bash Tools/uepy.sh Saved/scratch/check_creation_parts_libraries.py
# 期望：CREATION_PARTS_LIBRARIES: PASS female_parts=17 female_base_anims=7 hair=8 face=8 male_hair=3 slots_ok=22 failures=0
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE 中
# 期望：CHARMAKE_PANEL: PASS failures=0 | … | INFO helper: sprite=1 initial_hidden=1 weapon1_page=4 sticky_page=4 closed=1 after_close_page=6 reset=1 pages=5/5
bash Tools/uepy.sh Tools/creation_weapons_check.py         # 浮窗 PIE 中
# 期望：CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0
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

- 覆盖：14 个固定客户端动作源 sha256 与 `man.chx`/`woman.chx` 槽位（1、4..9）；两性布条骨全键角差（源 + 导出 glTF）；
  导出 glTF 动画名；UE 重导资产读回；浮窗 PIE 面板/武器/站姿回归；截图目视（长袍形态与参考图对照）；日志/工作流/数据/教训门禁。
- 盲区：**`eMotion_Battle_Gum_Standard` 的枚举数值未从固定客户端源码/二进制取得**——「第 4..9 槽 = 六种持械站姿、顺序剑/拳/刀/枪/弓/暗器」
  由 `man.chx` 槽位排法（10..15 六种 walk、16..21 六种 run、282.. 命名 `m_gum_01..04`/`m_kwon_01..04`）+ 姿态语义
  （m005 抱拳、m009 掷姿）与布条骨一致性推出，**没有原作创建界面截图逐帧对照**；其余 5 件武器站姿的命名映射同理；
  `stand_default`（m001）只用于编辑器 stand-in，客户端创建界面实际只播 6 种持械站姿；同一动作在不同身高/体格缩放下
  的衣摆穿插未逐件目检；未改玩家世界角色 `SK_Character_Stand` 的旧 Titan `stand_default`（不在本卡范围）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 557 节；验收：PASS（`CREATION_MOTIONS: PASS sources=14 slots=14 cloth_bones=22/21 male_cloth_max=26.0 female_cloth_max=43.8 gltf_clips=14 gltf_cloth_max=43.8`；两性 base 重导 `CREATION_PARTS_BUILD: PASS (1/1)`；`build_creation_scene` PASS；`CHARMAKE_SCENE: PASS failures=0`；`CREATION_PARTS_LIBRARIES: PASS`；浮窗 PIE `CHARMAKE_PANEL: PASS failures=0`、`CREATION_WEAPONS_PIE: PASS rows=12 sexes=2 problems=0`；`log_scan RESULT 0`、`preflight ready`）。
- 根因：旧 `stand_default/stand_gum` 来自 `Titan.pak`（放大泰坦模型），对 96 骨布条辅助骨（`Bone01..Bone27`）与 `.bind` 差 mean 136–141°/max 180° → 23000 长袍垂带骨链翻折成黑三角（旧 glTF 门禁 FAIL 14 条 175.7–180.0°）；改用 `man.chx/woman.chx` 第 1、4..9 槽（`m/w001` + `m/w004..009`，`Character.pak` #2813..2821 / #4847..4855）→ 源与导出 glTF PASS 26.0/43.8°。
- 偏差：重导后编辑器 stand-in 需重跑 `build_creation_scene.py`（feet -96.87 → actor z 96.87，新站姿根骨平移不同）；PIE 日志男 bounds feet -97/head 52 由 C++ 着地定时器按新包围盒落地（截图为证）；`extract_character_sources.py` 全量跑仍带 2 个既有 `w_face07/08.mod` conflict（非本卡，`--check` 为 `RESULT: store complete`）。
- 盲区：`eMotion_Battle_Gum_Standard` 枚举数值未从客户端源码取得（4..9 槽 = 六种持械站姿、顺序 剑/拳/刀/枪/弓/暗器 由 `man.chx` 排法 + 姿态语义 + 布条骨一致性推出，无原作创建界面截图对照）；世界玩家 `SK_Character_Stand` 的旧 Titan `stand_default` 未动；未跑 `run_tests.sh`（无 C++ 改动）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 557 节 / `Docs/CREATION-SCENE-RESEARCH.md` 第 16 节 / `Saved/Screenshots/LXJ515_pie_male_sword.png`、`LXJ515_pie_male_{kwon,do,chang,gung,amki}.png`、`LXJ515_pie_female_sword.png`、`LXJ515_editor_view.png`
