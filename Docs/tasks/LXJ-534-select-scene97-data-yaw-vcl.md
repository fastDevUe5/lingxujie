# 任务卡：LXJ-534（character · 97 选角场景数据修正：`rotation_4` 非零角 yaw 约定 + `97.stm`/`97.vcl` 18 组带顶点色 glTF）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`005f443`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

修正 `L_CharSelect`（97 选角场景）数据侧两处实测缺陷，产出 UE 侧下一卡（LXJ-535）直接可用的数据：

1. **`rotation_4` 非零角 yaw 约定**（固定 Executive `0x6500fb80`/`0x6500f630`：标准 Rodrigues R 写为行、变换 `S*R*T` 行向量；配 MOD X 镜像 glTF + UE glTF `(x,z,y)` 导入 → actor yaw 应为 `(180 − degrees(angle)) % 360`，而非旧 `+180`）：
   - 改 `Tools/prepare_select_scene97_objects.py` 的 yaw 公式与 docstring/note（附录推导与几何证据）；重新生成 `Assets/Map/scene97/97_objects_layout.json`（`--check` PASS）；`prepare_select_scene97_anim.py` 重新生成 `Assets/Map/scene97/97_anim_layout.json`（static layout sha 更新；`--check` PASS；2 个 `*_anim.gltf` 字节不变）。
   - 受影响 2 行：line 13 `97_titan_mang` yaw `235.5769 → 124.4231`（披风在静态 Titan 背后：重心前向 −210.1 cm、贴面中位 59.4 cm；旧值 +376.3 cm / 107.5 cm 在身前）；line 30 `star_001` yaw `69.9922 → 290.0078`（θ=−1.92 rad）；其余 17 行 θ=0 仍 180。
   - 新增独立探针 `Saved/scratch/lxj534_verify_yaw.py`（不导入生成器）：解析 `97_bg.mod`（Titan 静态体 + face03/head03 朝向）与 `97_titan_mang.mod`（原始顶点）按固定客户端行向量 `S*R*T` 公式与 `97.map` 原始行计算放置，验证 `97_objects_layout.json` 的 proposed 与公式一致、披风在 Titan 背后。
2. **`97.vcl` 烘焙顶点光 + 97.stm 直接导出 18 组带 `COLOR_0` 的 glTF**（新脚本 `Tools/prepare_select_scene97_arch.py`，纯 stdlib，冻结 `97.stm`/`97.vcl` 哈希）：
   - 证据：`97.vcl` 42444 B = 10611×4 与 `97.stm` 32 object 顶点数逐对象相等（0 哨兵 4 个未引用；导出 10607v/11059tri 与原 18 组计数逐组相等）；alpha 全 255；`0xAARRGGBB` 语义由“距 fire/star 位置越近越亮/越暖（fire≤300 cm 均 RGB 230,130,122；2–5 m 均 85,90,87）”实测支持（通道/组合公式推断，见盲区）。
   - 输出 `Assets/Moxiang/ue_import/select_scene97_arch/<slug>.gltf` ×18（glTF = `(clientX, clientY, −clientZ)*0.01`，UE 无旋转导入即 `(clientX, −clientZ, clientY)`；POSITION/NORMAL/TEXCOORD_0=`(u, 1−v)`/COLOR_0=`(R/255,G/255,B/255,1)`（VCL 原始字节；按线性光强解释）；三角形反转为 glTF CCW；逐组单 primitive；不写材质纹理引用，材质名=texture）。
   - 输出 `Assets/Map/scene97/97_arch_colors.json`：源哈希、18 组 `{slug, texture, gltf, gltf_sha256, gltf_bytes, objects(ST件名), vertices, triangles, vcl_records, color_min/max}`、总计。`--check` 逐字节复算并校验组计数与 `97_arch.json` 一致。
   - 自检：哈希、VCL 长度/alpha、无哨兵/非有限 UV 引用、法线单位化、`cross(b−a,c−a)·normal` 翻转后一致（记录异常面数 ≤13/11059）、每三角形索引有效。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 568/570 节（LXJ-526/528）。
