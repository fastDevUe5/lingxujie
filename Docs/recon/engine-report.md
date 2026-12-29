# 原作游戏只读侦察报告：引擎 / 打包格式 / 资源结构

- 日期：2026-12-29
- 对象：研究区固定源解包目录 `C:\Users\tk\Desktop\moxiang-study\client`（CN2025 安装包 `MXCN_241028.exe` 的静态解包产物）
- 方式：**只读**。仅执行目录/文件元数据枚举、PE 版本资源读取、7 个 `.pak` 的 92 字节头 + 首条记录头 + 16 字节载荷探针。
- 本轮**未运行**任何游戏可执行文件、**未解包/解压/解密**任何载荷、**未修改**研究区任何文件。

## 0. 结论（先看这里）

| 项 | 结论 |
| --- | --- |
| 引擎类型 | **自研 / 第三方授权 3D 引擎：4DyuchiGX（Eya Interactive / esofnet）**。客户端模块已重命名为 `SS3D*ForMuk.dll`（PE 原始文件名仍是 `4DyuchiGX*.dll`）。**不是 UE3/UE4，也不是 Unity（Mono/IL2CPP 均不适用）** |
| 打包格式 | **SS3D PAK v1 自定义容器**（92 字节 pack 头 + 每条 32 字节 record 头 + NUL 结尾原名 + 原样载荷）；7 个 `.pak` 合计 17,752 条记录。另有 5,031 个松散文件 |
| 加密状态 | **容器层无需解密**：头部/记录保留字节为 0、无加密标志，记录名为明文 ASCII/CP949，载荷头探测为明文（TIFF `II*`、DDS、`*MOD_FILE_NUM` 文本、ANM 二进制）。载荷内部是否有二级编码需按格式单独确认（见 §7 盲区） |
| 建议下一步 | 只读静态侦察：PE 导入/导出表与模块职责、`.chx` / `.beff` / `.bin` 脚本格式采样、缺失的完整主客户端可执行体确认（见 §8）。**不进入提取阶段** |

## 1. 复现命令与期望输出

```powershell
py Saved\scratch\recon_inventory.py
# 期望：files=5031 total_bytes=2523792160 out=C:\Users\tk\Desktop\lingxujie\Docs\recon\client-files.tsv

py Saved\scratch\recon_pak_header.py
# 期望：7 个 pak，header_version 全为 1，declared_entries_in_header 依次 7102/1729/4381/3235/422/619/264

(Get-ChildItem -LiteralPath 'C:\Users\tk\Desktop\moxiang-study\client' -Recurse -File -Force).Count
# 期望：5031
```

- 完整文件清单（名称 + 字节数，仅元数据）：`Docs/recon/client-files.tsv`（5,031 行数据 + 表头）。
- 本轮临时探针脚本（不进仓库）：`Saved/scratch/recon_pak_header.py`、`Saved/scratch/recon_inventory.py`。

## 2. 游戏根目录清单（`client/`，仅文件名与大小）

总计 **5,031 个文件 / 2,523,792,160 字节**。根目录直接文件 36 个 + 目录 8 个：

