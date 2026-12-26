# 任务卡：LXJ-570（character · login 灯笼 prop `login_light00` 仍走旧受光材质/旧贴图/动画 —— 按固定数据查清并复刻）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`7fe6ae7`（LXJ-569 更正后；owner 2026-12-26：「继续」）。

## 唯一目标

把 login 场景的灯笼（和同批可见 props）从「旧道具管线」修到固定数据正确的渲染：
1. **已证事实**（不是猜）：灯笼 = `Saved/CharMakeProps/plan.json` 的 `login_light00`（1 个）：
   label `MX_LZ_103_PROP_LOGIN_LIGHT00_15`，mesh `/Game/Moxiang/SM_LZ_103_PROP_LOGIN_LIGHT00`
   （3424v/1752tri/28 primitives），location (18970.3008, −4332.2598, 750.0) yaw 180 scale 1；
   MIC `M_LZ_103_PROP_103_DACO00` → parent **`M_Moxiang_Building_Masked`**（旧受光母材质，只有 BaseTex），
   BaseTex `/Game/Replica/Textures/Map/103_daco00__tif`，mesh `has_vertex_colors=False`；
   `mod_inspect` `extracted/Map/login_light00.mod`：28 材料块全 103_daco00.TIF、colour=0xFFFFFF、第一块 168v/172tri/2 groups、
   bones 24、`mesh_flag 0x0`；anim plan：animated_joints 20、channels 20、duration 3.966667s、fps30、frames120、
   rigid_pieces 18、skinned_pieces 0、joints 25、primitives 28、triangles 1752。
   → LXJ-568/569 的 arch VCL 改动没碰过这个 prop；上一轮「灯笼已修」是错的（已在 NEXT-SESSION §611 更正）。
2. 接下来按固定数据查清 **正确的渲染用法**：`.mod` 材质（D3DMATERIAL diffuse/ambient/emissive、SELF_ILLUMIN/material flag）、
   是否有 `RENDER_TYPE_SELF_ILLUMIN 0x80`、是否应按 97 LXJ-537/538 的 VL 路径（no lights → ambient 0x202020）或
   `SELF_ILLUMIN → Emissive=Diffuse`；动画（ANM 20 关节/120 帧）朝向是否正确（「灯笼倒了」可能来自动画/轴）；
   贴图 `/Game/Replica/Textures/Map/103_daco00__tif` 与固定 `103_daco00.tif`/工程 PNG 是否同图同向（可能需改回 T_ 103 贴图）。
3. 研究结论写进文档后再改 → 改完重建三图 / 检查 / PIE 截图 / 测试 / 门禁。

## 2026-12-26 20:20 新证据（LXJ-571 文字修好后续查；替换上面的猜测方向）

- 根因在 **`Tools/prepare_103_prop_anim.py` 的 rigid piece 变换**：`login_light00` 的 18 个 rigid piece
  原顶点**已在模型空间**（raw 质心 ≈ `anim.parse_mod` 的 `node_matrix` 世界平移，`dmax` ≤ 34cm；
  即挂在各自 Bone 下方），但 `export_mod_gltf.needs_chunk_transform()` 只看 `|center|<1000` 且
  `node_tm` 平移≈center（这里 node_tm 平移只有 ~3,41,0 → 误判）→ 又乘一次 mesh-local NODE_TM
  → 灯笼被甩到顶中/右下簇（`p14 center(3.27,8.91,2.32)` → 屏幕 527,65 等）。骨骼位置是对的
  （Bone13 379,190 / Bone01 900,189 / Bone21 488,354 / Bone25 839,503 左/右柱+顶角）。
- 判据：rawC vs node_matrix 世界平移 dmax：light00 全部 ≤34；tree 的 needTM=True 者 ≥54；horse add 71
  → 阈值 50cm 只命中 light00。修复：这样的 rigid piece 不再 `transform_points(node_tm)`；
  重生成 `Saved/CharMakePropAnim/gltf/login_light00.gltf` → 重导 SK_LZ_103_PROP_LOGIN_LIGHT00 + Anim
  → 重建三图 → 截图核对 灯笼回到左/右柱 + 两个顶角（参考 01：左柱 4、右柱 4、顶角各 1）。

