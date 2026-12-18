# 任务卡：LXJ-538（character · 按固定 CN 渲染器反汇编复核 VL/VLS/BillBoard 渲染路径，修正 97 对象 EFFECT 自发光因子与 fire/star billboard 材质）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`1ddd3d5`（LXJ-537 完成）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

延续 LXJ-537，用**固定 CN `SS3DRendererForMuk.dll`（sha `75d65e76…`）反汇编**核实 97 场景三类网格的真实渲染状态，并据此改正 LXJ-537 的近似：

1. **固定 CN 渲染器静态事实**（Ghidra 项目 `Saved/scratch/ghidra_renderer2/Renderer2`，脚本 `Saved/scratch/ghidra/*`；证据写入 `Saved/scratch/lxj538_*.txt/utf8`，不得写研究区）：
   - 网格对象工厂 `0x6400ecf0`：shadeType `flags&0xF==3` → alloc 0x94/ctor `0x64001ba0`（CLM/lightmap）；`flags&0xF0==0x30` → alloc 0x68/ctor `0x6400a0e0`（CBillBoardObject，vtable `0x6403f80c`）；rigid `0x100` → alloc 0xb8/ctor `0x64004f80`（CVLSMeshObject，vtable `0x6403f628`）；否则 alloc 0x5c/ctor `0x64003cf0`（CVLMeshObject，vtable `0x6403f5fc`）。三张 vtable 的 slot6（+0x18）= Render：`0x64004450`（VL）、`0x64005300`（VLS）、`0x6400a2a0`（BillBoard）。
   - **VL Render `0x64004450`**：`D3DRS_LIGHTING TRUE`（`0x6400480c` push 1/push 0x89）；按面组拷贝 17 dword `D3DMATERIAL8`（MOD 材质 +0x24）；若无 `SELF_ILLUMIN` 材质属性(property bit 0x2)：**渲染标志 `RENDER_TYPE_SELF_ILLUMIN`(0x80) 置位时 Emissive=Diffuse**（`0x640048eb-0x6400494d`），否则 Emissive=renderer+0x400（ctor `FUN_6400fe00` 清零 param[0x100..0x102]=0）；`SetMaterial`（dev vtable +0xa8）、`BeginAlphaMeshObject(2, dwAlpha)`、stage0/1 `COLOROP=MODULATE(4)`（`0x640049fb`/`0x64004a0b`）；结束 `LIGHTING FALSE`（`0x64004c22`）。
   - **VLS Render `0x64005300`**：`ALPHABLEND FALSE`、stage0 `COLOROP=MODULATE(4)`、stage1 `COLOROP=DISABLE(1)`，`D3DRS_LIGHTING FALSE`，每材质只在 SELF_ILLUMIN 属性时 SetMaterial；证实 arch 伽马 1× 顶点色调制。
   - **BillBoard Render `0x6400a2a0`**：stage0 `COLOROP=MODULATE(4)`、stage1 `COLOROP=DISABLE(1)`；**从不开启 LIGHTING**（init `0x6400d3ad` SetRenderState(0x89,0)，VLS/VL 结束还原 false）；VB 由 `FUN_6400a5b0` 经 `FUN_640067b0(stride 0x14, usage 8, FVF 0x102 [XYZ|TEX1，无 diffuse], pool 1)` 创建 → `D3DTA_DIFFUSE` 白 → 输出=原始贴图 RGB×alpha；additive 材质 flag `0x104` → `BeginAlphaMeshObject(1)` 的 `SRCALPHA/ONE`；无 UV 动画/SubUV、无 emissive 倍率、无底边淡出；meshFlag<0 时 `ZWRITEENABLE FALSE`（star/wood pf00 flag `0x9e000030`/`0xbc000030`，fire flag `0x30` 否）。
