# 任务卡：LXJ-537（character · `L_CharSelect` 按固定客户端 D3D8 固定管线重做材质光照：伽马空间顶点色调制 + 去自造日光 + 动态物件环境因子）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`69389bc`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

按固定客户端渲染管线（`SS3DRendererForMuk.dll` 内部名 `4DyuchiGXRenderer.dll`，**导入 `d3d8.dll`**，2007 Eya 引擎，D3D8 固定管线）重做 `L_CharSelect` 材质/光照，消除“乱/亮绿纸片感”：

1. **固定管线伽马空间调制**（`Tools/build_select_scene97.py` 的 `ensure_baked_arch_material` 改为生成伽马图；Gain 默认保持 `1.0`）：
   `Emissive = ( pow(BaseTex.RGB, 1/2.2) × ComponentMask(VertexColor.RGB) × Gain , saturate ) ^ 2.2`。
   依据：D3D8 固定管线默认 `D3DTOP_MODULATE` = 原始贴图字节 × 顶点 `D3DCOLOR` 字节（伽马空间 8-bit，不做 sRGB 解码），等价于 `display_byte = clamp(tex_byte × vcl_byte / 255)`；UE 线性材质直接相乘会把低 VCL 区域相对提亮约 `x^(1-1/2.2)`（墙/地板/披风偏亮、对比被压平、亮符文满屏 → “乱”）。编辑器对比图：旧线性 Gain1 `Saved/Screenshots/LXJ536_select_scene97_view.png`（亮平绿）vs 伽马 Gain1 `Saved/scratch/lxj534/lxj536_gamma_clean_g1.png`（暗洞窟、火池/水晶局部亮、符文subtle）。已有母材质若是旧图（无 `MaterialExpressionPower`/`Saturate`）则原位清空表达式重建；Gain 默认仍由 `BAKED_GAIN=1.0` 同步。
