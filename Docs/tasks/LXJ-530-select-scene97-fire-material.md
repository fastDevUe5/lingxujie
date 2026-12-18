# 任务卡：LXJ-530（character · 97 fire 卡材质细化：4×2@30fps SubUV + 原 UV 子区重映射 + 底边淡出 + emissive 1.6）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`597e31c`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

把选角场景 97 的 fire 卡（`fire.chr` ×8 对象，1 面 4v/2tri）从 LXJ-529 的极简静态 additive（`M_LZ_97_OBJ_Additive`，整张图集单格静态）升级为与项目已验收 map17 火焰（`Tools/replica_map_fx.py` 的 `M_Map17_Fire`、`Docs/MAP-FX-17.md` §4）一致的材质行为，**保留原 MOD UV 子区**（fire 的 UV 只覆盖 4×2 图集一格：实测 `fire.gltf` TEXCOORD_0 u 0.004037..0.243977、v 0.003439..0.494544，v 小=顶/v 大=底）：

- 在 `Tools/build_select_scene97.py` 新建母材质 `/Game/Moxiang/M_LZ_97_OBJ_FireCard`（**新建**资产、不修改已有被引用材质；若已存在则复用）：
  - `BLEND_ADDITIVE`、`MSM_UNLIT`、`two_sided=True`、`disable_depth_test=True`；
  - `TextureSampleParameter2D`（参数名 `BaseTex`，RGB→Emissive）+ `ScalarParameter Phase`（默认 0）；
  - UV 重映射：`TextureCoordinate` → `(uv - raw_min) / (raw_max - raw_min)`，`raw_min/raw_max` 由 builder 从 `Assets/Moxiang/ue_import/select_scene97/fire.gltf` 的 `TEXCOORD_0` 实测读取并打印（不硬编码盲抄；`raw_min≈(0.004037,0.003439)`、`raw_max≈(0.243977,0.494544)`）；
  - 4×2 图集 30 fps SubUV：`floor((Time + Phase) * 30)` 取列 `mod 4 / 4`、行 `floor(counter/4) mod 2 / 2`，`uv' * (1/4, 1/2) + (col, row)` → BaseTex 的 UVs（同 `replica_map_fx.sheet_uv`）；
  - 颜色 `tex.RGB × 1.6`；底边淡出 6%：`fade = saturate((1 - v') * (1 / 0.06))`（v'=0 顶 / v'=1 底，与 map17 卡片的“底 V=0”相反，因原 MOD UV 方向不同；等价于底边为 0、往上 6% 渐亮），`faded = gain * fade` → `MP_EMISSIVE_COLOR`。
- 新建 MIC `/Game/Moxiang/M_LZ_97_OBJ_FIRE`（父 `M_LZ_97_OBJ_FireCard`，BaseTex=`T_LZ_97_OBJ_SKULL_FLAME01`），**只给 `fire` 模型槽 `skull_flame01`** 绑定；`wood_lamp01` 的火槽（锥形火焰网格，UV 跨整张图集 0..1）继续绑 `M_LZ_97_OBJ_SKULL_FLAME01`（静态 additive，本轮不动）；`star_001`、`titan`、灯木 3 张、`M_LZ_97_OBJ_Additive` 母材质与 19 actor 变换/cast_shadow 均不变；`L_CharSelect` 仍 42 actors。
- 扩展 `Tools/select_scene97_check.py`：`M_LZ_97_OBJ_FireCard` 存在且 blend/shading/two_sided/disable_depth_test 读回正确、含 `Phase` 标量参数与 2 个 UV 常量（raw_min / span 容差）、`M_LZ_97_OBJ_FIRE` 存在且父级/BaseTex 正确；`fire` 模型槽预期 MIC 改 `M_LZ_97_OBJ_FIRE`（网格资产槽 + 组件 `get_material` 读回），其余模型预期不变；摘要行格式与 `objects=19/19 actors=42` 不变。
- 浮窗 PIE 验证：火苗外观正常（更亮、底边不硬切、无黑块）；间隔约 0.5 s 连拍两张并裁剪 fire 区域证明两帧不同（SubUV 在动）；输出 `Saved/Screenshots/LXJ530_select_scene97_fire.png`、`LXJ530_fire_a.png`、`LXJ530_fire_b.png`。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 571 节（LXJ-529）。
- `Tools/build_select_scene97.py`、`Tools/select_scene97_check.py`。
- `Tools/replica_map_fx.py` 的 `VISUAL["fire"]`、`sheet_uv`、`ensure_material`（632–770 行）与 `Docs/MAP-FX-17.md` §4（map17 已验收火焰材质参数）。
- `Assets/Moxiang/ue_import/select_scene97/fire.gltf`（UV 实测）。

## 允许修改

