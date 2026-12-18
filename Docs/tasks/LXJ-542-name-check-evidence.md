# 任务卡：LXJ-542（character · 创建界面「检测」按钮/名称校验：固定 CN2025 证据调研与 blocked 裁决）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`e0f5c60`（LXJ-541 完成，NEXT-SESSION §583）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

裁决创建界面「检测」按钮（`LXJButton_OverlapCheck`，现 `SetIsEnabled(false)` 占位）与名称校验：只读固定 CN2025 数据核对
（`Assets/UI/char_make/CharMakeNewDlg.decoded.txt` 来自固定 `client/Image/InterfaceScript/CharMakeNewDlg.bin`；`client/Image/image_msg.bin`
经研究区 `Tools/mhfile_codec.py` 只读解码；研究区 `Docs/capability-report.md` 可执行体结论），产出可复制证据工具
`Tools/char_make_name_evidence.py` 与文档裁决。**有固定规则/服务证据才做实现；无证据则保持按钮 disabled、记录 blocked，不做本地假检测**
（不编造长度/字符集/重名规则，不接假 handler）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 583 节（LXJ-541）。
- `Docs/CREATION-UI-ORIGINAL.md`（`CMID_OverlapCheck` / `CM_OverlapCheckBtnFunc` / 文字 33；D 流程）、`Docs/CREATION-UI-ATLAS.md`、
  `Docs/CREATION-PLAN.md`（LXJ-488/501/540/541 记录：重名检查按钮禁用占位）。
- `Assets/UI/char_make/CharMakeNewDlg.decoded.txt`、`Assets/UI/char_make/ui_text_ids.tsv`、`Tools/prepare_ui_text.py`。
- `Source/LingXuJie/LXJCreationWidget.cpp`（`Button_OverlapCheck` 生成/禁用处）。
- 研究区（只读）：`C:\Users\tk\Desktop\moxiang-study\AGENTS.md`、`Docs/capability-report.md`、`client/Image/InterfaceScript/`、
  `client/Image/image_msg.bin`、`Tools/mhfile_codec.py`。

## 允许修改

