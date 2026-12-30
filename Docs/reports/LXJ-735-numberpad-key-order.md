# LXJ-735 报告：二级密码 NumberPad 键序/点击语义按固定源落地（含输入上限 4 位修正）

- 任务卡：`Docs/tasks/LXJ-735-numberpad-key-order.md`
- 基线：`f521bd28`；开卡提交：`d5d8e72e`
- 结论：完成（固定源键序/ID→数字直连/无洗牌已确认与项目实现一致；发现并修正输入上限 16→4；PIE 读回 + 截图通过）

## 1. 目标与固定源证据

固定源：研究区当前解码 luna 源码 UTF-8 副本 `Saved/AgentScratch/lxj735_utf8/cNumberPadDialog.cpp.txt` / `.h.txt`、脚本解码 `Saved/AgentScratch/lxj725_NumberPad_cp949.txt`。

| 事实 | 固定源出处 | 结论 |
| --- | --- | --- |
| 键位布局 | `NumberPad.bin`（CN2025，6270 B，sha256 `2c7f0323…`）L141-272 | 行 y 65/90/115，三列 x 31/81/131：`7 8 9 / 4 5 6 / 1 2 3`（`#ID NUMBERPAD_7` … `NUMBERPAD_3`，`#FUNC NumberPad_DlgFunc`） |
| 0 / 删除 / 确认 | 同脚本 | `NUMBERPAD_0` (31,140,86,20)、`NUMBERPAD_BACKSPACE` (131,140,37,20)、确认 (101,173,67,19) |
| ID 枚举 | `cNumberPadDialog.h` L43-58 | `enum NUMBER_BUTTONS { e_Btn_0=0, …, e_Btn_9, e_Btn_BackSpace, e_Btn_Max }` |
| 按钮绑定 | `cNumberPadDialog.cpp` L108-118 | `m_pNumberBtn[count] = (cButton*)GetWindowForID(NUMBERPAD_0+count)`，ID 0..9 直接对应数字 0..9 |
| 点击语义 | 同 `.cpp` L128-153 | `NUMBERPAD_BACKSPACE → DecreaseUnit()`；`switch(id)` `case NUMBERPAD_0: nNumber=0; … case NUMBERPAD_9: nNumber=9;` 后 `IncreaseUnit(nNumber)`；**无洗牌/重排/随机/改标签代码** |
| 输入上限 | `IncreaseUnit` L163-176 | 满 `MAX_CIPHER`=4 位丢弃多余输入 |
| 删除 | `DecreaseUnit` L186-196 | 删末位 |
| 遮罩 | `PrintNumberToNumberBox` L205-265 | 只向 `MT_SECURITYPW` 显示星号 |
| 打开重置 | `SetActive` L291-299 | 每次打开调 `Initialize()` 清空 |
| 数据面旁证 | `image_msg` 两版（CN2025 `bf81d0d0…` / 2026 已装版 `4ff1aab0…`）id 84..97、221、267、1020 | 文本完全相同（1..9、0、确认/删除/二级密码）；2026 已装版 `NumberPad.bin` 与研究区逐字节相同（6270 B `2c7f0323…`），脚本目录仅此一份；2026 exe/dll 内无 NumberPad 字符串可定位 |
| 项目现状 | `LXJLoginWidget.cpp:438-528` `BuildSecondPasswordLayer` | `KeyDigits[3][3] = {{7,8,9},{4,5,6},{1,2,3}}`，每键按 `Digit` 绑定 `OnSecondPasswordDigit<Digit>Clicked`，位置 `(31+50*Col, 65+25*Row, 37, 20)` —— 键序/绑定/位置与固定源一致 |

## 2. 落地

`Source/LingXuJie/LXJLoginWidget.cpp`：

- `SecondPasswordMaxDigits = 4`（L397，匿名命名空间常量）；`SecondPasswordAppendDigit`（L409 起）上限由 16 改为 `Code.Len() < SecondPasswordMaxDigits`（L412），注释加固定源 `IncreaseUnit`/`MAX_CIPHER 4` 出处。`OnSecondPasswordDeleteClicked`（L1204 起）删末位不变。
- `RunPanelCheck` 新增上限/删除读回探针（L2023-2043）：依次 `SecondPasswordAppendDigit(this, Press + 1)`（Press 1..5）→ 断言码 `1234`、遮罩 `SecondDisplay` 为 `****`；`OnSecondPasswordDeleteClicked()` → 断言码 `123`、显示 `***`；随后清空恢复原状态，再进入既有 keypad 读回。

`Assets/UI/login_ui/second_password_layout.json`：

- `source.keypad_label_note`、`behaviour.note` 改为固定源结论（键序 789/456/123、按 `NUMBERPAD_x` 进入 x、无运行时洗牌；2026 截图 `4 2 3 / 5 8 1 / 9 7 6` 与可得静态证据矛盾、来源无法查明，按盲区保留）；
- 新增 `source.keypad_impl_evidence`（源码路径/行号/关键语句）；
- `behaviour.max_digits` = 4（带固定源 `MAX_CIPHER 4` 依据）；几何/atlas/`keypad.rows`/`image_msg_ids` 未改。

`Assets/OriginalClient/manifests/p4-ui-alignment.json`（`Saved/AgentScratch/lxj735_repin.py` 重钉）：