2. **EFFECT(0x2) 自发光改正**：固定 `97.map` 19 行 flags 实测 14 行带 `0x2`（titan 1000002、west 4 fire 1000002、star×8 1000006、wood 1000002；east 4 fire flags=0、star L30 flags=0）；客户端 `GXObject.cpp:112-115,214-225` `GXOBJECT_CREATE_TYPE_EFFECT → EnableAsEffect() → EnableSelfIllumin()`（设 `RENDER_TYPE_SELF_ILLUMIN` 0x80，`GXObject.cpp:107` 默认注释可见）。→ VL 网格 Emissive=Diffuse：
   - `titana_v3_c`：两条材质 diffuse 0x171717(23)、ambient 0x7a/0x0a；每通道 `23/255 + (ambient/255)*(32/255)`：mat0 `0.150242`（142 面）、mat1 `0.095117`（66 面）；面加权 `(142*0.150242+66*0.095117)/208 = 0.132746` → **Factor 0.1327**（替换 LXJ-537 的 0.0425）。
   - `dg_lamp04`/`lamp_wood`/`lamp_wood2`：diffuse=ambient=0xffffff → `1 + 32/255 = 1.1255` clamp 1.0 → **Factor 1.0**（替换 0.1255）。
   - `titana_v3_c` 仍为单 UE MIC 面加权近似（记盲区）。
3. **billboard 材质按固定路径修正**：
   - `M_LZ_97_OBJ_Additive` 母材质改为伽马空间 α 调制图：`Emissive(linear) = pow(saturate(pow(BaseTex.RGB,1/2.2) × BaseTex.A), 2.2)`，保持 BLEND_ADDITIVE / MSM_UNLIT / two_sided / depth test 开启（`disable_depth_test` 不设）；已有旧图（无 Power/Saturate）原位清空重建（`clear_material_expressions` 逐个删残留）。
   - `fire` 模型槽不再用 `M_LZ_97_OBJ_FIRE`（FireCard）：`Tools/build_select_scene97.py::build_objects` 去掉 fire override 与 FireCard 创建调用，`fire` 的 `skull_flame01` 槽直接绑 `M_LZ_97_OBJ_SKULL_FLAME01`（`M_LZ_97_OBJ_Additive` + BaseTex）；不再 4×2@30fps SubUV/底边淡出/emissive 1.6/disable_depth_test；fire.gltf 原始 UV 子区（u 0.0040..0.2440, v 0.0034..0.4945）直接静态采样。`M_LZ_97_OBJ_FireCard`/`M_LZ_97_OBJ_FIRE` 旧资产保留在 Content 但不再使用，不删除。
   - `star_001`/`wood_lamp01` `skull_flame01` 继续用 additive MIC，自动获得新 α 图（wood_lamp01 Cone01 VL 网格的 0.1255 环境因子未单独拆槽，记盲区）。