2. **移除自造日光 4 件套**（固定 `97.map` `GX_LIGHT 0`、无天空/雾字段；LXJ-527 的 Sun/SkyLight/SkyAtmosphere/HeightFog 是占位推断）：`build_daylight()` 不再生成任何灯/天空/雾；场景背景用引擎默认清屏（黑）。`L_CharSelect` actor 数 42 → **38**（18 arch + 19 objects + 1 camera）。摘要行相应改为 `lights=0 camera=1 mode=True actors=38 saved=True`，check 摘要 `lights=none … actors=38`。
3. **动态物件不受自造日光、按固定管线 VL 光照结果伽马调制**（执行中按固定数据修正，原卡数值 0.5257/1.0 系误读 `0x0a0a0a` 与漏乘全局环境光）：新母材质 `M_LZ_97_OBJ_Baked`（Opaque、Unlit、two-sided；`Emissive = ( pow(BaseTex.RGB,1/2.2) × Factor , saturate ) ^ 2.2`，参数 `BaseTex`/`Factor` 默认 1.0）。4 个非加法对象贴图 MIC（`dg_lamp04`/`lamp_wood`/`lamp_wood2`/`titana_v3_c`）改父材质为该母材质并设 Factor。固定依据：`97_bg`/97.stm 的 `.mod` 网格 `mesh_flag=0`、`97_titan_mang` mesh c `mesh_flag=0x10`（NOT_SOLID）、`wood_lamp01` Mesh01/Cone01/WDG* `flag=0` → 引擎走 VL 动态网格（`VLMeshObject.cpp:249` `D3DRS_LIGHTING TRUE`；`MaterialManager.cpp:211-256` 把 MOD `dwDiffuse/dwAmbient/dwSpecular` 写入 `D3DMATERIAL8`，flag `SELF_ILLUNUM=0x10000000` 才置 Emissive=白；固定 CN `SS3DRendererForMuk.dll` 的 ghidra `FUN_6400d3a0` 初始化 `SetAmbientColor(0xff202020)`，`ghidra_alphainit.utf8.txt`；`typedef.h:61` `DEFAULT_AMBIENT_COLOR 0xff202020`）。`97.map` `GX_LIGHT 0` 无灯 → D3D8 顶点色 = 材质 ambient × 全局环境光 `0x20/255`：`97_titan_mang.mod` 2 条材质（倒序 g_mtl 映射）g_mtl=1/142 面 → material[0] ambient `0x7a7a7a`(122)，g_mtl=0/66 面 → material[1] ambient `0x0a0a0a`(10) → 面加权 `((142×122+66×10)/(208×255)) × (32/255) = 0.04255` → MIC Factor **0.0425**（glTF 合并同贴图材质后两原始面组共用一个 UE MIC，此为单槽加权近似）；`wood_lamp01.mod` 材质 `dg_lamp04`/`lamp_wood`/`lamp_wood2` ambient `0xffffff` → `32/255 = 0.12549` → **0.1255**。**billboard 路径另计**：`fire`（`fire.mod` mesh `pf00` `mesh_flag=0x30` ALIGN_VIEW）、`star_001`（`mindle01..05` `mesh_flag=0x9e000030`）、`wood_lamp01` `pf00` 走 `CBillBoardObject`（源码未在审计副本内，未反编译）→ `skull_flame01`/`star_001` 保持既有 `M_LZ_97_OBJ_Additive`/`M_LZ_97_OBJ_FireCard` 不改（`star_001.mod` 材质 flag `0x10000104` 含 `SELF_ILLUNUM` 与 raw texture additive 一致）。`M_LZ_97_OBJ_STAR_001`/`M_LZ_97_OBJ_TITANA_V3_C` 的 SkeletalMesh usage override 保留。
4. `Tools/select_scene97_check.py` 更新：无灯 actor 断言（不再要求 Sun/SkyLight/SkyAtmosphere/HeightFog，且 4 个 label / 4 个灯类不应存在）、actors==38、check 摘要行 `lights=none`；arch 母材质新增伽马图断言（`MaterialExpressionPower>=2`、`MaterialExpressionSaturate>=1`、指数 1/2.2 与 2.2，`Gain=1.0` 等既有断言保留）；新母材质 `M_LZ_97_OBJ_Baked` 属性/表达式读回（Unlit/Opaque/two-sided/BaseTex/`Factor=1.0`/Power≥2≥含两指数/Saturate/Multiply）；4 对象 MIC 父材质=`M_LZ_97_OBJ_Baked`，`titana_v3_c` Factor=`0.0425±1e-4`，lamp 3 个=`0.1255±1e-4`。
5. 验证（编辑器内重摆/pilot，资产改动 ≤12：新建 1 母材质 + 重建 4 MIC + 修改 arch 母材质）：
   - `py -m py_compile`；`bash Tools/uepy.sh Tools/build_select_scene97.py` → `SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=0 camera=1 mode=True actors=38 saved=True)`（日志 `created arch baked-light master … gamma`、`created baked object master`、无 sky/daylight 行）。
   - `bash Tools/uepy.sh Tools/select_scene97_check.py` → `SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19 lights=none camera=SelectScene97Camera(PLAYER0) actors=38`。
   - 编辑器 `CaptureViewport`（相机 C1 `(11800,-7400,900)` yaw -96 pitch 0）→ `Saved/Screenshots/LXJ537_select_scene97_view.png`；浮窗 PIE（`StartPIE` floating warmup 3）：`lxj532_pie_anim_check.py` 两次 → `SELECT_SCENE97_ANIM_PIE: PASS animated=10 … problems=0`；`select_panel_check.py` → `SELECT_PANEL: PASS failures=0`；`SlateInspector.Snapshot` 新 PIE 窗 ref → `Screenshot` → `Saved/Screenshots/LXJ537_select_scene97_pie.png`；`StopPIE` → 恢复视口到相机 C1 → `Status.ps1`：level L_CharSelect 38 actors、camera `11800,-7400,900 yaw -96 pitch 0`、windows none。
   - `bash Tools/log_scan.sh` → `RESULT: 0`；`py Tools/preflight.py` → `PREFLIGHT: ready`。
   - 文档：`Docs/CREATION-SCENE-RESEARCH.md` §37、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`（L_CharSelect：38 actors/无灯/伽马母材质/对象 baked｜），本卡、NEXT-SESSION、lesson（如适用）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 578 节（LXJ-536）。
- `Tools/build_select_scene97.py`、`Tools/select_scene97_check.py`、`Tools/build_moxiang_map.py`（`make_texture_instance`）。
- 固定客户端只读源：`extracted/Map/97.map`（GX_LIGHT 0）、`97_titan_mang.mod`/`wood_lamp01.mod`/`fire.mod`/`star_001.mod` 材质表与 mesh_flag、`client/SS3DRendererForMuk.dll`（PE 元数据：`4DyuchiGXRenderer.dll`、imports `d3d8.dll`，见研究区 `Reports/pe-records.jsonl`；初始化 `SetAmbientColor(0xff202020)` 见 `Saved/scratch/ghidra_alphainit.utf8.txt`）、机制副本 `Saved/scratch/original_render_audit/{VLMeshObject,VLSMeshObject,MaterialManager,CoD3DDevice,typedef.h}`（台服源码只解释机制，数值一律取固定 CN 数据）。

## 允许修改

- `Tools/build_select_scene97.py`、`Tools/select_scene97_check.py`。
- `Content/` 生成资产（不入库）：`M_LZ_97_ARCH_Baked`（原位重建伽马图）、`M_LZ_97_OBJ_Baked`（新建 1 个）、4 个对象 MIC（`M_LZ_97_OBJ_DG_LAMP04`/`LAMP_WOOD`/`LAMP_WOOD2`/`TITANA_V3_C` 重建并设 Factor）、`Content/Maps/L_CharSelect.umap`（38 actors）。
- `Saved/scratch/lxj537_*` 探针/恢复脚本；`Saved/Screenshots/LXJ537_*.png`；`Assets/Map/log_allowlist.json`（`LogHttp:` 上限 100→300：实测本编辑器会话 MCP 调用触发离线 `api.openai.com/v1/chat/completions` 重试，54 min 128 条 `Retry 1`，非工程缺陷）。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§37）、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`/`WORKFLOW-CORE.md`（需要时）。

