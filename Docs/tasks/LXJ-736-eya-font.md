# 任务卡：LXJ-736（original_client_alignment）

> 状态：`done`；scope：`original_client_alignment`；基线提交：`a55a9b30`。**2026-12-30 由 owner 裁决「这个字体无所谓」关闭**：接受 SimSun 替代（`owner_waived`），不再 blocked；见 `Docs/reports/LXJ-739-installed-client-baseline.md`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

只读核查固定源客户端使用的 `2002_EYA.ttf` 字族文件是否可从离线可得来源取得（不启动客户端、不联网）。可得则按 UE 官方字体资产（FontFace / Slate `FSlateFontInfo` 或 `FCompositeFont`）路径落地并读回；不可得则如实 `blocked` 写卡点报告，不编造、不用替代字体冒充。

固定源依据（只读 UTF-8 副本 `Saved/AgentScratch/lxj734_utf8/cWindowManager.cpp`、`cFont.cpp`、`cFont.h`）：
- `cWindowManager.cpp:191` `RemoveFontResourceEx( "./Data/Interface/Windows/2002_EYA.ttf", FR_PRIVATE, 0 );`；`:196` `Init()` 里 `AddFontResourceEx( "./Data/Interface/Windows/2002_EYA.ttf", FR_PRIVATE, 0 );`（私有字体从 `Data/Interface/Windows/2002_EYA.ttf` 注册）。
- `cWindowManager.cpp:205-222` `FONT0` `lfHeight=-11`、`lfFaceName="2002_EYA"`；`:224-227` `FONT8` `-18`；`:229-232` `FONT4` `-MulDiv(9,nNumerator,72)`；`:235-238` `FONT1` `-14`；`:240-244` `FONT2` `-14`；`:246-249` `FONT3` `-MulDiv(35,...,72)`；`:252-255` `FONT5` `-MulDiv(14,...,72)`，面名均为 `2002_EYA`。
- `cFont.cpp:34` `BOOL cFont::CreateFontObject(LOGFONT * pFont, WORD idx)`；`cFont.h:33` 声明。
- 项目现状：`Source/LingXuJie/LXJLoginWidget.cpp:106` 注释记录 `FONT0 lfHeight -11`、`FONT2 -14`（face `2002_EYA`），当前字族仍是引擎默认字体，工程内无任何 ttf/otf/ttc/fon/fnt 字体文件。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节（第 778 节，LXJ-735）
- `Saved/AgentScratch/lxj734_utf8/cWindowManager.cpp`（L186-260）、`Saved/AgentScratch/lxj734_utf8/cFont.cpp`（L30-60）、`cFont.h`
- `Source/LingXuJie/LXJLoginWidget.cpp`（L90-130 及字族注释）、`Assets/UI/login_ui/*.json`（font/family 字段）
- 前序报告盲区：`Docs/reports/LXJ-727-*.md`（缺 `2002_EYA.ttf` 字族）、`Docs/reports/LXJ-735-numberpad-key-order.md`

## 允许修改

- `Docs/tasks/LXJ-736-eya-font.md`、`Docs/reports/LXJ-736-eya-font.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`
- `Saved/AgentScratch/`（只读探针脚本与证据输出，一次性文件不入库）
- 若未来 owner 提供合法字体文件并另行授权，才允许改 `Content/`、`Assets/`、`Source/` 与 ledger；本卡实际只读核查，未改任何 C++ / Content / Assets / ledger。

## 禁止

- 不在本卡启动原客户端（`C:\MoyoI\新墨香` 只读文件证据）、不联网、不做 B01–B10（需 owner 批准）。
- 不编造字体可得性证据；不拿替代商用/开源字体冒充 `2002_EYA`；未取得字体文件前不改字族/字号/字宽/布局。
- 不重启编辑器（PID 5652 运行中）；不改 C++、不重烤 Shipping、不跑 `RunTests`、不改门禁阈值、不改研究区（只读）。
- 不修改/不重钉 `Assets/OriginalClient/manifests/p4-ui-alignment.json`（本卡无内容或源码改动，原钉仍一致）。

## 执行步骤

1. 读固定源 `cWindowManager.cpp` 字体注册与 `CreateFontObject` 调用，确认所需文件名、路径（`./Data/Interface/Windows/2002_EYA.ttf`）、面名 `2002_EYA` 与 6 个字号用法。
2. 只读离线核查（`Saved/AgentScratch/lxj736_font_probe.py`）：① 原版安装目录 `C:\MoyoI\新墨香` 的字体文件与 `Data/Interface/Windows`；② 研究区 `C:\Users\tk\Desktop\moxiang-study` 的 ttf/otf/ttc/fon；③ 系统字体目录两处（`C:\Windows\Fonts` 与 `C:\Users\tk\AppData\Local\Microsoft\Windows\Fonts`）按文件名 + 字节 + 注册表 `HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts` 搜 `2002_EYA`；④ 原版安装器 `C:\Users\tk\Desktop\mx\MXCN_241028.exe` 用 7z 列条目（NSIS-3，压缩包字节 grep 不作证据）；⑤ 整份安装目录按字面量 `2002_EYA` 二进制 grep 并带阳性对照。证据落 `Saved/AgentScratch/lxj736_probe.txt`、`Saved/AgentScratch/lxj736_mxcn_list.txt`。
3. 判定：可得 → 按官方路径落地并读回；不可得 → 本卡 `blocked`，写报告 + NEXT-SESSION + 交接指针，保留 `blocked.reason`，交 owner 决定（提供合法字体文件 / 批准替代方案 / 跳过该项）。**本次实际走不可得 → `blocked`。**