| 名称 | 类型 | 字节 |
| --- | --- | ---: |
| `AutopatchOption.opt` | 文件 | 26 |
| `Character.pak` | 文件 | 680,457,537 |
| `Effect.pak` | 文件 | 230,193,337 |
| `FreeImage.dll` | 文件 | 673,480 |
| `GameGuard.des` | 文件 | 529,224 |
| `INetwork.dll` | 文件 | 118,784 |
| `Map.pak` | 文件 | 637,009,180 |
| `MFC71.dll` | 文件 | 1,060,864 |
| `MH.ico` | 文件 | 90,022 |
| `MHAutoPatch.exe` | 文件 | 559,304 |
| `MHClient-Connect.exe` | 文件 | 3,254,440 |
| `MHCN.ini` | 文件 | 1,277 |
| `MHExecuter.exe` | 文件 | 128,712 |
| `MHVerInfo.ver` | 文件 | 21 |
| `monster.pak` | 文件 | 208,302,044 |
| `mss32.dll` | 文件 | 380,616 |
| `msvcp60.dll` | 文件 | 401,462 |
| `MSVCP60D.DLL` | 文件 | 516,173 |
| `msvcp71.dll` | 文件 | 499,712 |
| `msvcp71d.dll` | 文件 | 765,952 |
| `msvcr71.dll` | 文件 | 348,160 |
| `msvcr71d.dll` | 文件 | 544,768 |
| `MSVCRTD.DLL` | 文件 | 434,252 |
| `NPC.pak` | 文件 | 40,841,004 |
| `Pet.pak` | 文件 | 54,588,603 |
| `SoundLib.dll` | 文件 | 173,768 |
| `SS3DAudio_muk.dll` | 文件 | 172,095 |
| `SS3DExecutiveForMuk.dll` | 文件 | 135,168 |
| `SS3DFileStorage.dll` | 文件 | 114,759 |
| `SS3DGeometryForMuk.dll` | 文件 | 212,992 |
| `SS3DGFunc.dll` | 文件 | 122,880 |
| `SS3DGFuncN.dll` | 文件 | 122,880 |
| `SS3DGFuncSSE.dll` | 文件 | 122,880 |
| `SS3DRendererForMuk.dll` | 文件 | 348,160 |
| `Titan.pak` | 文件 | 25,422,976 |
| `uninst.exe` | 文件 | 125,664 |
| `$PLUGINSDIR/` | 目录 | — |
| `GameGuard/` | 目录 | — |
| `Image/` | 目录 | — |
| `Ini/` | 目录 | — |
| `Microsoft.VC90.CRT/` | 目录 | — |
| `Microsoft.VC90.MFC/` | 目录 | — |
| `Resource/` | 目录 | — |
| `Sound/` | 目录 | — |

**`Binaries/`、`Content/`、`<游戏名>_Data/` 均不存在**（这是 UE / Unity 的目录约定；本作为 2004 世代的自研引擎，使用 `Resource/`、`Image/`、`Sound/`、`Ini/`、`GameGuard/`）。

## 3. 关键子目录清单（摘要；完整名称+大小见 `client-files.tsv`）