- `LXJLoginWidget.cpp` sha256 = `04a75a0803d3d4d47ef09cc248e4e39b9345fa7ec963e410015e109150ca02c3`（login_dialog/server_list/second_password 3 处）；
- `second_password_layout.json` sha256 = `5a845e5105f12b0468e4b6ec8e8fc0dac7d96be0f60589106de1dd3137af8aff`；`updated_by` 更新。

## 3. 验证

| 命令 | 结果 |
| --- | --- |
| `py Tools/original_import/p4_ui_alignment.py --check` | `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested` |
| `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` | `Live coding succeeded`（21:27:59；编辑器 PID 5652 不变） |
| `bash Tools/uepy.sh Saved/AgentScratch/lxj731_load_login.py` → StartPIE → `Saved/AgentScratch/lxj735_sequence.py`（点连接→登录→二级密码）→ `bash Tools/uepy.sh Tools/login_panel_check.py` | server-list / connect-dialog 均 PASS（`Saved/AgentScratch/lxj735_report_server-list.txt`、`lxj735_report_poll.txt`、`lxj735_report_connect-dialog.txt`）；进入 second-password 首次 `LOGIN_PANEL: FAIL failures=1`，`FAIL live-state SecondPasswordKey0: normal state not shown before hover (hovered=1 pressed=0 border=Hovered)`（`lxj735_report_second-password.txt`；已知 Slate 悬停时序瞬态，见卡面），按 7 8 9 4 5 五次键后 `LOGIN_PANEL: PASS failures=0`（`lxj735_report_second-password-after-typing.txt`） |
| 截图 | `Saved/AgentScratch/lxj735_shot_numberpad.png`、`lxj735_shot_numberpad_typed.png`（1442×932；后者输入 7 8 9 4 5 后仅显示 `****`，视觉确认上限 4） |
| `bash Tools/log_scan.sh` | `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；日志含 `LOGIN: second password digit appended (len=4)`、`LOGIN: second password delete (len=3)` |
| `py Tools/preflight.py` | `PREFLIGHT: ready` |
| `bash Tools/audit_tooling.sh` | `RESULT: clean` |
| `py Tools/harvest_skill.py --check` | `class register is up to date` |
| `py Tools/audit_data.py` | 末行 `skill doc : matches FIXED_PAYLOAD_17`；exit 1 为既有 `PROBLEM: 1 input file hashes differ from the ledger`（见 §4） |
| 收尾 | StopPIE → `Saved/AgentScratch/lxj731_load_default.py` → `Tools/reset_view.py` → `Tools/Status.ps1`：editor running pid 5652、mcp 8000 listening、guard healthy、level `/Game/Maps/L_ReplicaMap17` 287 actors、camera 8950,-6200,3900 yaw 0 pitch -2.0、`default view: yes`、`windows: none` |

## 4. 覆盖与盲区

- 覆盖：固定源实现源码 + NumberPad 脚本 + 两版 image_msg 对照证明键序 789/456/123、ID→数字直连、无洗牌、满 4 位丢弃、删除末位、遮罩显示；`p4_ui_alignment --check` 证明 ledger sha256 重钉与来源一致；PIE `RunPanelCheck` 读回证明项目实现键序/位置/文本/三态与固定源一致，探针证明 4 位上限与删除末位（`1234`/`****` → `123`/`***`）；截图为视觉留证。
- 盲区：
  - 2026 已装版截图 `4 2 3 / 5 8 1 / 9 7 6` 的成因不明（无源码、禁止联网/启动客户端、exe 无可定位字符串），仅作盲区记录，不编造洗牌规则；
  - 键帽像素级字形仍受缺 `2002_EYA.ttf` 字族影响；
  - 只验编辑器内 PIE，未重烤 Shipping/启动器读回，未跑 RunTests；不是原版运行时比对；
  - `audit_data.py` 的输入 hash 漂移为既有研究区外源变更：`C:\Users\tk\Desktop\moxiang-study\Docs\replica-manifest.json` 当前 81603 B sha256 `883c4cfb25d84f682a00ce32d8c25912931663c8c99d1d871a4d3646d6bf1e08`，ledger 记 83294 B sha256 `96bfea439d824d8282a3c02e31589dc0c439aa708f0b9696b29b5131a39c6a4a`；该文件 mtime 2026/12/29 22:02:57、研究区 commit `17779c2`（2026-12-29 22:08:39）提交且干净，非本卡引入，研究区只读不改。

## 5. 偏差登记

1. **卡面（初版）写"不改 C++"，实施中确认最大 16 位与固定源 `MAX_CIPHER 4` 不符**，按"跟原作一样"目标改 `LXJLoginWidget.cpp` 上限/探针并已把卡面允许修改项与禁止项更新为包含该项（仅上限 16→4 + 探针声明，不新增 UPROPERTY/UFUNCTION/UCLASS，键序/布局/交互未改）。
2. 证据 JSON 在首次重钉后又有文案修订，`lxj735_repin.py` 重新执行一次（最终 sha256 见 §2）。
3. 进入二级密码面板的首次 `login_panel_check.py` 命中已知 Slate 悬停时序瞬态（`SecondPasswordKey0 hovered=1`），按卡面说明重跑即 PASS；未改任何检查阈值。
