# LXJ-736 报告：登录 UI 缺 `2002_EYA.ttf` 字族——离线源不可得（BLOCKED）

- 任务卡：`Docs/tasks/LXJ-736-eya-font.md`
- 基线：`a55a9b30`（`docs(handoff): point current.json at fe139331 (LXJ-735 done)`）
- 开卡提交：本卡与报告、NEXT-SESSION、指针同批落地（工作提交见 handoff `work_commit`；指针提交由 `Tools/handoff.py` 产生）
- 结论：**BLOCKED（不做假）**——固定源要求 `./Data/Interface/Windows/2002_EYA.ttf`（面名 `2002_EYA`），但当前离线、不联网、不启动原客户端的条件下，原版安装目录、研究区、系统字体、原版安装器条目、整份安装目录字面量 grep 均无可得字体文件；项目字族保持引擎默认，未改任何 C++ / Content / Assets / ledger，交 owner 决定（提供合法字体 / 批准替代 / 跳过）。

## 1. 目标与固定源证据

固定源：只读 UTF-8 副本 `Saved/AgentScratch/lxj734_utf8/cWindowManager.cpp`、`cFont.cpp`、`cFont.h`（研究区当前解码 luna 源码）。

| 事实 | 固定源出处 | 结论 |
| --- | --- | --- |
| 字体文件路径 | `cWindowManager.cpp:191` `RemoveFontResourceEx( "./Data/Interface/Windows/2002_EYA.ttf", FR_PRIVATE, 0 );`；`:196` `AddFontResourceEx( "./Data/Interface/Windows/2002_EYA.ttf", FR_PRIVATE, 0 );` | 客户端启动时从 `Data/Interface/Windows/2002_EYA.ttf` 以 `FR_PRIVATE` 注册私有字体 |
| 面名 | 同文件 `:221`、`:226`、`:237`、`:243`、`:248`、`:254` `lstrcpy(font.lfFaceName,"2002_EYA");` | 字体面名 `2002_EYA` |
| 字号用法 | `:205-222` `FONT0` `lfHeight=-11`；`:224-227` `FONT8` `-18`；`:229-232` `FONT4` `-MulDiv(9,nNumerator,72)`；`:235-238` `FONT1` `-14`；`:240-244` `FONT2` `-14`；`:246-249` `FONT3` `-MulDiv(35,...,72)`；`:252-255` `FONT5` `-MulDiv(14,...,72)` | 登录界面使用的 FONT0(-11)/FONT2(-14) 等 6 个字号全部依赖该面名 |
| 创建函数 | `cFont.cpp:34` `BOOL cFont::CreateFontObject(LOGFONT * pFont, WORD idx)`；`cFont.h:33` 声明 | 固定源字体对象由 `CreateFontObject` 建立 |
| 项目现状 | `Source/LingXuJie/LXJLoginWidget.cpp:106` 注释记录 `lfHeight -11`、`FONT2 -14`（face `2002_EYA`）；工程内 `*.ttf/*.otf/*.ttc/*.fon/*.fnt` 扫描 0 文件；`Source/LingXuJie/*.cpp/*.h` 无字体资产引用（仅该注释） | 项目只对齐了像素字号，未取得原字体文件；字族仍为引擎默认 |

## 2. 离线可得性核查（只读，全部有命令与机器输出）

一次性只读探针：`Saved/AgentScratch/lxj736_font_probe.py`（未入 git；输出 `Saved/AgentScratch/lxj736_probe.txt`，安装器条目列表 `Saved/AgentScratch/lxj736_mxcn_list.txt`）。

| 来源 | 方法 | 结果 |
| --- | --- | --- |
| 原版安装目录 `C:\MoyoI\新墨香` | 安装目录枚举字体扩展名 + `Data\Interface\Windows` 存在性；`Data` 子目录枚举 | 总文件 5262；字体文件 **0**；`Data\Interface\Windows` **不存在**（`Data` 下只有 `89024`，4 个文件 `.UIQ/.UIS/.GNV/.UII`） |
| 研究区 `C:\Users\tk\Desktop\moxiang-study` | 枚举 `*.ttf/*.otf/*.ttc/*.fon/*.fnt`；grep `2002_EYA` | 字体文件 **0**；grep 0 命中 |
| 系统字体（两处目录） | 文件名 + 文件内容字节（ASCII/UTF-16LE/BE）搜 `2002_EYA`，注册表 `HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts` 搜 `2002`/`EYA` | `C:\Windows\Fonts` 286 个 ttf/ttc/otf；`C:\Users\tk\AppData\Local\Microsoft\Windows\Fonts` 0 个；名称/字节/注册表命中 **0** |
| 原版安装器 `C:\Users\tk\Desktop\mx\MXCN_241028.exe` | `7z l`（NSIS-3，LZMA）列 5031 条 `Path`，过滤 `ttf|otf|ttc|fon|font|^Data\\` | 命中 **0** 条（条目统计：Resource 3612、Image 875、Sound 492、`$PLUGINSDIR` 4、Ini 2、Microsoft.VC90.* 等）。注：安装器内容为 LZMA 压缩，字节 grep 本身不作证据，依据是 7z 条目列表 |
| 整份原版安装目录字面量 `2002_EYA` | Git `grep -r -a -l -m 1 '2002_EYA' 'C:/MoyoI/新墨香'`，并做阳性对照 `'This program cannot be run in DOS mode'` | 退出码 1（**无匹配**）；阳性对照命中 `FreeImage.dll` 等（证明枚举有效） |
| 工程内字体文件 | `Get-ChildItem -Recurse -Include *.ttf,*.otf,*.ttc,*.fon,*.fnt`（排除 Intermediate/Saved/Binaries/DDC） | **0** 文件 |