4. `Tools/select_scene97_check.py` 更新：`OBJ_BAKED_FACTORS` titan 0.1327±1e-4、lamp 3 个 1.0±1e-4；additive 母材质新增伽马α图断言（Unlit/Additive/two_sided/Power≥2 含 1/2.2 与 2.2 指数/Saturate/Multiply/BaseTex 参数/非 disable_depth_test）；移除 FireCard 母材质与 `M_LZ_97_OBJ_FIRE` 断言；`expected_slot_mic` 去掉 fire 特例（fire 槽期望 `M_LZ_97_OBJ_SKULL_FLAME01`）；其余 18 arch/19 objects/38 actors/lights=none/MIC/相机断言保留。
5. 独立探针 `py Saved/scratch/lxj537_verify_fixed_pipeline.py` 更新为完整固定管线证据（本卡继续用该文件名，避免 L117 命令悬空）：校验固定 CN DLL hash/PE32/imports `d3d8.dll`、`4DyuchiGXRenderer`、ghidra init `SetAmbientColor(0xff202020)`、工厂/三 vtable slot6 与关键机器码字节（工厂 `flags&0xF0==0x30` → 0x68/`0x6400a0e0`；VL `push 0x89 +1` 与 stage0/1 MODULATE；VLS stage0 MODULATE/stage1 DISABLE；BillBoard stage0 MODULATE/stage1 DISABLE 且 0xa2a0-0xa640 无 push 0x89；VB FVF 0x102/stride 0x14）、97.map lights=0/EFFECT 14/19、MOD 材质 ambient/diffuse 与 titan 面组，重算 titan factor 0.132746 → 0.1327、lamp clamp 1.0；打印 `SELECT_SCENE97_FIXED_PIPELINE: PASS (...)`。
6. 验证（编辑器内 pilot，改动资产 ≤12：重建 1 母材质 Additive + 更新 4 baked MIC Factor + 重绑 1 网格槽 = 6）：
   - `py Saved/scratch/lxj537_verify_fixed_pipeline.py` → expected line（见下）。
   - `bash Tools/uepy.sh Tools/build_select_scene97.py` → `SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=0 camera=1 mode=True actors=38 saved=True)`；日志 `rebuilt additive unlit master M_LZ_97_OBJ_Additive with gamma-alpha graph`、`obj titana_v3_c baked Factor -> 0.1327`、`obj dg_lamp04/lamp_wood/lamp_wood2 baked Factor -> 1.0000`、fire mesh slot 绑 `M_LZ_97_OBJ_SKULL_FLAME01`。
   - `bash Tools/uepy.sh Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19 lights=none camera=SelectScene97Camera(PLAYER0) actors=38`。
   - 视口 `CaptureViewport`（相机 C1）→ `Saved/Screenshots/LXJ538_select_scene97_view.png`；浮窗 PIE（`StartPIE` floating warmup 3）：`lxj532_pie_anim_check.py` 两次 → `SELECT_SCENE97_ANIM_PIE: PASS animated=10 … problems=0`；`select_panel_check.py` → `SELECT_PANEL: PASS failures=0`；`SlateInspector.Snapshot` 新 PIE 窗 ref → `Screenshot` → `Saved/Screenshots/LXJ538_select_scene97_pie.png`；`StopPIE` → `lxj536_restore_view.py` 恢复机位 → `Status.ps1`：level L_CharSelect 38 actors、camera `11800,-7400,900 yaw -96 pitch 0`、windows none。
   - 目视：Titan 动态披风（Factor 0.1327）恢复暗部可见但不过亮；fire 火卡为静态单帧原始贴图×α additive（无 1.6 增亮、无序列帧/底边淡出）；star/wood 火同样。
   - 门禁：`bash Tools/log_scan.sh` → `RESULT: 0`；`py Tools/preflight.py` → `PREFLIGHT: ready`；`bash Tools/audit_tooling.sh` → `RESULT: clean`；`py Tools/audit_data.py` → `matches FIXED_PAYLOAD_17`；`py Tools/harvest_skill.py --check` → `up to date`；`py Tools/retro.py check` → `RESULT: OK`。
   - 文档：`Docs/CREATION-SCENE-RESEARCH.md` §38、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`（L_CharSelect 行）、本卡、NEXT-SESSION、lessons（新增 L118，并同步 L117 检查串/补充修正说明）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 579 节（LXJ-537）。
- `Tools/build_select_scene97.py`、`Tools/select_scene97_check.py`、`Saved/scratch/lxj537_verify_fixed_pipeline.py`。
- 固定客户端只读源：`client/SS3DRendererForMuk.dll`（sha 75d65e76…）、`client/SS3DExecutiveForMuk.dll`、`extracted/Map/97.map`、4 个 `.mod`/`.chr`；审计机制副本 `Saved/scratch/original_render_audit/{VLMeshObject,VLSMeshObject,MaterialManager,CoD3DDevice,GXObject,EngineObject,executive_utf8,typedef.h}`（台服源码只解释机制，数值取固定 CN 数据）。
- Ghidra 项目 `Saved/scratch/ghidra_renderer2/Renderer2`（Ghidra 12.2 + JDK `C:\Tools\jdk25\jdk-25.0.5.1+2`），脚本 `Saved/scratch/ghidra/{DecompileFunctions,DumpRange,DumpFunctionInstructions,ListFunctions,ScanPushImmediates,ScanVtableCalls,ScanImmediates}.java`。

## 允许修改

- `Tools/build_select_scene97.py`、`Tools/select_scene97_check.py`。
- `Content/` 生成资产（不入库）：`M_LZ_97_OBJ_Additive`（原位重建图）、4 个 baked MIC（`DG_LAMP04`/`LAMP_WOOD`/`LAMP_WOOD2`/`TITANA_V3_C` 更新 Factor）、`SM_LZ_97_OBJ_FIRE` 槽重绑、`Content/Maps/L_CharSelect.umap`（38 actors 重摆保存）。
- `Saved/scratch/lxj537_verify_fixed_pipeline.py`、`Saved/scratch/lxj538_*`；`Saved/Screenshots/LXJ538_*.png`。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§38）、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`/`WORKFLOW-CORE.md`（需要时）。不改 `Assets/Map/log_allowlist.json`（除非新日志确需且有实测理由，并先记卡）。

