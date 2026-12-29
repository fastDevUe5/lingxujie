# a-storage — A06 / A08 静态逆向小结

- Timeline: `tree=tree-8d367737154e100b`，任务 `a-storage`，只覆盖 A06、A08。
- 证据文件：`Docs/recon/a06.json`、`Docs/recon/a08.json`（每条结论带 DLL、VA/RVA、函数/字段/分支）。
- 所有结论来自无窗口静态分析：Ghidra 12.2 headless 反编译/反汇编 + 研究区 Reports 旁证；没有运行客户端、没有联网、没有改研究区/固定清单/UE 源码或资产，没有申请运行时 B 类。
- 证据脚本与导出物在 `Saved/AgentScratch/a-storage/`（不入库）。

## DLL 身份（SHA256 实算）

| DLL | 路径 | SHA256 | ImageBase |
| --- | --- | --- | --- |
| SS3DExecutiveForMuk.dll | `C:\Users\tk\Desktop\moxiang-study\client\SS3DExecutiveForMuk.dll` | `520B3752E744199E2C206C144A364B49547F6AA52D2D7960104EA0C5AAE22439` | 0x65000000 |
| SS3DGeometryForMuk.dll | `C:\Users\tk\Desktop\moxiang-study\client\SS3DGeometryForMuk.dll` | `8D97819B1A5380EE40C534E9EA4C859576DBEE65F82943A249B5E6A78A10579F` | 0x63000000 |
| SS3DRendererForMuk.dll | `C:\Users\tk\Desktop\moxiang-study\client\SS3DRendererForMuk.dll` | `75D65E76F5A21B0C06E3BCB485927E5C88C8CD75D5C64FBF1EF78B43EC91FF70` | 0x64000000 |
| SS3DFileStorage.dll | `C:\Users\tk\Desktop\moxiang-study\client\SS3DFileStorage.dll` | `2E5B92148916FE1E6932595FEBD9F06E811CF1BEC1763BD6BE8603F180E54EF3` | 0x67000000 |

注意：0x67xxxxxx 的 OpenFile/PAK 表逻辑属于独立的 `SS3DFileStorage.dll`，不是 Executive；此前总结里笼统写 “Exec 的 OpenFile” 应更正为“Executive 经全局 `DAT_65022d30` 调用 FileStorage vtable”。

## A06 — ANM 同名选择 / 缺失回退 / 跨 PAK 顺序

**顶层状态：`verified`（核心链路已证；跨 PAK 顺序与实际 FileStorage 模式为 `hypothesis_only`，注册入口调用方为盲区）**

### 已证链路（带证据）

1. **CHX 装载器**：Executive `FUN_6500aa00`（0x6500aa00）`_GetExt_8` 后按扩展名分派；CHX/CHR 分支用 `(**(code **)(*DAT_65022d30 + 0x44))(DAT_65022d30, name, 1)` 打开，`vtable+0x48` 格式化读 token（`*MOD_FILE_NAME` → `FUN_65007e80`；`"%u"` 在 `0x6501a57c`）。
2. **动作名分发**：Executive `FUN_65007e80`（0x65007e80）解析 `*MOTION_NUM`（0x6501a570），逐名调用模型对象 `vtable+0x34`；Geometry 的槽位由 ctor 的 `MOV [ESI],0x63028998` + 数据引用证明：`0x630289cc(+0x34)=0x63015b70`（动作名/ANM），`0x630289d0(+0x38)=0x63015cc0`（`*MATERIAL_NUM` 名字）。
3. **ANM 缓存/装载**：`FUN_63015b70` 返回 `FUN_63009080(this+0x60, name)`；缓存键 = `_GetNameRemovePath_8` 去路径 + `_CharToSmallASCII_12` ASCII 小写后的 basename，VBH 存于 this+4。未命中 `operator_new(0xb8) -> FUN_63013750 ctor -> FUN_63013770`（FileStorage `+0x44` 打开、`+0x4c` 读 0xa0 字节外层头、构建 VBH、`+0x54` 关闭）→ `FUN_630144e0` 入表。`this+0x60` 与 `FUN_630091e0` 的 `this+0x60` 取值相同；两者 this+4 是否共享同一张表（一表还是两表各自一个 VBH）未在数据流上完全追死。
4. **同名选择**：缓存命中即返回同一对象并调用其 `vtable+4`（引用计数）；单 Geometry 实例内归一化后同 basename 的 ANM 只读一份。大小写/目录不同但归一化后同键 → 同一个对象。
5. **缺失 ANM**：`FUN_63009080` 未命中且装载失败返回 0 → `FUN_63015b70` 返回 `0xffffffff`；Executive `FUN_65007e80` **不检查** `vtable+0x34` 的返回值，继续下一个名字。ANM 链路内没有任何候选名/扩展名重试。
6. **路径解析/文件缺失**：`SS3DFileStorage.dll FUN_670017b0`（0x670017b0，vtable 槽 +0x44 OpenFile）：`FUN_67002a10` = 去路径 + `_CharToSmallASCIILen_8` 小写生成键（扩展名不改），对单一全局 VBH `this+0xc` 做 `VBHSelect`；未命中且 `this+0x2c != 1` 走 `LAB_670018b3` 释放并把 `File Not Found : %s`（0x6701304c 附近字符串）交给 `this+0x134` 回调，返回 0。**没有扩展名替换、没有大小写变体重试**。

