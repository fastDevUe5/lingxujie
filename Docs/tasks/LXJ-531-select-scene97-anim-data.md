# 任务卡：LXJ-531（character · 97 动画数据落盘：star_001 + 97_titan_mang 的 `.mod/.anm` → 带单段循环动画的 skinned glTF + 动画布局 JSON）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`a83e54d`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

97 动画的数据块（**纯 Python 数据落盘，不改 UE 资产/关卡/C++，不改现有导出器**）：新增 `Tools/prepare_select_scene97_anim.py`，复用已验收的 `Tools/prepare_103_prop_anim.py::build_model(stem, anm_stem)`（LXJ-507 管线）把固定客户端 `moxiang-study/extracted/Map/` 的 2 个有骨骼/对象动画的 97 对象导出为 skinned glTF 2.0（单段 animation，内嵌 base64 buffer）：

- 源哈希冻结（与 `Assets/Map/scene97/97_objects_layout.json` 的 `source.sha256` 一致）：`star_001.mod` `9a0220b0…`、`star_001.anm` `a1ef5d15…`、`97_titan_mang.mod` `6d02f8b0…`、`97_titan_mang.anm` `399e3a7b…`。
- 输出 2 个 glTF 到 `Assets/Moxiang/ue_import/select_scene97/`：
  - `star_001_anim.gltf`：joints 6（Root + 5 个网格对象 `mindle01..05`）、bones 0、object_joints 5、rigid_pieces 5、animated_joints 5、channels 5（translation，每轨 599 keys）、frames 599、fps 30、duration 19.933333 s、verts 20、tris 10、prims 5、materials `['star_001.tga']`、frame0_max_error ≈0.0018；每轨首尾闭合 ≤0.003 m（实测 0.0006–0.0028 m），最大位移 3.96–9.04 m（漂浮星芒轨迹）。
  - `97_titan_mang_anim.gltf`：joints 11（Root + 10 骨 `Bone27/Bone28/Bone23/Bone24/Bone25/Bone26/Bone18/Bone20/Bone21/Bone22`）、bones 10、skinned_pieces 1（mesh `c` physique 蒙皮）、animated_joints 6、channels 6（rotation：`Bone23/Bone24/Bone25/Bone18/Bone20/Bone21`，每轨 85 keys）、frames 85、fps 30、duration 2.8 s、verts 158、tris 208、prims 2、materials `['titanA_v3_c.tif']`、frame0_max_error ≈0.0117；首尾闭合 0.32–6.23°（2.8 s 循环）。
  - `asset.generator` 改为 `LingXuJie 97 object anim exporter`（几何/动作数据原样来自 `build_model`）；输出 JSON 确定性（`sort_keys=True, separators=(",", ":")`）+ 内嵌 base64。
- 写 `Assets/Map/scene97/97_anim_layout.json`：schema、source sha256（4 项）、`static_layout_sha256`（97_objects_layout.json 的 sha256）、models（每模型的 gltf 路径/字节数/sha256、`build_model` stats、每通道的 node/path/keys/t_start/t_end/首尾闭合（translation 用 m、rotation 用 deg）与最大位移/摆幅）、animated placements（从 `97_objects_layout.json` 取 `star_001` 9 行 + `97_titan_mang` 1 行 = 10 条，含 line/model/原 label 约定 `MX_LZ_97_OBJ_<MODEL>_L<line>`）、static placements 9 条（fire 8 + wood_lamp01 1）、counts。
- 脚本自检：`verify_bind_geometry(stem, gltf, objects)` 与静态导出器逐顶点一致（pos/norm/uv ≤1e-5）；另与 LXJ-528 落盘的静态 glTF（`select_scene97/star_001.gltf`、`97_titan_mang.gltf`）按属性集比较 POSITION/NORMAL/TEXCOORD_0 最大误差 ≤1e-5（实测 0.0）；关键 stats 与期望表一致，否则失败。
- `py Tools/prepare_select_scene97_anim.py --check` 重算并逐字节比对 2 个 glTF + layout JSON；独立探针 `Saved/scratch/lxj531_verify_anim.py` 不导入导出器，直接解析 glTF/JSON/buffer 与客户端源哈希复核。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 572 节（LXJ-530）。
- `Tools/prepare_103_prop_anim.py`（`build_model` / `verify_bind_geometry`，LXJ-507 管线）、`Docs/CREATION-SCENE-RESEARCH.md` §8、`Tools/prepare_select_scene97_objects.py`（97 静态布局与 `--check` 风格）。
- `Assets/Map/scene97/97_objects_layout.json`（源哈希与 19 placements）。

## 允许修改

