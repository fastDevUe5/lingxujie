# 逆向进度客观盘点（2026-12-30）

> 性质：只读盘点报告；不写盘解包、不运行原作/游戏/编辑器、不修改研究区。
> 盘点时点：2026-12-30 00:48（Asia/Shanghai）。研究区 `C:\Users\tk\Desktop\moxiang-study` HEAD `17779c2`（块 4AF），工作区 `git status --porcelain` 为空；本工程 HEAD `1f12e58c`。
> 判读规则：只列计数、文件、判定和原话边界；**不给总体百分比，不做自我评价**。一个格子的 `decoded` 只代表该格所在验收层，不外推到语义层、运行时层、UE 导入层或原作行为层。
> 证据来源：研究区 `Docs/coverage.json`（本次只读脚本 `Saved/AgentScratch/status_audit_extract.py` 重读）、`Docs/capability-report.md`、`Docs/REPLICATION-PACKAGE.md`；本工程 `Docs/recon/` 各报告、`Docs/blockers.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 730 节。各项历史 PASS 记录来自对应报告；本次只读重算仅覆盖 `coverage.json` 计数与工作区/提交状态。
> 逐行配套表（LXJ-688）：[status-audit-table-2026-12-30.md](status-audit-table-2026-12-30.md) —— 固定四列（逆向对象 / 当前档位 / 证据 / 未覆盖或残余风险）、档位只用 `verified` / `hypothesis_only` / `blocked` / `not_started`，20 行逐对象列出。

## 1. 基线层（解包 / 索引 / 落盘）

| 层 | 分母 | 已有记录 | 状态 | 来源 |
| --- | ---: | --- | --- | --- |
| 固定源 | 1 个安装包 | `MXCN_241028.exe`，SHA-256 `e4435753c20b1254298311b520b776c4a0448b19b808615a74240772e1ad335b` | 固定 | capability-report.md:3 |
| NSIS 静态解包 | 5,031 文件 / 2,523,792,160 B | 5,031 / 全字节 | complete | capability-report.md:20 |
| 逐文件身份 | 5,031 | 大小+SHA-256+32-byte magic 5,031 | complete | `Reports/archive-files.jsonl` |
| PAK 容器 | 7 / 17,752 records | parsed 17,752、hashed 17,752、status complete | complete | `coverage.json baseline.pak_records` |
| PAK 净载荷落盘 | 17,752 / 1,875,977,778 B | written 17,752、verified 17,752、missing_or_bad 0、extra_files 0、status verified | verified | `coverage.json baseline.extracted_payloads` |
| 包内重名/冲突/尾残 | 17,752 | 重复组 0、歧义冲突 0、包尾残留 0 | complete | capability-report.md:23 |
| 跨 PAK 同名 | 17,752 | 621 组，按包限定身份保留 | complete，非自动冲突 | `Reports/cross-pak-collisions.json` |

PAK 分母：Character 7,102；Effect 1,729；Map 4,381；monster 3,235；NPC 422；Pet 619；Titan 264（capability-report.md:28）。

## 2. 统一格式分母（基础 census，22,783 = 5,031 散文件 + 17,752 PAK 净载荷）

数字取自 `coverage.json` 的 `payload_formats` 基础字段（逐扩展名）与 `format_census.totals`。

| 域 / 格式 | 数量 | decoded | partial | blocked | unsupported | unclassified | 该格验收层 / 备注 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| MOD 二进制容器 | 5,107 | 0 | 5,107 | 0 | 0 | 0 | 结构层走完；容器边界 decoded 不进总状态，载荷语义仍 partial |
| ANM 记录容器 | 4,053 | 0 | 4,053 | 0 | 0 | 0 | 同上；外层 160 B + 块链结构已解 |
| CHX 角色/效果组合 | 1,207 | 1,119 | 88 | 0 | 0 | 0 | 列表语法层；88 个文件各 1 条声明数量不一致 |
| CHR 场景/角色记录 | 236 | 232 | 4 | 0 | 0 | 0 | 列表语法层 |
| MTL 固定布局 | 108 | 108 | 0 | 0 | 0 | 0 | 固定布局 + 贴图引用语法 |
| MAP 固定文本语法 | 72 | 70 | 2 | 0 | 0 | 0 | 2 个源语法异常保留 partial |
| STM | 72 | 0 | 72 | 0 | 0 | 0 | struct-decode=0；72 条 partial |
| HFL | 64 | 0 | 64 | 0 | 0 | 0 | `structure_decoded=64`，基础状态 decoded=0/partial=64 |
| VCH | 64 | 64 | 0 | 0 | 0 | 0 | 仅 raw record 层 |
| VCL | 73 | 73 | 0 | 0 | 0 | 0 | 仅 raw record 层 |
| DDS | 5,539 | 0 | 0 | 0 | 0 | 5,539 | 基础扩展名状态 unclassified；图像 census 另计 |
| TGA | 521 | 0 | 0 | 0 | 0 | 521 | 同上 |
| TIF | 1,075 | 0 | 0 | 0 | 0 | 1,075 | 同上 |
| BEFF | 3,264 | 0 | 3,264 | 0 | 0 | 0 | 固定容器层 |
| BEFL | 3 | 0 | 3 | 0 | 0 | 0 | 固定容器层 |
| BSAD | 11 | 0 | 11 | 0 | 0 | 0 | 固定容器层 |
| BIN | 424 | 0 | 424 | 0 | 0 | 0 | 固定容器层 |
| WAV PCM | 469 | 467 | 2 | 0 | 0 | 0 | 2 个源异常保留 partial |
| MP3 | 12 | 0 | 12 | 0 | 0 | 0 | 基础只验到帧链；PCM 有效覆盖另计 |
| AVI（实为 MPEG-1 PS） | 1 | 0 | 1 | 0 | 0 | 0 | 基础 partial；像素/PCM 有效覆盖另计（见下方口径差异） |
| CUR/ICO/TXT/OPT/VER/CFG | 10/1/5/1/1/1 | 19 | 0 | 0 | 0 | 0 | 小格式整格式验收 |
| EXE/DLL/ASI/DES | 4/30/2/1 | 0 | 37 | 0 | 0 | 0 | PE 结构层 |
| 地图辅助 TTB/BMHM/LM/AM2/LFG/OFG/PAL/TST | 109/118/73/11/3/3/1/2 | 198 | 122 | 0 | 0 | 0 | TTB/LM/AM2/OFG/TST decoded；BMHM/LFG/PAL partial |
| 其他小格式 UVW/TMP/CHI/CHT/INI/MANIFEST/BMP/DB | 6/1/2/1/3/2/1/2 | 16 | 2 | 0 | 0 | 0 | 2 个 partial 为 INI |
| PAK 容器（7 个文件） | 7 | 7 | 0 | 0 | 0 | 0 | 容器层 |
| Miles 驱动 .m3d/.flt | 6/1 | 0 | 7 | 0 | 0 | 0 | PE 结构层 |
| **基础 census 合计** | **22,783** | **2,373** | **13,275** | **0** | **0** | **7,135** | `coverage.json format_census.totals`（parse_errors 0） |

口径差异登记：`capability-report.md` 第 53 行格式表把 AVI 记为 decoded=1，但第 64 行基础合计 decoded 2,373 与 `coverage.json payload_formats['.avi']`（decoded=0、partial=1）一致；本表以 `coverage.json` 为准。该差异只影响 AVI 一格的基础层归类，不影响有效覆盖。

## 3. 有效覆盖（基础 census 之上叠加已验证格式/像素/音频/CMHFile 验收）

来源：`coverage.json effective_format_census.totals` 与 `Docs/REPLICATION-PACKAGE.md` 域清单。

| 域 | 记录 | 字节 | 有效 decoded/partial/blocked/unsupported/unclassified | 域状态 |
| --- | ---: | ---: | --- | --- |
| `character` 角色/武器/动作 | 7,102 | 680,121,903 | 7,101/1/0/0/0 | partial |
| `monster` 怪物 | 3,235 | 208,159,853 | 3,150/85/0/0/0 | partial |
| `npc` NPC | 422 | 40,822,023 | 422/0/0/0/0 | decoded |
| `pet` 宠物 | 619 | 54,560,416 | 619/0/0/0/0 | decoded |
| `titan` 泰坦 | 264 | 25,410,534 | 262/2/0/0/0 | partial |
| `effect` 特效 | 4,996 | 233,348,382 | 4,995/1/0/0/0 | partial |
| `map` 地图/场景 | 4,604 | 857,036,183 | 4,477/127/0/0/0 | partial |
| `ui` 界面/启动器 | 878 | 318,932,191 | 877/1/0/0/0 | partial |
| `audio` 音频 | 493 | 54,591,672 | 491/2/0/0/0 | partial |
| `video` 视频 | 1 | 20,238,336 | 1/0/0/0/0 | decoded |
| `data` 数据表 | 113 | 12,114,828 | 113/0/0/0/0 | decoded |
| `modules` 程序模块/协议 | 44 | 17,305,485 | 2/42/0/0/0 | partial |
| `installer` 安装器残留 | 5 | 313,451 | 2/3/0/0/0 | partial |
| `packages` PAK 容器 | 7 | 1,876,814,681 | 7/0/0/0/0 | decoded |
| **有效合计** | **22,783** | **4,399,769,938** | **22,519/264/0/0/0** | — |

标注：基础 census 的 7,135 条 unclassified 全部是 DDS/TGA/TIF，以图像 census 的 7,135 条 decoded 叠加；MP3 12 条与 Intro.avi 1 条以 PCM/像素验收叠加为 decoded；基础 census 本身不改写（capability-report.md:49-54、65-76）。

## 4. 行为域与语义层状态（研究区能力矩阵原话边界）

| 域 | 状态 | 已证明 / 已记录 | 未证明 / 未做 |
| --- | --- | --- | --- |
| 角色、怪物、NPC、宠物、泰坦 | partial | 包条目全入账；六源直接引用 27,715/36,053；MOD 5,107/5,107（27,630 mesh、147,825 bone、2,409,344 faces、2,253,434 vertices；材料块 1,444 B/10 贴图槽）；ANM 4,053/4,053（rotation/position/scale/第四轨 morph 数组）；Physique 1,052,323 次 bone 引用零失败；reader/consumer 见 `Reports/model-animation-semantics.json`、`Reports/ghidra-anm-channels.json`、`Reports/scene-native-evidence.json` | 8,337 次缺失、1 个 unsupported；材质/贴图身份绑定未证；运行时渲染/播放未执行；`character_model_animation` ready 带前置条件 |
| DDS/TGA/TIF 图像 | decoded（仅严格容器 + 全部 RGBA8 像素面） | 7,135/7,135；35,773 面 Pillow 字节一致；MTL 46/111、STM 562/2,082、HFL 0/6,657 直接贴图已解析；HFL 另有 5,754/6,657 同 stem DDS 候选观察 | MTL 65 + STM 1,519 + HFL 6,657 个直接缺失、1 个 PSD；DDS 替换假设、透明度/颜色空间、运行时绑定、转换与 UE 导入均未证 |
| 全部地图 | partial | MAP 72：70 decoded + 2 源语法 partial；`rotation_4`=axis+radian，固定 Executive 代码 row-vector `S*R*T`（`0x6500b370`/`0x6500fb80`/`0x6500f630`）；STM 72/72 EOF + 4 B 零 trailer；HFL 64/64（fFaceSize=100、facesPerTile=4、tile=400；tile 低 14 位槽/高 2 位方向，越界 0）；VCH/VCL 4 B `0xAARRGGBB`（alpha=0xFF）；VCL 72/72 与 STM 顶点色字节匹配，另有 1 个 orphan VCL 保留；HFL 纹理表 0x82 条目（2 B 前缀 + 128 B 路径） | 直接引用缺失使引用闭合仍 partial（MAP 22、STM 1,519 + 1 PSD、HFL 6,657；PAL 193 缺失/366 DDS 候选）；HFL `.tga` 只有同 stem DDS 候选、不升级身份；VCH 可选 +0x9c 处理器未解码；TTB/LFG/OFG/PAL/TST 语义、碰撞体语义、运行时/UE 重建未做；`map_rebuild` ready（2 个源语法异常 MAP 排除） |
| 特效 | partial（BEFF/BEFL 载荷全解码，语义未解） | CMHFile 编解码器解码 3,264/3,264 BEFF + 3/3 BEFL（含 35 个 15042016 BEFF）；3,264 固定容器逐条验收；文本 Effect 脚本；5,844 个 `#SOUNDNUM` 全部指向 SoundList ID（399 个唯一） | effect 时间轴/粒子/网格/材质语义、effect 引用完整闭包、运行时 |
| UI / 输入 / 相机 | partial | 877 条 UI 分母；CMHFile 解码 220/220 个 InterfaceScript `.bin`（含 65 个 15042016，载荷为脚本文本）；547 图像、2,148 表面；启动器 8/8 图像引用闭合；10 CUR + 1 ICO 严格几何 | 窗口层级/事件/布局语义、字体渲染、键位、相机、运行时绑定 |
| 音频 | partial | 469 WAV（467 decoded + 2 源异常）PCM 全部解码；12 MP3 PCM canonical 69,162,525 samples，mpg123 独立波形最大差 2.358e-06；SoundList.bin 1,675 SNDIDX（490 解析到 WAV/MP3、918 null、267 缺失）；5,844 个 BEFF `#SOUNDNUM` 全部命中 SoundList ID | 267 个缺失源文件；循环/音量/空间规则、运行时加载顺序与绑定 |
| 视频 / MPEG-1 PS | decoded（像素 + Layer II PCM） | Intro.avi 20,238,336 B 逐字节覆盖；1,747 帧 720×540（I/P/B=117/466/1,164）与 1,747 picture 逐项相符、0 damage；2,233 Layer II frames / 2,572,416 samples，mpg123 最大差 8 LSB；GOP time code 116/117 在 1 帧内 | frame→picture 的 PTS 级绑定、2 个 timecode 离群、运行时播放/A-V 同步/循环、UE 呈现规则 |
| 数据表 / 任务 / 文本 | decoded（全部 BIN 载荷已解；表语义/运行时未解） | 424 BIN 容器逐条验收；CMHFile 解码 424/424 BIN（含 110 个 15042016 BIN，其中 35 个 Resource 表）；110 个 Resource 表列画像 1,073 列/137,413 行；CHI 72 行、CHT 5 组、UVW 2,790 条、TMP 278,784 RGBA、VC90 manifest 2 条 | 逐文件表 schema、逐字段/跨表语义、UVW u32/TMP 网格语义、运行时加载规则（`table_schema`/`runtime_binding` blocking） |
| 小格式 / 安装器残留 | partial（header/grammar） | 18 条小格式 decoded 16 + partial 2；BMP 191×290；OLE DB 889 sectors；两个 MHCN.ini 不透明 | INI 加密载荷、OLE 流、BMP/DB 运行时用途 |
| 可执行模块 / 协议 | partial（PE 结构层）／协议 static_candidates_only | 37 个客户端/System PE：4 EXE + 30 DLL + 2 ASI + 1 DES；+7 Miles 驱动 `.m3d/.flt`；142 导入 DLL / 5,994 函数 / 38,465 导出；11 签名；2 加壳/保护；`MHAutoPatch` 静态 host `mx.down.moyoi.cn`，`INetwork` WS2_32 IOCP；块 4Z：11 个游戏/引擎模块无 zlib/通用压缩导入或签名，无 `SoundList`/`.beff`/`BEFF`/`BEFL`/`.bin`/`BSAD` token（仅 FreeImage/MHAutoPatch 带 zlib）；块 4AA（DIE 4.0.0）：`MHClient-Connect.exe` 受 Themida/WinLicense (1.XX-2.XX) 保护、`GameGuard.des` 为 UPX (3.08) [NRV, brute]（UPX 5.3.1 拒绝解包），其余 39 个无保护签名 | 无明文主客户端（唯一候选受 Themida 保护、是否完整未证明）、加壳载荷未解、opcode/wire format、函数/RVA 语义、驱动音频行为、动态抓包与行为验证；载荷 reader 已被 4Z 排除在固定模块之外 |
| 服务端 / 热更 | 不在安装包覆盖内 | 无 | 只能显式列为盲区，不能从客户端补写成事实 |

