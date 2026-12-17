# 任务卡：LXJ-511（character · 创建预览默认服装对齐参考：23000 轻罗衣 + 27000 土布鞋）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`d20c652`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

创建预览（`L_CharMake` 编辑器 stand-in + PIE 两性）的默认服装与 `Docs/reference/charmake_front.png` / `back.png` 对齐：**蓝色长袖及膝长袍 + 青绿腰带 + 白色侧摆 + 蓝裤 + 浅色布鞋（深色滚边）**。已查明当前偏差不是贴图而是模型与组合：

- 现在 base 用 `23250`（短上衣 + 白色宽裤）+ `27250`（红金靴模型）——来源是固定客户端 `CharMake_SelectOption.bin` 里**被 `@` 注释隐藏的**衣服/鞋行 `dwData=24250/28250`（物品名 衡山云雾衣/靴，681710/303950 金）；同表的**显示标签**是 `轻罗衣`/`土布鞋`，对应物品表精确同名物品 **23000 轻罗衣**（col32=127→`23000_lod2`，贴图 `M_MooMyung`）与 **27000 土布鞋**（col32=185→`27000.mod`，贴图 `M_MooMyung_s`）。软件渲染 `23000_lod2` + `m_moomyung.dds` 与参考图逐项一致。
- 现在 base 把 `m_body01`（裸体）/`m_shoes01` 与衣服合并；客户端是**衣服/鞋替换 Body/Foot 部件**（`AppearanceManager::SetCharacterWearedAppearance`：`ChangePart(PartType>2?PartType:PartType-1,…)`，衣服→Body、鞋→Foot）。叠加导致参考里没有的皮肤穿模/露肩。
- 结果：`creation_part_lists.py` 改为按标签在 ItemList（GBK）里精确同名解析衣/鞋物品；`base_parts` 改为客户端替换后的组合 `[衣, 手, 鞋]`（不含 body/shoes01），新增 `centre_part`（body）保持共享中心与既有发型/脸型部件一致；重新导出/导入两性 base（男 `23000,m_hand01,27000`；女 `w23000,w_hand01,w27000`（`_lodN` 后缀去掉后落到 23000/27000 本体，与 `_lod2` 同网格）），重指派材质（`M_Char_M_MooMyung_push` / `M_Char_M_MooMyung_s_push` / 女性同理）；重算编辑器 stand-in 落地；更新 `charmake_scene_check.py` 槽断言。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 552 节。
- `Tools/creation_part_lists.py`、`Tools/export_creation_parts.py`、`Tools/build_creation_parts.py`、`Tools/import_creation_base.py`、`Tools/build_creation_scene.py`、`Tools/charmake_scene_check.py`、`Tools/build_character.py`（`WEARABLE_PARTS`/`TEXTURE_OVERRIDES`）。
- `Saved/scratch/research/AppearanceManager.cpp`（`SetCharacterWearedAppearance`）、`Saved/scratch/lxj511/` 软件渲染对照图（`combo_replace_front.png` 等）。

## 允许修改

- `Tools/creation_part_lists.py`（标签→同名物品解析、`centre_part`、`base_parts` 组合）、`Tools/export_creation_parts.py`（centre 取 `centre_part`）、`Tools/build_character.py`（`WEARABLE_PARTS` 加 `23000/27000/w23000/w27000`；**不动** `TEXTURE_OVERRIDES`）。
- `Tools/charmake_scene_check.py`（`BASE_SLOT_PLAN` 改 `23000_mat`/`27000_mat`，断言无旧 `23250_`/`27250_` 槽与 follower 网格/leader pose）。
- `Tools/build_creation_scene.py`（stand-in 增加默认发/脸 Leader Pose followers `MX_CREATION_PREVIEW_HAIR/FACE`）、`Tools/export_mod_anim_gltf.py`（`mirror_u_islands` 跳过 23000/27000 及 w 版：原始 UV 与参考一致，且多 primitive 共用 TEXCOORD accessor 时逐岛镜像重复翻转搅乱 UV）。
- `Assets/UI/character_creation_parts.json`、`Assets/Moxiang/ue_import/batch/creation/creation_base*.gltf/bin`（由工具重生成）。
- `Saved/scratch/*`、`Saved/Screenshots/LXJ511_*.png`、文档（`Docs/CHARACTER-ASSETS.md`、`Docs/CREATION-PLAN.md`、`Docs/CREATION-SCENE-RESEARCH.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`）。

## 禁止

