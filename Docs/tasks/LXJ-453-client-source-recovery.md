# 任务卡：LXJ-453

> owner：`当前会话（研究/验收）；DeepSeek（后续按卡实现）`；执行级别：`L2 核心研究`。
> 状态：`in_progress`；基线提交：`06351c222730f461578c802f25a646d29dc08d85`。
> 用户已明确范围：**整个客户端**，不是仅兰州17＋玉门关19。
> 交接预算：≤15 行；完整清单和证据放研究区，工程只保留指针与结论。

## 唯一目标

从固定安装包 `Desktop/mx/MXCN_241028.exe` 重建独立、可复核的研究区，形成覆盖整个客户端的
源文件索引、PAK 条目索引、格式能力矩阵、数据/行为缺口账和 DeepSeek 实施任务卡；
**先证明资料完整，再授权 UE 实现，不把旧笔记或样例猜测当作完成。**

## 先读

- `Docs/workflow/current.json`、本卡、`Docs/NEXT-SESSION.md` 第 457–466 节（只读相关段）。
- `Docs/UE5-Knowledge/deepseek-agent-handbook.md`（只约束之后的 UE 实现）。
- 研究区 `C:\Users\tk\Desktop\moxiang-study\AGENTS.md` 与后续 `Docs/capability-report.md`。

## 允许修改

