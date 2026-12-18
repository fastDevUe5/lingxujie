# 任务卡：LXJ-528（character · 选角场景 97 放置对象数据落盘：4 组 MOD→静态 glTF + 纹理/动画元数据 + 19 条摆放计划）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`9d777b0`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

选角场景 97 的第三小步：**只做** `97.map` 19 个放置对象（4 组固定客户端模型）的数据落盘/导出（不改 C++/关卡/Content/编辑器；导入摆放是下一卡）：

- 4 组模型（固定客户端只读，`moxiang-study/extracted/Map/`，源码哈希已在 LXJ-526 `Assets/Map/scene97/97_scene_layout.json` 冻结）：
  - `fire.mod` + `fire.anm` + `fire.chr`：1 mesh `pf00` 4v 2tri，1 材质 `skull_flame01.tga`；bounds (m) `(-0.401,-0.177,0.001)-(0.396,2.094,0.001)`；`parse_anm` 0 tracks。
  - `star_001.mod/.anm/.chr`：5 mesh `mindle01..05` 20v 10tri，材质均 `star_001.tga`（去重 1）；bounds `(-8.625,2.149,-4.0)-(7.542,4.591,3.446)`；5 条 position tracks。
  - `wood_lamp01.mod/.anm/.chr`：6 mesh `Mesh01/pf00/Cone01/WDG05..07` 22 primitive 697v 62tri，22 材质记录去重 4（`dg_lamp04`、`skull_flame01`、`lamp_wood2`、`lamp_wood`）；bounds `(-0.523,-0.069,-0.439)-(0.44,3.178,0.464)`；0 tracks。
  - `97_titan_mang.mod/.anm/.chr`：1 mesh `c` + 10 bones `Bone18/20..28`，2 primitive 316v 208tri，材质 `titanA_v3_c.tif`（去重 1）；bounds `(-1.852,0.338,0.227)-(1.199,3.941,2.79)`；6 条 rotation tracks。
- 新增 `Tools/prepare_select_scene97_objects.py`（只读复用项目 `prepare_103_props.parse_mod_objects/material_metadata` + `export_mod_gltf.build_gltf(..., bake_base=False)`，研究区 `legacy_maps.parse_map` + `export_mod_anim_gltf.parse_anm`）：
  - 校验 4 组 `.mod/.anm/.chr` 与 `97.map` sha256（同 LXJ-526 冻结值）；校验 6 张 PNG 在 `Assets/Moxiang/textures_png/`（`dg_lamp04/lamp_wood/lamp_wood2/skull_flame01/star_001/titanA_v3_c.png`）存在；
  - 导出 4 个静态 glTF（embedded base64 buffer；材质按 texture stem 去重；`.mod/.anm` 坐标/exporter 约定沿用 103/map17：glTF=(-clientX,clientHeight,clientZ) 米，UE 导入后本地几何 yaw-180，actor yaw=client axis+angle(deg)+180）到
    `Assets/Moxiang/ue_import/select_scene97/{fire,star_001,wood_lamp01,97_titan_mang}.gltf`；
  - 写 `Assets/Map/scene97/97_objects_layout.json`：`source` 哈希、`models`（stats：vertices/triangles/primitives/unique materials/bounds/slots/gltf_sha256/纹理是否存在/anm track 摘要）、`placements`（19 条：line/source_name/model/raw `scale_3/translation_3/rotation_4/flags` + 建议 `ue_location=[x,-z,y]`、`ue_scale=[sx,sz,sy]`、`ue_yaw_deg=(deg(angle)+180)%360`、`cast_shadow=!(flags&0x2)`；每行带 `note` 标注建议值是按 103/map17 约定推导、未在场景中验证）、`textures` 清单、`texture_presence`。
  - `--check` 重算 4 个 glTF 与 JSON 逐字节比较；摘要：
    `SELECT_SCENE97_OBJECTS_PREPARE: PASS (4 models: fire 4v/2tri, star_001 20v/10tri, wood_lamp01 697v/62tri, 97_titan_mang 316v/208tri; 19 placements; 6 textures present)`。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 569 节（LXJ-527）、`Assets/Map/scene97/97_scene_layout.json`、`Assets/Map/scene97/97.map.decoded.txt`。
- `Tools/prepare_select_scene97.py`（冻结哈希/落盘/`--check` 模式）、`Tools/prepare_103_props.py`（`parse_mod_objects/material_metadata/convert_model`）、
  `Tools/export_mod_gltf.py`（`build_gltf`）、`Tools/export_mod_anim_gltf.py`（`parse_anm`）、`Assets/Moxiang/ue_import/objects/wood_lamp01.*`（旧导出对照）。
- `Saved/scratch/lxj527_*`。

## 允许修改