| 目录 | 文件数 | 主要内容（扩展名=数量） |
| --- | ---: | --- |
| `$PLUGINSDIR/` | 4 | NSIS 安装器残留：`InstallOptions.dll`、`LangDLL.dll`、`ioSpecial.ini`、`modern-wizard.bmp` |
| `GameGuard/` | 1 | `MHCN.ini`（1,533 B） |
| `Ini/` | 2 | `GameDesc.bin`（302 B）、`ServerList.bin`（174 B） |
| `Microsoft.VC90.CRT/` | 4 | `msvcr90.dll` 等 VC90 CRT |
| `Microsoft.VC90.MFC/` | 5 | `mfc90*.dll`、`mfcm90*.dll` 等 |
| `Resource/` | 66 直接 | 全部 `.bin`：数据表（`ItemList.bin` 2,972,878 B、`SkillList.bin` 779,774 B、`MonsterList.bin` 199,086 B、`ItemMixList.bin` 6,143,086 B 等） |
| `Resource/Client/` | 33 | 32 `.bin` + 1 `.cfg`（客户端侧参数/选项表） |
| `Resource/EffectScript/` | 3,267 | 3,264 `.beff` + 3 `.befl`（特效脚本） |
| `Resource/InsDungeonScript/` | 6 | 副本脚本 `.bin` |
| `Resource/Map/` | 223 | 118 `.bmhm` + 105 `.ttb`（地图数据，`.ttb` 多为 2,097,160 B） |
| `Resource/QuestScript/` | 6 | 任务脚本 `.bin`（`QuestScript.bin` 295,614 B 等） |
| `Resource/SkillArea/` | 11 | `.bsad`（技能范围模板） |
| `Image/` | 37 直接 | `.bin` 文本/UI/路径索引表（`image_*_path.bin`、`Npc_Msg.bin` 等） |
| `Image/2D/` | 127 | 122 `.tif` + 4 `.dds` + 1 `.db` |
| `Image/Autopatch/CN/` | 13 | 早期自动更新残留（无直接文件在 `Autopatch/`） |
| `Image/Damage/` | 33 | 伤害数字贴图 |
| `Image/InterfaceScript/` | 220 | 界面布局脚本 `.bin` |
| `Image/LoadingMap/` | 129 | 126 `.dds` + 3 `.tif`（载入图） |
| `Image/MiniMap/` | 147 | 小地图 |
| `Image/Mouse/` | 10 | 光标 `.cur` |
| `Image/Movie/` | 1 | `Intro.avi`（20,238,336 B） |
| `Image/MunpaMark/` / `Image/UnionMark/` | 118 / 40 | 门派/联盟标记图 |
| `Sound/` | 2 直接 | `SoundList.bin`（63,870 B）、`null.wav` |
| `Sound/bgm/` | 12 | `.mp3` |
| `Sound/character/`、`effect/`、`interface/`、`monster/`、`pet/`、`weapon/` | 45 / 65 / 31 / 260 / 4 / 63 | `.wav` |
| `Sound/Miles/` | 10 | Miles Sound System 组件（`mss32.dll`、`mss*.m3d`、`mssmp3.asi`、`mssdsp.flt`） |

**松散文件扩展名普查（5,031 个）**：`.beff` 3264、`.wav` 469、`.bin` 424、`.dds` 223、`.tga` 166、`.tif` 158、`.bmhm` 118、`.ttb` 105、`.dll` 30、`.mp3` 12、`.bsad` 11、`.cur` 10、`.pak` 7、`.m3d` 6、`.txt` 5、`.exe` 4、`.ini` 3、`.befl` 3、`.asi` 2、`.manifest` 2、以及 `.ico`/`.des`/`.opt`/`.flt`/`.ver`/`.avi`/`.cfg`/`.bmp`/`.db` 各 1。

## 4. 引擎识别特征（按文件名 + PE 版本资源）

### 4.1 标志性文件检索（递归全目录）

| 搜索项 | 命中 |
| --- | --- |
| `UnityPlayer.dll`、`Assembly-CSharp.dll`、`GameAssembly.dll`、`global-metadata.dat` | **0** |
| `*.uasset`、`*.umap`、`*.utoc`、`*.ucas` | **0** |
| `*.assets`、`*.resS`、`*.unity3d`、`*.bundle`、`*.obb` | **0** |
| `*.bfs`、`*.rgn`、`*.sig` | **0** |
| `*.pak` | **7**（即 §5 的 7 个文件，容器为自研格式，不是 Unreal PAK） |

### 4.2 实际命中的引擎/DLL 与 PE 版本资源（`Get-Item VersionInfo`）