## 禁止

- 不改 C++；不改 18 arch 几何/贴图/顶点色/相机/对象位置/动画资产/骨骼槽绑定；不删除 `M_LZ_97_OBJ_FireCard`/`M_LZ_97_OBJ_FIRE` 旧资产；不改 `M_Moxiang_Building*`；不删静态旧资产；不改 glTF/JSON 数据。
- 不关编辑器/不跑 commandlet（本卡 ≤6 资产，编辑器内 pilot）；不跑 `RunGame.ps1`；不改窗口；不碰研究区写操作；同一问题两轮无新证据就停并写卡点报告。

## 执行步骤

1. 用 Ghidra 完成固定 CN 渲染器工厂/三渲染函数/VB helper 复核，保存反汇编证据（`Saved/scratch/lxj538_*.txt`）。
2. 更新 `Tools/build_select_scene97.py`（additive 伽马α图 + fire 槽直绑 additive MIC + deleted override/FireCard 创建调用 + 新 Factor 常量）、`Tools/select_scene97_check.py`、探针 `Saved/scratch/lxj537_verify_fixed_pipeline.py`。
3. `py -m py_compile`；`py Saved/scratch/lxj537_verify_fixed_pipeline.py`；编辑器内 `bash Tools/uepy.sh Tools/build_select_scene97.py` → PASS；`bash Tools/uepy.sh Tools/select_scene97_check.py` → PASS。
4. 截图/PIE 回归（顺序同目标 6）→ `StopPIE` → 恢复视口 → `Status.ps1`。
5. 文档 + 门禁 → commit → `handoff.py`。

## 验收命令与期望

