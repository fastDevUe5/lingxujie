# 任务卡：LXJ-735（original_client_alignment）

> 状态：`done`；scope：`original_client_alignment`；基线提交：`f521bd28`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION 或报告文件。

## 唯一目标

用固定源实现源码钉死二级密码 NumberPad 的键序与点击语义，确认项目实现与固定源一致（LXJ-735 发现输入上限 16 vs 固定源 MAX_CIPHER 4 不符，已改为 4 并在 `RunPanelCheck` 加读回探针），并把证据写入 `second_password_layout.json`（不编造 2026 截图的洗牌规则）：

① 固定源证据（只读研究区 `Saved/AgentScratch/lxj725_NumberPad_cp949.txt` 解码全文 + 实现源码 UTF-8 副本 `Saved/AgentScratch/lxj735_utf8/cNumberPadDialog.cpp.txt` / `.h.txt`）：
- 脚本 `NumberPad.bin`（CN2025，6270 B sha256 `2c7f0323…`）L141-272：行 y 65/90/115 三列 x 31/81/131 依次 `@7 @8 @9 / @4 @5 @6 / @1 @2 @3`，控件 `#ID NUMBERPAD_7` … `#ID NUMBERPAD_3`，`#FUNC NumberPad_DlgFunc`；0 键 `NUMBERPAD_0` (31,140,86,20)，删除 `NUMBERPAD_BACKSPACE` (131,140,37,20)，确认 (101,173,67,19)。
- `cNumberPadDialog.h` L43-58 `enum NUMBER_BUTTONS { e_Btn_0=0, …, e_Btn_9, e_Btn_BackSpace, e_Btn_Max }`。
- `cNumberPadDialog.cpp` L108-118 `Linking()`：`m_pNumberBtn[count] = (cButton*)GetWindowForID(NUMBERPAD_0+count)`（ID 0..9 直接对应数字 0..9）；L128-153 `OnActionEvent`：`NUMBERPAD_BACKSPACE → DecreaseUnit()`，`switch(id)` `case NUMBERPAD_0: nNumber=0; … case NUMBERPAD_9: nNumber=9;` 后 `IncreaseUnit(nNumber)`——**无洗牌 / 重排 / 随机 / 改标签代码**。
- `IncreaseUnit`（L163-176）满 4 位丢弃多余输入；`DecreaseUnit`（L186-196）删末位；`PrintNumberToNumberBox`（L205-265）只向 `MT_SECURITYPW` 显示星号；`SetActive`（L291-299）每次打开调 `Initialize()` 清空。
- 数据面旁证：`image_msg` 两版（CN2025 `bf81d0d0…` / 2026 已装版 `4ff1aab0…`）id 84..97、221、267、1020 文本完全相同（1..9、0、确认/删除/二级密码）；2026 已装版 `NumberPad.bin` 与研究区逐字节相同（6270 B `2c7f0323…`），脚本目录仅此一份；2026 exe/dll 内无 NumberPad 字符串可定位。
- 项目现状：`LXJLoginWidget.cpp:438-528` `BuildSecondPasswordLayer` 用 `KeyDigits[3][3] = {{7,8,9},{4,5,6},{1,2,3}}`，每键按 `Digit` 绑定 `OnSecondPasswordDigit<Digit>Clicked`，位置 `(31+50*Col, 65+25*Row, 37, 20)`；`RunPanelCheck` L1938-1976 已断言键位/文本/绑定/位置/三态/0/删除/确认/关闭——键序与绑定**已与固定源一致**。但输入上限原为 `Code.Len() < 16`（LXJ-562），与固定源 `MAX_CIPHER 4` 不符；已改为 `SecondPasswordMaxDigits = 4`（`SecondPasswordAppendDigit`）并在 `RunPanelCheck` 新增读回探针：连按 1..5 → 码 `1234`、显示 `****`；删除 1 次 → 码 `123`、显示 `***`（探针后清空恢复）。

② 落盘：`Assets/UI/login_ui/second_password_layout.json` 的 `source.keypad_label_note`、`behaviour.note` 改为上述证据结论（固定源键序 = 789/456/123，按 `NUMBERPAD_x` 进入 x，无运行时洗牌；2026 截图 `4 2 3 / 5 8 1 / 9 7 6` 与可得静态证据矛盾，来源无法查明，按盲区保留）；新增 `source.keypad_impl_evidence`（源码路径/行号/关键语句）；重钉 `Assets/OriginalClient/manifests/p4-ui-alignment.json` 中该 JSON 的 sha256 与 `updated_by`（按 `Saved/AgentScratch/lxj733_repin.py` 方式）。

