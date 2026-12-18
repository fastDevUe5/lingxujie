# 任务卡：LXJ-526（character · 选角场景 97 资料表与可复算数据落盘：`97.map` / `97.stm` / `97_bg.mod` / `97_arch`）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`a0f377e`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

选角场景 97（`L_CharSelect` 背景仍是空图 + 日光）的**第一小步：只做固定客户端数据落盘/资料表**，不改 C++/关卡/Content/编辑器（场景搭建是下一张卡）。

固定客户端（CN2025 只读，`moxiang-study/extracted/Map/`）事实（已调研、本卡用工具冻结复算）：

- `97.map`（sha256 `028f38f3db83232fe9116dc7881f83e71441f86fc7e158287d50926c850d4c3d`，CP949 文本）：`GX_MAP` →
  `STATIC_MODEL 97.stm`、`HEIGHT_FIELD NA`（无 `.hfl`）；`BOX_MIN (0.0,-71.048218,0.0)`、`BOX_MAX (18574.962891,3802.316895,17298.152344)`；
  `GX_OBJECT` 19 条：`star_001.chr`×9、`fire.chr`×8、`97_titan_mang.chr`×1、`wood_lamp01.chr`×1（含原始 `scale_3/translation_3/rotation_4/flags`）；
  `GX_LIGHT` 0、`GX_TRIGGER` 0、`GX_ZONE` 0。
- `97.stm`（sha `f77b6ce8…`）：version 1，18 个材质槽（`titanA_v3_h.tif`、`T_Wa_v2.tga`、`titanA_v3_l.tif`、`titanA_v3_a.tga`、
  `titanA_v3_b.tga`、`L181.tif`、`banner.tif`、`sujung.tif`、`stair_01.tga`、`stalagmite_1.tga`、`wall_2.tga`、`75_bottom_01.tga`、
  `75_bottom_02.tga`、`75_bottom_03.tga`、`wall_1.tga`、`dragon.tga`、`stalactite_1.tga`、`throne_1.tif`）；节点流语义 research 标 partial。
- `97_bg.mod`（sha `063292a7…`）：32 个 mesh 对象、10611 顶点 / 11059 三角、18 个材质（与 `97.stm` 18 个名字同集合）；其中 4 个顶点是
  哨兵坐标（min -431602080.0），有效顶点 10607、有效范围 `(6533.400879,-55.584656,6661.942383)-(18574.962891,3802.316895,17298.152344)`。
- 现有项目导出：`Assets/Moxiang/ue_import/97_arch.json` 18 组 / 10607 顶点 / 11059 三角；18 张同名贴图在
  `Assets/Moxiang/textures_png/<texture>.png` 全部存在。
- 放置模型源：`97_titan_mang.chr/.mod/.anm`、`fire.chr/.mod/.anm`、`star_001.chr/.mod/.anm`、`wood_lamp01.chr/.mod/.anm` 均在
  `extracted/Map/`（工具冻结 17 个源文件 sha256）；`97.lm` 为空文件、`97.vcl` 为 42444 bytes 顶点色记录（只记哈希）。
- 新增 `Tools/prepare_select_scene97.py`（只读复用研究区 `legacy_maps.parse_map`、`legacy_scene.parse_stm` 与项目
  `prepare_103_props.parse_mod_objects/material_metadata`）：
  - 校验 17 个源文件 sha256；解析 `97.map`（对象/边界/声明计数/无 HFL/无灯区）；
  - 解析 `97.stm` 18 材质槽；解析 `97_bg.mod`（32 对象/顶点/三角/材质/哨兵顶点计数与有效范围）；
  - 汇总 `97_arch.json` 18 组与贴图存在性、4 组放置模型的 `.chr/.mod/.anm` 哈希与 19 条对象引用计数；
  - 输出 `Assets/Map/scene97/97.map.decoded.txt`（CP949→UTF-8 LF 解码文本）与 `Assets/Map/scene97/97_scene_layout.json`（全部事实 +
    哈希，保证确定性格式）；`--check` 重新计算逐字节比较。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 567 节（LXJ-525）、`Docs/MAP-RECONSTRUCTION-SOP.md`（只读了解，不动场景）。
- `Tools/prepare_login_ui.py` / `Tools/prepare_char_select_ui.py`（数据落盘 + `--check` 模式）、`Tools/prepare_103_props.py`
  （`parse_mod_objects`/`material_metadata`）、研究区 `Tools/legacy_maps.py`、`legacy_scene.py`、`Reports/map-transform-objects.jsonl`。
- `Saved/scratch/lxj526_probe97.py`（本研究草稿）。

## 允许修改

- 新增 `Tools/prepare_select_scene97.py`。
- 新增 `Assets/Map/scene97/97.map.decoded.txt`、`Assets/Map/scene97/97_scene_layout.json`（文本入库）。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§26 选角场景 97 资料表）、`Docs/CREATION-PLAN.md`、本卡、`Docs/NEXT-SESSION.md`、
  `Docs/workflow/current.json`（+ 如出现新教训才动 `lessons.json`/`WORKFLOW-CORE.md`）。
- `Saved/scratch/*`。

## 禁止

