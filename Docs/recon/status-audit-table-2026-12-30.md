# 逆向进度逐行表（status-audit 12 节配套表 · 2026-12-30）

> 性质：只读盘点配套表；不写盘解包、不运行原作/游戏/编辑器、不修改研究区。
> 主报告：[status-audit-2026-12-30.md](status-audit-2026-12-30.md)（12 节）。本表把主报告 12 节的 12 组内容逐对象抽成固定四列；时点/HEAD 与主报告一致：盘点时点 2026-12-30 00:48（Asia/Shanghai）；研究区 HEAD `17779c2`（块 4AF），工作区 clean；本工程基线 HEAD `3767e955`。
> 列固定：`逆向对象 | 当前档位 | 证据（命令/报告/哈希） | 未覆盖或残余风险`。档位只允许四个词，不含修饰语：
> - `verified`：能用已冻结数据/已提交记录直接复现，并经独立路径或机器台账交叉核对（只限证据列声明的层、样本与范围）；
> - `hypothesis_only`：解释与观测一致，但缺少消费端/运行时证据，不提升；
> - `blocked`：缺数据/缺访问/待 owner 决策，无法形成已验证结论；
> - `not_started`：工作尚未开始。
> 本表不做总体百分比、不用自评词；每个 `verified` 只对主报告与证据列写明的验收层成立，不外推到语义层、运行时层、UE 导入层或原作行为层。

