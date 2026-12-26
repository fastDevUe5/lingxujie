# 任务卡：LXJ-568（character · 根因：103 arch 丢了 VCL 顶点烘焙光，却用自造日光 → 接回 103.vcl 的 baked 材质）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`bbc7e26`（LXJ-567 后；owner：「肯定没有找到根因，请仔细研究好原作，弄明白底层原因，再进行复刻」）。
> **本卡是合同**：结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

按固定 CN2025 数据修 **103 三个前端场景（L_CharMake/L_CharSelect/L_Login）的 arch 光照根因**：
1. `103.stm` 47,355 顶点与 `103.vcl` 47,355 条顶点色逐条对齐（均值 ~208；wall01 均值 154,135,107；wall02 167,149,122；light00 191,177,155）；
   固定 103.map **GX_LIGHT = 0**（无实时灯数据）。
2. 工程现有 103 arch 的 20 个 OBJ（47,339 v / 28,803 tri）是纯几何，UE 里 `has_vertex_colors=False`，母材质
   `M_Moxiang_Building` 只有 `BaseTex → BaseColor`+Constant，**103.vcl 完全没有进 UE**；我们反而按自选配方加了
   Sun/SkyLight/SkyAtmosphere/HeightFog 4 灯。
3. 修复：从 `103.stm`+`103.vcl` 生成 20 组带 `COLOR_0` 的 glTF（同 LXJ-535/537 的 97 管线，三角反向、米制、UV 1−v、
   颜色 R/255,G/255,B/255）；用官方 Interchange glTF 导入为 **新** `SM_LZ_103C_<SLUG>`；
   建 103 专用未受光母材质 `M_LZ_103C_ARCH_Baked`（Unlit two-sided，Emissive = `pow(saturate(pow(BaseTex,1/2.2)*VertexColor.RGB*Gain),2.2)`，Gain 1.0）
   与每 slug 的 MIC `M_LZ_103C_<SLUG>`，20 组 actor 用新 mesh+MIC；三个场景由各自 builder 重建并读回。
4. 检查器按新事实更新（arch mesh/MIC/颜色存在、场景自有灯数不再作为要求需明确处置）。**灯光是否移除/保留**按固定数据与
   owner 先例决定并记录证据：103.map 0 GX_LIGHT；VL 动态对象（角色/道具）的 ambient 语义仍属未证明，本卡先把 arch 改对，
   不擅自重做角色/道具材质；若保留 daylight 只为角色/道具当且仅当在结果中说明。

## 先读

- `Docs/workflow/current.json`、NEXT-SESSION §609、`Docs/CREATION-SCENE-RESEARCH.md` §37（97 的 VCL baked 管线）、§9/§40/§57。
- `Saved/scratch/lxj568_vcl_probe.py`/`_out`（records 47355 = STM 顶点 47355；OBJ 47339）、`lxj568_vcl_stats.py`（每材质均值）、
  `lxj568_check_vcl_assets.py`（6 mesh `has_vertex_colors=False`；master 只有 2 节点）、`103.map`（GX_LIGHT 0）。
- `Tools/prepare_select_scene97_arch.py`（parse_stm/parse_vcl/colored glTF 写法）、`Tools/build_creation_scene.py`
  （`build_arch`/`mesh_for`/`material_for`/`build_daylight`/`set_camera`）、`Tools/charmake_scene_check.py`/`select_scene_check.py`/`login_scene_check.py`。
- 97 的材质配方（git 历史 `lxj540` 前 `Tools/build_select_scene97.py` 的 `configure_gamma_baked_material`）。

## 允许修改

- 新增 `Tools/prepare_creation_scene103_arch.py`；产出 `Assets/Moxiang/ue_import/creation_scene103_arch/*.gltf` +
  `Assets/Map/scene103/103_arch_colors.json`（文本，入库）。
- `Tools/build_creation_scene.py`（103 arch 改新 mesh/MIC/master；保留/移除 daylight 按证据并注释）；三个场景只由 builder 重建
  → `.umap` 不入库（Content ignored）。
- 三个 scene check（`charmake_scene_check.py`/`select_scene_check.py`/`login_scene_check.py`）仅做与新事实同步的断言。
- 文档（CREATION-SCENE-RESEARCH 新节、SCENE-ARCHITECTURE、本卡、NEXT-SESSION、current.json、lessons 如需）。
- `Saved/scratch/lxj568_*`、`Saved/Screenshots/LXJ568_*`。

## 禁止

- 不改角色/道具材质/骨架/外观、不改 UI/机位数值（LXJ-567 的机位动过但不回滚，除非证据要求）；
  不改其它地图（LingXuJie/17 等）、不删旧 `SM_LZ_103_*` 资产（保留，改引用新 `SM_LZ_103C_*`）。
- 不改 103.vcl/103.stm 源；不改阈值掩盖失败；不关重启编辑器（改 assets/builder 可在编辑器内 uepy；若必须 UBT 走合法链）。
- 不宣称 `GX_LIGHT 0` 之外的原作 VL 光照语义已证明；只按固定数据 + 97 先例做 arch 的已知路径。

## 执行步骤

1. preflight ready；研究证据落盘（见「先读」）。
2. 写 `Tools/prepare_creation_scene103_arch.py`（拷 97 脚本改 103 常量/哈希/20 组/47355 记录/47339v/28803tri）；`py ...`
   生成 20 gltf + manifest，`--check` 复核 == 旧 103_arch 的 20 组 vertex/triangle 总数。
