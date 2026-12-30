# 任务卡：LXJ-739（original_client_alignment）

> 状态：`done`；scope：`original_client_alignment`；基线提交：`d4ecd07b`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行** + 指向 NEXT-SESSION 节号与报告文件；完整证据写报告 `Docs/reports/LXJ-739-installed-client-baseline.md`。

## 唯一目标

按 owner 2026-12-30 22:41 三条裁决（m00481）落地：① 字体 `2002_EYA.ttf`「无所谓」，关闭 LXJ-736 字体阻塞（`owner_waived`）；② 以**本机已装原作客户端** `C:\MoyoI\新墨香` 为唯一参照基线、不再比较版本。据此把登录节点仍按 CN2025/研究区兄弟版本落地的项改为已装客户端实测表现：登录对话框几何改按 `IDDlg_N3.bin`（196×150、label y32/60、editbox y31/59、checkbox (24,86,16,16) 文字 (43,84)）；NumberPad 键序 4 2 3 / 5 8 1 / 9 7 6、提示语「请输入二级密码。」、服务器名与选中行黄色按已装客户端参考截图对齐并验证；更新横切状态、清单、门禁、决策与报告。

## 允许修改

- `Source/LingXuJie/LXJLoginWidget.cpp`、`Assets/UI/login_ui/login_ui_layout.json`、`Assets/UI/login_ui/second_password_layout.json`、`Assets/OriginalClient/manifests/p4-ui-alignment.json`、`Tools/original_import/p4_ui_alignment.py`。
- `Docs/reports/LXJ-737-login-ui-fixed-source.md`、`Docs/reports/LXJ-739-installed-client-baseline.md`、`Docs/DECISIONS.md`、`Docs/tasks/LXJ-736-eya-font.md`、`Docs/tasks/LXJ-739-installed-client-baseline.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。
- 临时脚本只放 `Saved/AgentScratch/`。

## 禁止

- 不启动原客户端（只读其已装文件与既有参考截图）、不联网、不做 B01–B10；不关闭编辑器（PID 5652 常开，C++ 走 `Tools/live_compile.ps1`）。
- 不改与登录节点无关的 char_select / char_make 资产；不改已入库关卡；不为任何事项改窗口尺寸/位置；不把 `owner_waived` 写成「字形 verified」。

## 执行步骤

1. 核实已装客户端 `Data/Interface/Windows/*.bin` sha 与内容：`IDDlg_N3.bin` 几何、`ServerListDlg.bin`/`NumberPad.bin` sha 与参考截图一致；记录偏差项。
2. 改 `LXJLoginWidget.cpp`：登录对话框几何按 N3；NumberPad 键序按已装客户端运行时 4 2 3 / 5 8 1 / 9 7 6；同步 `RunPanelCheck` 断言与日志；`live_compile.ps1` 编译成功。
3. 改两个 layout JSON + `p4_ui_alignment.py` 盘点基线 + 重生成 `p4-ui-alignment.json` 账本，`--check` 与 `--self-test` 通过。
4. 编辑器 PIE 跑 `LingXuJie.LoginPanelCheck`（三面板），读回 snapshot 位置/颜色；截 `lxj739_dialog.png`、`lxj739_numpad.png`。
5. 更新 `lxj737_stage_inventory.py` 重生成清单，更新 LXJ-737 报告横切表、写 LXJ-739 报告、`Docs/DECISIONS.md` D35、LXJ-736 卡关单、Timeline 任务、`handoff.py` 写第 783 节并指针提交。

## 验收命令与期望

```bash
cd /c/Users/tk/Desktop/lingxujie
py Tools/original_import/p4_ui_alignment.py --check
# 期望：PASS panels=5 elements=100 matched=97 ... deviation_registered=3；PANELS 行 login_dialog=matched server_list=matched second_password=matched
py Tools/original_import/p4_ui_alignment.py --self-test
# 期望：SELF-TEST: PASS
py Tools/audit_server_list_color.py
# 期望：... PASS（row1 (255,219,0) x362，无 (255,234,0)）
py Tools/preflight.py
# 期望：PREFLIGHT: ready（handoff 后为 done 指针仍须无 PROBLEM）
```

## 覆盖范围与盲区

- 覆盖：已装客户端 `IDDlg_N3.bin` 几何与实现/PIE snapshot 一致（196×150、checkbox origin 683,497 相对 24,86、文字 726,581 相对 43,84）；NumberPad 9 键运行时位置（4/2/3 y537、5/8/1 y562、9/7/6 y587；x 714/764/814）；三面板 `LOGIN_PANEL: PASS failures=0`；选中行色/服务器名/提示语对齐已装客户端参考截图。
- 盲区：① 已装客户端 `NumberPad.bin` 脚本静态键序仍为 7 8 9 / 4 5 6 / 1 2 3，运行时为何呈现 4 2 3 / 5 8 1 / 9 7 6（洗牌/断线重排机制）未查明，只对齐可见结果；② 已装客户端没有 `2002_EYA.ttf`，SimSun 替代是 owner 豁免，不记字形 verified；③ 参考截图只覆盖已显示的文字色/位置，O2/O3/O4/O5/O6/O7/O9 未收口；④ char_select/char_make 为下游另案（char_make 旧 3 项 deviation_registered 未在本卡收口）。

## 止损

- 已装客户端文件/截图不足以判定某差异时，按已装客户端实际可见表现落实现并如实写盲区，不再引入第三份来源或发明规则；编辑器中运行时读回 FAIL 先看是否 live-state 瞬态（hover 键已知瞬态），重试一次仍 FAIL 即停下写卡点报告；同一问题不连试两次以上。

## 交接

- 报告 `Docs/reports/LXJ-739-installed-client-baseline.md`；`Docs/DECISIONS.md` D35；LXJ-736 卡已关单；`Saved/AgentScratch/lxj739_handoff.json` → `py Tools/handoff.py --spec Saved/AgentScratch/lxj739_handoff.json`（写 NEXT-SESSION 第 783 节，`status=done` + `next_candidates`）。
- 收尾门禁：`py Tools/preflight.py`、`py Tools/audit_data.py`（末行 `matches FIXED_PAYLOAD_17`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/harvest_skill.py --check`（`up to date`）、`bash Tools/log_scan.sh`（`RESULT: 0`）。

## 结果（≤5 行）

- 工作提交：见 `Docs/NEXT-SESSION.md` 第 783 节 / handoff `work_commit`；报告 `Docs/reports/LXJ-739-installed-client-baseline.md`；卡 `done`。
- 字体：owner 裁决「这个字体无所谓」→ SimSun 替代 `owner_waived`，LXJ-736 关单（`closed_by_owner`），不记字形 verified。
- 基线对齐：登录对话框按 `IDDlg_N3.bin` 196×150（label y32/60、editbox y31/59、checkbox 24,86/43,84）；NumberPad 键序 4 2 3 / 5 8 1 / 9 7 6；提示语、服务器名、选中行色按已装客户端参考截图，全部 PIE 读回 `LOGIN_PANEL: PASS failures=0`。
- 验收：`p4_ui_alignment.py --check` PASS panels=5 elements=100 matched=97 deviation_registered=3；`--self-test` PASS；`audit_server_list_color.py` PASS；live_compile succeeded。
- 盲区保留：洗牌机制未查明、SimSun 不冒充原版字形、O2–O7/O9 未收口、char_make 3 项旧偏差属下游。