## 允许修改

- `Tools/build_creation_scene.py`（prop 材质/贴图/动画绑定部分，新建 prop 专用材质而非改共享母材质）；
  prop 导出/导入工具（若证实用法错）。`Tools/prepare_103_prop_anim.py`（UV/几何变换部分，本轮）。
- `Docs/CREATION-SCENE-RESEARCH.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、lessons。
- `Saved/scratch/lxj570_*`、截图 `Saved/Screenshots/LXJ570_*`。

## 禁止

- 不改 arch 的 `SM_LZ_103C_*` / `M_LZ_103C_ARCH_Baked` / `RAW_UV_SLUGS` 结论（LXJ-568/569 已提交）；
  不删旧 `SM_LZ_103_*`/旧材质；不凭猜直接换材质/灯；不静默改阈值。
- 不擅自动角色（SK_CreationBase）与 Preview；不动 UI/机位。

## 执行步骤

1. preflight ready → 写卡 + current.json in_progress + commit 认领。
2. 只读取证：
   - 研究区 97/538 的 VL 渲染公式 & `.mod` material field layout（diffuse/ambient/emissive/flags）；
   - 找 login_light00.mod 的 flags/SELF_ILLUMIN 证据（`export_mod_anim_gltf.py` 的 material 解析字段）；
   - 比对 `/Game/Replica/Textures/Map/103_daco00__tif` 与固定 TIF/PNG 是否同图；检查 SM 的 UV/朝向/mesh 是否与固定 mod 一致；
   - 查动画：当前 SkeletalMesh/Anim 的朝向与帧 0 位姿是否符合固定 anm（例如灯笼应竖直、流苏在下）。
3. 依据证据改（一次只改一类：先材质，后动画/贴图）；重建三图、读回、PIE 截 `LXJ570_*.png`、比对原作 01。
4. 回归三 check / RunTests / log_scan / preflight；文档 + handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py                                      # PREFLIGHT: ready
py Tools/mod_inspect.py 'C:\Users\tk\Desktop\moxiang-study\extracted\Map\login_light00.mod'  # RESULT: OK（28 materials 等）
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py   # LOGIN_SCENE: PASS failures=0
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py
powershell -ExecutionPolicy Bypass -File Tools/RunTests.ps1  # completed=23 failed=0
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh    # RESULT: 0
```

## 覆盖范围与盲区

- 覆盖：待填。盲区：主客户端 exe 不在固定包（Themida），VL/CHR 运行期灯光是否由客户端代码额外设置无法直接证明；只能用固定 .mod 材质字段 + 97 已被接受的 VL 机制。
- 另：`/Game/Replica` 贴图来源需查内存/管线证据，不能假定与我们 textures_png 相同。

## 止损

一轮只改一种（材质 / 动画 / 贴图）；同一种两次无新证据就停下写报告。改坏先回滚到 7fe6ae7。

## 交接

结果 ≤5 行 + NEXT-SESSION §612；handoff spec `Saved/scratch/lxj570/handoff_spec.json`。

## 结果（≤5 行）

- 提交：`de63c7e`；验收：`PROP_ANIM: PASS`、三 scene check PASS、`log_scan RESULT: 0`、`PREFLIGHT: ready`。
- 根因：light00 的 18 个 rigid piece 已在模型空间（raw 质心≈anim node_matrix 世界平移 ≤34cm），`needs_chunk_transform` 误判再乘一次 mesh-local NODE_TM → 灯笼成顶中/右下簇。改 `<50cm` 跳过 NODE_TM（只命中 light00）；重生成 gltf→重导 SK+Anim→三图重建；灯笼回左右柱+顶角，「酒店」不再被挡、动效仍在。
- 偏差：材质/贴图未改（旧受光管线，未证 100%）；static 导出 heuristic 未改（场景不用）；未跑 RunTests（无 C++）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 613 节 / `Saved/Screenshots/LXJ570_*` / `Saved/scratch/lxj571_*`。
