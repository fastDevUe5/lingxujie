# 任务卡：LXJ-725（ServerListDlg.bin / NumberPad.bin 固定源解析与 34 行 screenshot_derived 升级）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对）。
> scope：`original_client_alignment`；基线提交：`3725da4f`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写报告与 NEXT-SESSION。

## 唯一目标

owner 2026-12-30 裁决后的下一张小卡：在研究区（`C:\Users\tk\Desktop\moxiang-study`，单向 研究→工程）确认 `ServerListDlg.bin` / `NumberPad.bin` 的固定源（CN2025）解出结果，用它替换/校验工程里 `Assets/UI/login_ui/server_list_layout.json` 与 `second_password_layout.json` 的截图量测值，并把 P4 账本中 34 行 `screenshot_derived` 按证据升级（能证明 → `matched`，与现实现有差异 → 按固定源改实现并登记；解不出/无法确证 → 保持 `screenshot_derived` 或标 `blocked`，不得宣称固定源已对齐）。

1. 研究区已发现 `Tools/mhfile_codec.py` 能解这两只文件（上一轮会话初次解码输出，CLI 用法需先确认；如仍解不出就在卡里写 `blocked` + 证据并结束）。
2. 先做资料表：`Docs/reports/LXJ-725-serverlist-numberpad-fixed-source.md` 或 `Docs/ORIGINAL-UI-FIXED-SOURCE-*.md`（每条带出处脚本 + 命令 + 期望输出），再动工程。
3. 已知初步解码值（**⚠️ 未经二次核验，仅作研究线索；以研究区正式解码与校验为准**）：
   - `ServerListDlg.bin`：sha256 `44707b1e57627f3e5a002ae36f5fc0e77a5ac417004f8d627d43fd59087ef921`，1726 B，version 15044563 type 836 version_base 15042016 aes-256-ecb；`#POINT 385 200 251 389`、`#OFFSET 0 -50`、`#CAPTIONRECT 0 0 251 21`；标题 `POINT 15 3 0 0` FONTIDX 2 TEXT 471「服务器列表」；`LISTCTRL POINT 30 30 200 350`、`ROWS 10`、`HEADHEIGHT 23`、`BODYHEIGHT 25`、`INSERTCOLUMN 0 22 65` / `1 475 120`；连接按钮 `POINT 40 350 75 19`、退出 `POINT 140 350 75 19`、TEXTXY 0 4、TEXTALIGN 2、BTNTEXT 472/473。
   - `NumberPad.bin`：sha256 `2c7f03237d4bece05f52317088c084c99adfb9eb5f0f69f36195bd2d000ae950`，6270 B，version 15048306 type 42 version_base 15042016 aes-256-ecb；`POINT 412 379 196 200`、`OFFSET 0 -30`、`BASICIMAGE 0 505 0 701 110`、正文 `0 505 244 701 344`；标题 `POINT 15 3 0 0` TEXT 1020「二级密码」；编辑框 `NUMBERPAD_EDT_PW POINT 38 35 120 21`；关闭键 `POINT 175 0 21 19`；数字键 7/8/9、4/5/6、1/2/3 均 `37 20`（POINT 31/81/131, 65/90/115）但脚本键位顺序是 7-8-9 顶排，而截图量测里为 4-2-3 / 5-8-1 / 9-7-6——**需查明是否运行时打乱/加密键盘，不能靠截图直接断言**；0 键 `POINT 31 140 86 20` SCALE 1.15 1；返回键 `POINT 131 140 37 20`；确认 `POINT 101 173 67 19` SCALE 1.2 1.1 TEXT 221「确认」；提示行未显式带 TEXT（`POINT -390 215 998 20`）与两行文案 TEXT 1266/1267。
