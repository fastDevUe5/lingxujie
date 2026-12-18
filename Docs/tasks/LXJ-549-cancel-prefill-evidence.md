# 任务卡：LXJ-549（character · 创建面板「取消」语义与已有 def 再进创建预填：固定 CN2025 证据调研 → blocked 裁决）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`1436d68`（LXJ-548 完成，NEXT-SESSION §590）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

只读核对固定 CN2025 数据，裁决两个流程细节：
1. 创建面板「取消」按钮（`CMID_CharCancel` / `#FUNC CM_CharCancelBtnFunc` / `#BTNTEXT 224=取消`）的真实行为
   （现状工程 = `ULXJCreationWidget::OnCancelClicked → ResetSelection()` 恢复默认，不返回登录/选角）；
2. 已有已提交角色 def 时再次进入创建面板是否预填旧角色（现状工程 = 新面板默认空名字/默认选项，不预填；LXJ-541 实测记录）。
核对：`Assets/UI/char_make/CharMakeNewDlg.decoded.txt` 脚本块（取消/创建按钮字段、编辑框/值字段有无默认文本、`#GUAGECURVALUE 50`
与 `#ACTIVE` 初始态）、`image_msg.bin` 是否有取消确认文案（仅 12 `确定要删除该角色吗？` 属选角删除确认）、全部固定 InterfaceScript
的取消钩子引用、研究区 `Docs/capability-report.md:405` 主客户端可执行体缺失、工程 `LXJCreationWidget.cpp` 的 OnCancelClicked/
ResetSelection/无 `GetCharacterDef`/`HasCharacterDef` 预填入口。**有固定实现/规则证据才改；无证据则保持现状并记 blocked**，产出只读证据工具
`Tools/char_cancel_prefill_evidence.py`。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 590 节（LXJ-548）、第 583 节（LXJ-541：已有 def 再进创建为默认空态）、
  §584（LXJ-542 同类 blocked 裁决范式）。
- `Docs/CREATION-UI-ORIGINAL.md`（取消按钮行、D 流程、§8 名称证据）、`Assets/UI/char_make/CharMakeNewDlg.decoded.txt`、
  `Assets/UI/char_make/ui_text_ids.tsv`、`Tools/prepare_ui_text.py`。
- `Source/LingXuJie/LXJCreationWidget.cpp`（`OnCancelClicked`、`ResetSelection`、`GetDefinition`）、`LXJFlowSubsystem.h/.cpp`。
- 研究区（只读）：`Docs/capability-report.md`、`client/Image/image_msg.bin`、`client/Image/InterfaceScript/*.bin`、
  `Tools/mhfile_codec.py`。

## 允许修改

- 新增 `Tools/char_cancel_prefill_evidence.py`（纯只读证据工具，缺任一证据 exit 1）。
- `Saved/scratch/lxj549_*`（探针输出切片）。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§46）、`Docs/CREATION-UI-ORIGINAL.md`（追加 §9 证据/裁决）、`Docs/CREATION-PLAN.md`、
  本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lessons（需要时，用 `py Tools/retro.py add/report`）。

## 禁止

- 不改 C++/UMG/面板/Flow 子系统/关卡/资产/材质/配置/`Assets/Map/log_allowlist.json`；不改取消行为或预填行为（无固定证据）；
  不改 `Assets/UI/char_make/*`；不写研究区；不关/不重启编辑器；不跑 `RunGame.ps1`/commandlet；不跑 PIE（纯只读证据 + 源码静态核对）；
  不编造客户端语义；不把「无证据」写成「客户端就是这样」。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`Tools/Status.ps1` 记录起始（`L_CharSelect` 62 actors、camera `2624,-1853,156`、
   windows none；不改动编辑器）。
2. 只读核对固定 CN2025 数据（`CharMakeNewDlg.decoded.txt`、`image_msg.bin` 全 1422 条、220 个 InterfaceScript 解码扫描、
   `capability-report.md:405` 主 exe 缺失）与工程源码（`LXJCreationWidget.cpp` 取消 → ResetSelection 默认值；全文件无
   `GetCharacterDef`/`HasCharacterDef` 预填入口；`ULXJFlowSubsystem` 只存一份 def 供选角/世界读）。
3. 写成 `Tools/char_cancel_prefill_evidence.py`（缺任一证据 exit 1），运行得 `CANCEL_PREFILL_EVIDENCE: PASS ... verdict=blocked`。
4. 文档写裁决与证据（CREATION-SCENE-RESEARCH §46、CREATION-UI-ORIGINAL §9、CREATION-PLAN、卡末结果）；需要时加 lesson。
5. 门禁（`log_scan.sh` `RESULT: 0`、`preflight.py` `PREFLIGHT: ready`、`audit_tooling.sh` `RESULT: clean`、`audit_data.py`
   `matches FIXED_PAYLOAD_17`、`harvest_skill.py --check`、`retro.py check`）→ 工作提交 → `handoff.py`（spec 带 `session`）。

