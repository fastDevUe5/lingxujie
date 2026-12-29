# A09 HFL 地形绘制/材质绑定 + A11 InterfaceScript 220 UI 控件树/字体 — 静态逆向记录

- Timeline: `tree-8d367737154e100b` / `tasks=a-ui-terrain`
- 范围：只做 A09、A11；硬约束为只读静态分析（Ghidra 12.2 headless / Python），不联网、不运行客户端/官方服、不启动可见 GUI、不改研究区或固定清单。临时脚本/项目都在 `Saved/AgentScratch/a-ui-terrain/`。
- 机器可读交付：`Docs/recon/a09.json`、`Docs/recon/a11.json`（由 `Saved/AgentScratch/a-ui-terrain/build_recon.py` 从 `dec/*.c` 与统计摘要生成，修改脚本后重跑即可复现）。
- 顶部状态：A09 = `hypothesis_only`，A11 = `hypothesis_only`（各自 verified/hypothesis_only/blocked 结论见下）。

## DLL 指纹（SHA-256 + 映像基址，pe_probe.py 实算）

| DLL | SHA-256 | ImageBase | 说明 |
| --- | --- | --- | --- |
| SS3DGeometryForMuk.dll | `8d97819b1a5380ee40c534e9ea4c859576dbee65f82943a249b5e6a78a10579f` | `0x63000000` | HFL 读取、tile→bucket 记录、几何批 |
| SS3DRendererForMuk.dll | `75d65e76f5a21b0c06e3bcb485927e5c88c8cd75d5c64fbf1ef78b43ec91ff70` | `0x64000000` | TilePalette/纹理对象、槽绘制助手、UI 渲染、字体设备 |
| SS3DExecutiveForMuk.dll | `520b3752e744199e2c206c144a364b49547f6aa52d2d7960104ea0c5aae22439` | `0x65000000` | 本次未取证，仅列基线 |

固定路径：`C:\Users\tk\Desktop\moxiang-study\client\<上述 DLL>`；反编译脚本 `moxiang-study\Tools\ghidra\DecompileFunctions.java`（Ghidra 12.2：`C:\Tools\ghidra_12.2\ghidra_12.2_PUBLIC`）。



## A09：HFL tile → 槽位/方向 → 地面绘制（`Docs/recon/a09.json`）

已有研究区结论（只引用、不重复臆测）：

- `Reports/ghidra-mod-hfl-layout.json`：HFL 纹理表 count 在 `+0x44`、指针在 `+0x40`，条目 0x82 字节（2 字节前缀 + 128 字节路径名）；`FUN_6300c1f0` 复制 count×0x82；`FUN_6300c260` 校验槽索引后调 `*(ctx+0x14)->vtable+0x20`；报告明确写 **"cell->material binding is NOT proven"**。
- `Reports/ghidra-hfl-scale.json`：64 个 HFL，tile 16×16 cells (1600 单位) 59 个 / 8×8 (800) 5 个；cell size 100.0，extent/(width-1)==100.0；`texture_material_name_overlap=1`（"name overlap is not identity"）。
- 原生 row-vector、VCH/VCL 布局结论直接沿用；本卡没有用程序材质顶替任何缺失证据。
- 已有几何/槽/方向/UV 部分已按下列函数逐行复算（Ghidra 反编译见 `Saved/AgentScratch/a-ui-terrain/dec/`，原始脚本输出见 `xref_geo2.txt`）。

### 结论条目

