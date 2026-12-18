# 任务卡：LXJ-522（character · 登录面板数据落盘：`IDDlg.bin` + `image_msg.bin` → `Assets/UI/char_login` + `--check`）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`4b70a98`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

把固定客户端（CN2025 只读）登录对话框的原始数据落盘成工程内可复算的文本资产，**只做数据落盘，不改任何 C++ / UMG**（登录面板 UI 是下一张 LXJ-523）：

- 固定客户端源：`C:/Users/tk/Desktop/moxiang-study/client/Image/InterfaceScript/IDDlg.bin`（sha256
  `4e6cbd94006bb1d5e0160dd64ad5f24ca7c8bd91dca78e087d978eaa7295c418`，CMHFile version 20152059 type 42 cp949，
  decoded sha256 `e5531d5dfb084226af6049efd0c21309f6ce6bb15f2ba87c44a9641cc0324a91`）与
  `Image/image_msg.bin`（sha256 `bf81d0d098c7255231dd1969cbc91e6934059752c1a32cc24c62ca7b424a9af8`，decoded sha256
  `185524df0360608fb353cc85c7ca72cd8d5db5e71b50e86da551c634f57028a0`）。
- 新增 `Tools/prepare_login_ui.py`（只读复用研究区 `Tools/mhfile_codec.py::decode_record`）：
  - 校验源文件 sha256、decoded sha256、表格文本 sha256；
  - 解析 `$DLG MT_LOGINDLG`：`#POINT 412 279 197 150`、`#SCREENBASE 5 #WINDOWBASE 5 #OFFSET 0 -30`、
    `#BASICIMAGE (0 702 0 899 150)`、`#CAPTIONRECT 0 0 197 19`、`#MOVEABLE 1`、`#ACTIVE 0`；
  - 3 个 `$STATIC`：标题 `(15,3,0,0)` 文本 170「连接」、标签 `(20,42,30,18)` 文本 23「账号」`#TEXTALIGN 1`、
    标签 `(20,74,30,18)` 文本 24「密码」`#TEXTALIGN 1`；
  - 2 个 `$EDITBOX`：`MT_IDEDITBOX` `(58,41,120,21)` 底图 `(852,195)-(972,216)` `#EDITSIZE 300 200`、`MT_PWDEDITBOX`
    `(58,73,120,21)` 同底图 `#EDITSIZE 100 16` `#SECRET 1`，文本色 255,255,255，func `MT_EditReturnFunc`；
  - 2 个 `$BTN`：`MT_OKBTN`/`MT_LogInOkBtnFunc` 文本 25「登录」`(37,114,56,19)` `#TEXTXY 11 4`、`MT_ENDBTN`/`MT_ExitBtnFunc`
    文本 224「取消」`(107,114,56,19)` `#TEXTXY 16 4`，三态图 `(791,152)-(847,171)` / `(791,171)-(847,190)` /
    `(791,191)-(847,209)`，文字色 225,225,225；
  - 写 `Assets/UI/char_login/IDDlg.decoded.txt`（UTF-8 LF 解码文本）与
    `Assets/UI/char_login/char_login_layout.json`（源哈希 + 原始常量 + 解析文本 + 按钮/输入框/静态项）。
- `--check` 重新解码并逐字节比较两份输出文件；期望
  `CHAR_LOGIN_UI_PREPARE: PASS (IDDlg 197x150, 2 editboxes, 2 buttons, texts 170/23/24/25/224)`。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 563 节（LXJ-521）。
- `Docs/CREATION-UI-ATLAS.md` §3f（选角面板数据落盘模式）、`Tools/prepare_char_select_ui.py`、
  `Assets/UI/char_select/char_select_layout.json`、`Saved/scratch/lxj522_probe.py`（研究草稿）。
- 固定客户端 decoded 文本参考：`Saved/scratch/lxj521/IDDlg.bin.txt`（只读，非权威——以固定客户端源重新解码为准）。

## 允许修改

- 新增 `Tools/prepare_login_ui.py`（UTF-8 无 BOM 文本）。
- 新增 `Assets/UI/char_login/IDDlg.decoded.txt`、`Assets/UI/char_login/char_login_layout.json`（文本入库）。
- 文档：`Docs/CREATION-UI-ATLAS.md`（新增 §3g 登录面板数据）、`Docs/CREATION-SCENE-RESEARCH.md`（§22）、
  `Docs/CREATION-PLAN.md`（LXJ-522 段落）、本任务卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。
- `Saved/scratch/*`（草稿/证据）。

## 禁止

- 不改任何 `Source/` C++（不建 `ULXJLoginWidget`、不改 `ALXJLoginGameMode`/`LXJLoginHUD`/`L_Login`；那是 LXJ-523）。
- 不导入/保存 UE 资产、不改 `Content/`、不跑编辑器重建/重启、不跑 `EditorGuard -Action restart`、不用 `RunGame.ps1`。
- 不碰研究区（只读源文件）；不修改 `Assets/UI/char_select/` 或 `Assets/UI/char_make/`。
- 不把推断写成事实：本卡只落盘脚本原值；`#SCREENBASE 5` 的锚点语义（居中锚）只作为数值推断记录（`#POINT 412 = (1024-197)/2`、
  `279 = (768-150)/2 - 30`），不得声称已从客户端源码证实。不得引用 TW 源码作为依据。