| 逆向对象 | 当前档位 | 证据（命令/报告/哈希） | 未覆盖或残余风险 |
| --- | --- | --- | --- |
| 容器层（PAK） | verified | LXJ-669 `pak-index-validation.md`：7/7 PAK 声明条数=实际记录数=17,752；`end_offset==file_size`、记录头/名称/保留区逐项 17,752/17,752 通过、失败 0；与 `Reports/pak-entries.jsonl` 17,752 行逐字段 0 不一致。研究区 `Docs/coverage.json`：`baseline.pak_records` parsed/hashed 17,752、complete；`baseline.extracted_payloads` written/verified 17,752、missing_or_bad 0、verified。`Reports/cross-pak-collisions.json`：跨 PAK 同名 621 组，按包限定身份保留 | 容器层 verified 不覆盖 `BLK-001`（工程消费端期望的 manifest 哈希与 4AF 后研究区工作区文件不一致，见第 15 行）；不证明载荷语义；621 组跨 PAK 同名不自动判冲突 |
| .tga | verified | LXJ-684 `TGA_VERIFY: PASS`：`Character.pak#1001:fx02.tga` 6,188 B，SHA-256 `cfc09830f6f3c24a368d93d8534dfe62d65d9d3685d5fa6630d994d19b1321e5` → `fx02.png` 1,840 B，SHA-256 `3d0800f07b627d9a3e5675d76ce22f04a5b48a37c84eb21b34b820a6dbf6b5b8`；RGBA 32×64×4=8,192 B，RGBA SHA-256 `24f5d56f4d72399ae521940be09de10a0df4c58ecb7b387058eabd774692fffc`（与 census 一致）；Pillow 12.3.0。研究区图像 census：7,135/7,135 decoded（其中 TGA 521） | 语料只验严格容器 + 全部 RGBA8 像素面；alpha/颜色空间/运行时绑定/转换与 UE 导入未证；本工程只导出并验 1 个冻结样本；PNG 字节哈希依赖导出器 zlib 参数 |
| .chx | verified | LXJ-680 / LXJ-686 `LXJ686_RECHECK: PASS`：`chx_files=1,207`、`parse_errors=0`、`models=1,416`；列表语法层（研究区 `coverage.json`：CHX 1,119 decoded / 88 partial）；LXJ-680 明细集与 686 重跑 `detail_set_equal_680=true` | 仅列表语法层；models/motions 列表的语义、声明数与解析列表哪侧正确、运行时引用与加载未证；88 个文件各带 1 条声明不一致（见第 13 行） |
| .mod v2 网格 | verified | LXJ-671 `mod-format-validation.md`：3 个 v2 样本 H1/H2/H3 verified（96/96 mesh，声明=预测=2,760,248 B，EOF 精确）；LXJ-673 `mod-format-coverage-2.md`：联合 25 样本 H1/H2 25/25、H3 24/24 个含 mesh 文件（1,172/1,172 mesh）verified；全量扫描 5,107/5,107 可读、0 错误，version=2 2,427；对象 175,492 / 材质 24,817 / 顶点 2,253,434 / 面 2,409,344 与研究区 4AD 一致（`RESEARCH_CLAIMS_MATCH: True`） | 长度/边界仅为样本层独立验证（1,172 mesh；全量 5,107 只做结构扫描对照，未逐条重跑研究区全量测试）；顶点坐标、法线方向、索引合法性、UV 数值、材质 1444 B 字段语义、渲染均未证；`verified` 不外推到未覆盖的 flag/none 尾块之外的分支 |
| .mod v1 网格 | verified | LXJ-672 `mod-format-coverage.md`：v1 样本 `Character.pak#2776:jansang.mod` 28 B（0 对象）、`Character.pak#4076:null.mod` 526 B（mesh-only、0 材质）、`Map.pak#1147:58event_flag00.mod` 9,510 B（v1+physique+非 mesh）；LXJ-673：v1 12 样本（11 新 + 1 复用），联合 17 个 v1 文件 H1–H6 全 verified；全量 v1 2,680；v1/v2 唯一布局差异 = 骨记录 stride v1 32 / v2 44（H4 verified：8 个 v1 含 physique 文件、4,531 条骨记录，按 44 读会多 54,372 B 并越过声明帧尾） | 样本层；`v1 camera/camera_target`、`v1 纯 bone 无 mesh` 两层无样本（not covered）；语义、数值、权重全量普适、渲染未证 |
| .mod physique | verified | LXJ-673 H5 verified：16/16 含 physique 文件、29 个 physique mesh、17,443 条顶点 strip、18,043 条骨记录；`vertex_bind_issues=0`、`weight_range_issues=0`、`weight_sum_issues=0`、`binding_failures=0`；LXJ-672：4 样本 5 个 physique mesh、90 顶点记录、144 骨记录、失败 0；研究区 4AD 全量 1,052,323 次 bone 引用零失败（仅对照）；v1 stride 32 / v2 44 已验 | 样本层 29 mesh，未对全量 5,107 逐条重验；全量“非空 strip 权重和=1”不成立：`BLK-002` 2 条零权重 strip（`costume_wing_15.mod` 顶点 1313、2582，`bone_count=2`，`weights=[0.0,0.0]`），容差 0.001 未改；权重/绑定在引擎中的运行时语义未证 |
| .mod camera/camera_target | verified | LXJ-676 `mod-camera-full-coverage.md`：全量 8 个 camera + 8 个 camera_target 实例（8 文件 / 16 实例），H7 逐实例 verified（base 324 + tail 4 = declared 328，`frame_issues=0`）；8/8 文件 H1–H3 verified；输出 `CAMERA_FULL_VERDICT: verified` / `CAMERA_TARGET_FULL_VERDICT: verified` | 8 文件全为 v2，v1 camera/camera_target 无样本（H4 `not_exercised`）；只验结构与 4 B 尾长，尾值语义未解释（camera 尾=index+1、camera_target 尾全 0 仅记录）；投影/渲染/运行时绑定未证 |
| .mod 非 mesh（bone/light/camera/camera_target） | verified | LXJ-672/673 H6：非 mesh 固定尾长 bone 264 B、light 24 B、camera 4 B、camera_target 4 B，尾后精确到声明帧尾（LXJ-673：18/18 文件、553 个对象；LXJ-672：5/5 样本、四种尾长均实测）；全量 5,107 MOD 对象计数 bone 147,825 / light 21 / camera 8 / camera_target 8；camera_target 8 实例另由 LXJ-676 全部覆盖 | light 仅样本层（21 实例未逐实例全验）；bone 层级/变换/挂接语义、light 参数语义、运行时未证；H5 全量普适受 `BLK-002` 约束 |
| .mod plane | blocked | LXJ-672/673 全量 5,107 个 `.mod`、27,630 个 mesh 中 `(mesh_flag & 0xF)==3` 为 0：`plane_mods=0`、`plane_meshes=0`、`plane_count_positive_meshes=0`、`max_plane_count=0`；LXJ-673 25 样本 mesh_flag 低 nibble 全 0；H7 预测布局 `12 + 100×plane_count` 未实测 | 无样本可验，分支布局与语义全未证；需找到含该分支样本或外部手段（静态反汇编/运行时）另开任务；不猜测、不填 verified/hypothesis_only |
| .anm 块链 | verified | LXJ-678 `anm-full-structure-scan.md` H1/H3：4,053/4,053 `.anm`、236,993 块、10,640,560 条记录（position 2,455,338 / rotation 5,890,336 / scale 1,598,660 / animated 696,226）；marker/size/trailing/truncated/read_errors 全 0；86 个头部常量变体 | 只验结构/长度/块边界；块头字段命名来自尺寸约定，未由消费端确认；不证明运行时播放、时长/FPS、骨骼绑定、蒙皮；H2 见第 11、12 行 |
| .anm 全量 | verified | LXJ-678 H1/H3 覆盖 4,053/4,053（0 读取错误）；LXJ-679 `anm-zero-keyframe-files.md`：8 个零关键帧文件（27 空块、0 记录、size=152、精确 EOF、单块 2/多块 6、last=0 2/last>0 6）结构分类 verified；LXJ-677 5 样本结构抽验；`coverage.json` ANM 4,053/4,053（容器层 partial） | H2 预注册常量（全量 first=0、key_step=1）被 86 个变体证伪，`Pet.pak#23` 3,496 条 u32 越界 → H2 = hypothesis_only；rot/pos/scale 命名未由消费端确认；播放/时长/FPS/绑定语义未证；全量结构扫描不等于全量语义 |
| .anm 哨兵（`p_tigerbaby_07.anm` `first=0xFFFFFFFF`） | hypothesis_only | LXJ-686 `replica-ready-686-final-verdicts.md` / LXJ-678：`Pet.pak#23:p_tigerbaby_07.anm` 载荷 87,008 B，SHA-256 `03e751c1c7a37253a21dc8772dc08b642e0b6d3ae1d70c266576c596d7f8fe2a`；first=4294967295、last=74；45 块、3,496 条（position 1,064 / rotation 2,432 / scale 0 / animated 0）；帧字段 min 0 / max 74，tick 0..12000；u32 `[4294967295,74]` 越界 3,496/3,496，s32 `[-1,74]` 越界 0；全语料仅此一例；`LXJ686_RECHECK: PASS`；`anm_outer_reader` 135 条指令内无边读/比较/哨兵特判（窄结论 verified）；辅助源码按无符号 DWORD 读取 | 无消费端/运行时证据证明 `0xFFFFFFFF` 被当作 `-1` 哨兵及其对播放/裁剪的语义；`first_frame` 的播放用途、`key_step` 语义未证；u32/s32 两种读法只是算术差别，不构成语义证明；不提升、不修数据 |
| .chx 缺失/声明不一致 | verified | CHX 88 条声明不一致：1,207 `.chx`、0 解析异常、1,416 models；88 个文件各 1 条：87 `model_count_mismatch`（85 条 declared 1/parsed 3；2 条 declared 5/parsed 6：Titan#140/#141）+ 1 `motions_count_mismatch`（Effect#1610，declared 1/parsed 0）；明细集与 LXJ-680 完全一致（`LXJ686_RECHECK: PASS`）。缺失引用：48 个缺失 `.anm` 引用全部溯源（57 occ / 34 CHX / 42 model / 4 PAK；token 22,020 / distinct 3,722 / resolved 3,674 / missing 48）；`chx-missing-anm-refs.md` H2/H3 verified | 只证存在性、构成与静态分类；不一致成因、哪侧正确、合法性、运行时影响、缺失成因（删除/改名/漏打包）与加载回退/报错均未证；不修源数据、不改期望、不补文件；`92 vs 88` 口径已澄清（CHX+CHR vs CHX-only） |
| 同名 basename | verified | LXJ-681 `anm-duplicate-basenames.md`：21 组 / 43 成员（20×2 + 1×3）；SHA 5 组全同 / 15 组全异 / 1 组混合（`titan_portal.anm`）；18 组被引用、3 组未引用；47 occ / 36 CHX / 38 model；H1/H2/H3 verified | 仅静态分类 verified；运行时 PAK 搜索顺序/选中成员、SHA 相同是否语义等价、重复成因未证；仅登记、不合并资产 |
| BLK-001（manifest 哈希 / EOL 口径） | blocked | `Docs/blockers.md:3-82`：`Tools/replica_map_convert.py` 期望研究区 `Docs/replica-manifest.json` SHA-256 `96bfea439d824d8282a3c02e31589dc0c439aa708f0b9696b29b5131a39c6a4a`（4AD 版 CRLF）；4AF 后研究区工作区文件 `883c4cfb25d84f682a00ce32d8c25912931663c8c99d1d871a4d3646d6bf1e08`；HEAD git blob（LF）`cee0baeb…`；研究区 `core.autocrlf=true`、2,442 行 CRLF、无 BOM；需同步检查 `Tools/replica_texture_import.py:62`、`replica_wav_import.py:93`、`replica_model_gltf.py:89`、`Tools/next_task.py:31` | 保持 open、未修、期望值未改；需 owner 决定口径（审查 4AF 变更后更新期望，或统一换行策略）；只影响工程侧 manifest 消费门禁，不影响容器层 verified |
| BLK-002（H5 权重和长尾例外） | blocked | `Docs/blockers.md:97-123`：全量 5,107 `.mod` 可读、parse_errors=0；仅 2 条零权重 strip：`costume_wing_15.mod` 顶点 1313、2582，`bone_count=2`，`weights=[0.0,0.0]`；其余指标 0 问题；样本级 H5 与 63 个 physique mesh verified；0.001 容差未改 | 保持 open、未修、未放宽容差；全量“权重和=1 无长尾例外”不成立；`[0.0,0.0]` 是否合法、未绑定顶点含义、加载器/蒙皮如何处理未证；需反汇编 `SS3D+ForMuk.dll` 加载/蒙皮路径或运行时观察 |
| 最小提取（三格式冻结样本→临时目录） | verified | LXJ-683 `MOD_VERIFY: PASS`：`Character.pak#6628:w_face01.mod` 7,220 B，SHA `a8d7d180…c2eead` → `w_face01.mod.obj` 19,678 B（SHA `0f117e98411e65139033d8f3ff2c75b97207d01e650ad0f0d24fbddbbd5b48c5`）+ `.mtl` 119 B（`2d3004b96517a67d24c1bdc9f408386956524c46a8186a61734a07d5e9847aea`）+ manifest 3,417 B（`c728a7144897663cefdf2f07681c5597f30701220db539a5b00b8024d6d9036e`）；LXJ-684：`fx02.tga` 6,188 B → `fx02.png` 1,840 B（`3d0800f0…`）+ manifest 1,177 B（`b4e0490caadbc180d297e2e1e30c7e06dcf627aeb3ee5acb7044a4f2d367d7f6`）；LXJ-685：`monster.pak#247:l807_07.anm` 25,120 B，SHA `f5ce2ed7…c9f0bac` → `l807_07.anm.gltf` 32,715 B（`03d07a9a8cb8af91941725a24aa72a1dcafb6dd3c099d5b01b1d8e9f88ab5167`）+ manifest 14,487 B（`0cc5bd9e3ae0fecea71214004af301f4bec1b3bec288f62a4192be05f2a8b3ae`）；导出位置 `%TEMP%\lxg-replica-ready\` 下子目录 `lxg683` / `lxg684` / `lxg685`（7 个文件）；`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0` / `ORIGINAL_PAYLOAD_FILES_WRITTEN: 0` | 各格式仅 1 个冻结样本；导出为自定 canonical 容器（OBJ+MTL / PNG / glTF），不是原字节再导出；未进入批量提取；MOD 只导出 v2 mesh（无 physique、无非 mesh/plane）分支；TGA 仅 RGBA8 样本；ANM 是 position/rotation 通道结构投影（不含渲染语义） |
| 消费端打开（独立工具打开三样本导出物） | verified | LXJ-683：trimesh 5.2.6 + numpy 2.3.5 打开 OBJ → Trimesh `w_face01` 127 v / 202 f / 127 uv / 127 n / 2 groups，bounds 一致，顶点/UV/法线/面 canonical 哈希与报告一致（`MOD_VERIFY: PASS`）；LXJ-684：Pillow 12.3.0 打开 PNG（RGBA 32×64 单帧、`verify()` CRC）并在内存打开原 TGA（RGB 32×64）→ RGBA 字节与 SHA `24f5d56f…` 一致（`TGA_VERIFY: PASS`）；LXJ-685：Khronos glTF Validator 2.0.0-dev.3.10 + Node v26.13.1 → errors=0/warnings=0/infos=51（NODE_EMPTY）/hints=0，51 节点、1 动画、35 通道（translation 10 / rotation 25）、735 关键帧、21 帧（ticks 160..3360），canonical 哈希一致（`ANM_VERIFY: PASS`） | “消费端”仅指独立第三方工具（trimesh / Pillow / glTF Validator + Node），不是原作引擎；3 个样本 PASS 不外推到其他样本/分支；导出物规范符合性 ≠ 原版消费者行为一致 |
| 原作引擎消费端打开（加载/播放） | not_started | 未运行原作 exe/dll/游戏；各卡记录 `READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；仅有静态证据：研究区 `Reports/ghidra-anm-channels.json`（ANM 消费端 stride：rotation 24 / translation 20 / scale 36，记录 +4 int32 时间键）、`Reports/scene-native-evidence.json`（`anm_loader_call_site`、`anm_outer_reader`）、`Reports/model-animation-semantics.json`；未做 UE 导入 | 未开始：未运行原生加载器、无动态加载/播放/渲染/蒙皮/材质绑定验证；ANM 第四轨、`first_frame` 用途、循环/时长/FPS 未证；主客户端受 Themida 保护，动态网络路径 blocked |
| 运行/原版对照 | not_started | 主报告 §4、§10：未运行原作程序；未启动编辑器；未做 UE 导入/重建；未做原版与复刻运行时行为对照；研究区 `runtime_binding` 类项为 not_run/blocked；`REPLICATION-PACKAGE.md` 的 7 个 ready scope 均带前置条件 | 全部运行时/原版行为对照未开始；网络协议/主客户端（Themida）对应路径 blocked；本表不给任何运行时结论 |