## 5. 引用闭包与原生证据（研究区已运行验收）

| 指标 | 数值 | 状态 |
| --- | --- | --- |
| SOURCE_RECORDS / PARSE_ERRORS | 1,759 / 0 | — |
| REFERENCES | 36,053：resolved 27,715、missing 8,337、ambiguous 0、unsupported 1 | REFERENCE_CLOSURE: PARTIAL |
| UNIQUE_EDGES / DUPLICATE_GROUPS / CYCLIC_COMPONENTS | 8,636 / 1,058 / 0 | — |
| MTL_TEXTURES | discovered 111、missing 65、resolved 46；DDS 候选 65 observations / candidate_resolved 65 | — |
| STM_REFERENCES | discovered 2,082、missing 1,519、resolved 562、unsupported 1；DDS 候选 ambiguous 1 / missing 13 / resolved 1,505（observations 1,519） | — |
| HFL_REFERENCES | discovered 6,657、missing 6,657；HFL_SLOTS 14,663（non-reference：empty_slot 4,360 + no_extension 3,646）；DDS 候选 missing 903 / resolved 5,754（observations 6,657） | — |
| MAP_CLOSURE | resolved 3,204/3,226、missing 22、NA 9 | VERIFIED PARTIAL |
| SCENE_ACCEPTANCE | HFL_VCH=64/64、STM_VCL_EXACT=71/72 | VERIFIED PARTIAL |
| NATIVE_EVIDENCE | ranges=35、assertions=155、unknowns=10 | CHECK_PASS |
| MODEL_ANIMATION_SEMANTICS | mod=5,107、anm=4,053、meshes=27,630、bones=147,825、binding_failures=0 | PASS |
| MHFILE_CODEC | records=3,702、decoded=3,702、blocked=0 | PASS |
| TABLE_COLUMN_CENSUS | tables=110、decoded=110、blocked=0、profiled=86、columns=1,073、rows=137,413 | PASS |
| IMAGE_CENSUS | records=7,135、decoded=7,135、partial=0、surfaces=35,773、RGBA_bytes=2,620,834,216、errors=0 | PASS |
| AUDIO_PCM | streams=12、canonical_samples=69,162,525、padding=1,152 | VERIFIED |