- 不改 C++（不重启编辑器、不跑 live_compile）；不改 PIE 机位/面板/登录条/道具/地面/光照/arch；不改 `ALXJCharMakePawn::ApplyCamera`。
- 不改既有发型/脸型部件资产（共享中心不变）；不改 `TEXTURE_OVERRIDES`（玩家 `SK_Man` 仍用）；不删资产。
- 不在 GUI 里批量保存 >12 条资产（本卡两性 base 各 1 个 glTF）；不碰研究区；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/` 二进制。

## 执行步骤

1. 改 `creation_part_lists.py`（衣/鞋按标签精确同名物品解析 + `centre_part` + `base_parts`）、`export_creation_parts.py`、`build_character.py`；`py Tools/creation_part_lists.py --write` → `--check` PASS。
2. `py Tools/export_creation_parts.py --library male --only creation_base` 与 `--library female --only creation_base_w`；检查 glTF 槽名（`23000_mat1..6`、`m_hand01_mat1`、`27000_mat1`；女 `w23000_mat1`、`w_hand01_mat1`、`w27000_mat1`）与 7 clips。
3. GUI 编辑器内 `bash Tools/uepy.sh Tools/import_creation_base.py`（男）+ `Saved/scratch/import_creation_base_w.py`（女，同 `build_creation_parts.py --library female --only creation_base_w`）；读回槽材质与动画。
   （执行中发现并修：`--u-islands` 对 23000 多 primitive 共用 UV accessor 重复镜像 → UV 搅乱，已在导出器跳过 23000/27000 后重导重导。）
4. 改 `charmake_scene_check.py`；`build_creation_scene.py` 加默认发/脸 followers 并重算 stand-in 脚底落地（29.95）→ `CHARMAKE_SCENE: PASS`（actors=65 base_slots=7）；`CaptureViewport` 取 `Saved/Screenshots/LXJ511_editor_view.png`。
5. 浮窗 PIE：`charmake_panel_check.py` → PASS；`lxj509_probe_weapon.py` → PASS；SlateInspector Screenshot → `Saved/Screenshots/LXJ511_charmake_pie.png`（对照参考）；切女截图 `LXJ511_charmake_pie_female.png`；`StopPIE`；恢复编辑器创建视角。
6. 文档 + 门禁（`log_scan`/`preflight`/`audit_tooling`/`audit_data`/`retro`）+ 提交 + `handoff.py`。

## 验收命令与期望

```bash
py Tools/creation_part_lists.py --check
# 期望：male base=23000,m_hand01,27000 centre=m_body01 rig=m_body01；female base=w23000,w_hand01,w27000 centre=w_body01；CREATION_PART_LISTS: PASS
py Tools/export_creation_parts.py --library male --only creation_base
# 期望：creation_base ok 23000, m_hand01, 27000 clips=stand_default,stand_gum,stand_kwon,stand_do,stand_chang,stand_gung,stand_amki
bash Tools/uepy.sh Tools/import_creation_base.py
# 期望：creation_base SK_CreationBase 8 slot(s) ... CREATION_PARTS_BUILD: PASS (1/1)
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（base_slots=7：23000_mat1..6→M_Char_M_MooMyung_push、27000_mat1→M_Char_M_MooMyung_s_push，无 23250_/27250_ 槽）
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE 中
# 期望：CHARMAKE_PANEL: PASS failures=0
bash Tools/uepy.sh Saved/scratch/lxj509_probe_weapon.py    # 浮窗 PIE 中
# 期望：LXJ509_PIE: PASS bases=2 weapons=2 male_visible=True female_visible=False problems=0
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

- 覆盖：标签→物品映射（ItemList GBK 精确同名，工具打印）；manifest 校验；base glTF 槽名/夹片/骨架（导出一致性）；UE 资产槽材质读回（check 脚本）；两性编辑器 stand-in 与 PIE 截图（男性对照参考）；既有 PIE 面板/武器/缩放回归断言；日志/工作流/数据门禁。
- 盲区：无女性官方参考图（仅同流派/同物品逻辑）；PIE 姿态仍为剑姿（参考为站立，站姿属既有决定）；截图受光照影响、仅目视对照非逐像素；未重跑 `run_tests.sh`（无 C++ 改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 553 节；验收：PASS（`CREATION_PART_LISTS: PASS`；`CHARMAKE_SCENE: PASS failures=0` actors=65 base_slots=7；`CHARMAKE_PANEL: PASS failures=0`；`LXJ509_PIE: PASS`；`CREATION_PARTS_LIBRARIES: PASS … slots_ok=22`；`log_scan RESULT 0`；`preflight ready`）。
- 偏差与风险：无女性官方参考；PIE 剑姿下侧摆铺腿前（与站姿参考观感不同）；预览整组左右手性与参考相反（既有导出约定，未改）；C++ 未改未跑 run_tests。
- 完整证据：`Docs/NEXT-SESSION.md` 第 553 节 / `Docs/CREATION-SCENE-RESEARCH.md` 第 12 节 / `Saved/Screenshots/LXJ511_editor_view.png`、`LXJ511_charmake_pie.png`、`LXJ511_charmake_pie_female.png`