探针末行（`Saved/AgentScratch/lxj736_probe.txt`）：

```
LXJ736_FONT: BLOCKED reason=no_EYA_font_in_offline_sources install_fonts=0 install_Data_Interface_Windows=False research_fonts=0 system_fonts_scanned=286 system_font_matches=0 installer_font_entries=0
```

说明：探针第一版曾因 `Get-ChildItem -Include` 用法导致 `system fonts scanned: 0`（假阴性），已改用正确枚举后重扫为 286 个并搜名/字节 0 命中；旧的 0 计数作废，不用于结论。

## 3. 卡点结论与本卡边界

- 卡点：**缺原版私有字体文件 `2002_EYA.ttf`（固定源要求放在 `Data/Interface/Windows/` 下）**。在"不启动原客户端、不联网、不做 B01–B10"的 owner 约束下，所有离线可得来源均无该文件。
- 本卡不做的（按禁止项）：不启动原客户端、不联网、不拿替代商用/开源字体冒充、不改字族/字号/字宽/布局、不改 C++/Content/Assets/ledger、不重启编辑器、不重烤 Shipping、不跑 RunTests。
- 本卡未改任何源码或内容文件，因此不需要 `live_compile` / PIE / 重钉 ledger。
- 需要 owner 决定之一：① 提供合法可用的 `2002_EYA.ttf` 文件（并告知可入工程路径/授权），后续另卡按 UE 官方字体资产（FontFace + `FSlateFontInfo`/`FCompositeFont`）落地、`RunPanelCheck` 读回、截图验证；② 批准某个明确的替代方案（须明确授权，不得由 agent 自行冒充）；③ 跳过该项，保留现有默认字体盲区。

## 4. 验收与门禁

| 命令 | 期望 | 实际 |
| --- | --- | --- |
| `bash -lc 'source Tools/env.sh && py Saved/AgentScratch/lxj736_font_probe.py'` | 末行 `LXJ736_FONT: BLOCKED reason=no_EYA_font_in_offline_sources ...` | 见上（exit 0） |
| `bash Tools/log_scan.sh` | `RESULT: 0 problem(s) worth reading` | `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`（exit 0） |
| `py Tools/preflight.py` | `PREFLIGHT: ready` | `PREFLIGHT: ready`（log/workflow/retro/handoff/kb 均 0，exit 0；指针提交后复跑一次） |
| `bash Tools/audit_tooling.sh` | `RESULT: clean` | `RESULT: clean`（exit 0） |
| `py Tools/harvest_skill.py --check` | `class register is up to date` | `class register is up to date`（exit 0） |
| `py Tools/audit_data.py` | 末行 `skill doc : matches FIXED_PAYLOAD_17`（exit 1 为既有 BLK-001 研究区输入 hash 漂移） | `outputs 115/115 hashes match`；`PROBLEM: 1 input file hashes differ from the ledger`（既有 `Docs/replica-manifest.json` 研究区漂移，前卡已证明非本卡）；末行 `skill doc : matches FIXED_PAYLOAD_17`；exit 1 |
| `py Tools/original_import/p4_ui_alignment.py --check` | `PASS panels=5 elements=100 matched=97 deviation_registered=3` | `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested`（exit 0）；`PANELS: login_dialog=matched server_list=matched second_password=matched char_select=matched char_make=deviation_registered` |

## 5. 覆盖范围与盲区

- 覆盖：固定源 `cWindowManager.cpp:191/196/221-255`、`cFont.cpp:34`；离线源 6 路（原版安装目录、Data 目录、研究区、系统字体两处 + 注册表、MXCN 安装器 7z 条目、整份安装目录字面量 grep + 阳性对照）+ 工程内字体文件扫描；项目 C++ 字体相关 grep。
- 盲区：未启动原客户端（禁止）、未联网（禁止）；安装器为 LZMA 压缩、包内字节不可直接 grep（仅条目列表为证），其他安装器/补丁缓存未逐一解包；若字体来自在线下载/补丁/安装器安装后才写入的 `Data\Interface\Windows`（当前离线不可得），本卡无法看到；项目字体仍为引擎默认，字形/字宽与原件不同；未做 C++ 读回、未编译、未开 PIE、未重烤 Shipping、未跑 RunTests。

## 6. 下一步（余项清单，见 `Docs/workflow/current.json` `next_candidates`）

1. **LXJ-736（本卡，blocked）**：等 owner 提供合法 `2002_EYA.ttf` / 批准替代 / 跳过。
2. 逐按钮三态截图：用 `SlateInspectorToolset` 的 `Hover` + `Screenshot`（见 LXJ-732 报告；本轮无证据显示它依赖 `2002_EYA.ttf`，但按 owner "真正 blocked 再停" 的指令，当前停在本卡点等 owner 决定）。
3. `p4_ship_verify`：Shipping 重烤 + 启动器读回（`py Tools/check_package_freshness.py` → `Tools/Package.ps1 -Config Shipping`），需先与 owner 确认。
4. `b_needs_owner_observations`：B01–B10 原版运行时观察，需 owner 批准，未批准前不做。