来源：capability-report.md:1014-1083；STATES 全部数字与 `coverage.json` 对齐。

## 6. 本工程只读逆向卡（LXJ-678–686）判定矩阵

| 卡 | 范围 | 预注册判定 | 关键计数 | 产物 |
| --- | --- | --- | --- | --- |
| LXJ-678 | 全量 `.anm` 块链与关键帧边界 | H1 verified；H2 hypothesis_only；H3 verified | 4,053 文件 / 236,993 块 / 10,640,560 记录；marker/size/trailing/truncated/read_errors 全 0；86 个头部常量变体；`Pet.pak#23` 3,496 条 u32 越界集中；8 个零关键帧文件 | `anm-full-structure-scan.md` |
| LXJ-679 | 8 个零关键帧 `.anm` | H1/H2/H3 verified | 8 文件 / 27 空块 / 0 记录；单块 2、多块 6；last=0 2、last>0 6；pointer 只记录不解释 | `anm-zero-keyframe-files.md` |
| LXJ-680 | `.chx` 的 48 个缺失 `.anm` 引用 | H1 hypothesis_only（仅因 88 issues）；H2/H3 verified | 1,207 `.chx`、0 解析异常、1,416 models；token 22,020、distinct 3,722、resolved 3,674、missing 48；57 occ / 34 CHX / 42 model / 4 PAK；88 issues | `chx-missing-anm-refs.md` |
| LXJ-681 | 21 组同名 `.anm` basename | H1/H2/H3 verified | 21 组 / 43 成员（20×2 + 1×3）；5 组 SHA 全同、15 组全异、1 组混合（`titan_portal.anm`）；18 被引用、3 未引用；47 occ / 36 CHX / 38 model | `anm-duplicate-basenames.md` |
| LXJ-682 | 四卡汇总与边界收口 | 聚合 verified=10、hypothesis_only=2、blocked=0 | 基线 entries=17,752、anm=4,053、chx=1,207；`BASELINE`/`VERDICT: PASS`；READ_ONLY_PAYLOAD_FILES_WRITTEN 0 | `reverse-678-682-summary.md` |
| LXJ-683 | `.mod` 冻结样本只读导出与 trimesh 验证 | MOD_VERIFY: PASS | `Character.pak#6628:w_face01.mod` 7,220 B；导出 obj 19,678 B（`0f117e98…`）、mtl 119 B（`2d3004b9…`）、manifest 3,417 B（`c728a714…`）；127 v / 202 f / 127 uv / 127 n / 2 groups | `replica-ready-683-mod-export.md` |
| LXJ-684 | `.tga` 冻结样本只读导出与 Pillow 验证 | TGA_VERIFY: PASS | `Character.pak#1001:fx02.tga` 6,188 B；导出 png 1,840 B（`3d0800f0…`）、manifest 1,177 B（`b4e0490c…`）；RGBA 32×64 单帧；RGBA sha256 `24f5d56f…` | `replica-ready-684-tga-export.md` |
| LXJ-685 | `.anm` 冻结样本只读导出 glTF 与 Khronos/Node 验证 | ANM_VERIFY: PASS | `monster.pak#247:l807_07.anm` 25,120 B；导出 gltf 32,715 B（`03d07a9a…`）、manifest 14,487 B（`0cc5bd9e…`）；errors=0、warnings=0、infos=51（NODE_EMPTY）、hints=0；51 节点 / 1 动画 / 35 通道 / 735 关键帧 / 21 帧 | `replica-ready-685-anm-export.md` |
| LXJ-686 | 两项最终定性 + 三样本汇总 | H1 hypothesis_only（`0xFFFFFFFF` 哨兵）；H2 verified（CHX 88 存在性与构成）；H3 verified；H4 verified | `lxj686_recheck.py` PASS：ANM_SAMPLE first=4294967295、last=74、records=3,496、out_of_range_u32=3,496、out_of_range_s32=0；CHX_RECHECK chx_files=1,207、issues_total=88、detail_set_equal_680=true；三验证器重跑 PASS | `replica-ready-686-final-verdicts.md` |