## 执行步骤

1. 写 `Tools/prepare_login_ui.py`（从 `Saved/scratch/lxj522/prepare_login_ui.py` 定稿移入；顶部 docstring 写清来源 sha/期望输出）。
2. `py Tools/prepare_login_ui.py` 生成 `Assets/UI/char_login/IDDlg.decoded.txt` 与 `char_login_layout.json`；
   再跑 `py Tools/prepare_login_ui.py --check`，期望 PASS。
3. 独立复算：`py Saved/scratch/lxj522_verify.py` 确认落盘文本与源解码一致、JSON 常量与固定客户端逐项一致；`git diff --stat` 仅上述文本文件。
4. 文档：`Docs/CREATION-UI-ATLAS.md` 新增 §3g（来源 sha、解码结果、表项、`--check` 复现命令与期望输出、盲区）；
   `Docs/CREATION-SCENE-RESEARCH.md` 新增 §22；`Docs/CREATION-PLAN.md` 记录 LXJ-522。
5. 门禁：`bash Tools/log_scan.sh`（RESULT 0）、`py Tools/preflight.py`（PREFLIGHT: ready）、`bash Tools/audit_tooling.sh`（clean）、
   `py Tools/audit_data.py`（matches FIXED_PAYLOAD_17）、`py Tools/harvest_skill.py --check`（up to date）、`py Tools/retro.py check`。
6. 提交（工作文件）→ `py Tools/handoff.py --spec Saved/scratch/handoff.json`（LXJ-522 收尾，`status: done`）。

## 验收命令与期望

```bash
py Tools/prepare_login_ui.py --check
# 期望：CHAR_LOGIN_UI_PREPARE: PASS (IDDlg 197x150, 2 editboxes, 2 buttons, texts 170/23/24/25/224)
sha256sum /c/Users/tk/Desktop/moxiang-study/client/Image/InterfaceScript/IDDlg.bin
# 期望：4e6cbd94006bb1d5e0160dd64ad5f24ca7c8bd91dca78e087d978eaa7295c418
py Saved/scratch/lxj522_verify.py
# 期望：LOGIN_UI_VERIFY: PASS (IDDlg 197x150, texts 170/23/24/25/224, 3 statics, 2 editboxes, 2 buttons)
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：固定客户端 `IDDlg.bin`/`image_msg.bin` 源哈希与 decoded sha 校验；`$DLG` 常量、3 静态项、2 输入框、2 按钮、
  文本 id 170/23/24/25/224 与文本内容、图集矩形逐项断言；`IDDlg.decoded.txt` + `char_login_layout.json` 可 `--check` 逐字节复算；
  独立探针 `Saved/scratch/lxj522_verify.py` 交叉验证。
- 盲区：**不验证客户端运行时布局**（`#SCREENBASE 5` = 居中锚只是由 `#POINT 412 279 197 150` 与 1024×768 的算术推断；
  `#TEXTALIGN 1`/`#TEXTXY`/`#EDITSIZE`/`#MOVEABLE 1`/`#BTNCLICKSOUND` 语义未从客户端源码证实）；不实现登录面板 UI（LXJ-523）；
  不实现账号认证/服务器/取消退出流程；无原作用户截图可逐像素对照；未跑打包/cook。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 `Docs/NEXT-SESSION.md` 第 564 节；验收：PASS（`CHAR_LOGIN_UI_PREPARE: PASS (IDDlg 197x150, 2 editboxes, 2 buttons, texts 170/23/24/25/224)`；`LOGIN_UI_VERIFY: PASS (IDDlg 197x150, texts 170/23/24/25/224, 3 statics, 2 editboxes, 2 buttons)`；源 sha 4e6cbd94…/bf81d0d0…；`log_scan RESULT 0`、`preflight ready`）。
- 修改：新增 `Tools/prepare_login_ui.py`、`Assets/UI/char_login/IDDlg.decoded.txt`、`char_login_layout.json`；文档 `CREATION-UI-ATLAS` §3g、`CREATION-SCENE-RESEARCH` §22、`CREATION-PLAN`。
- 盲区：`#SCREENBASE 5` 居中锚为 `#POINT` 算术推断；`#TEXTALIGN 1`/`#TEXTXY`/`#EDITSIZE`/`#MOVEABLE 1`/`#BTNCLICKSOUND` 语义未验证；UI 在 LXJ-523；无原作截图/认证/服务器。
- 完整证据：`Docs/NEXT-SESSION.md` 第 564 节 / `Docs/CREATION-UI-ATLAS.md` §3g / `Saved/scratch/lxj522_verify.py`。