- `C:\Users\tk\Desktop\moxiang-study\`：新建研究工具、报告和本地提取产物；有自己的 git。
- 本工程仅 `Docs/tasks/LXJ-453-client-source-recovery.md`、`Docs/workflow/current.json`、
  `Docs/NEXT-SESSION.md` 及后续明确新增的研究交接文档。

## 禁止

- 不运行安装程序、不让原客户端联网、不修改桌面 `mx/MXCN_241028.exe`。
- 不操作 UE 编辑器/PIE/MCP，不重建地图，不替换正式资产，不修改现有 C++/配置/验收阈值。
- 不把旧韩服/台服/工具包字段与数值当作当前 CN2025 事实；跨版本只保留为冲突证据。
- 不用文件名相似代替引用证明；不把“已解包/已导出”写成“已还原/已验收”。
- 不删除历史日志或加白名单压零；全局 UE 日志门禁未处理前，后续 UE 实现卡不得开工。
- 同一问题两轮没有新证据即停；记录未知，禁止猜值。

## 执行块

1. **恢复基线**：只读完整解开 NSIS；记录安装包 SHA-256、5,031 文件清单、逐文件哈希与冲突。
2. **全包索引**：枚举每个 PAK 的记录、逻辑名、净载荷、哈希、重复/冲突；覆盖所有条目而非角色子集。
3. **格式与数据**：按 MOD/ANM/CHX/CHR、地图/STM/VCH、贴图/材质、特效、UI、音频、数据表、
   可执行模块分别建立 parser/decoder 状态；每条记录标 `decoded / partial / blocked / unsupported`。
4. **行为与协议**：从当前客户端可执行模块和资源引用还原类、字段、流程、网络消息与运行时规则；
   旧源码只辅助定位符号，必须回到当前二进制或当前数据复核。
5. **复刻资料包**：输出机器可读 manifest、coverage、conflicts、dependency graph 和人工入口；
   对每个玩法域生成“资料完成→转换→UE 实现→原作对照”的独立 DeepSeek 任务卡。
6. **派工门禁**：资料不足的卡保持 blocked；资料足够的卡也必须一次一个可观察目标、独立验收和回退。

## 当前块验收命令与期望（块 1–2）

```powershell
py C:\Users\tk\Desktop\moxiang-study\Tools\verify_baseline.py
# ARCHIVE_FILES: 5031/5031
# ARCHIVE_SHA256: e4435753c20b1254298311b520b776c4a0448b19b808615a74240772e1ad335b
# PAK_ENTRIES: <indexed>/<discovered>，两者相等
# CONFLICTS: 0（若非 0 则 BASELINE: CONFLICT，不得写成 PASS）
# BASELINE: PASS
```

## 进度：块 1–2 已完成

- 研究区提交：`845644a`；`BASELINE: PASS`，`ARCHIVE_FILES: 5031/5031`，`PAK_ENTRIES: 17752/17752`，`CONFLICTS: 0`。
- 包内重复名 0、包尾残留 0；跨 PAK 同名 621 组已单独入账。4 个 PAK synthetic/boundary tests 全过。
- 详见研究区 `Docs/capability-report.md`、`Docs/coverage.json`、`Docs/NEXT-SESSION.md` 第 1 节；载荷仍为 `unclassified`，不得据此派 UE 实现。

## 进度：块 3 已完成

- 研究区提交：`264223f`；全部 17,752 条 PAK 净载荷按包限定原路径落盘，共 1,875,977,778 bytes。
- 独立复算：`EXTRACTED_FILES: 17752/17752`、`MISSING_OR_BAD: 0`、`EXTRA_FILES: 0`、`EXTRACTION: PASS`。
- 路径安全与 PAK 边界共 7 tests 全过；ledger、源 PAK 哈希、原子写入及错误目标拒覆盖均有门禁。
- 本块只证明净载荷逐字节完整，不证明格式解码、引用闭合或 UE 可导入；下一步进入整格式恢复。

```powershell
py C:\Users\tk\Desktop\moxiang-study\Tools\verify_extraction.py
# EXTRACTED_FILES: 17752/17752
# EXTRACTED_BYTES: 1875977778
# MISSING_OR_BAD: 0
# EXTRA_FILES: 0
# EXTRACTION: PASS
```

## 进度：块 4A 已完成（统一 census＋四种格式结构层）

- 研究区提交：`4d3a6b0`；22,783 条统一身份逐条入账，连续重跑记录账本 SHA-256 均为 `c324e70b0b52fe056a2ae3221f8fa4981af3ccaaefd95b4c5c38b8cdd3711546`。
- MOD 5,107/5,107、ANM 4,053/4,053 容器边界通过且零解析失败，但数值/块载荷语义仍为 partial；CHX 1,119 decoded＋88 partial，CHR 232＋4（仅列表语法层）。
- 总计 decoded 1,351、partial 9,252、unclassified 12,180；17 tests 全过。87 个 CHX 模型/LOD 计数异常及 4 个 CHR 异常均保留，未清洗。
- 引用存在性/版本闭合、地图/图像/BEFF/BIN/音频/PE/协议与行为仍未完成，不得据此派 UE 实现。

```powershell
cd C:\Users\tk\Desktop\moxiang-study
$env:PYTHONPATH='Tools'; py -m unittest discover -s Tests -v
# Ran 17 tests ... OK
py Tools\format_census.py
# PAYLOAD_RECORDS: 22783
# PARSE_ERRORS: 0
# FORMAT_CENSUS: PASS
py Tools\summarize_inventory.py
# FORMAT_CENSUS: VERIFIED
# PAYLOAD_STATES: decoded=1351 partial=9252 blocked=0 unsupported=0 unclassified=12180
# COVERAGE: FORMAT_CENSUS
```

## 进度：块 4B 已完成（CHX/CHR 精确引用身份闭包）

- 研究区提交：`1433f34`；全量 1,443 个 CHX/CHR 共 23,977 次 MOD/ANM/MTL 引用，resolved/missing/ambiguous/unsupported=23,903/74/0/0。
- 7,655 条唯一已解析边、768 组重复边、0 循环；42 个被引用目标 basename 跨包碰撞组均由同包精确候选解析，无模糊替代。
- 26 tests 全过；连续两次报告与边账本 SHA-256 一致。coverage 门禁现验证固定源、22,783 分母、工具哈希、三份本地账本哈希/行数及状态求和。
- 本块只完成精确名称身份闭包，**引用总体仍 partial**：MTL→贴图、MOD 内部、地图/表/PE 依赖、运行时绑定与版本约束均未证明；74 个 missing 不得近似补齐。

```powershell
cd C:\Users\tk\Desktop\moxiang-study
$env:PYTHONPATH='Tools'; py -m unittest discover -s Tests -v
# Ran 26 tests ... OK
py Tools\reference_closure.py
# REFERENCES: 23977 resolved=23903 missing=74 ambiguous=0 unsupported=0
# REFERENCE_CLOSURE: PARTIAL
# REFERENCE_TOOL: PASS
py Tools\summarize_inventory.py
# FORMAT_CENSUS: VERIFIED
# REFERENCE_CLOSURE: VERIFIED PARTIAL resolved=23903/23977 missing=74 ambiguous=0
# PAYLOAD_STATES: decoded=1351 partial=9252 blocked=0 unsupported=0 unclassified=12180
```

## 进度：块 4C 已完成（DDS/TGA/TIF 严格容器＋全部像素面）

- 研究区提交：`d57625c`；7,135/7,135 图像逐条固定 SHA 复核后 decoded，35,773 面独立 RGBA8 与 Pillow 全字节一致，错误 0。
- 36 tests OK；严格报告/ledger SHA 为 `E80061180F6F92E0873D3112F18A0AAAAB4246E90563DBCF6588B0DA30749254` / `97dbb9a76479bfbf258d4ca8fe6cb6dcd8424d0b8cd8ef99b819a7f9e82fbf0e`。
- 有效 decoded/partial/unclassified=8,486/9,252/5,045，基础 census 仍为 1,351/9,252/12,180；颜色/透明度语义、MTL→贴图、转换、UE 导入与行为未证明。

```powershell
cd C:\Users\tk\Desktop\moxiang-study
$python='C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
$env:PYTHONPATH='Tools'; & $python -m unittest discover -s Tests -v  # Ran 36 tests ... OK
& $python Tools\image_census.py  # IMAGE_CENSUS: PASS；decoded=7135，errors=0
py Tools\summarize_inventory.py  # IMAGE_CENSUS: VERIFIED；EFFECTIVE decoded=8486，unclassified=5045
```

## 进度：块 4D 已完成（MTL 固定布局＋直接贴图闭包）

- 研究区提交：`b6c31fe`；108/108 MTL 通过 1,456-byte 固定布局、严格 CP949/NUL/零填充验收，语义仍 partial。
- 111 个直接贴图引用 resolved/missing=**46/65**（TGA 6/71、TIF 40/40）；65 个同 stem DDS 只记候选，直接边仍 missing，`runtime_binding=not_run`。
- 总闭包 resolved/discovered=**23,949/24,088**，missing=139、ambiguous/unsupported=0；基础 decoded=**1,459**，有效 decoded=**8,594**。
- 旧 74 个缺失 occurrence、92 个语法问题和 42 组旧碰撞完整保留；45 tests OK，两次全量生成的 9 份报告/账本 SHA-256 全同。
- 下一步继续地图/MOD-ANM 数值语义/BEFF-BIN/音频/PE；DDS 替换规则必须由 PE 函数/数据引用证明或否决，不凭同 stem 候选定案。

```powershell
cd C:\Users\tk\Desktop\moxiang-study
$python='C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
$env:PYTHONPATH='Tools'; & $python -m unittest discover -s Tests -v  # Ran 45 tests ... OK
& $python Tools\format_census.py       # MTL decoded=108 partial=0 errors=0；FORMAT_CENSUS: PASS
& $python Tools\reference_closure.py   # REFERENCES: 24088 resolved=23949 missing=139 ambiguous=0 unsupported=0
& $python Tools\summarize_inventory.py # EFFECTIVE decoded=8594；PAYLOAD decoded=1459；COVERAGE: FORMAT_CENSUS
```

## 进度：块 4E 已完成（MAP 严格文本语法＋直接引用闭包）

- 研究区提交：`dc8f4da`；72/72 MAP 通过严格 CP949、section/count/field/EOF 语法验收，coverage 为 **70 decoded＋2 partial**，语义仍全为 partial。
- 保留 3,091 object、2,026 light、192 zone 与 9 个显式 `HEIGHT_FIELD NA`；`211.map`/`25.map` 的 light 计数异常未清洗。
- MAP 直接引用 resolved/discovered=**3,204/3,226**，missing=22；STM 72/72、HFL 63/63，CHR/MOD 缺失不近似替代。
- 全源总引用 resolved/discovered=**27,153/27,314**，missing=161；基础 decoded/partial/unclassified=**1,529/9,254/12,000**，图像叠加有效值=**8,664/9,254/4,865**。
- 旋转字段未证明为四元数；transform/light/zone、STM/HFL/VCH/VCL 和运行时绑定仍待独立验收。
- 54 tests OK；连续全量重建 11 份输出逐字节一致，旧 CHX/CHR/MTL 引用、缺失、碰撞及 DDS candidate-only 回归完全一致。

```powershell
$env:PYTHONPATH='Tools'; & $python -m unittest discover -s Tests -v  # Ran 54 tests ... OK
& $python Tools\format_census.py       # MAP decoded=70 partial=2 errors=0；FORMAT_CENSUS: PASS
& $python Tools\reference_closure.py   # REFERENCES: 27314 resolved=27153 missing=161 ambiguous=0 unsupported=0；REFERENCE_TOOL: PASS
& $python Tools\summarize_inventory.py # MAP_CLOSURE: VERIFIED PARTIAL resolved=3204/3226 missing=22 NA=9；EFFECTIVE decoded=8664
```

- 下一步继续 STM/HFL 结构与 VCH/VCL 通道语义，再推进 MOD/ANM、BEFF/BIN、音频和 PE；不得把候选记录布局或同 stem DDS 当成已证明语义。

## 进度：块 4F 已完成（STM/HFL 固定结构＋VCH/VCL 原始记录＋STM 引用）

- 研究区提交：`d445261`；STM 72、HFL 64 仅 structure/coverage partial，VCH 64、VCL 73 仅 raw 四字节记录布局 decoded，语义全为 partial，parse error=0。
- 2,087 个 STM 材料项中 5 空、2,082 非空；46,086 个节点仅为启发式候选，不是顺序文法，非零 padding、pointer-like 值和 opaque tail 未猜语义。
- HFL→VCH 派生/实际记录数在 pack-qualified 同 stem 下 64/64 一致；STM 候选 position 数与 VCL 在 72 对中 71 对一致。`login.stm` 17,530 vs 20,131（差 2,601）及无 STM 的 `stvertexcolor.vcl` 均保留为例外。
- STM 直接贴图 resolved/missing/unsupported=**562/1,519/1**；`106_wall00.psd` 为 unsupported。1,519 个缺失只生成 DDS 候选（1,505 resolved、13 missing、1 ambiguous），不修补直接边。
- 五源全局 resolved/discovered=**27,715/29,396**，missing=1,680、ambiguous=0、unsupported=1；MAP 独立账仍 3,204/3,226、missing=22、NA=9，MTL 仍 46/111、missing=65。
- 基础 decoded/partial/unclassified=**1,666/9,390/11,727**，图像叠加有效值=**8,801/9,390/4,592**；75 tests OK，连续两轮 11 份输出 SHA-256 全同。

```powershell
cd C:\Users\tk\Desktop\moxiang-study
$python='C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
$env:PYTHONPATH='Tools'; & $python -m unittest discover -s Tests -v  # Ran 75 tests ... OK
& $python Tools\format_census.py       # STM/HFL partial=72/64；VCH/VCL decoded=64/73；FORMAT_CENSUS: PASS
& $python Tools\reference_closure.py   # REFERENCES: 29396 resolved=27715 missing=1680 ambiguous=0 unsupported=1；REFERENCE_TOOL: PASS
& $python Tools\summarize_inventory.py # STM_CLOSURE resolved=562/2082；SCENE_ACCEPTANCE HFL_VCH=64/64 STM_VCL_EXACT=71/72
```

- 下一块继续 STM 顺序文法/opaque 字段、HFL tile/高度、VCH/VCL 通道与颜色语义，再推进 MOD/ANM、BEFF/BIN、音频和 PE；DDS fallback 仍须 PE 函数/数据引用证明或否决。

## 进度：块 4G 已完成（HFL 扩展结构＋六源闭包＋独立截断校验）

- 研究区提交 `3c0c089`；HFL 64/64 为 coverage/structure/semantic=`partial/decoded/partial`，未把 float、cell 或运行时绑定猜成 decoded。
- 独立工具从原始偏移复算 15,857,216 floats、14,663 slots、3,346,432 cells；CP949 固定两组各 32 文件、60 个唯一整文件哈希，最后 cell 字节截断 64/64 拒绝。
- 六源 resolved/discovered=**27,715/36,053**，missing=8,337、ambiguous=0、unsupported=1；HFL 为 0/6,657、全 missing，DDS 直接边与 fallback 行均为 0。
- 基础 decoded/partial/unclassified=**1,666/9,390/11,727**，图像叠加有效值=**8,801/9,390/4,592**；80 tests OK，11 份生成输出及独立校验报告均两轮同 SHA-256。

```powershell
cd C:\Users\tk\Desktop\moxiang-study
$python='C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
$env:PYTHONPATH='Tools'; & $python -m unittest discover -s Tests -v  # Ran 80 tests ... OK
& $python Tools\format_census.py; & $python Tools\reference_closure.py; & $python Tools\summarize_inventory.py
# HFL_CLOSURE: VERIFIED PARTIAL resolved=0/6657 missing=6657 slots=14663 DDS_FALLBACK=not_run
& $python Tools\validate_hfl_structure.py  # HFL_TRUNCATION_REJECTIONS: 64/64；HFL_STRUCTURAL_VALIDATION: PASS
```

- 下一块继续 STM 顺序文法/opaque 字段、HFL float/高度与 cell 绑定、VCH/VCL 通道与颜色语义；资料不足的 DeepSeek 实现卡继续 blocked。

## 进度：块 4H 已完成（固定模块指令证据＋HFL float32→runtime Y）

- 研究区提交：`21f1ac0`；hash-bound 报告覆盖 15 个指令 range、47 条精确断言、5 类 unknown。
- HFL getter/emitter 以 `x + y * width` 读取 float32，emitter 原样写 vertex `+4`；`_CalcXZ@48` 只写 `+0/+8` 平面输出。字段更名为 `height_grid`，原 runtime Y 表示已解码。
- 高度单位/世界缩放/UE 转换、cell→材质绑定仍 unknown；STM 顺序文法及 VCH/VCL 通道两轮无新证据，按止损不猜值。
- 引用与覆盖总数不变；83 tests OK，13 份生成输出两轮同 SHA-256，2 份图像报告不变；未执行原客户端或操作 UE/PIE/MCP。

```powershell
cd C:\Users\tk\Desktop\moxiang-study
$python='C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'; $env:PYTHONPATH='Tools'
& $python -m unittest discover -s Tests -v  # Ran 83 tests ... OK
& $python Tools\scene_native_evidence.py --check  # NATIVE_EVIDENCE: CHECK_PASS ranges=15 assertions=47 unknowns=5
```

## 进度：块 4I 已完成（MOD 原生 reader 绑定＋非 F4 严格长度＋F4 止损）

- 研究区提交：`8961a3b`；固定 DLL 证据覆盖 26 个指令 range、76 条精确断言、6 类 unknown，marker→constructor→vtable→reader 已直接绑定。
- common reader 证明 `0x144+4*n` 前缀与 128-byte 名称槽；F1/F2/F3/F5 全量 21/21、8/8、8/8、147825/147825 长度严格相等，147,862 块零 mismatch。
- MOD `decoded` 仅限 container blocks，payload/semantic 仍 partial/unclassified。F4 保留 common prefix＋opaque tail；固定 DLL 只证明第二数组 8-byte stride，旧 ten-byte stride 等转录错误已撤回，不接受 residual fitting 或 mesh/bone 命名。
- ANM 原生 reader/consumer 尚未定位，工作字段名不升级为语义。88 tests OK，13 份生成输出两轮同哈希；7,135/7,135 图像重新严格解码通过，逐条像素记录哈希不变。
- 六源 resolved/discovered 仍为 27,715/36,053；未执行安装包/原客户端，未联网，未操作 UE/PIE/MCP。

```powershell
cd C:\Users\tk\Desktop\moxiang-study
$python='C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'; $env:PYTHONPATH='Tools'
& $python -m unittest discover -s Tests -v  # Ran 88 tests ... OK
& $python Tools\scene_native_evidence.py --check  # NATIVE_EVIDENCE: CHECK_PASS ranges=26 assertions=76 unknowns=6
& $python Tools\format_census.py; & $python Tools\reference_closure.py; & $python Tools\summarize_inventory.py
# FORMAT_CENSUS: PASS；REFERENCE_TOOL: PASS；IMAGE_CENSUS: VERIFIED decoded=7135/7135 surfaces=35773 errors=0
```

- 下一块定位并验证固定 CN2025 ANM 原生 reader/consumer；两轮无新证据则保留 unknown，转 BIN/BEFF、音频、UI、PE/协议。

## 进度：块 4J 已完成（ANM 原生消耗公式＋全量独立验收＋语义止损）

- 研究区提交：`0770196`；固定 DLL 新增九个 ANM 指令 range，证据总账为 **35 ranges / 155 assertions / 10 unknowns**，caller/constructor/outer reader/block factory/payload reader/post-read 链已绑定。
- 外层头 160 bytes、块固定头 152 bytes；`h` 为块固定 DWORD 时，payload=`152+24*h[1]+20*h[2]+36*h[3]+Σ(24+12*r[+8]+8*r[+12])`，原生顺序为 20/24/36-byte 数组再读可变记录，整文件精确 EOF。
- 独立原始字节验证 **4,053/4,053 records、236,993 blocks、448,418,500 bytes**；声明尺寸/块数/尾部/parser mismatch 全为 0，独立与生产 parser 各拒绝 **4,053/4,053** 个单字节截断。逐记录身份、哈希、尺寸与计数已入报告。
- ANM decoded 仅限物理消耗和边界；marker/header/zero/name 均为 corpus observations，NUL/CP949 为 parser policy。数值/通道、post-read transform 和保留字段仍 unknown，工作标签不升级；本轮无新语义证据，按止损停止。
- **94 tests OK**；ANM/native 两份报告 `--check` 均通过，SHA-256 分别为 `cc2659a3…a6a76dd8`、`0eea25f1…8741f3`。工程 preflight 实测 log problems=13,848、workflow/retro/handoff=0，仍因既有日志 blocked；未清理日志或放宽门禁。
- 未修改生产 ANM parser，未执行安装包/原客户端，未联网，未操作 UE/PIE/MCP。

```powershell
cd C:\Users\tk\Desktop\moxiang-study
$python='C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'; $env:PYTHONPATH='Tools'
& $python -m unittest discover -s Tests -v  # Ran 94 tests ... OK
& $python Tools\scene_native_evidence.py --check  # ranges=35 assertions=155 unknowns=10
& $python Tools\validate_anm_native.py --check  # ANM_NATIVE_VALIDATION: CHECK_PASS
```

- 下一块转 BIN/BEFF 固定结构、引用与原生 reader，再继续音频、UI、PE/协议；ANM numeric/channel semantics、MOD F4、STM/HFL-cell/VCH/VCL 无固定客户端新证据不重开。

## 进度：块 4K 已完成（BIN/BEFF/BEFL/BSAD 固定容器＋全量独立验收）

- 研究区提交 `c7a6932`；3,702/3,702 条逐条复核 SHA-256 后通过容器验收：BIN 424、BEFF 3,264、BEFL 3、BSAD 11，共 17,630,511 bytes。
- 布局：12-byte header（u32 timestamp、u32 field_a、u32 field_b）→ offset 12 起 `field_b` 字节编码载荷 → 2-byte trailer → 0–15 byte padding；文件大小严格 `14 + field_b + padding`。
- BEFF/BEFL 3,267/3,267 为 16-byte 对齐；BSAD 11/11 padding=0；BIN 286 对齐、138 零 padding，其中 87 条既不 16-byte 对齐也不是零 padding，原因未查明。
- 21 条空 BEFF 为 `field_a=1, field_b=0`、trailer=`0x0101`；`field_a` 语义未知。载荷 codec 仍 unknown：无明文引用 token，defLATE/LZSS/固定 XOR 均无结果；trailer 不匹配常见 CRC/Adler/Fletcher/MD5/SHA-1。
- 原生 reader 未定位：安装包缺少主客户端 exe，`MHClient-Connect.exe` 为加壳 stub；未逆向加壳器，也未把“找不到”写成“官方不可用”。
- 独立验证：`parser_mismatches=0`；1-byte 截断在 357 条无 padding 记录上全部拒绝，其余 3,345 条因 padding 长度不可独立认证而不可区分。
- 107 tests OK；census 基础 decoded/partial/unclassified=**1,666/13,092/8,025**，图像叠加有效值=**8,801/13,092/890**，分母仍 22,783。
- 本块未执行安装包/原客户端，未联网，未操作 UE/PIE/MCP。工程 preflight 仍被既有 UE 日志门禁 blocked，未清理日志或放宽门禁。

```powershell
cd C:\Users\tk\Desktop\moxiang-study
$python='C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'; $env:PYTHONPATH='Tools'
& $python -m unittest discover -s Tests -v            # Ran 107 tests ... OK
& $python Tools\validate_packed.py --check            # PACKED_VALIDATION: CHECK_PASS
& $python Tools\format_census.py                      # FORMAT_CENSUS: PASS；partial=13092 unclassified=8025
& $python Tools\summarize_inventory.py                # EFFECTIVE decoded=8801 partial=13092 unclassified=890
```

- 下一块转音频、UI、PE/协议与其他 unclassified 格式；BIN/BEFF 载荷 codec、`field_a`、trailer 用途、ANM 数值语义与 F4/STM/HFL-cell/VCH/VCL 无新固定客户端证据不重开。

## 进度：块 4L 已完成（WAV PCM 解码、MP3 帧结构与音频账）

- 研究区提交 `5bc7305`；分母 **481 / 54,524,356 bytes**：WAV 469、MP3 12。
- WAV 469/469 通过严格 RIFF/WAVE chunk 走查与 `RIFF size == file_size − 8`；467 条 decoded，2 条源异常保留 partial：
  `eff_max2.wav`（data 11,369 奇数且末尾无 pad）、`M170_Hit.wav`（data 3,183 奇数、缺 pad，后随 7 字节非 chunk 尾料）。
- PCM 采样全部解码：13,406,900 frames / 13,462,238 samples / 539.695960 s；8-bit 按规范无符号、16-bit 小端有符号。
- 独立复核：Python `wave` + `audioop` 与生产 numpy 逐条一致（参数/帧数/原始 PCM SHA-256/peak/RMS/mean），mismatch 0；WAV 单字节截断 469/469 拒绝。
- MP3 12/12 走完 Layer III 帧链，11 条 structure=decoded，共 60,043 frames / 69,169,536 samples / 1,483.727184 s，全部 CBR；
  `BG_Town3.mp3` 末帧被 0xFF 填充截断（truncated_final_frame=1），保留 partial。工具链无 MP3 PCM 解码器，MP3 只到帧结构。
- `Intro.avi` 实测为 MPEG program stream（1,751 pack、9,421 video PES、461 audio PES、117 sequence header/GOP），
  不是 RIFF/AVI；本块不解析，1 条保持 unclassified，留给视频/UI 块。
- 事件映射未运行：已解码文本格式中没有 `.wav/.mp3` 引用 token；引用只可能在 BIN/BEFF 载荷或可执行体中。
- 121 tests OK；census 基础 decoded/partial/unclassified=**2,133/13,106/7,544**，有效值 **9,268/13,106/409**，分母 22,783。
- 本块未执行安装包/原客户端，未联网，未操作 UE/PIE/MCP。工程 preflight 仍被既有 UE 日志门禁 blocked，未清理日志或放宽门禁。

```powershell
cd C:\Users\tk\Desktop\moxiang-study
$python='C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'; $env:PYTHONPATH='Tools'
& $python -m unittest discover -s Tests -v            # Ran 121 tests ... OK
& $python Tools\validate_audio.py --check              # AUDIO_VALIDATION: CHECK_PASS
& $python Tools\format_census.py                       # FORMAT_CENSUS: PASS；decoded=2133 partial=13106 unclassified=7544
& $python Tools\summarize_inventory.py                 # EFFECTIVE decoded=9268 partial=13106 unclassified=409
```

- 下一块转 UI（图像/脚本/布局）与视频/MPEG-PS（`Intro.avi` 的 pack/PES/sequence 结构），再 PE/协议；
  MP3 PCM 解码、音频事件映射、BIN/BEFF 载荷 codec、ANM 数值、MOD F4、STM/HFL-cell/VCH/VCL 无新固定客户端证据不重开。

## 进度：块 4M 已完成（UI 资源账＋MPEG-1 PS 视频结构）

- 研究区提交 `aefd159`；UI 分母 **877**＝565 decoded＋312 partial：547 张图像（2,148 个 RGBA8 表面，复用图像 census）、
  311 个 `.bin` 只到 packed 容器、10 CUR、1 ICO、启动器 5 个文本与 8/8 TGA 引用。
- `Intro.avi` 实测 MPEG-1 Program Stream：**20,238,336 bytes**、1,751 pack、9,882 PES（video 9,421/audio 461）、
  117 sequence+GOP、1,741 picture、2,233 audio frames；逐字节覆盖闭合；像素/PCM/GOP time-code 未解。
- **137 tests OK**；`Reports/ui-validation.json` / `Reports/video-validation.json` `--check` 均可复核。

```powershell
cd C:\Users\tk\Desktop\moxiang-study
$python='C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'; $env:PYTHONPATH='Tools'
& $python Tools\validate_ui.py; & $python Tools\validate_video.py
# UI_RECORDS: 877 DECODED: 565 PARTIAL: 312；PATCHER_REFS: 8/8；UI_VALIDATION: PASS
# PACKS: 1751 PES: 9882 video=9421 audio=461；VIDEO_VALIDATION: PASS
```

## 进度：块 4N 已完成（PE 模块结构、加壳边界与静态协议候选）

- 研究区提交 `67b99be`；PE 分母 **37 / 16,497,149 bytes**（4 EXE＋30 DLL＋2 ASI＋1 DES），178 section；
  142 导入 DLL / 5,994 导入函数 / 38,465 导出 / 464 资源条目 / 11 带签名。
- `MHClient-Connect.exe` 为加壳 stub（主客户端不在安装包内）；`GameGuard.des` 为保护型反作弊。
  协议只到静态字符串/导入：`MHAutoPatch` host `mx.down.moyoi.cn`，`INetwork` 为通用 WS2_32 IOCP 框架，
  `wire_format=unclassified`、`dynamic_validation=not_run`。
- **143 tests OK**；`python Tools\validate_pe.py --check` → `PE_VALIDATION: CHECK_PASS`。

## 进度：块 4O 已完成（地图辅助 TTB/BMHM/LM/AM2/LFG/OFG/PAL/TST）

- 研究区提交 `3e1cbba`；分母 **320 / 228,895,842 bytes**，decoded 198＋partial 122。
- TTB 109 全 1024×1024（114,294,784 cells）；BMHM 118 packed 容器；LM 73 全空；AM2 11（7×u32）；
  LFG 3 文本但声明比记录多 1；OFG 1,154/1,154 名称解析；PAL 声明 1000 实 559、直接 TGA 0/559、DDS 候选 366、缺失 193；TST 65 节×16 行。
- **154 tests OK**；`python Tools\validate_map_aux.py --check` → `MAP_AUX_VALIDATION: CHECK_PASS`。

## 进度：块 4P 已完成（UVW/TMP/CHI/CHT/INI/MANIFEST/BMP/DB）

- 研究区提交 `3fddfd0`；分母 **18**，decoded 16＋partial 2（两个加密 `MHCN.ini`）。
- UVW 6（2,790 条 20-byte 记录＋44,126 u32）、TMP 278,784 RGBA8、CHI 2、CHT 1、MANIFEST 2、BMP 1、DB 2（OLE 889 sectors）。
- **163 tests OK**；`python Tools\validate_small_formats.py --check` → `SMALL_FORMAT_VALIDATION: CHECK_PASS`。

## 进度：块 4Q 已完成（PAK 容器复核＋Miles 驱动 PE）

- 研究区提交 `f944d6d`；PAK 7/7 重走 92-byte header＋17,752 records，7 文件恰为 EOF，
  合计 1,875,977,778 payload / 1,876,814,681 file bytes，与既有 ledger 一致。
- Miles 驱动 7/7（`.m3d` 6＋`.flt` 1，948,736 bytes）PE32/x86 结构层 partial。
- **有效 unclassified 归零**：有效 census 9,508/13,275/0/0/0；基础 7,135 条 unclassified 全是 DDS/TGA/TIF，
  已由图像 census 覆盖（不改写基础扩展名状态）。**165 tests OK**。
- `python Tools\validate_pak.py --check`、`validate_miles_drivers.py --check` 均 CHECK_PASS。

## 进度：块 4R 已完成（HFL 同 stem DDS 候选闭包）

- 研究区提交 `e5c34ea`；HFL 6,657 个显式 `.tga` 直接边仍 0/6,657；同 stem `.dds` 候选
  **resolved 5,754**（same_pak_path 5,717＋cross_pak_unique 37）/ **missing 903**，不升级为直接边。
- `python Tools\validate_hfl_fallback.py --check` → `HFL_FALLBACK_VALIDATION: CHECK_PASS`；165 tests OK。

## 进度：块 4S 已完成（复刻资料包、域依赖图与派工门禁）

- 研究区提交 `7bc7889`；22,783 条按路径/PAK 规则分入 **14 域**（合计精确 22,783、4,399,769,938 bytes）。
- 输出：`Docs/replica-manifest.json`（域/状态/缺口/派工）、`Docs/dependency-graph.json`（12 条域→域边、
  36,053 次引用、`null.anm` 12,194 次单列）、`Docs/REPLICATION-PACKAGE.md`（人工入口）；
  生成器 `Tools/build_replica_package.py`，独立校验 `Tools/validate_replica_package.py`。
- 有效状态仍 **9,508/13,275/0/0/0**（基础 2,373/13,275/0/0/7,135 不改写）。
- 派工门禁：**ready 2**（`texture_import` 7,135 张图像；`wav_pcm_import` 467 条 WAV，排除 2 条源异常）；
  **blocked 9**（角色/怪物模型动画、特效、地图重建、UI 布局事件、MP3、音频事件、视频、数据表、协议），
  每个 blocked scope 绑定具体 gap id。
- **173 tests OK**；`build --check` / `validate --check` 均通过，校验器含 10 个负例；
  未解码新格式、未执行安装包/原客户端、未联网、未操作 UE/PIE/MCP。

```powershell
cd C:\Users\tk\Desktop\moxiang-study
$python='C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'; $env:PYTHONPATH='Tools'
& $python Tools\build_replica_package.py --check          # REPLICA_PACKAGE: CHECK_PASS
& $python Tools\validate_replica_package.py --check        # REPLICA_PACKAGE_VALIDATION: CHECK_PASS
```

## 进度：块 4T 已完成（派工卡与缺口卡；研究侧收口）

- 按 `replica-manifest.json` 的 `dispatch.ready` 写出两张**可执行** DeepSeek 任务卡：
  - `Docs/tasks/LXJ-454-texture-import.md`（`texture_import`，7,135 张 base surface → PNG → `UTexture2D`）；
  - `Docs/tasks/LXJ-455-wav-pcm-import.md`（`wav_pcm_import`，467 条 WAV → `USoundWave`，排除 2 条源异常）；
  - `Docs/tasks/LXJ-456-blocked-scopes.md`：9 个 blocked scope 的**缺口卡**，明确“不是实现卡”。
- 每张可执行卡都含：唯一可观察目标、逐项输入哈希（含研究区工具哈希）、官方 UE 机制三问
  （`UAssetImportTask`/`IAssetTools::ImportAssetTasks`/`UTextureFactory`/`USoundFactory`/
  `UTextureExporterPNG`/`USoundExporterWAV`，均给引擎源码文件:行）、可复制验收命令与精确输出、
  覆盖/盲区、两轮回退、≤15 行交接。
- 为写卡新增的**只读测量**（不改研究区资料）：
  - DDS 5,539 中 **4,757 条的 mip 链不完整**（UE 全链定义），是 Interchange 拒绝客户端 DDS 的实测原因；
  - 图像命名规则（PAK 桶＋目录＋文件名＋`__ext`）在 7,135 条上**零碰撞**、最长 48 字符；
  - 467 条可导入 WAV = **454 条 16-bit + 13 条 8-bit**；2 条排除项（`eff_max2.wav`、`M170_Hit.wav`）
    都是 8-bit；唯一立体声为 `Sound/character/ch_mob_respawn3.wav`；
  - `Reports/audio-records.jsonl` 的报告哈希是 **LF 归一化**值 `a949b32a…`，磁盘字节因 CRLF 为
    `bf5dbe21…`，两值都已写进卡；
  - 工程 `Tools/dds_to_png.py` 的 565 展开与研究 census（Pillow）不一致，抽样 41 个 DDS 哈希 41/41 不等，
    卡里禁止再用它冒充逐字节一致。
- 验证：`py Tools/preflight.py` 仍为 `PREFLIGHT: blocked`（既有 UE 日志门禁，本卡不处理、不删日志）；
  研究区 `build_replica_package.py --check`、`validate_replica_package.py --check` 通过；
  本块未执行安装包/原客户端、未联网、未操作 UE/PIE/MCP。
- **LXJ-453 研究侧到此收口**；工程侧先处理 `PREFLIGHT: blocked`，再按 LXJ-454 → LXJ-455 一张一张执行；
  9 个 blocked scope 在出现新原生证据前不得拆卡。

## 覆盖范围与盲区

- 覆盖：固定安装包可静态取得的文件与 PAK 条目，以及工具实际验证过的格式/行为。
- 盲区：安装包本身没有的服务端逻辑、后期热更、第三方服务器数据；动态行为若未实测标 `⚠️ 未验证`。
- “整个客户端”表示索引不得遗漏，不表示所有未知格式会在一块内自动解出；阻塞项必须进入缺口账。
- 当前全局 `preflight` 仍被既有 UE 日志门禁 blocked；本卡不触碰 UE，也不宣称工程恢复 ready。

## 止损

解包失败先保存 7-Zip 原始返回码和日志；PAK 解析失败保留偏移、前后字节和样本哈希。
同一格式两轮无新证据就标 blocked，交回研究负责人；不得跳过失败项后报告 100%。

## 交接

- 每块更新研究区 `Docs/NEXT-SESSION.md` 并提交研究区 git；工程同步本卡/current/NEXT-SESSION 后提交工程 git。
- DeepSeek 只读资料包和被派任务卡，不自由扩范围；完成后返回提交、文件、验收、偏差与风险（≤15 行）。