- `Tools/build_select_scene97.py`、`Tools/select_scene97_check.py`。
- `Content/` 生成资产（不入库）：新建 `/Game/Moxiang/M_LZ_97_OBJ_FireCard`、`/Game/Moxiang/M_LZ_97_OBJ_FIRE`，`SM_LZ_97_OBJ_FIRE` 槽重绑保存，`L_CharSelect` 重存（42 actors 不变）；**≤12 资产在运行中的编辑器内用 `bash Tools/uepy.sh Tools/build_select_scene97.py` 完成（无需关编辑器/commandlet）**。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§30）、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`（若材质说明需更新）、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lesson/WORKFLOW-CORE（有新教训时）。
- `Saved/scratch/*`、`Saved/Screenshots/LXJ530_*.png`。

## 禁止

- 不改 C++；不改 18 arch / 4 灯 / `SelectScene97Camera` / 42 actor 数量 / 19 actor 的 location/scale/yaw/cast_shadow；不改 `Assets/Map/scene97/97_objects_layout.json`、`Assets/Map/scene97/*`、glTF 或 `prepare_select_scene97*.py`（UV 常量只读 `fire.gltf`）。
- 不修改已有被引用材质（`M_LZ_97_OBJ_Additive`、`M_Moxiang_Building*`、`M_Map17_Fire` 等一律不改；只新建 `M_LZ_97_OBJ_FireCard` 与 `M_LZ_97_OBJ_FIRE`）。
- 不改 `wood_lamp01` 的槽绑定/材质；不导出/播放 `.anm`、不做 star_001/97_titan_mang 动画；不跑 `RunGame.ps1`；不改窗口尺寸位置；不提交 `Content/`；不碰研究区写操作。
- 同一问题两轮没有新证据就停；不擅自关闭编辑器（本轮无需关闭）。

## 执行步骤

1. 扩展 `Tools/build_select_scene97.py`：`M_LZ_97_OBJ_FireCard` 母材质构建（`MaterialEditingLibrary` 节点同 `replica_map_fx.sheet_uv`/`ensure_material`；`BaseTex` 参数化采样；UV 重映射常量从 `fire.gltf` 读取）、`M_LZ_97_OBJ_FIRE` MIC、`bind_object_slots` 对 `fire` 模型槽用 `M_LZ_97_OBJ_FIRE`；扩展 `Tools/select_scene97_check.py`；`py -m py_compile`。
2. `bash Tools/uepy.sh Tools/build_select_scene97.py` → `SELECT_SCENE97_BUILD: PASS (… objects=19/19 … actors=42 saved=True)`；`bash Tools/uepy.sh Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 | … arch=18/18 objects=19/19 … actors=42`；若材质图/绑定报错，先读编辑器日志再改（不反复重试）。
3. 浮窗 PIE（`StartPIE` `PlayMode_InEditorFloating` warmup 3）：Snapshot 取本次 PIE 窗口 ref（不猜旧 ref）→ `Screenshot` 存主图 `LXJ530_select_scene97_fire.png`，等待约 0.5 s 再抓第二张（同一 PIE 会话）；裁剪火苗区域对比两帧（哈希/目视）；`select_panel_check.py` PASS；`StopPIE` → `Status.ps1`（level L_CharSelect 42 actors、camera 11500,-8400,1400 yaw -120 pitch -6.2、windows none）。
4. 文档 + 教训（有返工才加）+ 门禁 → commit → `handoff.py`。

## 验收命令与期望

```bash
bash Tools/uepy.sh Tools/build_select_scene97.py
# 期望：SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=4 camera=1 mode=True actors=42 saved=True)
bash Tools/uepy.sh Tools/select_scene97_check.py
# 期望：SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19 lights=Sun,SkyLight,SkyAtmosphere,HeightFog camera=SelectScene97Camera(PLAYER0) actors=42
bash Tools/uepy.sh Tools/select_panel_check.py   # 浮窗 PIE L_CharSelect
# 期望：SELECT_PANEL: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：`M_LZ_97_OBJ_FireCard` 属性/参数/UV 常量读回；`M_LZ_97_OBJ_FIRE` 父级与 BaseTex；fire 网格槽/组件材质读回为 `M_LZ_97_OBJ_FIRE`；其它对象/arch/灯/相机/42 actors 回归检查；浮窗 PIE 主图 + 两张间隔截图证明火焰帧在变（裁剪区域哈希不同）；`select_panel_check` + 门禁。
- 盲区：4×2@30fps / emissive 1.6 / 底边 6% / `disable_depth_test` 沿用 map17 已验收视觉值，**不是解码 `fire.anm`**（LXJ-528 实测 fire ANM 0 tracks）；所有 fire actor 共享同一 MIC（`Phase=0` 同步跳动，未做逐 actor 相位）；`wood_lamp01` 火槽仍静态全 UV additive；`star_001`/`97_titan_mang` 仍静态无 `.anm`；两帧截图只证明在动，不逐格校验 8 格顺序；`M_LZ_97_OBJ_Additive` 仍被 star/灯火 MIC 使用（未改）；灯光/机位仍 LXJ-527 推断；无原作截图对照；未打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 572 节；验收：`SELECT_SCENE97_BUILD: PASS (… objects=19/19 obj_textures=6/6 obj_materials=6/6 … actors=42 saved=True)`、`SELECT_SCENE97: PASS failures=0 | … arch=18/18 objects=19/19 … actors=42`、`SELECT_PANEL: PASS failures=0`、`log_scan RESULT 0`、`preflight ready`。
- 修改：`Tools/build_select_scene97.py`（`M_LZ_97_OBJ_FireCard` 母材质 + `M_LZ_97_OBJ_FIRE` 仅绑 fire 模型槽）、`Tools/select_scene97_check.py`（属性/Phase/UV 常量独立校验 + fire 槽预期）；文档。
- 盲区：SubUV/emissive/淡出沿用 map17 视觉值非解码 fire.anm；8 个 fire 共享 MIC 同步跳动（Phase=0）；wood_lamp01 火槽静态；star/titan 无动画；无原作截图对照；未打包。
- 完整证据：`Docs/NEXT-SESSION.md` 第 572 节；截图 `Saved/Screenshots/LXJ530_select_scene97_fire.png`、`LXJ530_fire_a.png`/`LXJ530_fire_b.png`。