| 文件 | ProductName | Company | OriginalFilename | FileVersion |
| --- | --- | --- | --- | --- |
| `SS3DExecutiveForMuk.dll` | 4DyuchiGXExecutive | Eya Interactive | `4DyuchiGXExecutive.dll` | 1.0.1.3 |
| `SS3DRendererForMuk.dll` | 4DyuchiGXRenderer | Eya Interactive | `4DyuchiGXRenderer.dll` | 1.0.1.3 |
| `SS3DGeometryForMuk.dll` | 4DyuchiGXGeometry | Eya Interactive | `4DyuchiGXGeometry.dll` | 1.0.1.3 |
| `SS3DGFunc.dll` / `SS3DGFuncN.dll` / `SS3DGFuncSSE.dll` | 4DyuchiGXGFunc | esofnet | `4DyuchiGXGFunc.dll` | 1.0.1.3 |
| `SS3DFileStorage.dll` | esofent 4DyuchiFileStorage | esofnet | `4DyuchiFileStorage.dll` | 1.0.0.101 |
| `SS3DAudio_muk.dll` | 4DyuchiGX 3D Sound Component | esofnet | `4DyuchiAudio.dll` | 1.0.0.46 |
| `INetwork.dll` | I4DyuchiNET | yuchi soft | `4DyuchiNET` | 2004.1.13 |
| `SoundLib.dll` | （空） | （空） | （空） | （空） |
| `mss32.dll` | Miles Sound System | RAD Game Tools | — | 6.5e |
| `GameGuard.des` | nProtect GameGuard | INCA Internet | `GameGuard.des` | 2015.10.2.1 |
| `MHClient-Connect.exe` | MHClient-Connect | （空） | `MHClient-Connect.exe` | 2.1.1.1 |
| `MHAutoPatch.exe` | MX Patcher | GameResearch | `MHAutpPatch.exe` | 1.0.0.2 |
| `MHExecuter.exe` | MH Executer | （空，韩文描述「LogReporter MFC 应用」） | `MHExecuter.exe` | 1.0.0.2 |

结论：`SS3D*ForMuk.dll` 是 **4DyuchiGX** 引擎的改名封装；这是韩国 Eya Interactive/esofnet 的自研 3D 引擎体系（2004 世代），并配套 `INetwork`（4DyuchiNET）网络库、Miles 音效、nProtect GameGuard。研究区既有 `Docs/capability-report.md` 记录 `MHClient-Connect.exe` 受 **Themida/WinLicense** 保护（本轮仅做 PE 版本读取，未复核加壳状态）。

## 5. `.pak` 头部信息（只读，不校密/不解包）

`pyuepak` 不在本机 PATH（`Get-Command pyuepak` 无结果）；且该容器不是 Unreal PAK，不适用 pyuepak。改用研究区既有容器定义（`Tools/pak.py`）+ 独立 92 字节头探针：

- **pack 头 = 92 字节**：`<u32 version=1, u32 record_count, 84 bytes reserved>`（little-endian）。
- **每条记录**：32 字节记录头 `<u32 record_size, u32 payload_size, u32 name_length, u32 record_offset, 16 bytes reserved>`，随后是 NUL 结尾的原名（ASCII 或 CP949 韩文），再后是 `payload_size` 字节的原样载荷。`record_offset` 必须等于记录实际偏移；文件在最后一条记录处正好到 EOF。
- 研究区 `Reports/source-manifest.json` 记录（2026-12-10 全量扫描，本轮未重跑）：7 个 pak 的 `scanned_entries == declared_entries`，且 `end_offset == file_size`，总计 **17,752 条 / 1,875,977,778 载荷字节**。

独立探针结果（2026-12-29，读 92 字节头 + 首记录头 + 首 16 字节载荷）：

| PAK | 文件大小 | 头 version | 头部声明条数 | 头保留字节非零数 | 首记录名 | 首载荷前 16 字节（ASCII/HEX） |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| `Character.pak` | 680,457,537 | 1 | 7,102 | 0 | `w_wing_02 copy.tga` | `00 00 02 00 …`（二进制） |
| `Effect.pak` | 230,193,337 | 1 | 1,729 | 0 | `snowflower.chx` | `*MOD_FILE_NUM.1.`（明文文本） |
| `Map.pak` | 637,009,180 | 1 | 4,381 | 0 | `prefab_light_03.mod` | `02 00 00 00 …`（二进制） |
| `monster.pak` | 208,302,044 | 1 | 3,235 | 0 | `turtl2_boss.tif` | `II*……………`（little-endian TIFF） |
| `NPC.pak` | 40,841,004 | 1 | 422 | 0 | `zone_portal.tif` | `II*……………`（little-endian TIFF） |
| `Pet.pak` | 54,588,603 | 1 | 619 | 0 | `w_santa_h.dds` | `44 44 53 20` = `DDS `（DDS 贴图） |
| `Titan.pak` | 25,422,976 | 1 | 264 | 0 | `walk_kwon.anm` | `01 00 00 00 a0 00 00 00 …`（ANM） |

