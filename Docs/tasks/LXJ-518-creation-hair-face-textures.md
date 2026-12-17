# 任务卡：LXJ-518（character · 创建预览发型/脸型贴图：按 mod 材质块扩展名选变体，`.tif` 垂直翻转）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`e4dbdb3`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

owner「武器好像正常了。眼睛好像没有，还有头发好像没对。」。实测根因（同 stem 的 `.tif` 与 `.dds` 是**两张不同的图**，材质块
扩展名才是权威）：

- mod 材质块：`m_face01..05/07/08`(=`face_a/face_b/face_b_1`)、`w_face01..06`(=`new_face_w`) 写 `.tif`；`m_hair01/02/04/05`、
  `m_hair_11..13`（`m_hair_11` 材质指向 `m_hair_12.tga`、`m_hair_12` 指向 `m_hair_11.tga`，交叉）、`w_hair02/04/05`、
  `w_hair_11..13`、`m_hands` 写 `.tga`；`m_hair03`、`w_hair01/03`、`w_hair_12`(=`w_hair_13.tif`) 写 `.tif`。
- `.tif` 图（`m_face01.tif` 有眼睛的正常脸；`m_hair01.tif` 是平涂棕发片）按 mod 的 UV 采样要 **V 翻转**（离线对照
  `Saved/scratch/lxj518/conv_test.png`、`hair03_flip_compare.png`）；`.dds` 图（`m_hair01.dds` 深色细致发丝；`m_face01.dds`
  无眼的贴图集）**不翻转**、才是 `.tga` 材质对应的图（`m_hair01` 用 dds 渲染为正常发型：`hair_tex_matrix.png` 第 3 格）。
- 现状错因：`Tools/build_character.py::texture_source(stem)` 不看扩展名：`lxj_sources.sources.texture` 优先 `.tif` →
  `T_m_hair01` 用了平涂 tif（“头发没对”）；`m_face01` 命中旧缓存 `Saved/converted_textures/m_face01.png`（由 dds 解码）→
  `T_m_face01` 无眼（“眼睛没有”）；`ensure_texture` 资产存在时不再重导。

修复：`Tools/tif_to_png.py`（新，纯 stdlib：未压缩 8-bit RGB/RGBA TIFF → PNG，可 `--flip`）；`texture_source(stem, ext=None)` /
`ensure_texture(stem, ext=None)` 按材质块扩展名选变体（`.tif`→tif+flip，`.tga`/`.dds`→dds），变体缓存 `<stem>__<variant>[_flip].png`，
用导入戳 `Saved/converted_textures/imported_textures.json` 在源变化时 `replace_existing` 重导；`build_creation_parts.py` 与
`build_character.py` 主循环把材质块扩展名传下去；无扩展名时保持旧行为（基装 `M_MooMyung` 等源文件已不在盘上，走旧缓存）。
`build_creation_parts.py` 加 `--materials-only`（不重导网格，只重贴图/材质指派）；GUI 内跑一遍 → 导出 UE 纹理与期望图比对 →
编辑器视角/浮窗 PIE 截图（眼睛、头发）→ 恢复创建机位。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 559 节（LXJ-517）。
- `Tools/build_character.py`（`texture_source`/`ensure_texture`/主循环 `assign`）、`Tools/build_creation_parts.py`（`assign_materials`、
  `load_helpers`、`main`）、`Tools/dds_to_png.py`（`write_png`）、`Tools/lxj_sources.py`（`find`/`texture`）。
- 证据图：`Saved/scratch/lxj518/`（`face_only_flip.png`、`face_only_noflip.png`、`hair_tex_matrix.png`、`conv_test.png`、
  `hair03_flip_compare.png`、`T_m_face01.png`、`T_m_hair01.png`、`pie_now_head4x.png`、`editor_head2_crop.png`）。

## 允许修改

- 新增 `Tools/tif_to_png.py`、`Tools/creation_textures_check.py`；修改 `Tools/build_character.py`、`Tools/build_creation_parts.py`、
  `Tools/build_creation_previews.py`（若需传 ext）。
- `Saved/converted_textures/*`（缓存与导入戳，不入库）、`Saved/scratch/*`、`Saved/Screenshots/LXJ518_*.png`。
- 文档：`Docs/CHARACTER-ASSETS.md`、`Docs/CREATION-SCENE-RESEARCH.md` §19、`Docs/CREATION-PLAN.md`、本卡、
  `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`、`Docs/WORKFLOW-CORE.md`。

## 禁止

- 不改 C++、骨架/网格/动画/武器资产；不改材质公式（`ensure_material` 不动，只重贴图内容）；不改基装 `23000/27000/m_hand01`
  的贴图变体选择（无扩展名回退旧行为）；不改女性相关行为以外的部件。
- 不跑 `RunGame.ps1`；不改窗口尺寸/位置；不提交 `Content/`；不在 GUI 里做 >12 件导入/保存（本次只重导贴图资产，逐个 `AssetImportTask`
  单文件，≤ 需重导的张数，先 pilot：`m_face01`+`m_hair01` 两张 → 余下再跑）；不碰研究区（只读）。

## 执行步骤