- 新增 `Tools/prepare_select_scene97_objects.py`。
- 新增 `Assets/Moxiang/ue_import/select_scene97/{fire,star_001,wood_lamp01,97_titan_mang}.gltf`（文本 glTF，入库）。
- 新增 `Assets/Map/scene97/97_objects_layout.json`（文本入库）。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§28）、`Docs/CREATION-PLAN.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（出现新教训才动 lessons/WORKFLOW-CORE）。
- `Saved/scratch/*`。

## 禁止

- 不改任何 `Source/` C++、不改 `Content/`、不改 `L_CharSelect`/`L_CharMake`/`L_Login`/关卡、不导入资产、不启停编辑器、不跑 `RunGame.ps1`。
- 不把推断写成事实：`rotation_4` 轴/角度语义、负 scale（fire `sz=-1.39331`）的最终朝向/镜像效果未在 UE 场景验证；`97.map` 无 HFL、无 GX_LIGHT，flags 0x2/0x4 语义沿用 103/map17 约定只作建议；`anm` 动画本轮**不导出**（只记 track 数量/名字元数据）；不声称 4 模型动画/特效与原作一致。
- 不改固定客户端源/研究区；不覆盖旧 `/Game/Moxiang/Props/*` 或 `Assets/Moxiang/ue_import/objects/wood_lamp01.*`。

## 执行步骤

1. 写 `Tools/prepare_select_scene97_objects.py`（冻结哈希、解析/导出/去重/写 JSON、`--check`）；`py -m py_compile` 语法检查。
2. `py Tools/prepare_select_scene97_objects.py` 生成 4 个 glTF + JSON；`py Tools/prepare_select_scene97_objects.py --check` 期望 PASS（摘要见上）。
3. 独立复核：`py Saved/scratch/lxj528_verify_objects.py`（或内联 probe）确认 4 glTF 可 JSON 解析、primitive/material 计数/边界、19 条 placement 计数（9 star/8 fire/1 titan/1 wood_lamp）、6 PNG 存在；`git status --short` 仅预期文本/文档。
4. 文档 `Docs/CREATION-SCENE-RESEARCH.md` §28 + `Docs/CREATION-PLAN.md`；本卡状态 `done` + 结果 ≤5 行。
5. 门禁：`bash Tools/log_scan.sh`（RESULT 0）、`py Tools/preflight.py`（ready）、`bash Tools/audit_tooling.sh`（clean）、`py Tools/audit_data.py`（matches FIXED_PAYLOAD_17）、`py Tools/harvest_skill.py --check`（up to date）、`py Tools/retro.py check`。
6. 提交（工作文件）→ `py Tools/handoff.py --spec Saved/scratch/handoff.json`（LXJ-528 收尾）。

## 验收命令与期望

```bash
py Tools/prepare_select_scene97_objects.py --check
# 期望：SELECT_SCENE97_OBJECTS_PREPARE: PASS (4 models: fire 4v/2tri, star_001 20v/10tri, wood_lamp01 697v/62tri, 97_titan_mang 316v/208tri; 19 placements; 6 textures present)
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：4 组 `.mod/.anm/.chr` + `97.map` 源哈希冻结校验；4 个静态 glTF 生成（顶点/三角/primitive/去重材质/bounds/哈希）；6 张 PNG 存在；19 条摆放计划（raw + 建议 UE 变换）；`--check` 逐字节复算。
- 盲区：不导出 `.anm` 动画（只记 track 元数据；fire/wood 0 tracks，star 5 position tracks，titan 6 rotation tracks）；4 个模型都是静态 bind pose；negative scale/rotation 语义与建议 UE 变换未在 UE 场景验证；未导入 UE 资产、未摆进 `L_CharSelect`（下一卡）；`masked/透明/发光` 材质语义未证；无原作截图对照；未做打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 570 节；验收：PASS（`py Tools/prepare_select_scene97_objects.py --check` → `SELECT_SCENE97_OBJECTS_PREPARE: PASS (4 models: fire 4v/2tri, star_001 20v/10tri, wood_lamp01 697v/62tri, 97_titan_mang 316v/208tri; 19 placements; 6 textures present)`；独立探针 `py Saved/scratch/lxj528_verify_objects.py` → `SELECT_SCENE97_OBJECTS_VERIFY: PASS (4 glTF counts/bounds/sha OK; 19 placements; 6 textures present)`；`log_scan RESULT 0`、`preflight ready`）。
- 修改：新增 `Tools/prepare_select_scene97_objects.py`、`Assets/Moxiang/ue_import/select_scene97/{fire,star_001,wood_lamp01,97_titan_mang}.gltf`、`Assets/Map/scene97/97_objects_layout.json`；文档 `CREATION-SCENE-RESEARCH` §28、`CREATION-PLAN`、lessons L107 + WORKFLOW-CORE。
- 偏差/过程：独立探针首跑报 `missing textures ['titanA_v3_c']`（metadata `texture_stem` 小写 `titana_v3_c` vs EXPECTED_TEXTURES 用了真实 PNG 大小写）；改 lowercase key 后用 `os.listdir` 映射真实 PNG 文件名，重生成后两脚本 PASS（L107 enforced measured）。
- 盲区：静态 bind pose（不导出 `.anm` 动画，仅 track 元数据）；建议 UE 变换/负 scale/旋转语义未在场景验证；未导入/摆放；`masked/透明/发光` 语义未证；无原作截图对照；未打包/cook。
- 完整证据：`Docs/NEXT-SESSION.md` 第 570 节 / `Docs/CREATION-SCENE-RESEARCH.md` §28 / `Assets/Map/scene97/97_objects_layout.json`。