合计头部声明记录数：7,102 + 1,729 + 4,381 + 3,235 + 422 + 619 + 264 = **17,752**（与研究区清单一致）。

**加密状态判定**：
- 头部与记录保留区全 0，格式里**没有加密/压缩标志字段**；记录名直接可读（ASCII/CP949）；7 个 pak 的首载荷均以已知明文格式开头（TIFF/DDS/文本 CHX/ANM）。
- 因此 **容器层无需解密**（已知格式、明文存储）。无法从头部证明「每个载荷内部都没有私有变换/压缩」——这属于载荷语义层，保留为盲区。

## 6. Unity 判别

不适用：全目录没有 `UnityPlayer.dll`、`Assembly-CSharp.dll`（Mono）或 `GameAssembly.dll` + `global-metadata.dat`（IL2CPP），也无 `.assets`/`.resS`/`*.unity3d`。因此既不是 Unity Mono，也不是 Unity IL2CPP。

## 7. 脚本 / 资源结构（面上观察）

### 7.1 松散目录（运行时可直接读取）
- **数据表**：`Resource/*.bin`（66 个）、`Resource/Client/*.bin`（32 个）、`Ini/*.bin`、`Image/*.bin`（37 个）——固定宽/变长记录的自研二进制表。
- **脚本**：`Resource/EffectScript/*.beff|*.befl`（3,267 个特效脚本）、`Resource/QuestScript/*.bin`（6 个任务脚本）、`Resource/InsDungeonScript/*.bin`（6 个副本脚本）、`Image/InterfaceScript/*.bin`（220 个界面布局脚本）。
- **地图/技能**：`Resource/Map/*.ttb`（105 个，每个 2,097,160 B = 2 MiB 整块）与 `*.bmhm`（118 个）、`Resource/SkillArea/*.bsad`（11 个）。
- **媒体**：`Image/2D` 与 `Image/LoadingMap` 等 `.tif/.dds`、`Image/Movie/Intro.avi`、`Sound/*` 的 `.wav/.mp3` + Miles 驱动。

### 7.2 PAK 内资源（17,752 条，扩展名普查来自研究区 `Reports/pak-entries.jsonl`）
`.dds` 5,316、`.mod` 5,107（模型）、`.anm` 4,053（动画）、`.chx` 1,207（角色/特效脚本）、`.tif` 917、`.tga` 355、`.chr` 236、`.mtl` 108（材质）、`.lm` 73、`.vcl` 73、`.stm` 72、`.map` 72、`.vch` 64、`.hfl` 64、`.am2` 11、`.uvw` 6、`.ttb` 4、`.lfg` 3、`.ofg` 3、`.tst` 2、`.chi` 2、`.db` 1、`.cht` 1、`.tmp` 1、`.pal` 1。

按 pak 的分布（前 6 类）：`Character.pak`（`.mod` 3632、`.dds` 1725、`.anm` 722、`.tif` 342、`.tga` 282、`.chx` 226）、`Effect.pak`（`.mod` 513、`.anm` 503、`.chx` 498、`.dds` 160、`.tga` 27、`.tif` 21）、`Map.pak`（`.dds` 3007、`.tif` 311、`.mod` 265、`.chr` 176、`.anm` 171、`.lm` 72）、`monster.pak`（`.anm` 2073、`.mod` 446、`.chx` 335、`.dds` 228、`.tif` 139、`.tga` 12）、`NPC.pak`（`.dds` 105、`.anm` 96、`.chx` 79、`.mod` 71、`.tif` 53、`.tga` 15）、`Pet.pak`（`.anm` 396、`.chx` 61、`.mod` 61、`.dds` 58、`.tif` 37、`.tga` 6）、`Titan.pak`（`.mod` 119、`.anm` 92、`.dds` 33、`.tif` 14、`.chx` 6）。跨 pak 同名 621 组。