| ID | 状态 | 结论（DLL / VA / 字段 / 指令） |
| --- | --- | --- |
| A09-C1 | **verified** | Geometry `FUN_630130f0`（RVA `0x130f0`，VA `0x630130f0`）：tile word 取自 `*(ushort*)(base + ((y*W + x)*2))`，`base = *(param_1+0x54) + (*(param_1+0x60) + *(this+4) + uVar10)*2`；路由 `slot = (word >> 0xe) + (word & 0x3fff)*4` 作为 bucket 索引，取 12 字节条目（4 ushorts = 4 方向）。所以 **tile word = 高 2 位 dir 编码 + 低 14 位 slot 索引**（与 HFL layout 报告一致）。每个 slot 的 4 方向条目在 `param_1+0x58` 初始化：`base`, `base|0x4000`, `base|0x8000`, `base|0xc000`（写入 4 个位置 `puVar11[-0xc] / [-6] / [0] / [+6]`）。 |
| A09-C2 | **verified** | Geometry `FUN_63011a50`：把 bucket 的 12 字节条目原样复制到每个 record 的 `+0x16/+0x18/+0x1a` 字段（`piVar3` 3 个 dword 写入，随后 `param_2 += 0x30`），即 record 带有槽/方向条目（16 字节头 + 条目镜像）。`FUN_630119e0`：按 `(entry_word & 0x3fff)*0xc` 把 3 dword 条目复制到 `ctx+0x58` 槽数组并登记进 `ctx+0x5c` 列表（`ctx+0x60` 计数）。 |
| A09-C3 | **verified** | Geometry `FUN_630130f0`：每 tile 记录 0x60 字节（`operator_new(local_24 * 0x60)`），坐标来自 `*(int*)(this+0x10) + local_2c*8`（XZ 格坐标），槽条目取自 bucket；随后 `FUN_630127e0(this, param_1, 0xffff, 0)` 生成绘制网格；起始先 `FUN_630119e0` 清/装 slot 表。记录按奇偶性分入 4 张表（`((a&1)<<1 \| (b&1)) == uVar10`，写 `+0x3c` 起始指针与 `+0x3e` 计数）。 |
| A09-C4 | **verified** | Geometry `FUN_6300c1f0` / `FUN_6300c260`：HFL 纹理槽表装载（count 写 `param_1+0x44`，步长 0x82），`FUN_6300c260` 把槽名写入 `*(param_1+0x40)` 对应槽位并调用 GPU 设备虚表 `+0x20`；`FUN_6300c1f0` 调虚表 `+0x1c` 批量创建。槽索引与 HFL 纹理表 1:1 对应。 |
| A09-C5 | **verified** | Renderer `FUN_64007b00` / `FUN_64007c80` / `FUN_64013aa0`：地面材质槽表每槽 0xc 字节对象（`operator_new(param_3*0xc + 4)`），以 `*(param_1+0x4fc) + slot*0xc` 写入；`FUN_64013aa0` 做名称规范化 + `_VBHSelect_20` 缓存查询、未命中 `FUN_64013670` 创建并 `FUN_64006020` 保存；失败报字符串 `"\nFail to Load TilePalette, TextureFile Not Found %s \n"`（`strings` 实证）。`FUN_64007c80` 为单槽重载，槽索引必须 `< *(param_1+0x40)`。 |
| A09-C6 | **hypothesis_only** | Renderer `FUN_64007930` / `FUN_64008130`：`FUN_64007930` 以栈上槽索引经 `FUN_64005ff0` 取纹理对象、返回 `+8` 指针；`FUN_64008130` 是"按槽绘制"的通用助手（设渲染状态、绑定 `+0x94`/`+0x90` 资源）。5 处几何侧调用点用 `CALL dword ptr [reg+0x30]`（6300684e / 630086b8 / 6300d8df / 6301126b / 630179df）。**但这些调用点没有一处被证明就是 HFL 地面绘制**——没有 HFL 地表 → FUN_64008130 的直接调用链。`FUN_630130f0` 产出 `0x60` 记录后只调 `FUN_630127e0`；网格组织（occupancy 网格 `FUN_630114b0`、按内容再分 4 张表）在 `FUN_630127e0` 内，尚未追到 tile → 槽 → `+0x30` 虚调用的完整路径。`FUN_63017810` 经核对是对象加载（对象表步长 0x3d0），不是 HFL emitter。 |
| A09-C7 | **blocked** | 地面 UV 的实际采样与混合：没有在 Geometry/Renderer 中找到 HFL 地面绘制时逐顶点的 2D UV 生成（无 tile 混合、无层数采样器、无 blend/weight）。既有工程结论"客户端地面本来就没有 tile 混合"(gotcha #129–#134)与本卡无相反证据；仍**不能**从静态代码证明地面材质的 VA/偏移/分支、纹理坐标采样与混合公式。材质阶段 VA/偏移（如该走哪套 shader state）未定位，不得写 verified。 |

### 复算 / 复现

- 反编译：`Saved/AgentScratch/a-ui-terrain/dec/630130f0.c`、`6300c1f0.c`、`6300c260.c`、`630119e0.c`、`63011a50.c`、`630127e0.c`、`64007b00.c`、`64007c80.c`、`64013aa0.c`、`64007930.c`、`64008130.c`。
- 交叉引用：`Saved/AgentScratch/a-ui-terrain/xref_geo2.txt`（`630130f0` 只被 `FUN_63013630`/`FUN_630108d0` 调用；`63011a50` 只被 `FUN_630130f0` 调用；`630119e0` 只被 `FUN_630130f0` 调用；`630127e0` 被 `FUN_630130f0`/`FUN_63011c60`/`FUN_63012c80` 调用；`63010d80` 的 5 个调用点如上）。
- 重跑：`py Saved/AgentScratch/a-ui-terrain/build_recon.py`（需要 `dec/*.c` 与统计摘要存在；输出两个 JSON，并在末尾打印 `EXCERPT PROBLEM` 若摘录 marker 不匹配）。

### A09 盲区 / 下一步

- 未追 `FUN_630127e0` 内部生成顶点缓冲与最终 `+0x30` 绘制的完整调用图；可在 Ghidra 中反编译 `FUN_630127e0`（约 `0x630127e0..0x630139xx`）与 `FUN_630114b0`、并追 `0x30` 槽写入，确认渲染器 `64007930/64008130` 是否经函数指针表（vtable）被地面批调用。
- 材质阶段（VA/偏移/分支）未解：需要定位 Renderer 的 shader/FVF 声明（DX8 `SetVertexShader`/`SetFVF`）与地面绘制顶点格式常量；此为后续 A09 的唯一下一步，当前保持 blocked。
- `FUN_6300c1f0` 的调用者（谁把 HFL 槽装载到 Renderer 对象）尚未核查；`FUN_6300c260` 虚表 `+0x20` 的实现体是 GPU 侧（可能在本 DLL 或设备抽象），未反编译。

## A11：InterfaceScript 220 解码 + UI 控件树/文本/字体/九宫格/渲染层级（`Docs/recon/a11.json`）

### 结论条目

| ID | 状态 | 结论 |
| --- | --- | --- |
| A11-C1 | **verified** | 全量解码：220/220 个 InterfaceScript payload 均解码为明文并过 codec CRC；0 失败。版本基按记录头选择：**20150413 ×130、20230131 ×12**（AES-256-ECB 零密钥）；**15042016 ×65**（AES-256-ECB，零售恢复密钥 `KEY_MOYOI_HEX`）；**20040308 ×13**（最旧层简单字节变换 `BASE_SIMPLE`）；20090506 未出现。payload 明文合计 **1,365,117 字节**；编码分布 **cp949 191 / utf-8 29**。旧 C02 "InterfaceScript partial/blocked" 结论据此修正：数据层已全量可解，C02 `ui_widget_semantics` 只是解析层（817 records）尚未覆盖，不是解码 partial。 |
| A11-C2 | **verified** | 语法/控件树统计（`ui_tree.py` + `ui_tree_summary.json` 实算）：220 文件解析出 **310 个顶层 block（196 个不同 label）**、**9,405 个 block 实例/227 种 block 类型**、**225 种属性名**、**185 个函数名（func_names）**；**文本 ID 1,459 次出现（min 2 / max 1444 / distinct 665）**；31 个解析告警（跨少量文件），已在 `parse_problems_total` 与 `files_with_problems` 列明。`top_blocks`、`block_types`、`property_counts`、`fontidx`、`files` 明细见 `Saved/AgentScratch/a-ui-terrain/ui_tree_summary.json` 与 `Docs/recon/a11.json` 的 `ui_decode_statistics`。 |
| A11-C3 | **verified** | UI 文本 ID 与字体设备/字形渲染路径：Renderer `FUN_64010a40`（RVA `0x10a40`）用 `LOGFONTA*` 调 `_LALAlloc_4(*(this+0x14))` 分配字体对象，再走 `FUN_6401865a(ctx, LOGFONTA, out)` 创建；未命中返回 `+0x14`/`+0x1c` 错误码（`puVar1[2]=2` 等）。`FUN_64019ffc`/`FUN_64002f00` 是字体/文本设备相关入口（详见 dec/）。文本 ID → 字符串/文本资源的绑定未含在 UI 脚本内：脚本只存数字 ID（645 个 distinct），文本表在别处（研究区已有 TextTable 解释）。 |
| A11-C4 | **hypothesis_only** | 控件矩形/锚点/九宫格：`#POINT` / `#SCREENBASE` 等 block 具候选矩形/锚点字段，`#STYLE` 类的边距/九宫格候选字段只到"payload 解码 + 候选字段"层；没有静态证据把它们映射到渲染器的 9-slice/拉伸参数或屏幕锚定公式，按规则写 hypothesis_only，不冒充 verified。 |
| A11-C5 | **verified** | UI 渲染器路径：Renderer `FUN_640259a5`（RVA `0x259a5`）是 UI 绘制/布局主入口（调用 `FUN_64002f00`、`FUN_64011280`、`FUN_6400f1a0` 等），`FUN_64003a20`/`FUN_64002f00` 为窗口/子控件遍历与绘制助手（详见 dec 摘录与 `a11.json` evidence）；脚本 block 属性进入渲染器对象的路径见 `consumer_semantics`。命令/事件分发未见对应实现。 |
| A11-C6 | **hypothesis_only** | 九宫格渲染与像素格式：`0x15` 格式/4 字节每像素候选、九宫格（3×3 切分）相关常量未在 Renderer 中定位到直接分支；仅能从 payload 枚举候选字段。 |
| A11-C7 | **blocked** | 窗口层级/渲染顺序（Z 序、父子窗口裁剪）、事件分发（点击/按键→控件）在静态代码中未定位到命令表或鼠标命中测试函数；属 B 类画面样式/运行事件，明确留 B，不写 verified。 |

### 文本/编码/控件计数（复算见 a11.json `ui_decode_statistics` 与 `ui_corpus_repro`）

- `version_base` 分布：`{"15042016": 65, "20040308": 13, "20150413": 130, "20230131": 12}`；`mode_by_base` 按 codec 写入。
- 编码：cp949 191 / utf-8 29。
- 关键字/block/属性/文本 ID 计数见 `ui_tree_summary.json` 与 a11.json。
- 复算命令（只读研究区数据，无网络/无 GUI）：
  ```
  py Saved/AgentScratch/a-ui-terrain/decode_ui.py     # files 220 ok 220；统计+摘要
  py Saved/AgentScratch/a-ui-terrain/ui_parse.py
  py Saved/AgentScratch/a-ui-terrain/ui_tree.py       # 310 top blocks, 227 block types, 1459 text ids ...
  py Saved/AgentScratch/a-ui-terrain/build_recon.py   # 生成 Docs/recon/a09.json / a11.json
  ```
  三个脚本源码与 SHA-256 已内嵌在 `Docs/recon/a11.json` 的 `evidence` / `ui_corpus_repro` 中（研究区只读，脚本本身在 `Saved/AgentScratch/a-ui-terrain/`）。
- 研究区旧接口：`moxiang-study/Tools/mhfile_codec.py` `ui_scripts.decode()`（见 a11.json evidence 摘录）——本卡未改研究区任何文件。

### A11 盲区 / 下一步

- 解析层 817 records 与 UI 脚本 220 文件的对应（C02 旧结论）未逐一匹配；31 个 parse 告警需按 label 归类（可能是编码/续行问题）。
- 字体：`FUN_64010a40` 仅证 `LOGFONTA` 字体对象创建/缓存路径；字形位图（`FUN_64019ffc`、`FUN_64002f00`）与文本 ID→文本串映射未完成（文本表在 `moxiang-study` 其他项，不在 A11 范围内）。
- 控件矩形/锚点/九宫格/窗口 Z 序/事件分发按规则为 hypothesis_only 或 blocked；需要进一步追踪 `FUN_640259a5` 的布局分支与绘制调用序，或等 B 类（画面/运行事件）取证。

## 交付与验证

- 机器可读：`Docs/recon/a09.json`、`Docs/recon/a11.json`（`json.load` 校验通过；顶层字段齐全；evidence 21 条、全部带 decompiled_excerpt）。
- 汇总（本文件）：`Docs/recon/a-ui-terrain.md`。
- 复现脚本与中间产物：`Saved/AgentScratch/a-ui-terrain/`（`build_recon.py`、`decode_ui.py`、`ui_parse.py`、`ui_tree.py`、`dec/*.c`、`xref_geo2.txt`、`ui_*_summary.json`、`pe_probe.json` 等）。
- 本卡未运行客户端/官方服、未联网、未启动可见 GUI、未改 UE 源码/资产、未 git 提交、未写报告/current/NEXT、未改研究区。