### 仅静态推断（hypothesis_only）

- **跨 PAK 同名胜出**：单张全局 VBH（this+0xc）上，`FUN_670014a0` 对同键先释放旧 entry（`FUN_67002ea0`+`VBHDelete`+`LALFree`）再 `VBHInsert` → **后注册者覆盖先注册者**。但 PAK 装载入口 `FUN_67001270` 的调用方与 7 个 PAK（Character/Effect/Map/NPC/Pet/Titan/monster）的实际注册顺序未追出，无法证明 621 组跨 PAK 重复名里谁胜出。
- **FileStorage 实例模式 `this+0x2c`**：`==2` 直接走磁盘（跳过表）；`==1` 先查表再走磁盘回退 `FUN_67003580(param_2 原始名, …)`；其它值仅查表。实际取值未证明。磁盘回退用的是未归一化的原始名（与查表 key 不同）。

### 首切片可用的无冲突、引用闭合条件（由上述规则推出的工程条件）

1. 按归一化 basename（去路径、ASCII 小写，**保留扩展名**）对切片文件去重；跨 PAK 重复名只保留一个来源（否则胜出者取决于未证明的注册顺序）。这是唯一能静态保证“不冲突”的做法。
2. CHX 中 `*MOTION_NUM` 的每个名字在所选 PAK 集合内必须以精确归一化名（basename+扩展名）存在；研究区 Reports 的 57 个缺失 ANM 引用必须剔除或补齐——客户端没有回退，缺失只等于一次空槽/失败返回。
3. 12,194 次 `NULL.ANM` 引用会按真实文件名 `null.anm` 查表（研究区记录它解析到 Character.pak#4075:null.anm 哨兵）；首切片若带入该引用需保留同名条目，否则剔除。哨兵语义未证。
4. `.anm` 名字由 CHX token 自带后缀，不要靠程序追加/替换扩展名（本链路不替换扩展名，也没有 `.mod` 顶替动作名的路径）。
5. 同一归一化 basename 的大小写变体在客户端等价；切片保留原始大小写不影响查表。

### A06 盲区 / 下一步

- 未追 `FUN_67001270` 的调用方与 7 PAK 装载顺序 → A06-C8 仍 hypothesis_only。
- 未读 `FUN_67002890/670028f0/67002900/67002930/670029f0` 与 `FUN_67001230/67001250` 等，未知 `this+0x2c` 的 setter/取值。
- 未静态抽检 CHX 样本里动作名 token 是否都带 `.anm` 后缀（下一步可只读字节验证）。
- 未做运行时验证（B 类未申请/未执行），结论止于代码路径。

## A08 — 同 stem DDS 候选 / 大小写 / 缺失贴图

**顶层状态：`verified`（Renderer 侧名称/扩展名/缓存规则已证；HFL/地形调用链与缺失终局为 `hypothesis_only`；MTL/STM 贴图字段到 Renderer 的调用点为 `blocked`）**