- `Tools/prepare_select_scene97_objects.py`、`Tools/prepare_select_scene97_anim.py`、`Assets/Map/scene97/97_objects_layout.json`、`Assets/Moxiang/ue_import/97_arch.json`。
- 固定客户端只读源：`C:/Users/tk/Desktop/moxiang-study/extracted/Map/{97.stm,97.vcl,97.map,97_bg.mod,97_titan_mang.mod}`；研究区结论 `Docs/REPLICATION-PACKAGE.md` 第 98–99 行 / `Reports/ghidra-scene-semantics.json`（`0x6500fb80` 旋转矩阵源码）。

## 允许修改

- `Tools/prepare_select_scene97_objects.py`、`Assets/Map/scene97/97_objects_layout.json`（仅 yaw 值/note 变化）。
- `Assets/Map/scene97/97_anim_layout.json`（仅 `static_layout.sha256` 变化；2 个 `*_anim.gltf` 不变）。
- 新增 `Tools/prepare_select_scene97_arch.py`、`Assets/Moxiang/ue_import/select_scene97_arch/*.gltf`（18 个文本文件）、`Assets/Map/scene97/97_arch_colors.json`。
- 新增 `Saved/scratch/lxj534_verify_yaw.py` 等 scratch 探针。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（新节）、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`/`WORKFLOW-CORE`（有新教训时）、`Docs/SCENE-ARCHITECTURE.md`（如涉及）。

## 禁止

- 不改 UE 编辑器状态/Content/关卡/资产（本卡纯数据侧，不开 commandlet、不关编辑器、不操作 MCP 截图）；不改 `Tools/build_select_scene97.py`/`select_scene97_check.py`。
- **范围调整（LXJ-534 实测）**：`prepare_select_scene97_anim.py` 在 LXJ-532 加的 `transpose_inverse_bind_matrices` 与 LXJ-533 已修正的共享 `prepare_103_prop_anim.build_model` 叠加成双重转置（本次重跑 `skin bind is not identity 71.48` 被自检拦下）——允许删掉该转置函数/调用，直接用共享导出的标准列主序 IBM 并保留 `skin_bind_max_error<=1e-3` 自检与 `inverse_bind_matrices` 注记；2 个 `*_anim.gltf` 几何/通道不变（`97_titan_mang_anim.gltf` 仅 38 个 IBM float 差 ≤6e-8 = 节点 TRS 层级求逆的精度差，star_001 字节不变）。
- 不改 `97_arch.json`/旧 `97_arch_*.obj`/18 张 PNG；不改 `prepare_103_props.py`/`export_mod_gltf.py` 等共享导出器与 map17/103 的摆放逻辑/计划（旧 `+180` 对非零角的偏差记入文档与下一卡候选，本卡不扩散）。
- 不碰研究区写操作；不提交 `Content/`；不改手工资产/窗口。

## 执行步骤

1. 改 `prepare_select_scene97_objects.py` yaw 公式 + 注释；跑 `py Tools/prepare_select_scene97_objects.py` 与 `--check`；跑 `py Tools/prepare_select_scene97_anim.py` 与 `--check`；写并跑 `Saved/scratch/lxj534_verify_yaw.py`。
2. 写 `Tools/prepare_select_scene97_arch.py`；跑生成与 `--check`；跑独立的数据探针（VCL 长度/逐组计数/位置匹配旧 OBJ 抽样/颜色统计）。
3. 复跑 LXJ-526 数据检查：`py Tools/prepare_select_scene97.py --check`（应仍 PASS）；`py Tools/audit_data.py`、`bash Tools/log_scan.sh`、`py Tools/preflight.py`。
4. 文档（研究区 §34 + 任务卡结果）+ 教训（若适用）→ commit；本卡 `done`，随后 `handoff.py` 指向 LXJ-535。

## 验收命令与期望

```bash
py Tools/prepare_select_scene97_objects.py --check
# 期望：SELECT_SCENE97_OBJECTS_PREPARE: PASS (4 models: ...; 19 placements; 6 textures present)
py Tools/prepare_select_scene97_anim.py --check
# 期望：SELECT_SCENE97_ANIM_PREPARE: PASS (2 models: star_001 20v/10tri 5ch 599f 19.9333s, 97_titan_mang 158v/208tri 6ch 85f 2.8000s; 10 animated placements; bind geometry == static)
py Saved/scratch/lxj534_verify_yaw.py
# 期望：SELECT_SCENE97_YAW_VERIFY: PASS (titan_mang yaw=124.4231 forward_cm=-210.1 median_cm=61.3; star_L30 yaw=290.0078; zero_angle_rows=17 yaw=180)
py Tools/prepare_select_scene97_arch.py --check
# 期望：SELECT_SCENE97_ARCH_COLORS_PREPARE: PASS (18 groups 10607v 11059tri; vcl 10611 records; gltfs 18; matches 97_arch.json)
py Tools/prepare_select_scene97.py --check
# 期望：SELECT_SCENE97_PREPARE: PASS (97.map 19 objects, 97.stm 18 materials, 97_bg.mod 32 meshes 10611v 11059tri, 18 arch groups 10607v 11059tri, no height_field)
py Tools/audit_data.py
# 期望：... skill doc matches FIXED_PAYLOAD_17
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`rotation_4` 行向量 `S*R*T` 公式推导 + 布局重生成 + 独立探针几何验证；`97.stm` 全量解析到 EOF（440506 B，trailer 00000000，32 对象/10611v/11059tri/18 材质），`97.vcl` 逐对象对齐与颜色统计；18 个带 `COLOR_0` glTF 落盘与 `--check` 逐字节复算；与 `97_arch.json` 计数/旧 OBJ 抽样位置/UV 一致性；门禁。
- 盲区：**VCL 组合公式未从固定客户端渲染器代码证明**（`0xAARRGGBB` 通道序由 fire 暖色空间相关实测支持；“线性光强 × 贴图 × Gain”是 UE 侧拟合假设，LXJ-535 渲染后目视复核/记推断）；`star_L30` 仅按同一公式改 yaw（星点对称，无法从几何验证方向）；旧 `+180` 约定在 map17/103 非零角行的潜在偏差未在本卡修（仅 2 行草/其它，另卡）；不改 97 场景相机/灯光；未跑 UE。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/lxj534/handoff_spec.json`。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 576 节；验收：`SELECT_SCENE97_YAW_VERIFY: PASS (titan_mang yaw=124.4231 forward_cm=-210.1 median_cm=59.4; star_L30 yaw=290.0078; zero_angle_rows=17 yaw=180)`、`SELECT_SCENE97_ARCH_COLORS_PREPARE: PASS (18 groups 10607v 11059tri; vcl 10611 records; gltfs 18; matches 97_arch.json)`、`SELECT_SCENE97_ARCH_COLORS_VERIFY: PASS (18 gltfs 10607v 11059tri; colors==97.vcl 10607/10607; pos+uv==old OBJ 10607/10607; winding anomalies 13)`。
- 修改：`Tools/prepare_select_scene97_objects.py`（yaw=(180−deg(angle))%360）、`Tools/prepare_select_scene97_anim.py`（撤销 LXJ-532 转置，接 LXJ-533 共享列主序 IBM）、重生成 `97_objects_layout.json`/`97_anim_layout.json`（`97_titan_mang_anim.gltf` 38 个 IBM float 差 ≤6e-8；star 字节不变）；新增 `Tools/prepare_select_scene97_arch.py` + 18 个 `select_scene97_arch/*.gltf`（788,801 B）+ `97_arch_colors.json`（16,875 B）；独立探针 `lxj534_verify_yaw.py`/`lxj534_verify_arch_colors.py`。
- 关键发现：UE 5.8 OBJ 导入静默丢三角形（旧 `SM_LZ_97_ARCH_*` 如 l181 2523/3051、wall_1 888/1052；fresh import 同样 993/1190）；`97.vcl`=烘焙顶点光（距 fire≤300 cm 均 230,130,122）；行向量 S*R*T 证明旧 +180 对非零角 yaw 反了（披风由身前 +376 cm 改回背后 −210 cm）。
- 偏差与风险：VCL 组合公式/Gain 为推断（LXJ-535 目视复核）；`star_L30` 仅同公式改 yaw；map17/103 非零角行未动；未跑 UE（下一卡 LXJ-535 重建 `L_CharSelect`）。