## 7. 未决 / 开放项与定性

| 项目 | 当前定性 | 已证明 | 未证明 / 仍开放 | 处置 |
| --- | --- | --- | --- | --- |
| `Pet.pak#23:p_tigerbaby_07.anm` 的 `first=0xFFFFFFFF` 与 3,496 条记录 | `hypothesis_only` | 结构 fact verified（45 块 / 3,496 条 / position 1,064 + rotation 2,432 / 帧值 0..74 / u32 越界 3,496、s32 越界 0 / 全语料唯一）；`anm_outer_reader` 135 条指令内无边读/比较/哨兵特判（窄结论 verified）；辅助源码把该字段按无符号 DWORD 读取，未见边界比较 | 消费端/运行时是否把 `0xFFFFFFFF` 当 `-1` 哨兵、对播放/裁剪的语义；`first_frame` 的播放用途；`key_step` 语义 | 保持 `hypothesis_only`，不修数据、不升级 |
| CHX 88 条声明数量不一致 | `verified`（仅存在性与构成） | 1,207 `.chx`、0 解析异常、1,416 models；88 个文件各 1 条：87 `model_count_mismatch`（85 条 declared 1/parsed 3；2 条 declared 5/parsed 6：Titan#140/#141）+ 1 `motions_count_mismatch`（Effect#1610，declared 1/parsed 0）；本卡重跑明细集与 LXJ-680 完全一致；`92 vs 88` 口径已澄清（CHX+CHR vs CHX-only） | 不一致的成因、合法性、运行时影响 | 保留 88 issues，不改源数据、不改期望 |
| `.chx` 的 48 个缺失 `.anm` 引用 | 静态分类 verified；成因未决 | 48/48 有来源；57 occ / 34 CHX / 42 model / 4 PAK；词法族与索引关系已分类 | 删除/改名/漏打包等成因；运行时加载/回退/报错 | 不猜成因、不补文件、不提取 |
| 21 组同名 `.anm` basename | 静态分类 verified；运行时语义未决 | 21 组 / 43 成员；SHA 5 全同 / 15 全异 / 1 混合；18 组被引用、3 组未引用；47 occ | 运行时 PAK 搜索顺序/选中成员；SHA 相同是否语义等价；重复成因 | 仅登记，不合并资产 |
| 8 个零关键帧 `.anm` | 结构分类 verified；成因为未知 | 8/8 空块布局、size=152、精确 EOF、头部常量符合；27 空块 / 0 记录 | 来源/生成原因、是否应播放、`last`/pointer 语义 | 不外推、不改文件 |
| 跨 PAK 同 SHA 对 `n026_1.anm` / `boss001_bomul1.anm` | 描述性观察 | 不同 basename/PAK、均 640 B、payload SHA-256 相同、3 块结构同 | 用途；SHA 相同不等于运行时等价 | 仅登记 |
| 全部 `.mod` H5 权重和长尾例外 | `hypothesis_only`（BLK-002） | 全量 5,107 `.mod` 可读、parse_errors=0；仅 2 条零权重 strip（`costume_wing_15.mod` 顶点 1313、2582，`bone_count=2`、`weights=[0.0,0.0]`）；其余指标 0 问题；样本级 H5 与 63 个 physique mesh verified | 全量“权重和=1 无长尾例外”不成立；`[0.0,0.0]` 是否合法未绑定顶点、加载器/蒙皮如何处理 | BLK-002 保持 open；不放宽容差 |
| `.mod` `(mesh_flag & 0xF) == 3` plane 分支 | 无样本 | 全量 5,107 `.mod`、27,630 mesh 中 plane_mods=0、plane_meshes=0 | 该分支布局 `12 + 100×plane_count` 未验证 | 不猜测，需新样本或外部手段另开任务 |
| 主客户端 / 协议 | `blocked` | 固定源与 MoyoI 的 `MHClient-Connect.exe` 均受 Themida/WinLicense 保护；静态候选 host `mx.down.moyoi.cn`、`INetwork` WS2_32 IOCP | 无明文主客户端、wire format、动态抓包 | `network_protocol` 保持 blocked |