## 禁止

- 不改 C++；不改 18 arch 几何/贴图/顶点色数据/对象位置/动画资产/骨骼槽绑定/9 静态对象位置/`M_LZ_97_OBJ_Additive`/`M_LZ_97_OBJ_FireCard`/`M_Moxiang_Building*`（其它场景共用，不得改）。
- 不关编辑器/不跑 commandlet（新建 1 母材质 + 重建 4 MIC + 修改 1 母材质 = 6 ≤12，编辑器内 pilot 规模）；不删 Interchange 占位资产；不删旧静态 `SM_LZ_97_OBJ_*`。
- 不跑 `RunGame.ps1`；不改窗口；不碰研究区写操作；同一问题两轮没新证据就停并写卡点报告。

## 执行步骤

1. 改 `ensure_baked_arch_material`（伽马图+旧图原位重建）、新增 `ensure_baked_obj_material`、`build_objects` 4 个非加法 MIC 改父+Factor、`build_daylight` 改无自造灯、main 期望 lights=0/actors=38；改 `select_scene97_check.py`（无灯/38 actors/伽马图/对象 baked 母材质/4 MIC Factor）。
2. `py -m py_compile`；`bash Tools/uepy.sh Tools/build_select_scene97.py` → PASS；`bash Tools/uepy.sh Tools/select_scene97_check.py` → PASS。
3. 截图/PIE 回归（见目标 5）→ `StopPIE` → 恢复视口 → `Status.ps1`；`log_scan`/`preflight` → 文档 → commit → `handoff.py`。

## 验收命令与期望