- 新增 `Tools/char_make_name_evidence.py`（只读证据工具；解码 `image_msg.bin` 与研究区 codec 同路径方式，不改研究区）。
- `Saved/scratch/lxj542_*`（调研探针/输出切片）。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`（§42）、`Docs/CREATION-UI-ORIGINAL.md`（补固定消息 id 13–17 证据与 blocked 裁决）、
  `Docs/CREATION-PLAN.md`、本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lessons（需要时，用 `py Tools/retro.py add/report`）。

## 禁止

- 不改 C++/UMG/关卡/资产/材质/配置/`Assets/Map/log_allowlist.json`；不改「检测」按钮禁用状态，不新增 `OnOverlapCheck` handler，不写本地
  名称校验/重名假逻辑；不改 `Assets/UI/char_make/*`（只读引用）；不写研究区；不关/不重启编辑器；不跑 `RunGame.ps1`/commandlet；不编造规则。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`powershell -ExecutionPolicy Bypass -File Tools/Status.ps1` 记录编辑器状态（不改动）。
2. 只读核对固定 CN2025 数据（探针 `Saved/scratch/lxj542_probe_name_check.py`）：
   - `CharMakeNewDlg.decoded.txt`：`$BTN @중복체크` 块有 `#ID CMID_OverlapCheck`、`#FUNC CM_OverlapCheckBtnFunc`、`#BTNTEXT 33`；
     `$EDITBOX @이름에디트` 块有 `#ID CMID_IDEDITBOX`、`#EDITSIZE 100 16`，无 `#LIMITBYTES`/`#MAXLEN`/长度上限字段。
   - `image_msg.bin`（CMHFile 只读解码）：33=检测；13=可以使用的角色名称。14=不可使用的角色名称。15=角色创建成功。
     16=角色创建失败。17=角色已满，不可再创建。
   - 全部 `InterfaceScript/*.bin` 只读扫描：220 个脚本 155 解码/65 未解码；只有 `CharMakeNewDlg.bin` 含 `Overlap`（`#FUNC CM_OverlapCheckBtnFunc`）；
     `#LIMITBYTES` 只出现在聊天类输入框，创建名字编辑框没有。
   - 研究区 `Docs/capability-report.md:405`：主客户端可执行体不在安装包内（`MHClient-Connect.exe` 无网络导入，另受 Themida 保护）→
     `CM_OverlapCheckBtnFunc` 实现/请求协议/规则不可得；没有本地规则表。
3. 把上述核对写成 `Tools/char_make_name_evidence.py`（只读、可重复、缺任一证据返回非 0），运行得
   `NAME_CHECK_EVIDENCE: PASS ... verdict=blocked`；确认 `LXJCreationWidget.cpp` 仍 `Overlap->SetIsEnabled(false)` 且无新 handler（`git diff` 无源码）。
4. 文档写裁决与证据（§42、CREATION-UI-ORIGINAL.md、CREATION-PLAN、卡末结果）；需要时加 lesson。
5. 门禁（`log_scan.sh` `RESULT: 0`、`preflight.py` `PREFLIGHT: ready`、`audit_tooling.sh` `RESULT: clean`、`audit_data.py`
   `matches FIXED_PAYLOAD_17`、`harvest_skill.py --check`、`retro.py check`）→ 提交工作 → `handoff.py`（spec 带 `session`）。

## 验收命令与期望

```bash
py Tools/char_make_name_evidence.py
# 期望：NAME_CHECK_EVIDENCE: PASS button=CMID_OverlapCheck func=CM_OverlapCheckBtnFunc text33=检测 msg13=可以使用的角色名称。 msg14=不可使用的角色名称。 msg15=角色创建成功。 msg16=角色创建失败。 msg17=角色已满，不可再创建。 edit_limit=none rules=none main_exe=absent project_button=disabled verdict=blocked
grep -n "Overlap->SetIsEnabled(false)" Source/LingXuJie/LXJCreationWidget.cpp
# 期望：1 行（按钮仍禁用，未接假逻辑）
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：固定 `CharMakeNewDlg` 脚本的检测按钮钩子/文字 id/名字编辑框属性；固定 `image_msg.bin` 13–17 提示原文；全部 InterfaceScript 的
  `Overlap`/长度字段扫描；主客户端可执行体缺失的依据；工程按钮保持 disabled 的只读确认；文档裁决与门禁。
- 盲区：65/220 InterfaceScript 载荷未解码（研究区 codec partial）→ 不能证明其它脚本无名称规则；主客户端可执行体缺失 → `CM_OverlapCheckBtnFunc`
  的真实行为（请求发送/返回码/本地长度或字符集校验/重名与保留字规则）未知；消息 13/14 是客户端本地校验还是服务端返回无法区分；不据此实现，
  不宣称「原作没有重名检查」。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/lxj542/handoff_spec.json`（spec 必须带 `session`）。
- 收尾还要：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`。

## 结果（≤5 行）

- 裁决 blocked（未改 C++/面板/资产）：固定 `CharMakeNewDlg.decoded.txt` 有 `CMID_OverlapCheck`/`#FUNC CM_OverlapCheckBtnFunc`/`#BTNTEXT 33`，名字编辑框 `CMID_IDEDITBOX` 仅 `#EDITSIZE 100 16` 无长度/限制字段；固定 `image_msg.bin` 33=检测、13=可以使用的角色名称。14=不可使用的角色名称。15=角色创建成功。16=角色创建失败。17=角色已满，不可再创建。
- 全部 220 个 InterfaceScript 155 解码/65 未解码，仅 `CharMakeNewDlg.bin` 含该钩子；研究区 `capability-report.md:405` 主客户端可执行体不在安装包内 → 无 `CM_OverlapCheckBtnFunc` 实现/协议与名字规则表；不做本地假检测，`Button_OverlapCheck` 保持 `SetIsEnabled(false)`、无 handler。
- 新增只读证据工具 `Tools/char_make_name_evidence.py` → `NAME_CHECK_EVIDENCE: PASS button=CMID_OverlapCheck func=CM_OverlapCheckBtnFunc text33=检测 msg13=可以使用的角色名称。 msg14=不可使用的角色名称。 msg15=角色创建成功。 msg16=角色创建失败。 msg17=角色已满，不可再创建。 edit_limit=none rules=none main_exe=absent project_button=disabled verdict=blocked`（INFO scripts=155/220 decoded overlap_scripts=1 edit_size=present）。
- 文档：CREATION-SCENE-RESEARCH §42、CREATION-UI-ORIGINAL §8、CREATION-PLAN；门禁 `log_scan RESULT 0`、`preflight ready`、`audit_tooling clean`、`audit_data matches`、`harvest up to date`、`retro OK`。
- 盲区：65/220 InterfaceScript 未解码不能排除其它脚本规则；主 exe 缺失，钩子真实行为与消息 13/14 是本地还是服务端返回未知；不宣称原作无重名检查。证据：`Docs/NEXT-SESSION.md` §584。