## 8. 阻断与派工门禁

| 项 | 状态 | 事实 | 来源 |
| --- | --- | --- | --- |
| `BLK-001` | **open，未修** | 本工程 `Tools/replica_map_convert.py` 期望研究区 `Docs/replica-manifest.json` SHA-256 `96bfea439d824d8282a3c02e31589dc0c439aa708f0b9696b29b5131a39c6a4a`（4AD 版 CRLF）；研究区当前工作区文件（4AF 后）`883c4cfb25d84f682a00ce32d8c25912931663c8c99d1d871a4d3646d6bf1e08`；HEAD git blob（LF）`cee0baeb…`；研究区 `core.autocrlf=true`、2,442 行 CRLF、无 BOM；需 owner 决定口径（审查 4AF 变更后更新期望值，或统一换行策略），并同步检查 `Tools/replica_texture_import.py:62`、`replica_wav_import.py:93`、`replica_model_gltf.py:89`、`Tools/next_task.py:31` | `Docs/blockers.md:3-82` |
| `BLK-002` | **open，未修** | 见第 7 节；2 条零权重 strip；0.001 容差未改；需反汇编 `SS3D+ForMuk.dll` 加载/蒙皮路径或运行时观察 | `Docs/blockers.md:97-123` |
| 派工阻塞 scope（4 个） | blocked | `effect_content`（effect_semantics, runtime_binding）、`ui_layout_events`（ui_layout_events_fonts）、`data_tables`（table_schema, runtime_binding）、`network_protocol`（main_client_absent, wire_format） | `REPLICATION-PACKAGE.md:106-113` |
| 研究块阻塞（仍 blocked） | blocked | 块 4Y STM 顺序文法尝试 blocked；块 4Z 模块表面排查仍 blocked；块 4AA 可执行体加壳/编译器调查仍 blocked | capability-report.md 标题 672/695/725 |
| 可派工 scope（7 个） | ready（带前置条件） | `texture_import`（7,135）、`wav_pcm_import`（467）、`mp3_playback`（12）、`video_playback`（1）、`character_model_animation`（7,708）、`map_rebuild`（338）、`audio_event_mapping`（1） | `REPLICATION-PACKAGE.md:56-104` |
| 只读边界 | 保持 | 本工程四卡 LXJ-678–682 与 683–686 的脚本记录 `READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；仅三套样本导出到 `%TEMP%\lxg-replica-ready\`；未批量提取、未运行游戏/编辑器 | 各卡报告 / `current.json` |

## 9. 复刻就绪目标核对（owner 五项条件，证据为既有交付）

| # | 完成条件 | 证据 | 结果 |
| --- | --- | --- | --- |
| 1 | `.mod`、`.anm`、`.tga` 各选 1 个已冻结样本，只读解析器导出到临时目录，独立工具可打开且尺寸/帧数/哈希与报告一致 | LXJ-683/684/685：7 个导出物在 `%TEMP%\lxg-replica-ready\`；trimesh 5.2.6 + numpy 2.3.5（MOD_VERIFY PASS）、Pillow 12.3.0（TGA_VERIFY PASS）、Khronos glTF Validator 2.0.0-dev.3.10 + Node v26.13.1（ANM_VERIFY PASS）；LXJ-686 重跑一致 | 满足（3 个样本） |
| 2 | `p_tigerbaby_07.anm` 的 `0xFFFFFFFF` 哨兵记录、CHX 88 条声明不一致，各给出最终定性 | LXJ-686：对象 A `hypothesis_only`；对象 B `verified`（仅存在性与构成） | 满足 |
| 3 | `BLK-001`/`BLK-002` 保持 open，不修 | `Docs/blockers.md` 未修改；两处均标 open | 满足 |
| 4 | 每张卡写报告、任务卡、`current.json`、`NEXT-SESSION.md` 后停止，不自动批量提取或运行游戏 | LXJ-683–686 各自报告、任务卡、`NEXT-SESSION` 第 727–730 节、`current.json` 指针提交 | 满足 |
| 5 | goal 状态 active + armed 后开始执行（达成后 complete） | 目标记录：goal `goal-79017f56-d639-4162-a2e0-a3c5742c6e23`（maxGoalRounds 200）；完成时 `update_goal(action="complete")` 已执行 | 已 complete（本盘点未改动 goal） |

## 10. 盲区与未运行项

| 项 | 事实 |
| --- | --- |
| 原作程序运行 | 未运行原作 exe/dll/游戏；未启动编辑器；未做 UE 导入/重建 |
| 运行时语义 | 播放/渲染/蒙皮/材质绑定/A-V 同步/UI 事件/表加载/网络协议均未运行验证 |
| 样本范围 | 三种格式各只验证 1 个冻结样本；临时目录内容不入库 |
| 批量提取 | 未进入；研究区 `extracted/` 是既有研究基线，本工程本轮未写入 |
| 研究区改动 | 本次盘点未修改研究区任何文件；`git status --porcelain` 为空 |
| 口径差异 | 已登记 capability-report 第 53 行 AVI 基础状态与 `coverage.json` 的差异；不掩盖 |
| 报告 vs 机器台账 | 本报告表格数字来自 `coverage.json` 与各卡报告；未在本次盘点重新运行研究区全部验证器，历史 PASS 记录以各自报告为准 |

## 11. 复现命令与期望

```powershell
# 1) 只读重算：coverage 计数 + 研究区/本工程状态（本盘点实际运行过，exit 0）
cd C:\Users\tk\Desktop\lingxujie
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Saved\AgentScratch\status_audit_extract.py
# 期望关键行：
# coverage_top_keys: ...（含 baseline, format_census, effective_format_census, payload_formats, behavior_domains）
# format_census.totals: {"decoded": 2373, "discovered": 22783, "parse_errors": 0, "partial": 13275, "payload_records_bytes": 4399769938, "unclassified": 7135}
# effective_format_census.totals: {"decoded": 22519, "discovered": 22783, "parse_errors": 0, "partial": 264, "payload_records_bytes": 4399769938}
```

```powershell
# 2) 三项样本独立验证与 LXJ-686 复核（历史 PASS；本次盘点前已运行，命令保留）
cd C:\Users\tk\Desktop\lingxujie
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Saved\AgentScratch\lxj683_verify_mod.py    # 期望 MOD_VERIFY: PASS（exit 0）
& $py Saved\AgentScratch\lxj684_verify_tga.py    # 期望 TGA_VERIFY: PASS（exit 0）
node Saved\AgentScratch\lxj685_verify_anm.js     # 期望 ANM_VERIFY: PASS（exit 0）
& $py Saved\AgentScratch\lxj686_recheck.py       # 期望 LXJ686_RECHECK: PASS（exit 0）
```

```powershell
# 3) 工作流门禁
cd C:\Users\tk\Desktop\lingxujie
py Tools/preflight.py            # 期望 PREFLIGHT: ready
bash Tools/log_scan.sh           # 期望 RESULT: 0
bash Tools/audit_tooling.sh      # 期望 RESULT: clean
git -C C:\Users\tk\Desktop\moxiang-study status --porcelain   # 期望为空
```

## 12. 本盘点产物与指针

| 产物 | 路径 |
| --- | --- |
| 本报告 | `Docs/recon/status-audit-2026-12-30.md` |
| 逐行配套表（LXJ-688） | `Docs/recon/status-audit-table-2026-12-30.md` |
| 任务卡 | `Docs/tasks/LXJ-687-status-audit.md`（盘点）、`Docs/tasks/LXJ-688-status-audit-table.md`（逐行表） |
| 机器指针 | `Docs/workflow/current.json`（经 handoff 重写，status=done） |
| 接续节 | `Docs/NEXT-SESSION.md` 新增一节（handoff 追加） |
| 只读重算脚本（不入库） | `Saved/AgentScratch/status_audit_extract.py` |