- 新增 `Tools/prepare_select_scene97_anim.py`；新增 2 个 glTF `Assets/Moxiang/ue_import/select_scene97/{star_001_anim,97_titan_mang_anim}.gltf` 与 `Assets/Map/scene97/97_anim_layout.json`。
- `Saved/scratch/lxj531_*.py`（独立探针）、文档：`Docs/CREATION-SCENE-RESEARCH.md`（§31）、`Docs/CREATION-PLAN.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、必要时的 lesson/WORKFLOW-CORE。

## 禁止

- 不改 C++/UE 资产/关卡/`Content/`；不导入 UE、不摆 actor、不改 `L_CharSelect`（导入/播放是下一卡）。
- 不改 `Tools/prepare_103_prop_anim.py`、`Tools/export_mod_anim_gltf.py`、`Tools/export_mod_gltf.py`、`Tools/prepare_103_props.py`、LXJ-528 的静态 glTF/`97_objects_layout.json`/`prepare_select_scene97_objects.py`（只读复用/比对）。
- 不导出 `.anm` 第四轨（mesh/UV morph；fire/wood_lamp01 的 morph/UV 动画不属于本卡）；不碰研究区写操作；不跑 `RunGame.ps1`；不改窗口；不关编辑器。
- 同一问题两轮没有新证据就停；不擅自关闭编辑器。

## 执行步骤

1. 写 `Tools/prepare_select_scene97_anim.py`：冻结 4 源哈希 → `build_model` 导出 2 glTF（`generator` 标注）→ `verify_bind_geometry` + 与 LXJ-528 静态 glTF 属性集比对 → 统计通道首尾闭合/位移 → 写 layout JSON；`--check` 重算逐字节比较；`py -m py_compile`。
2. `py Tools/prepare_select_scene97_anim.py` → 写盘 + 期望摘要；`py Tools/prepare_select_scene97_anim.py --check` → PASS 行（见下）。
3. 写独立探针 `Saved/scratch/lxj531_verify_anim.py` 并运行，交叉验证 glTF 解析、缓冲区、通道时间/关键帧数、绑定几何、源哈希与 10 条 animated placement；不修改任何落盘文件。
4. 文档（§31 + CREATION-PLAN）+ 门禁（`log_scan`/`preflight`/`audit_tooling`/`audit_data`/`harvest_skill`/`retro`）→ commit → `handoff.py`。

## 验收命令与期望

```bash
py Tools/prepare_select_scene97_anim.py
# 期望：SELECT_SCENE97_ANIM_PREPARE: WROTE (2 models: star_001 20v/10tri 5ch 599f 19.9333s, 97_titan_mang 158v/208tri 6ch 85f 2.8000s; 10 animated placements)
py Tools/prepare_select_scene97_anim.py --check
# 期望：SELECT_SCENE97_ANIM_PREPARE: PASS (2 models: star_001 20v/10tri 5ch 599f 19.9333s, 97_titan_mang 158v/208tri 6ch 85f 2.8000s; 10 animated placements; bind geometry == static)
py Saved/scratch/lxj531_verify_anim.py
# 期望：SELECT_SCENE97_ANIM_VERIFY: PASS (2 glTF: star_001 5ch/599f/19.9333s, 97_titan_mang 6ch/85f/2.8s; bind geometry == static; 10 animated placements)
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：4 个固定客户端源哈希；2 个 skinned glTF 的确定性重建（`--check` 逐字节）；`build_model` 统计（joints/bones/channels/frames/duration/verts/tris/prims/materials/frame0_max_error）；绑定姿态几何与静态导出器及 LXJ-528 落盘静态 glTF 逐顶点一致；每轨 key 数/时间范围/首尾闭合/最大位移；10 条 animated placement 与 9 条 static 对应；独立探针直接解析 buffer 复核。
- 盲区：**未导入 UE、未播放**（下一卡：Interchange SkeletalMesh + AnimSequence + SkeletalMeshActor 循环）；未与固定客户端实际播放逐帧对照（时间/四元数约定沿用 LXJ-507 已验收推导）；`star_001` 19.93 s 与 `97_titan_mang` 2.8 s 都按 ANM 原始末帧循环（首尾闭合 titan 最大 6.2°，循环处可能有轻微跳变，属数据原样）；`fire.anm`（16 mesh keys）与 `wood_lamp01.anm`（30 mesh keys/UV 动画）的 morph/UV 轨未导出；骨骼名沿用 GBK 解码（两侧一致）；未生成打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 573 节；验收：`SELECT_SCENE97_ANIM_PREPARE: PASS (2 models: star_001 20v/10tri 5ch 599f 19.9333s, 97_titan_mang 158v/208tri 6ch 85f 2.8000s; 10 animated placements; bind geometry == static)`、独立探针 `SELECT_SCENE97_ANIM_VERIFY: PASS`、`log_scan RESULT 0`、`preflight ready`。
- 修改：新增 `Tools/prepare_select_scene97_anim.py`、`Assets/Moxiang/ue_import/select_scene97/{star_001_anim,97_titan_mang_anim}.gltf`（74,260 B / 34,791 B）、`Assets/Map/scene97/97_anim_layout.json`（7,061 B）、独立探针；文档 §31/PLAN。
- 盲区：未导入/播放；未逐帧对照原作；titan 循环闭合最大 6.23°；star 位移 3.96–9.04 m；fire/wood_lamp morph/UV 轨未做；未打包。
- 完整证据：`Docs/NEXT-SESSION.md` 第 573 节。