```bash
py Saved/scratch/lxj537_verify_fixed_pipeline.py
# 期望：SELECT_SCENE97_FIXED_PIPELINE: PASS (renderer PE32 d3d8 4DyuchiGXRenderer; classes VL=64004450 VLS=64005300 BillBoard=6400a2a0; 97.map lights=0 effects=14/19; titana_v3_c factor=0.13275 (0x17+0x7a*0x20/255 x142, 0x17+0x0a*0x20/255 x66); lamps factor=1.0 (clamped diffuse+ambient*0x20/255); billboard raw static texture*alpha additive)
bash Tools/uepy.sh Tools/build_select_scene97.py
# 期望：SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=0 camera=1 mode=True actors=38 saved=True)
bash Tools/uepy.sh Tools/select_scene97_check.py
# 期望：SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19 lights=none camera=SelectScene97Camera(PLAYER0) actors=38
bash Tools/uepy.sh Saved/scratch/lxj532_pie_anim_check.py   # 浮窗 PIE 第 1 次
bash Tools/uepy.sh Saved/scratch/lxj532_pie_anim_check.py   # 隔 ~1 s 第 2 次
# 期望（第 2 次）：SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0
bash Tools/uepy.sh Tools/select_panel_check.py
# 期望：SELECT_PANEL: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：固定 CN DLL 字节/vtable/工厂/Render 状态与 MOD/97.map 数据探针；EFFECT 14/19 行、VL Emissive=Diffuse 因子重算（titan 0.132746→0.1327、lamp clamp 1.0）；additive 伽马 α 图与 fire 槽直绑 additive MIC 的 builder/check 读回；PIE 动画 10/10 + 面板 PASS；两张新截图；恢复视口；门禁。
- 盲区：固定 CN `SS3DExecutiveForMuk.dll`/主客户端 exe 不在/未反编译，EFFECT→EnableSelfIllumin 的调用链用台服源码机制副本 + 固定 map flags；VL 顶点色 D3D8 浮点→8-bit 舍入未逐值模拟（用连续公式）；titan 两原始面组共用单 MIC 面加权近似；wood_lamp01 Cone01 等 VL 加性火槽共享 billboard additive MIC（0.1255 环境因子未拆槽）；fire billboard 在 UE additive 无深度写入 vs 固定 fire 写 z（未拆）；清屏黑、无灯为既定推断；无原作截图逐像素对照；未改 C++/未打包。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/lxj538/handoff_spec.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 580 节；验收：`SELECT_SCENE97_FIXED_PIPELINE: PASS (renderer PE32 d3d8 4DyuchiGXRenderer; classes VL=64004450 VLS=64005300 BillBoard=6400a2a0; 97.map lights=0 effects=14/19; titana_v3_c factor=0.13275 (0x17+0x7a*0x20/255 x142, 0x17+0x0a*0x20/255 x66); lamps factor=1.0 (clamped diffuse+ambient*0x20/255); billboard raw static texture*alpha additive)`、`SELECT_SCENE97_BUILD: PASS (… lights=0 camera=1 mode=True actors=38 saved=True)`、`SELECT_SCENE97: PASS failures=0 | … arch=18/18 objects=19/19 lights=none … actors=38`、`SELECT_SCENE97_ANIM_PIE: PASS animated=10 … problems=0`、`SELECT_PANEL: PASS failures=0`、`log_scan RESULT 0`、`preflight ready`。
- 修改：`Tools/build_select_scene97.py`（Additive 母材质改伽马α图、fire 槽直绑 `M_LZ_97_OBJ_SKULL_FLAME01` 去掉 FireCard override、Factor titan 0.1327/lamps 1.0）、`Tools/select_scene97_check.py`（additive 伽马α图断言、去掉 FireCard 检查、Factor 更新）、探针 `lxj537_verify_fixed_pipeline.py`（固定 DLL 字节/vtable/工厂/VL/VLS/BillBoard 证据 + 新因子）、文档 §38/PLAN/ARCHITECTURE/lesson L117+L118；截图 `Saved/Screenshots/LXJ538_select_scene97_view.png`（542,718 B）/`LXJ538_select_scene97_pie.png`（796,902 B，PIE w89）。
- 关键发现：固定 CN 渲染器工厂/vtable slot6 Render 三函数（VL 0x64004450 / VLS 0x64005300 / BillBoard 0x6400a2a0）；97.map EFFECT(0x2) 实测 14/19 行 → EnableSelfIllumin → VL Emissive=Diffuse；BillBoard lighting off、FVF 0x102 无 diffuse、stage0 MODULATE/stage1 DISABLE、additive SRCALPHA/ONE 原始静态贴图×α，无 SubUV/emissive 倍率/fade。
- 偏差与风险：EFFECT→EnableSelfIllumin 调用链用机制副本+固定 flags（主 exe 未反编译）；VL 8-bit 舍入未模拟；titan 单 MIC 面加权近似；wood cone VL 加性槽与 fire UE 无 z-write 未拆；无原作截图对照；未改 C++/未打包。
