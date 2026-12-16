# 任务卡：LXJ-482（map_rebuild · 固定 CN2025 客户端贴图 V/alpha 真相）

> owner：`owner 2026-12-16 说“ok, 请继续彻底了解”`（接 LXJ-481 的真相质疑）。
> 执行级别：`L1 研究/判定`；scope：`map_rebuild`；工程基线：`2632bb0`（LXJ-481）/ `f8fc92c`（交接指针）。
> 状态：`done`（2026-12-16；V/材质身份已定，alpha 透明渲染保留为未完全证明的盲区）
> 任务性质：**只查真相、先不改 UV/材质**。目标是回答：固定 CN2025 客户端到底把槽 35 `n_grass_002` / 43 `jp_light00`
> 渲染成 raw V 还是 1-raw V；alpha 是 masked 还是 opaque；LXJ-481 的“翻回 1-raw”是客户端真相还是旧管线误差。

## 已确认的事实（LXJ-481）

- 固定 STM 数据的槽 43/35 源 UV 是 raw；旧已验收 UE 网格（`SM_LZ_JP_LIGHT00` / `SM_LZ_N_GRASS_002`）同坐标 UV
  = 1-raw。新 glTF 原写 raw；LXJ-481 已改成 1-raw（只这两槽）。普通 `jp_roof02` 新=旧。
- 旧 P1 记录（2026-11-29 第 295/296 节）只对 **贴图**做过 `jp_light00` MAE 0.00、`n_grass_002` V翻转验证；
  那是旧管线/旧研究基线，不是固定 CN2025 客户端渲染路径实测。
- 旧验收 `M_LZ_JP_LIGHT00` 父材质是 opaque；新 `MI_jp_light00` 按客户端 flag 257 用 masked。
- 研究区真源规则：`AGENTS.md` 说固定 CN2025 是唯一数值/字段事实来源；旧韩/台/工具包只辅助定位。
  项目 D18：先 1:1 复刻《新墨香》国服。**旧验收/P1 不是客户端渲染真源**。

## 唯一目标

取得 **固定 CN2025 客户端** 对这两个材质的直接证据，给“raw vs 1-raw、masked vs opaque”一个可核验结论：

1. **固定客户端静态代码**：定位 `SS3DRendererForMuk.dll`（内部名 `4DyuchiGXRenderer.dll`，研究区 Reports/pe-validation.json 里
   sha256 `75d65e76…`）的纹理上传/TIF 加载/UV 处理路径；核对它是否在 D3D 纹理创建、TIF 行序、顶点 UV 或 shader 中翻转 V。
   旧 `4DyuchiGX...` 源码只能当作符号/结构参考，不能替代固定 DLL 证据。
2. 若固定客户端反射/渲染路径在固定载荷中无法静态取得，则找 **固定 CN2025（或原 2005）同一盏灯/同一面墙的客户端参考帧**，
   与当前 UE 的 `stm_material_043`/`stm_material_035` 对照；必须有可复现文件/来源，不用旧验收主图冒充客户端。
3. 结论必须明确：
   - 若客户端 raw：LXJ-481 的 V 翻转为错，回退槽 35/43 的 V，保持客户端 flag 对应的 masked；
   - 若客户端 1-raw：保留 LXJ-481 V；alpha 另按客户端代码/参考帧决定；
   - 若证据不足：写“未查明”，不再把旧验收叫真相，不扩大翻其它槽。
4. 产出：`Docs/MAP-TEXTURE-V-TRUTH-17.md`（或 append 到 MAP-MATERIALS）记录证据路径、函数/RVA、哈希、结论/盲区；
   `NEXT-SESSION` 第 524 节；不改变现有游戏状态，除非结论明确要求回退。

## 先读/允许

- 先读：`Docs/NEXT-SESSION.md` 第 523 节、`Docs/DECISIONS.md` D18、研究区 `AGENTS.md`、`Reports/pe-validation.json`、
  `Reports/module-surface.json`、`Reports/protector-survey.json`、`Reports/ghidra-scene-semantics.json`；
  `moxiang-study/.scratch/lunaref_utf8/4DYUCHIGX_RENDER__texture_manager.cpp.txt` 与 `...PLMeshObject.cpp.txt`（仅参考）。