3. 改 `Tools/build_creation_scene.py`：新 `SM_LZ_103C_<SLUG>` 用 Interchange glTF 导入（`make_gltf_override` 同 97）；
   新 `M_LZ_103C_ARCH_Baked`（同 `configure_gamma_baked_material` 的 Gamma-space Unlit 图，带 VertexColor）+ 20 个 MIC；
   actor label 不变 `MX_LZ_103_<SLUG>`；旧 `M_LZ_103_<SLUG>` 保留不动。
4. 在编辑器内逐场景重建：`build_creation_scene.py`（L_CharMake）→ `build_select_scene.py`（L_CharSelect）→ `build_login_scene.py`
   （L_Login）。每次读 `scene_check`（期望 PASS；char/select 的 grounded `preview` 还需新 SPOT 3423,-2273；login camera 不动）。
5. PIE 三张图各截图：L_CharMake（新机位）/ L_CharSelect / L_Login 服务器列表，与 owner 07/05/01 对照；记录 lights 实际数与
   `has_vertex_colors`/material 读回。
6. 回归：`select_scene_check`/`charmake_scene_check`/`login_scene_check`、`RunTests`、`log_scan`、`preflight` 及收尾门禁 →
   恢复 L_CharSelect 视角 + `select_scene_check` PASS → 文档 → `git commit` → `handoff.py`。

## 验收命令与期望

```bash
py Tools/preflight.py
# PREFLIGHT: ready
py Tools/prepare_creation_scene103_arch.py --check
# CREATION_SCENE103_ARCH_COLORS_PREPARE: PASS (20 groups 47339v 28803tri; vcl 47355 records; gltfs 20)
bash Tools/uepy.sh Tools/charmake_scene_check.py   # CHARMAKE_SCENE: PASS failures=0
bash Tools/uepy.sh Tools/select_scene_check.py     # SELECT_SCENE: PASS failures=0 actors=62
bash Tools/uepy.sh Tools/login_scene_check.py      # LOGIN_SCENE: PASS failures=0 actors=62
bash Tools/log_scan.sh                             # RESULT: 0 problem(s) worth reading
py Tools/preflight.py                                # PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：103.stm/103.vcl 一一对应；20 组 glTF 带 COLOR_0；新 mesh has_vertex_colors=True；baked 母材质图（Power≥2/Saturate/VertexColor）；
  三个场景 arch 的顶点色/材质读回；重新 PIE 截图观感；旧场景 check 与 tests 回归。
- 盲区：103 固定数据无 GX_LIGHT → 原作的 VL 动态对象（角色/36 道具）实际光照（global ambient 0x202020? 代码设置?）没有固定证据，
  本卡不宣称解决；若保留 daylight 仅供角色/道具，原作的背景仍可能在道具亮度上有差异；无逐像素原图对照。
  97 的 gamma 图是已接受的先例（D3D8 D3DTOP_MODULATE 机制副本），不是对 103 逐像素证明。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不改阈值/删断言掩盖。
若新 mesh+材质读回 PASS 但截图更差 → 保留旧 `SM_LZ_103_*`/`M_LZ_103_*` 以便回退并如实记录。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节；`py Tools/handoff.py --spec Saved/scratch/lxj568/handoff_spec.json`。
- 收尾还要：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、
  `py Tools/harvest_skill.py --check`、`py Tools/retro.py check`。

## 结果（≤5 行）

- 根因：`103.map` `GX_LIGHT 0`；`103.vcl` 47,355 条与 `103.stm` 47,355 顶点逐条对齐（均值 208,198,183；wall01 154,135,107 / wall02 167,149,122 / light00 191,177,155）→ 原作无实时灯、靠 VCL 烘焙。旧 20 组 OBJ 来自 `stm_exact` 纯几何：6 代表 mesh `has_vertex_colors=False`，`M_Moxiang_Building` 只有 BaseTex+Constant 2 节点，反而用自造 Sun/Sky/Atmosphere/Fog 4 件 → 两个背景不像的底层。
- 修复：新 `Tools/prepare_creation_scene103_arch.py` → 20 组带 `COLOR_0` glTF（47,339v/28,803tri；丢 16 哨兵；2 零法线用同位置合法法线；8 winding 异常原样）+ `Assets/Map/scene103/103_arch_colors.json`；builder 用 Interchange 导 `SM_LZ_103C_<SLUG>` 20 个、新建 `M_LZ_103C_ARCH_Baked`（Unlit two-sided，`BaseTex^(1/2.2) × VertexColor.RGB × Gain → saturate → ^2.2`，9 节点）+ 20 MIC；actor label 不变，旧 `SM_LZ_103_*`/`M_LZ_103_*` 保留。
- 验证：`--check` PASS；pilot 2 组 `has_vertex_colors=True`；commandlet `CHARMAKE_SCENE_BUILD: PASS`；三图重摆 PASS；三 scene check 加「`SM_LZ_103C_*` + `M_LZ_103C_ARCH_Baked` + 非白组 has_vertex_colors」断言后仍 PASS；`LXJ568_COLORED_ARCH: PASS colored=12 whitedropped=8 parents=20/20`；PIE 截图 `LXJ568_charmake_baked.png` / `LXJ568_login_baked.png` / `LXJ568_select_baked.png`；`RunTests` 23/23、log_scan 0、preflight ready。
- 偏差/盲区：daylight 4 件暂留（arch 已 Unlit 不受它影响；角色/36 道具只能由它照亮，VL 的 ambient 语义无固定证据，不宣称解决）；8 组 VCL 全白被 UE importer 优化掉 `has_vertex_colors=False`（乘白无异）；未逐像素对照、未打 Shipping。证据：`Docs/NEXT-SESSION.md` §610。