③ 验证：再次在 PIE 读回 NumberPad 布局与键序（`Tools/login_panel_check.py` → `LOGIN_PANEL: PASS failures=0`）并截图二级密码面板；不改 C++，不需要 `live_compile`。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节（第 777 节，LXJ-734）
- `Saved/AgentScratch/lxj725_NumberPad_cp949.txt`（L141-272）、`Saved/AgentScratch/lxj735_utf8/cNumberPadDialog.cpp.txt` / `.h.txt`
- `Source/LingXuJie/LXJLoginWidget.cpp`（`SecondPasswordAppendDigit` L403-413、`OnSecondPasswordDeleteClicked` L1199-1208、`BuildSecondPasswordLayer` L438-565、`RunPanelCheck` L1938-2017）
- `Assets/UI/login_ui/second_password_layout.json`、`Assets/OriginalClient/manifests/p4-ui-alignment.json`
- `Docs/reference/login_flow/04_second_password.png`（2026 截图参照，仅作对照）

## 允许修改

- `Assets/UI/login_ui/second_password_layout.json`（只改 `source.keypad_label_note`、`behaviour.note`，新增 `source.keypad_impl_evidence`；几何/atlas/键序 `rows`/文本不动）
- `Source/LingXuJie/LXJLoginWidget.cpp`（只改 `SecondPasswordAppendDigit` 上限 16→4、相关注释与 `RunPanelCheck` 新增上限/删除读回探针；不新增 UPROPERTY/UFUNCTION/UCLASS）
- `Assets/OriginalClient/manifests/p4-ui-alignment.json`（只重钉该 JSON 的 sha256 与 `updated_by`）
- `Docs/tasks/LXJ-735-numberpad-key-order.md`、`Docs/reports/LXJ-735-numberpad-key-order.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`
- `Saved/AgentScratch/`（临时脚本/截图/校验副本）

## 禁止

- 不改 `LXJLoginWidget.cpp` 键序/布局与既有交互（仅上限 16→4 与探针）；不改 `second_password_layout.json` 的 `keypad.rows`/几何/`image_msg_ids` 既有值。
- 不自行编造 2026 截图的洗牌规则；不把"未查明"写成"已查明"。
- 不启动原客户端（`C:\MoyoI\新墨香` 仅只读文件证据，不运行）、不联网、不做 B01–B10。
- 不重启编辑器（编辑器 PID 5652 运行中）；不重烤 Shipping；不跑 RunTests；不改门禁阈值。
- 不涉及批量资产导入/保存。同一问题两轮没有新证据就停，写卡点报告。

## 执行步骤

1. 写本卡、更新 `Docs/workflow/current.json`（`status` `in_progress` + `next_task`）并单独提交开卡。
2. 编辑 `LXJLoginWidget.cpp`（上限 4 + 注释 + `RunPanelCheck` 探针）；编辑 `second_password_layout.json` 证据字段（结论 + 源码出处 + `behaviour.max_digits`），保持 JSON 可解析；重钉 ledger sha256（`Saved/AgentScratch/lxj735_repin.py`，含 `LXJLoginWidget.cpp`）。
3. 验证并截图：`powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1`（`Live coding succeeded`）→ `bash Tools/uepy.sh Saved/AgentScratch/lxj731_load_login.py` → StartPIE（参数文件 `Saved/AgentScratch/lxj731_pie_args.json`，经 `Tools/mcp.py` 调 `EditorToolset.EditorAppToolset.StartPIE`）→ 切到二级密码面板 → `bash Tools/uepy.sh Tools/login_panel_check.py`（期望 `LOGIN_PANEL: PASS failures=0`）→ 截图 `Saved/AgentScratch/lxj735_shot_numberpad.png` → StopPIE → `Saved/AgentScratch/lxj731_load_default.py` → `bash Tools/uepy.sh Tools/reset_view.py` → `Tools/Status.ps1`（default view yes、windows none）。
4. 门禁：`py Tools/original_import/p4_ui_alignment.py --check`（期望 PASS panels=5 elements=100 matched=97 deviation_registered=3）→ `bash Tools/log_scan.sh`（`RESULT: 0`）→ `py Tools/preflight.py`（`PREFLIGHT: ready`）→ `bash Tools/audit_tooling.sh`（`RESULT: clean`）→ `py Tools/harvest_skill.py --check`（`up to date`）→ `py Tools/audit_data.py`（末行 `matches FIXED_PAYLOAD_17`）。
5. 写报告 `Docs/reports/LXJ-735-numberpad-key-order.md`、NEXT-SESSION 新节（第 778 节）、`Saved/AgentScratch/lxj735_handoff.json` → `py Tools/handoff.py --spec Saved/AgentScratch/lxj735_handoff.json`；然后继续余项清单下一项（缺 2002_EYA.ttf 字族）。