- 固定文件：`C:\Users\tk\Desktop\mx\MXCN_241028.exe`；研究区 `extracted`/Reports；禁止运行安装程序/联网/修改源包。
- 允许修改：工程文档/研究记录（如 `MAP-TEXTURE-V-TRUTH-17.md`、`MAP-MATERIALS-17.md`、`SKILL-MAP-RECON.md`、`DATA-MAP.md`、
  `NEXT-SESSION.md`、`current.json`、`lessons.json`/`WORKFLOW-CORE.md`、任务卡）；若结论要求回退 V，另需改
  `replica_map_convert.py`/`replica_map_verify.py` 并重导（**先得到 owner 确认或证据充分**）。
- 禁止：用旧验收 P1/旧主图当客户端真相；把旧源码当固定 CN2025 代码；为了“看起来对”再翻其它槽；跑 RunGame；改窗口/编辑器。

## 执行步骤

1. 研究区固定客户端模块：确认 `SS3DRendererForMuk.dll` 的模块/哈希/是否 unpacked；找 TIF 加载、纹理创建、UV 变换。
   可用的官方/已有静态工具：研究区 `Tools/ghidra`；先查已有 reports，避免重造。
2. 若能定位：反汇编/反编译目标函数，记录 RVA、输入输出、V 行顺序/UV 采样；和旧参考源码对照固定/差异。
3. 若不能：找固定客户端参考帧/原始客户端截图；明确来源与同条件（同机位/同对象），与当前 UE 材质/网格对照。
4. 写结论：raw 或 1-raw、masked/opaque、LXJ-481 是否正确；证据链/覆盖/盲区。必要时回退/保留，并验证。
5. 门禁；交接节 524。**本卡不做角色，不改地图其它层。**

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
# 结果文件（研究区/工程）必须含：
# - 固定客户端模块 sha256/路径（SS3DRendererForMuk.dll / MXCN_241028.exe 内模块）
# - 目标函数 RVA / 反编译或参考帧文件路径 / 可复核命令
# - 明确一句：jp_light00/n_grass_002 的客户端 V = raw 或 1-raw；alpha = masked/opaque；证据级别 measured/observed/unknown
# 若不改代码：py Tools\preflight.py -> PREFLIGHT: ready；git status 干净
# 若回退 V：重新 convert/reimport/verify/material/level/collision 并同步文档/expected ledger
```

## 覆盖范围与盲区

- 覆盖目标：固定 CN2025 客户端对两个材质的纹理/UV/alpha 语义；旧验收 vs 客户端差异；对 LXJ-481 的取舍。
- 不以旧验收/P1 代替客户端；不宣称全 105 槽全部真值；不运行客户端安装包；不联网。
- 可能结果：固定渲染链被保护/缺失，无法静态取得，则必须如实写“未查明”，等待 owner 提供客户端参考帧/允许的运行方式。

## 止损

同一路径连续两次无新证据就停，写卡点报告：固定客户端模块/函数、已查范围、怀疑原因 A/B/C、建议
（例如 owner 提供同机位客户端截图）。不许再靠旧验收/观感改 UV。

## 交接

- 写 `NEXT-SESSION` 第 524 节；`py Tools\handoff.py --spec Saved/scratch/handoff.json`；门禁同上。

## 结果（≤5 行）

- 固定客户端 `SS3DRendererForMuk.dll`（SHA `75d65e76…`）：`AddTexture` 的 `.tif/.TIF` 走 TIF 分支（无 DDS 回退），
  `0x6400ba70` 加载时把行写为 `height-1-r`；客户端 raw UV + TIF = TIF(1-raw)，UE 未翻转 TIF 必须用 `1-raw`。
- 固定图 **14 个 TIF 槽**（13 resolved + `test4` 96 unresolved）；旧 `NO_V_FLIP` 两槽只是其中 2 个。旧主图另外
  10 个 TIF 槽（25/28/40/44/46/89/92/101/103/104）是未翻转 TIF + raw，按客户端当时就是反的；旧验收不是客户端真相。
- 新材质此前按 dds>tif>tga 让 35/69 绑 DDS（DDS 是 TIF 的 V 翻转版）；LXJ-481 只翻 35/43，43 对，35 反而
  变成 DDS+1-raw（反）。V/材质身份的完整修正由 **LXJ-483** 完成，证据报告 `Docs/MAP-TEXTURE-V-TRUTH-17.md`。
- 未彻底：固定客户端 TIF 载入后的 D3D 上传二次翻转未直接反编译；alpha/masked（`TEX_FLAG_ALPHA_OPASITY`）
  未在固定 DLL 里逐条重证；其它 91 个 `.tga` 槽未逐槽验证；无 CN2025 客户端同机位参考帧。这些写入报告盲区。