- 不改任何 `Source/` C++、不改 `Content/`、不建/改 `L_CharSelect` 关卡/灯光/材质/网格/贴图、不导入资产、不运行编辑器/重启/`RunGame.ps1`。
- 不把推断写成事实：`rotation_4` 的运行时语义（axis-angle/轴/角度单位）仍按研究区"未证"记录原值；不声称 97 场景灯光/相机/机位已定
  （`97.map` 无灯、无 HFL；场景灯光需按参考自行配置，是下一张卡的决断）；不声称 `97_arch` 导出与 `97_bg.mod` 逐顶点完全一致（只记录
  组数/顶点/三角计数与 4 哨兵顶点事实）；不引用 TW 源码。
- 不改 `Assets/Moxiang/ue_import/` 或 `Assets/Moxiang/textures_png/`（只读检查存在性）；不碰研究区源文件。

## 执行步骤

1. 写 `Tools/prepare_select_scene97.py`（冻结 17 个 sha256；只读 import 研究区/项目 parser；写 txt + json；`--check` 逐字节复算 +
   摘要断言）。
2. `py Tools/prepare_select_scene97.py` 生成 `Assets/Map/scene97/` 两文件；`py Tools/prepare_select_scene97.py --check` 期望
   `SELECT_SCENE97_PREPARE: PASS (97.map 19 objects, 97.stm 18 materials, 97_bg.mod 32 meshes 10611v 11059tri, 18 arch groups 10607v 11059tri, no height_field)`。
3. 独立复算：`py Saved/scratch/lxj526_probe97.py` 核对哈希/材质/对象计数/贴图存在；`git status --short` 只应有本卡新增文本/文档。
4. 文档：`Docs/CREATION-SCENE-RESEARCH.md` 新增 §26（97 资料表 + 复现命令 + 期望输出 + 盲区）；`Docs/CREATION-PLAN.md` 记录 LXJ-526。
5. 门禁：`bash Tools/log_scan.sh`（RESULT 0）、`py Tools/preflight.py`（ready）、`bash Tools/audit_tooling.sh`（clean）、
   `py Tools/audit_data.py`（matches FIXED_PAYLOAD_17）、`py Tools/harvest_skill.py --check`（up to date）、`py Tools/retro.py check`。
6. 提交（工作文件，卡先改 `done`）→ `py Tools/handoff.py --spec Saved/scratch/handoff.json`（LXJ-526 收尾）。

## 验收命令与期望

```bash
py Tools/prepare_select_scene97.py --check
# 期望：SELECT_SCENE97_PREPARE: PASS (97.map 19 objects, 97.stm 18 materials, 97_bg.mod 32 meshes 10611v 11059tri, 18 arch groups 10607v 11059tri, no height_field)
py Saved/scratch/lxj526_probe97.py
# 期望：97.map 2938 bytes / 97.stm 440506 / 97_bg.mod 459390；objects 19 lights 0 zones 0；stm materials 18；bg mod objects 32 meshes 32 verts 10611 tris 11059；arch groups 18 verts 10607 tris 11059；arch textures present 18 missing []
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：17 个固定客户端 97 源文件 sha256 冻结校验；`97.map` 解析（边界/对象 19 条/无 HFL/灯光计数）；`97.stm` 18 材质槽；
  `97_bg.mod` 32 mesh/顶点/三角/18 材质/4 哨兵顶点/有效范围；`97_arch` 18 组/10607v/11059tri/18 贴图存在；4 个放置模型 `.chr/.mod/.anm`
  哈希与引用计数；两份输出 `--check` 逐字节复算。
- 盲区：不验证客户端运行时布局/相机/光照/渲染（`97.map` 无灯、无 HFL，场景搭建与灯光选择留给下一张卡）；`rotation_4` 语义、
  `97.vcl` 顶点色语义、`97.stm` 节点流完整布局未证；`97_bg.mod` 32 对象与 `97_arch` 18 组的逐对象对应未验证（只记录总数与 10611→10607
  的 4 哨兵顶点事实）；放置模型（fire/star/wood_lamp/titan）的运行时动画/材质/特效未做；无原作选角背景截图逐像素对照；未做打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 568 节；验收：PASS（`py Tools/prepare_select_scene97.py --check` → `SELECT_SCENE97_PREPARE: PASS (97.map 19 objects, 97.stm 18 materials, 97_bg.mod 32 meshes 10611v 11059tri, 18 arch groups 10607v 11059tri, no height_field)`；`py Saved/scratch/lxj526_probe97.py` 核对 17 源哈希/19 对象/18 材质/32 mesh/10611v/11059tri/18 arch/18 贴图存在；`log_scan RESULT 0`、`preflight ready`）。
- 修改：新增 `Tools/prepare_select_scene97.py`、`Assets/Map/scene97/97.map.decoded.txt`、`97_scene_layout.json`；文档 `CREATION-SCENE-RESEARCH` §26、`CREATION-PLAN`。
- 偏差：无（一次通过；`97_bg.mod` 4 哨兵顶点 -431602080.0 已记录为 `sentinel_vertices=4`、`bounds_valid` 10607 顶点）。
- 盲区：无运行时/灯光/相机验证（97.map 无 HFL、0 灯）；`rotation_4`/vcl/STM 节点语义未证；`97_bg.mod` 32 对象与 `97_arch` 18 组逐对象对应未验证；放置模型与场景搭建未做；无原作截图对照。
- 完整证据：`Docs/NEXT-SESSION.md` 第 568 节 / `Docs/CREATION-SCENE-RESEARCH.md` §26 / `Assets/Map/scene97/97_scene_layout.json`。