```bash
bash Tools/uepy.sh Tools/build_select_scene97.py
# 期望：SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 objects=19/19 obj_textures=6/6 obj_materials=6/6 lights=0 camera=1 mode=True actors=38 saved=True)
bash Tools/uepy.sh Tools/select_scene97_check.py
# 期望：SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 objects=19/19 lights=none camera=SelectScene97Camera(PLAYER0) actors=38
bash Tools/uepy.sh Saved/scratch/lxj532_pie_anim_check.py   # 浮窗 PIE 第 1 次
bash Tools/uepy.sh Saved/scratch/lxj532_pie_anim_check.py   # 隔 ~2 s 第 2 次
# 期望（第 2 次）：SELECT_SCENE97_ANIM_PIE: PASS animated=10 playing=10 looping=10 advancing=10 moved=10 problems=0
bash Tools/uepy.sh Tools/select_panel_check.py
# 期望：SELECT_PANEL: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：D3D8 固定管线伽马空间调制在图/graph 读回（arch 母材质与对象母材质 Power/Saturate/参数/默认值）；4 对象 MIC 父材质与 Factor 读回；无自造灯 actor 断言/38 actors；42→38 对象/arch/动画/相机回归；PIE 动画 10/10 + 面板 PASS；编辑器视口与 PIE 窗截图目视（暗洞窟、火池/蓝水晶局部亮、符文不刺眼、无白色天窗、披风暗蓝不发霓虹）；门禁。
- 盲区：D3D8 固定管线公式按 D3D8 `D3DTOP_MODULATE`（VLS static：lighting FALSE、stage0 texture×diffuse、stage1 disabled；VL：lighting TRUE、stage0/1 MODULATE）与固定 CN `SS3DRendererForMuk.dll`（PE32，imports `d3d8.dll`，4DyuchiGXRenderer，初始化 `SetAmbientColor(0xff202020)` + stage0 COLOROP=4/stage1 COLOROP=5 后由各网格类覆盖）推得；**未反编译 CN 渲染器的 VL render / billboard render 函数**，未证明 97 场景运行期没有覆盖 ambient/emissive 或启用全局方向光（主客户端 exe 缺失）；titan 两原始材质面组共用单 MIC，Factor 为面加权近似；fire/star billboard 亮度沿用已验收 map17 fire（emissive 1.6）与 raw additive，未按 billboard 源码逐项验证；Gain 1.0 为 1× modulate；清屏黑色为默认推断；无原作选角截图逐像素对照；未改 C++/未打包。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/scratch/lxj537/handoff_spec.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 579 节；验收：`SELECT_SCENE97_FIXED_PIPELINE: PASS (renderer PE32 imports d3d8.dll 4DyuchiGXRenderer init ambient 0xff202020; 97.map lights=0; titana_v3_c factor=0.04255 (142x0x7a+66x0x0a); lamp factor=0.12549; fire/star/wood pf00 billboards)`、`SELECT_SCENE97_BUILD: PASS (… lights=0 camera=1 mode=True actors=38 saved=True)`、`SELECT_SCENE97: PASS failures=0 | … arch=18/18 objects=19/19 lights=none … actors=38`、`SELECT_SCENE97_ANIM_PIE: PASS animated=10 … problems=0`、`SELECT_PANEL: PASS failures=0`、`log_scan RESULT 0`、`preflight ready`。
- 修改：`Tools/build_select_scene97.py`（伽马图母材质 arch/obj、去自造日光 actors 38、4 个非加法对象 MIC 改 `M_LZ_97_OBJ_Baked` + Factor titan 0.0425/lamp 0.1255）、`Tools/select_scene97_check.py`（伽马图/无灯/38 actor/对象母材质/Factor 读回）、`Assets/Map/log_allowlist.json`（`LogHttp:` 100→300，MCP 离线 OpenAI 重试实测）、文档 §37/PLAN/ARCHITECTURE/lesson L117；截图 `Saved/Screenshots/LXJ537_select_scene97_view.png`（541,194 B）/`LXJ537_select_scene97_pie.png`（794,335 B）。
- 关键发现：固定 CN 渲染器 D3D8 固定管线：VLS 静态顶点色 = 8-bit 伽马空间 texture×VCL（旧 UE 线性乘把暗部提亮 → 乱）；97.map GX_LIGHT 0 无灯；VL 动态网格顶点色 = MOD 材质 ambient × 全局环境光 0xff202020；fire/star/wood pf00 是 ALIGN_VIEW billboard。
- 偏差与风险：未反编译 CN VL/billboard render；运行期是否覆盖 ambient/emissive/方向光未证（主 exe 缺失）；titan 两原始材质共用单 MIC 面加权近似；无原作截图对照；未改 C++/未打包。