结构上看：**脚本（`.chx` 文本格式、`.beff/.befl`、界面/任务/副本 `.bin`）+ 数据表（`Resource/*.bin`）+ 模型/动画/材质/贴图（`.mod/.anm/.mtl/.chr/.hfl/.stm/.vcl/.vch/.lm/.dds/.tif/.tga`）+ 音频（`.wav/.mp3`，Miles）** 四层；PAK 只是这四类中「模型/动画/贴图/脚本」的打包容器。

## 8. 建议的下一步侦察动作（均为只读，不进入提取）

1. **确认完整主客户端可执行体**：安装目录只有 `MHClient-Connect.exe`（3.25 MB，研究区既有报告称 Themida/WinLicense 保护）、`MHExecuter.exe`、`MHAutoPatch.exe`、`uninst.exe`；研究区既有结论还记录「主客户端可执行体不在安装包内」。下一步只读做 PE 导入表/导出表/ASCII 字符串测绘，定位游戏逻辑与资源读取器所在模块（不运行、不脱壳）。
2. **PAK 只读索引复核**：用研究区 `Tools/pak.py`（`scan_pak(..., hash_payloads=False)` 级别）复核 7 个 pak 的 `scanned_entries == declared_entries` 与 EOF 边界（本轮只读头，未重跑全量）。
3. **脚本格式采样（只读前 N 条）**：`.chx`（1,207 条）与 `.beff/.befl`（3,267 个）的语法/编码；`.bin` 表头结构（已有研究区 `table_column_census` 等工具与报告）。只读采样，不批量导出。
4. **引擎模块职责测绘**：`SS3D*ForMuk.dll`（4DyuchiGXExecutive/Renderer/Geometry/GFunc/FileStorage/Audio）与 `INetwork.dll` 的导入/导出表，确定 PAK/MOD/ANM 读取器归属；研究区既有 Ghidra 结论可复用，不重复逆向。
5. **加密/保护复核**：`MHClient-Connect.exe` 的加壳保护状态、两个 `MHCN.ini`（根目录与 `GameGuard/`）等不透明文件的静态特征；只在只读层面确认。
6. **不要做的事**：不运行游戏/更新器、不联网、不解包/解密、不修改研究区 `client/`。

## 9. 覆盖范围与盲区

- **已覆盖（本轮实测）**：`client/` 全部 5,031 个文件的名字+字节数（`Docs/recon/client-files.tsv`）；扩展名普查；UE/Unity 标志文件检索（0 命中）；15 个 PE/模块的版本资源；7 个 PAK 的 92 字节头、首记录头、首 16 字节载荷；PAK 的 `Tools/pak.py` 格式定义。
- **引用研究区既有结论（本轮未重跑）**：`Reports/source-manifest.json` 的 7 个 PAK 全量条目数（17,752）与载荷字节（1,875,977,778）；`Reports/pak-entries.jsonl` 的 PAK 内扩展名分布；`Docs/capability-report.md` 关于 `MHClient-Connect.exe` Themida/WinLicense、`MHCN.ini` 不透明、主客户端缺失等结论。
- **盲区**：未解析任何载荷内容（只读 16 字节探针）；未验证容器内每条记录是否都存在私有编码/压缩；未运行任何程序、无动态行为/网络；未复核加壳状态；未重跑 PAK 全量扫描。
- 本轮**未改动** `Source/Content/Config/Tools/Assets`，未启动/关闭编辑器，未重烤 Shipping，未运行游戏。