## 验收命令与期望

```bash
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# Live coding succeeded
py Tools/original_import/p4_ui_alignment.py --check
# ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 ... deviation_registered=3
bash Tools/uepy.sh Tools/login_panel_check.py
# LOGIN_PANEL: PASS failures=0
bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# PREFLIGHT: ready
bash Tools/audit_tooling.sh
# RESULT: clean
py Tools/harvest_skill.py --check
# class register is up to date
py Tools/audit_data.py
# 末行 skill doc : matches FIXED_PAYLOAD_17（既有 BLK-001 输入 hash 漂移仍在）
```

## 覆盖范围与盲区

- 覆盖：固定源实现源码（`cNumberPadDialog.cpp`/`.h`）+ NumberPad 脚本 + 两版 image_msg 对照证明键序 789/456/123、ID→数字直连、无洗牌、满 4 位丢弃、删除末位、遮罩显示；`p4_ui_alignment --check` 证明 ledger sha256 重钉与来源一致；PIE `RunPanelCheck` 读回证明项目实现键序/位置/文本/三态与固定源一致，并探针证明 4 位上限与删除末位（`1234`/`****`→`123`/`***`）；截图为视觉留证。
- 盲区：2026 已装版截图 `4 2 3 / 5 8 1 / 9 7 6` 的成因不明（无源码、禁止联网/启动客户端、exe 无可定位字符串），仅作盲区记录；键帽像素级字形仍受缺 2002_EYA.ttf 字族影响；只验编辑器内 PIE，未重烤 Shipping/启动器读回；不是原版运行时比对。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再 `py Tools/handoff.py --spec Saved/AgentScratch/lxj735_handoff.json`（写 `NEXT-SESSION` + `Docs/workflow/current.json` 并做指针提交；spec 字段见 `Tools/handoff.py` 头注释）。未提交的交接不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/harvest_skill.py --check`（`up to date`）、`py Tools/audit_data.py`（末行 `matches FIXED_PAYLOAD_17`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 工作提交（见 handoff `work_commit`）；报告 `Docs/reports/LXJ-735-numberpad-key-order.md`；NEXT-SESSION 第 778 节。
- 结论：固定源 `cNumberPadDialog.cpp` L108-118/L128-153 + `NumberPad.bin` L141-272 + 两版 image_msg 证明键序 789/456/123、ID→数字直连、无洗牌；项目 `BuildSecondPasswordLayer` 键序/绑定/位置已一致。发现上限 16 与固定源 `MAX_CIPHER 4` 不符 → `SecondPasswordMaxDigits = 4`（L397/`:412`）。
- 落地：`LXJLoginWidget.cpp` 上限 4 + `RunPanelCheck` L2023-2043 读回探针；`second_password_layout.json` 证据/`behaviour.max_digits=4`；ledger 重钉（`LXJLoginWidget.cpp` `04a75a08…`、`second_password_layout.json` `5a845e51…`）。
- 验收：live_compile `Live coding succeeded`；`login_panel_check.py` → second-password 首次 `FAIL failures=1`（已知 `SecondPasswordKey0 hovered=1` 悬停瞬态）重跑 `LOGIN_PANEL: PASS failures=0`（`Saved/AgentScratch/lxj735_report_second-password-after-typing.txt`）；截图 `Saved/AgentScratch/lxj735_shot_numberpad.png` / `lxj735_shot_numberpad_typed.png`（输入 7 8 9 4 5 只显示 `****`）；`p4_ui_alignment --check` → `PASS panels=5 elements=100 matched=97 deviation_registered=3`；log_scan `RESULT: 0`；preflight `PREFLIGHT: ready`；audit_tooling `clean`；harvest_skill `up to date`；audit_data 末行 `matches FIXED_PAYLOAD_17`（既有研究区 BLK-001 输入 hash 漂移 `Docs/replica-manifest.json` `17779c2`，非本卡）。
- 偏差/风险：初版卡"不改 C++"已按固定源上限修正改为允许（仅上限/探针，不新增 UPROPERTY/UFUNCTION/UCLASS）；2026 截图键序 `4 2 3 / 5 8 1 / 9 7 6` 成因未查明作盲区；字族缺 2002_EYA.ttf；未重烤 Shipping、未跑 RunTests。