## 验收命令与期望

```bash
py Tools/char_cancel_prefill_evidence.py
# 期望：CANCEL_PREFILL_EVIDENCE: PASS cancel=CMID_CharCancel/CM_CharCancelBtnFunc/text224=取消 make=CMID_CharMake/CM_CharMakeBtnFunc/text50=创建 delete_confirm12=确定要删除该角色吗？ cancel_confirm_msgs=0 editbox_default_text=0 cancel_scripts=1/155 defaults=height50+width50+man_hair_active1 main_exe=absent project_cancel=ResetSelection project_prefill=none verdict=blocked
grep -n "Cancel->OnClicked.AddDynamic\|OnCancelClicked" -A3 Source/LingXuJie/LXJCreationWidget.cpp
# 期望：取消按钮绑定 OnCancelClicked，其函数体仅调 ResetSelection()
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：固定脚本取消/创建按钮块字段与文字 id；编辑框/value 字段无默认文本、高度/体格 GUAGECURVALUE 50、男性发型 `#ACTIVE 1`
  的固定初始态；固定消息表取消确认文案（仅删除角色确认 12，无创建取消确认）；全部 InterfaceScript 的取消钩子唯一引用；
  主客户端可执行体缺失依据；工程取消→ResetSelection 默认值/无预填入口的只读断言与可复制工具；文档裁决与门禁。
- 盲区：主客户端可执行体缺失 → `CM_CharCancelBtnFunc` 真实行为（是否关闭创建面板/返回上一状态/只重置/发请求）未知；65/220
  InterfaceScript 未解码；无账号/持久化服务证据 → 再次进入创建是否预填已提交角色无法从固定数据证明（当前实现为默认空态，仅记录）；
  不据此改语义，也不宣称「客户端取消=重置」或「客户端不预填」；未运行 UE/PIE（无代码/资产改动）。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/lxj549/handoff_spec.json`（spec 必须带 `session`）。
- 收尾还要：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`。

## 结果（≤5 行）

- 完成：只读证据工具 `Tools/char_cancel_prefill_evidence.py` → `CANCEL_PREFILL_EVIDENCE: PASS cancel=CMID_CharCancel/CM_CharCancelBtnFunc/text224=取消 make=CMID_CharMake/CM_CharMakeBtnFunc/text50=创建 delete_confirm12=确定要删除该角色吗？ cancel_confirm_msgs=0 editbox_default_text=0 cancel_scripts=1/155 defaults=height50+width50+man_hair_active1 main_exe=absent project_cancel=ResetSelection project_prefill=none verdict=blocked`（INFO `scripts=155/220 decoded ... edit_size=present sex_default_text=0 woman_hair_active0=yes gauge_max=100`）。
- 裁决 blocked，不改行为：固定脚本只有取消钩子名/按钮文案/固定初始值（编辑框无默认文本、`CMID_SexType` 无初始 `#TEXT`、男发 `#ACTIVE 1`/女发 `#ACTIVE 0`、高度/体格 `#GUAGECURVALUE 50`），`image_msg` 无创建取消确认文案（12=`确定要删除该角色吗？` 为删除确认），220 脚本仅 `CharMakeNewDlg.bin` 含取消/创建钩子（155 解码），主 exe 缺失；工程 `LXJCreationWidget.cpp:1054` Cancel→`OnCancelClicked`→仅 `ResetSelection()`，无 `GetCharacterDef`/`HasCharacterDef` 预填入口。
- 验收：`grep -n "Cancel->OnClicked.AddDynamic\|OnCancelClicked" -A3 Source/LingXuJie/LXJCreationWidget.cpp` → `:1054` 绑定 + `:679-682` 仅 `ResetSelection();`；`bash Tools/log_scan.sh` → `RESULT: 0`；`py Tools/preflight.py` → `PREFLIGHT: ready`；文档 `CREATION-SCENE-RESEARCH.md` §46 / `CREATION-UI-ORIGINAL.md` §9 / `CREATION-PLAN.md` 同步；未改 C++/关卡/资产/allowlist。
- 盲区：主 exe 缺失 → `CM_CharCancelBtnFunc` 真实行为（关闭/返回/仅重置/发请求）未知；65/220 InterfaceScript 未解码；无账号/持久化服务证据 → 再进创建是否预填已提交 def 不可判定（保持默认空态，LXJ-541 实测）；未跑 UE/PIE。证据：`Docs/NEXT-SESSION.md` §591。