1. 写 `Tools/tif_to_png.py`（`decode(path)` / `convert(path, out, flip_v=False)`；复用 `dds_to_png.write_png`）；`py Tools/tif_to_png.py <tif> <png> --flip` 自测（与 PIL 离线结果一致）。
2. 改 `build_character.py`：`texture_source(stem, ext=None)`、`ensure_texture(stem, ext=None)`（导入戳 + `replace_existing` 重导）；主循环传 ext。
   `build_creation_parts.py::assign_materials` 传 ext；加 `--materials-only`（载入已导入的 mesh，只做 assign_materials）；
   `build_creation_previews.py` 同步传 ext。
3. pilot：`bash Tools/uepy.sh Tools/build_creation_parts.py --materials-only --only m_face01,m_hair01` → 导出 `T_m_face01/T_m_hair01` 与
   期望图（tif+flip / dds）比对 → CaptureViewport 近景看头（眨眼/发丝）。
4. 全量：`bash Tools/uepy.sh Tools/build_creation_parts.py --materials-only`（两性 34 件材质重指派；只重导源变体变了的 T_ 资产）→
   `Tools/creation_textures_check.py` PASS → `charmake_scene_check.py` / `creation_weapons_check.py` / `charmake_panel_check.py`（PIE）PASS →
   浮窗 PIE `HighResShot` 截图 `Saved/Screenshots/LXJ518_charmake_male.png`（默认男性预览：眼睛可见、短发正确）与近景。
5. `StopPIE` → 创建机位 `2624,-1853,156 yaw 0.3 pitch -6.4` → `Status.ps1`（65 actors / windows none）。
6. 文档 + retro 教训 + 门禁（`log_scan` RESULT 0、`preflight` ready、`audit_tooling` clean、`audit_data` matches、
   `harvest_skill --check` up to date、`retro check` OK）→ commit → `handoff.py`。

## 验收命令与期望

```bash
py Tools/tif_to_png.py Assets/Moxiang/client_sources/tif/m_face01.tif Saved/scratch/lxj518/tif_selftest.png --flip
# 期望：tif_to_png: 256x256 RGBA (samples=4) flip=True -> ...（与 PIL 解码+翻转逐像素一致）
bash Tools/uepy.sh Tools/build_creation_parts.py --materials-only
# 期望：CREATION_PARTS_BUILD: PASS (34/34)（… materials-only；T_m_face01/T_m_hair01 等按 reimport 行列出）
bash Tools/uepy.sh Tools/creation_textures_check.py
# 期望：CREATION_TEXTURES: PASS face=… hair=… problems=0
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE
# 期望：CHARMAKE_PANEL: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：材质块扩展名与 `.tif/.dds` 变体存在性的全表（男性 8 脸+8 发、女性 8 脸+8 发及 w_face07/08 既有缺失）；tif 解码与 V 翻转
  离线逐像素一致；`T_m_face01/T_m_hair01` 等导出与期望图比对；`creation_textures_check.py` 按规则核对每张创建部件纹理的变体戳；
  编辑器/PIE 近景截图（眼睛可见、发型正确）；场景/面板/武器回归；门禁。
- 盲区：`w_face07/08.mod` 早年提取即为坏容器（既有冲突，不在本卡）；m_hair_11↔m_hair_12 材质名交叉按 mod 原样保留（客户端数据如此）；
  未与真实客户端创建界面截图逐像素对照（仅与参考裁切 `Docs/reference/charmake_front.png` 的可见特征对齐）；未跑 `run_tests.sh`（无 C++ 改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 560 节；验收：PASS（`CREATION_PARTS_BUILD: PASS (34/34)`（29 张重导；二次跑 `reimport` 0 行幂等）；`CREATION_TEXTURES: PASS faces=15 hair=16 skipped=1 problems=0`；`tif_to_png` 与 PIL 翻转逐像素 diff 0；UE 导出 `T_m_face01`==tif+flip、`T_m_hair01`==dds（diff 0）；`CHARMAKE_SCENE: PASS`、`CREATION_WEAPONS: PASS`、`CREATION_WEAPONS_PIE: PASS`、`CHARMAKE_PANEL: PASS`；`log_scan RESULT 0`、`preflight ready`）。
- 修改：`Tools/tif_to_png.py`（保留 `read_rgba`/`convert` 兼容，支持 RGB/RGBA 8-bit）；`build_character.py` `texture_variant/texture_source/ensure_texture(stem, ext=None)` + 导入戳 `Saved/converted_textures/imported_textures.json` + 变体缓存 `<stem>__<variant>[_flip].png`；`build_creation_parts.py` 传 ext + `--materials-only`；`build_creation_previews.py` 传 ext；新增 `Tools/import_creation_textures.py/.sh`（commandlet）与 `Tools/creation_textures_check.py`。
- 偏差：`w_face07` 的 `w_face_new_01.tif` 未被提取（既有缺口）→ 检查里记 `skipped=1` 不失败（旧资产不变）；`m_hair_11↔m_hair_12` 材质名交叉按 mod 原样。
- 盲区：`M_Char_m_face01` 仍是不透明材质（未接 TIF alpha 透明路径，LXJ-410 只在旧 replica 角色做过）；女性其它发型/脸型只过规则读回未逐项目检；未与真实客户端创建界面截图逐像素对照；未跑 `run_tests.sh`（无 C++ 改动）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 560 节 / `Docs/CREATION-SCENE-RESEARCH.md` §19 / `Docs/CHARACTER-ASSETS.md` 贴图变体规则 / `Saved/Screenshots/LXJ518_charmake_male.png`、`Saved/scratch/lxj518/editor_head3_face5x.png`、`Saved/scratch/lxj518/conv_test.png`、`hair_tex_matrix.png`