## 验收命令与期望

```bash
# 离线可得性只读探针（一次性脚本在 Saved/AgentScratch/，不入库）
bash -lc 'source Tools/env.sh && py Saved/AgentScratch/lxj736_font_probe.py'
# 期望（当前离线环境）：末行 LXJ736_FONT: BLOCKED reason=no_EYA_font_in_offline_sources install_fonts=0 install_Data_Interface_Windows=False research_fonts=0 system_fonts_scanned=286 system_font_matches=0 installer_font_entries=0
```

```bash
bash Tools/log_scan.sh; py Tools/preflight.py
# 期望：RESULT: 0 problem(s) worth reading；PREFLIGHT: ready
py Tools/original_import/p4_ui_alignment.py --check
# 期望：ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS ... deviation_registered=3（本卡无内容改动，应不变）
```

```bash
py Tools/handoff.py --spec Saved/AgentScratch/lxj736_handoff.json
# 期望：HANDOFF: PASS (pointer commit ...)
```

## 覆盖范围与盲区

- 覆盖：固定源字体注册/面名/字号源码依据；原版安装目录（5262 个文件，字体文件 0、`Data/Interface/Windows` 不存在）、研究区（字体文件 0）、系统字体（286 个 ttf/ttc/otf，文件名/字节/注册表命中 0）、原版安装器 MXCN 条目（5031 条，字体/`Data\` 条目 0）、整份原版安装目录 `2002_EYA` 字面量 grep（0 命中，带阳性对照）。结论：当前离线环境没有 `2002_EYA.ttf` 字族文件。
- 盲区：未启动原客户端（禁止）、未联网（禁止）；安装器为 LZMA 压缩，其包内字节无法直接 grep（以 7z 条目列表为证；其他安装器/补丁缓存未逐一解包）；若字体来自在线下载/补丁/安装器安装后的 `Data\Interface\Windows`（离线不可得），本卡看不到；项目字体仍为引擎默认，像素级字形/字宽与原件不同；未做 C++ 读回、未编译、未开 PIE（无改动）。

## 止损

离线可得来源全部查完仍无该字体 → 本卡 `blocked`，写卡点报告交 owner 决定（提供合法 `2002_EYA.ttf` 文件 / 批准替代方案 / 跳过该项）；同一问题不重复试第二轮，不编造、不冒充替代字体。

## 交接

- 已写报告 `Docs/reports/LXJ-736-eya-font.md`、NEXT-SESSION 新节（第 779 节）、`Saved/AgentScratch/lxj736_handoff.json` → `py Tools/handoff.py --spec Saved/AgentScratch/lxj736_handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 指针提交，`status=blocked` + `blocked.reason` + `next_task` 指向本卡）。
- 收尾门禁：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/harvest_skill.py --check`（`up to date`）、`py Tools/audit_data.py`（末行 `matches FIXED_PAYLOAD_17`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、卡点与需要的 owner 决定（≤15 行）。

## 结果（≤5 行）

- **2026-12-30 owner 裁决关闭**：owner 原话「这个字体无所谓」（m00481），SimSun 替代为 `owner_waived`，原 `2002_EYA.ttf` 获取项 `closed_by_owner`；仍不冒充原版字形。记录于 `Docs/DECISIONS.md` D35、`Docs/reports/LXJ-739-installed-client-baseline.md` §4/§5。
- 工作提交（见 handoff `work_commit`）；报告 `Docs/reports/LXJ-736-eya-font.md`；NEXT-SESSION 第 779 节；卡 `blocked`。
- 结论：离线源无 `2002_EYA.ttf`（安装目录 5262 文件 0 字体、`Data/Interface/Windows` 不存在；研究区 0；系统字体 286 个 0 命中；MXCN 安装器 5031 条 0 字体条目；整份安装目录字面量 grep 0 命中带阳性对照）→ 如实 `blocked`，未改任何 C++/Content/Assets。
- 证据：固定源 `cWindowManager.cpp:191/196/221-255`、`cFont.cpp:34`；探针 `Saved/AgentScratch/lxj736_font_probe.py` → `LXJ736_FONT: BLOCKED reason=no_EYA_font_in_offline_sources ...`（`lxj736_probe.txt`）。
- 验收：`bash Tools/log_scan.sh` → `RESULT: 0`；`py Tools/preflight.py` → `PREFLIGHT: ready`；`bash Tools/audit_tooling.sh` → `RESULT: clean`；`py Tools/harvest_skill.py --check` → `up to date`；`py Tools/audit_data.py` → 末行 `matches FIXED_PAYLOAD_17`；`py Tools/original_import/p4_ui_alignment.py --check` → PASS 不变。
- 需要 owner：提供合法可用的 `2002_EYA.ttf` 字族文件（或批准替代/跳过方案）；项目字族仍为引擎默认，字形/字宽与原件的差异继续作盲区保留。