4. 用固定源值更新 P4 对齐账本（`Assets/OriginalClient/manifests/p4-ui-alignment.json`）与 `Tools/original_import/p4_ui_alignment.py` 的源输入（`SERVER_J`/`SECOND_J` 改指固定源或新增 `Assets/UI/login_ui/*_fixed_layout.json`），34 行按证据改状态；与当前实现不同的几何项登记为偏差并**按原版改实现**（`Source/LingXujie/LXJLoginWidget.cpp` 的 `ServerList*` / `SecondPassword*` 字面量），只改有固定源证据的项。
5. 如需运行时读回：复用 `Tools/login_panel_check.py` 与 PIE 流程（会话内已有脚本与判据），新增 server_list / second_password 的读回断言并写进报告；无法读回就写盲区。
6. 全部改完：重生 P3（如涉及）/P4 账本、`py Tools/preflight.py`（ready/done 按收尾）、`bash Tools/log_scan.sh`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/harvest_skill.py --check`。

## 允许修改

- `Tools/original_import/p4_ui_alignment.py`、`Assets/OriginalClient/manifests/p4-ui-alignment.json`（由工具重生）；
- `Assets/UI/login_ui/server_list_layout.json`、`second_password_layout.json` 或新增的固定源 JSON（`Assets/UI/login_ui/*fixed*.json`）；
- `Source/LingXujie/LXJLoginWidget.cpp`（仅 ServerList/SecondPassword 相关字面量；C++ 用 `Tools/live_compile.ps1` 或 `build_all.sh --skip-level`）；
- `Tools/login_panel_check.py`、新增的 `Tools/*.py`（可复现验证命令）；
- `Docs/tasks/LXJ-725-*.md`、`Docs/reports/LXJ-725-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`；
- `Saved/scratch/`、`Saved/AgentScratch/`、`Saved/Screenshots/`（临时脚本与证据，不入库）。

## 禁止

- 不联网、不运行原客户端、不运行启动器、不接触原版安装目录/存档。
- 不改美术/资产基线；不动 `Tools/audit_original_replica.py` 既有阈值/负例；不删既有测试。
- 不把 `screenshot_derived` 写成 `matched`——没有固定源/像素证据就只能写 `screenshot_derived` 或 `blocked`。
- 不擅自关闭编辑器；C++ 改动先 `Tools/live_compile.ps1`，跑 commandlet 前 `bash Tools/build_all.sh --skip-level` 更新磁盘模块。
- 研究区只读（研究→工程单向），不改研究区文件。

## 执行步骤

1. `py Tools/preflight.py` 期望 `PREFLIGHT: ready`；读 `Docs/workflow/current.json` 与本节。
2. 研究区确认 `Tools/mhfile_codec.py` 解码 `ServerListDlg.bin`/`NumberPad.bin` 的命令与输出（CLI 未验证，先读其头部说明），把输出与 sha256 存到 `Saved/AgentScratch/`，写资料表并逐条核对上面的初步值。
3. 更新 `Tools/original_import/p4_ui_alignment.py` 源与 `Assets/OriginalClient/manifests/p4-ui-alignment.json`（重生成），`--check` → `--check --self-test`；`--strict` 仍允许非 matched 行存在。
4. 对与固定源不同的几何项改 `LXJLoginWidget.cpp` 字面量（一次一类：先 server_list 再 second_password），改完编译 + 读回验证。
5. 写报告、NEXT-SESSION 新节、`py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`。

## 验收命令与期望

```bash
py Tools/preflight.py
# PREFLIGHT: ready
py Tools/original_import/p4_ui_alignment.py --check --self-test
# SELF-TEST: PASS (baseline clean; 15 negative cases detected; strict rejects non-matched)
# 且 ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 ...（matched 数应 ≥ 63，screenshot_derived ≤ 34：按固定源证据实际结果填）
bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
bash Tools/audit_tooling.sh
# RESULT: clean
py Tools/harvest_skill.py --check
# class register is up to date
```

（若研究区仍无法解码：`py Tools/original_import/p4_ui_alignment.py --check` 保持不变 PASS，34 行保持 `screenshot_derived`，卡写 `blocked` + 证据，不宣称固定源已对齐。）

## 覆盖范围与盲区

- 覆盖：两只脚本的固定源解码值、P4 账本对应 34 行的状态与证据、由固定源证据驱动的 `LXJLoginWidget.cpp` 几何改动、门禁与测试。
- 盲区：原版运行时键盘随机顺序机制、原版字体渲染、`EDITSIZE` 等非几何属性、打包 Shipping 副本读回（除非另行验证）。

## 止损

同一问题两轮没有新证据就停下，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不改阈值、不删测试、不把 `screenshot_derived` 写成已验证；研究区解不出就写 `blocked` 结束本卡。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：`py Tools/handoff.py --spec Saved/AgentScratch/handoff.json`。
- 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）。

## 结果

- 提交：LXJ-725 工作提交（`git log --grep "LXJ-725: 服务器列表"` 取 SHA）；报告 `Docs/reports/LXJ-725-serverlist-numberpad-fixed-source.md`。
- 验收：`p4_ui_alignment.py --check --self-test` → `PASS panels=5 elements=100 matched=97 screenshot_derived=0 deviation_registered=3`，`SELF-TEST: PASS (15 negative cases)`；PIE `LOGIN_PANEL: PASS failures=0`；`preflight ready` / `log_scan RESULT: 0` / `audit_tooling clean`。
- 偏差：固定源键序 `7 8 9 / 4 5 6 / 1 2 3` 与 2026 截图键序不同（机制未查明，已登记盲区，按固定源实现）；底板溢出 10 px 保留原版可见行为；按钮/底板贴图仍为近似。
- 风险：编辑器占用 DLL，`build_all.sh --skip-level` LNK1104 未重跑 RunTests；未重烤 Shipping 副本。
- 详见 `Docs/NEXT-SESSION.md` 第 768 节与报告 §4–§5。