### 已证（含 A07 已核实的 Renderer 证据）

1. **贴图缓存**：`FUN_64013aa0` 先去路径 + ASCII 小写做键查贴图缓存，miss 调 `FUN_64013670(this, 原名, …)`。大小写/目录差异归并到同一缓存键。
2. **同 stem DDS 优先**：`FUN_64013670` 在按扩展名解码前先调 `FUN_64010fc0`：名字小写化 + 拼 `.dds` 做存在性检查、校验 `DDS ` magic 与 FourCC DXT1..DXT5；成功即以 DDS 加载，**替换扩展名、basename 不变**。
3. **扩展名分派**：DDS 失败后按原扩展名大小写不敏感分派 `.tga/.TGA` → TGA 解码 `FUN_6400bc10`；`.tif/.TIF` → TIF 解码 `FUN_6400ba70`；未知扩展名 `lstrcpyA((LPSTR)((int)&local_22c + (int)local_27c), '.tga')` 追加 `.tga` 再走 TGA。
4. **FileStorage 层不替换扩展名**：`FUN_670017b0` 只按去路径+ASCII 小写 basename（**含原扩展名**）查 `this+0xc` 单表；`foo.tga` 不会命中 `foo.dds` 条目。DDS 同 stem 替换完全发生在 Renderer 的名字处理层，不是 FileStorage fallback。
5. **材质名链**：Executive `FUN_65007e80` 解析 `*MATERIAL_NUM` 后逐名调用 Geometry 模型 `vtable+0x38`（`0x630289d0` = `FUN_63015cc0`）→ `FUN_630091e0`：去路径+小写 basename 查缓存，miss 时 `operator_new(0x9c) -> FUN_630184c0 -> FUN_63018430 -> FUN_63001ae0`（经 FileStorage `+0x44` 打开、`+0x4c` 读 12 字节头、count×0x230 记录、`+0x54` 关闭）。该 0x9c 对象是否就是 MTL 材质表未证明，结论不命名它。

### hypothesis_only / blocked

- **A08-C6（hypothesis_only）HFL/地形**：Executive 中 `GX_MAP/STATIC_MODEL/GX_OBJECT/HEIGHT_FIELD` token 的解析函数未追到 Renderer 贴图加载调用链。研究区 Reports 的 HFL 缺 6,657、同 stem DDS 候选 5,754（candidate_missing 903、cross_pak_unique 37、same_pak_path 5717）只是命名候选统计，不能证明 HFL 走 `FUN_64013670` 的 DDS sidecar。
- **A08-C7（hypothesis_only）缺失终局**：DDS sidecar 与扩展名解码都失败时 `FUN_64013670/FUN_64010fc0` 的返回值、`FUN_64013aa0` 是否重试/报错/回退默认贴图，未追完。只能证明 FileStorage 层不会偷偷换扩展名重试。
- **A08-C8（blocked）MTL/STM**：65 个 MTL、1,519 个 STM 缺失对应的贴图字段如何进入 Renderer 贴图加载（找到调用 `FUN_64013aa0/FUN_64013670` 的反编译片段）未定位。

### A08 盲区 / 下一步

- 追 MTL/STM 解析函数中贴图名字符串到 `FUN_64013aa0` 的调用点 → 可将 A08-C6/C8 升级或否定。
- 追 `FUN_64013670` 失败返回值与 `FUN_64013aa0` 后续分支 → 补 A08-C7。
- Renderer 细节本轮转引 A07 verified，未在 `out/renderer` 重新产出新证据文件；若需要独立复核，重跑 `DecompileFunctions` 即可。

## 与方法/约束的对照

- 未改研究区、未改固定清单、未改 UE 源码/资产、未提交 git、未写报告/current/NEXT。
- 临时 Ghidra 项目/脚本/导出物只在 `Saved/AgentScratch/a-storage/`（`out/` 下 filestorage/geometry/exec 等目录与 `scripts/`）。
- 所有状态分级：`verified` 仅在 JSON 中逐条有 DLL + VA/RVA + 函数/分支/字符串证据；缺少直接静态证据的结论写为 `hypothesis_only` 或 `blocked`。