档位分布（20 行）：`verified` 14 行（第 1–8、10–11、13–14、17–18 行）· `hypothesis_only` 1 行（第 12 行）· `blocked` 3 行（第 9、15、16 行）· `not_started` 2 行（第 19–20 行）。

## 复现与核对命令

```powershell
cd C:\Users\tk\Desktop\lingxujie
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Saved\AgentScratch\lxj683_verify_mod.py    # 期望 MOD_VERIFY: PASS（exit 0）
& $py Saved\AgentScratch\lxj684_verify_tga.py    # 期望 TGA_VERIFY: PASS（exit 0）
node Saved\AgentScratch\lxj685_verify_anm.js     # 期望 ANM_VERIFY: PASS（exit 0）
& $py Saved\AgentScratch\lxj686_recheck.py       # 期望 LXJ686_RECHECK: PASS（exit 0）
```

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Tools/preflight.py            # 期望 PREFLIGHT: ready
bash Tools/log_scan.sh           # 期望 RESULT: 0
bash Tools/audit_tooling.sh      # 期望 RESULT: clean
git -C C:\Users\tk\Desktop\moxiang-study status --porcelain   # 期望为空
```

## 边界

- 本表是主报告 12 节的逐对象抽出版；数字/结论直接引自主报告及其中列出的报告与机器台账，本表未新增逆向分析、未重跑研究区全量验收器。
- 四个档位词之外的限定（样本层/全量对照/仅静态等）只写在证据与残余风险列，不写进档位列。
- `BLK-001`/`BLK-002` 保持 open，不修；`0xFFFFFFFF` 哨兵保持 `hypothesis_only`；CHX 88 保持 `verified`（仅存在性与构成）。本表不开启批量提取、不运行游戏/编辑器。
