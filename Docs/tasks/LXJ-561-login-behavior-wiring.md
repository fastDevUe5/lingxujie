# 任务卡：LXJ-561（character · 登录前 UI 空行为收尾：官网/账号注册 URL + 保存账号持久化 + 服务器列表退出）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`90f89c6`（LXJ-560 交接指针，NEXT-SESSION §602）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

owner 2026-12-26「ok, 继续」→ 接 `next_candidates` 第 1 条：**登录前 UI 还只写日志的三处空行为接上**。UI 几何/文案不变；
**只改 `.cpp` 的函数体（不新增 UPROPERTY/UFUNCTION/成员 → 无 UCLASS 布局变 → 只 Live Coding，不关编辑器）**：

1. **游戏官网** → `UKismetSystemLibrary::LaunchURL(TEXT("https://mx.moyoi.cn/index.html"))`；**账号注册** →
   `UKismetSystemLibrary::LaunchURL(TEXT("http://passport.moyoi.com/reg.ftl"))`。URL 来源 = 官方公开启动器页 launcher1
   （镜像 `Docs/launcher_preview/board/index.html`，2026-12-26 抓取）的「进入官网」「注册账号」链接；日志 `LOGIN: button site clicked -> <url>` /
   `LOGIN: button register clicked -> <url>`。客户端 `MT_BtnCNFunc` 原函数体仍未恢复——这是官网自己的链接目标。
2. **保存账号**：写 `Saved/LXJLoginAccount.txt`（UTF-8 无 BOM，**只记账号名，绝不写密码/二级密码**）：
   - `NativeConstruct`：文件存在且非空 → `IdBox->SetText(...)`、`SaveAccountCheck->SetIsChecked(true)`、日志
     `LOGIN: saved account restored (len=N)`（不打印账号）。
   - `OnSaveAccountChanged(bool)`：checked 且账号文本非空 → `FFileHelper::SaveStringToFile`（ForceUTF8WithoutBOM）→ 日志
     `save account checkbox = 1 (persisted=1, len=N)`；checked 但空 → 不写、日志 `(empty account, not written)`；unchecked →
     `IFileManager::Get().Delete(...)` → 日志 `save account checkbox = 0 (saved account deleted=0/1)`。
   - `OnLoginClicked`：若 checked 且账号非空 → 再存一次 → 日志 `LOGIN: saved account on login = 1 (len=N)`；然后照旧进二级密码（LXJ-557）。
   - 文件不存在时默认仍是 unchecked / 空账号（原 `#SETCHECK 0`）。
   - `RunPanelCheck` 原第 906 行 `!SaveCheck->IsChecked()` 断言改为**状态感知**：checked 合法（恢复态）且若文件存在非空 →
     它的文本必须等于 `LoginIdBox` 文本（失败 `save-account checked: saved account file does not match LoginIdBox`）；INFO 的固定
     `保存账号 checkbox unchecked` 改成动态 `unchecked` / `checked (saved account restored)`（Failures==0 才写）。
3. **服务器列表 退出** → 日志 `LOGIN: server list exit clicked -> QuitGame` + `UKismetSystemLibrary::QuitGame(this, GetOwningPlayer(),
   EQuitPreference::Quit, false)`（PIE 里只停 PIE，编辑器不动）。
4. **取消**仍 disabled（owner 02 截图证据，不改）；**二级密码真实校验**仍 blocked（无服务端）；网络/账号校验不做。
5. 文档：`Docs/CREATION-PLAN.md` LXJ-561 条、`Docs/CREATION-SCENE-RESEARCH.md` 新节、`Docs/NEXT-SESSION.md` 新节、本卡 done、current.json；提交 + handoff。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §602、`Docs/CREATION-SCENE-RESEARCH.md` §51（LXJ-555 的三个空行为）/ §53（LXJ-557 二级密码）。
- `Source/LingXuJie/LXJLoginWidget.{h,cpp}`：`NativeConstruct`、`OnServerExitClicked`/`OnSiteClicked`/`OnRegisterClicked`/`OnSaveAccountChanged`/`OnLoginClicked`、
  `RunPanelCheck`（原 `!IsChecked` 断言）。
- 官方 API 核实：`Engine/Source/Runtime/Engine/Classes/Kismet/KismetSystemLibrary.h:1811 LaunchURL(const FString&)`、`:649 QuitGame(...)`；
  `Runtime/Core/Public/Misc/FileHelper.h` `SaveStringToFile/LoadFileToString`；`HAL/FileManager.h` `IFileManager::Delete`。
- 测试入口：`Tools/login_panel_check.py`（`LingXuJie.LoginPanelCheck` → `Saved/scratch/login_panel_check.txt`）；
  `Tools/login_scene_check.py` 会 `load_level(L_Login)`（PIE 前）；`Tools/uepy.sh`；SlateInspector `Snapshot/Click/Type/Screenshot`；
  `Saved/scratch/lxj554_pie_start_args.json`、`lxj554_stop_args.json`、`lxj540_restore_view.py`；`Saved/scratch/lxj561_*`。

## 允许修改

- `Source/LingXuJie/LXJLoginWidget.cpp`（只改函数体 + 2 个头 include；不改 .h）。
- `Docs/tasks/LXJ-561-login-behavior-wiring.md`、`Docs/CREATION-PLAN.md`、`Docs/CREATION-SCENE-RESEARCH.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。
- `Saved/scratch/lxj561_*`、`Saved/Screenshots/LXJ561_*.png`、`Saved/LXJLoginAccount.txt`（测试用 dummy `lxjtester`，测完删）。
- 不改 `Launcher/`（启动器）；不改 UE 关卡/资产/其他源码。

## 禁止

- 不自称已经做了「原客户端 MT_BtnCNFunc / MT_CheckBoxIDSaveFunc 的真实恢复」——只是用官方站点链接 + 合理本地持久化（盲区要写清）；
- 不写/抄 owner 真实账号或任何密码/二级密码；测试账号用 dummy `lxjtester`；日志只写长度/结果不写文本；
- 不改 UI 几何/文案/三态/音效；不加 UPROPERTY/UFUNCTION/成员；不改 header → 不触发 UCLASS 重编；
- 不重启/关闭编辑器；不 `taskkill`/`Stop-Process`；不 `RunGame.ps1`；不动别人的窗口；不写研究区；不提交 Saved/。
- 不用容差/跳过失败掩盖 mismatch。

## 执行步骤

1. `py Tools/preflight.py` → ready。改 `LXJLoginWidget.cpp` 的 include + `LoginSavedAccountFilePath()` 辅助 + `NativeConstruct` restore +
   三个 handler + `OnLoginClicked` 保存 + `RunPanelCheck` 的 checkbox 断言/INFO → `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` →
   `Live coding succeeded`（PID 3664 不变）。
2. `bash Tools/uepy.sh Tools/login_scene_check.py` → `LOGIN_SCENE: PASS`（会 load L_Login）。StartPIE（`lxj554_pie_start_args.json`）→
   `login_panel_check` → `LOGIN_PANEL: PASS failures=0 | INFO state server-list`（默认 unchecked）。
3. Slate：Snapshot 找 服务器列表 连接/退出 ref → Click 连接 → Snapshot 登录面板（textbox tb? / checkbox cb? / 游戏官网 / 账号注册）→ Type `lxjtester` 到账号 textbox →
   Click 保存账号 → 读 `Saved/LXJLoginAccount.txt` == `lxjtester` + 日志 persisted=1 len=9 → Snapshot checkbox checked。
   → Click 游戏官网/账号注册（日志带 URL；会开浏览器则照实写）→ StopPIE → StartPIE → 连接 → Snapshot textbox 显示 `lxjtester` + checkbox checked +
   日志 `saved account restored (len=9)` → `login_panel_check` PASS（INFO `保存账号 checkbox checked (saved account restored)`）→
   Click 保存账号 unchecked → 日志 deleted + 文件不存在 → Snapshot checkbox unchecked。→ StopPIE → StartPIE → 连接（默认无文件 → unchecked）→
   点一次 保存账号（先不输入）等。→ 测 退出：StopPIE→StartPIE（server-list）→ Snapshot 找 退出 ref → Click → 日志 `server list exit clicked -> QuitGame`，
   PIE 停（`login_panel_check` → no PIE world）→ 编辑器仍在（pid 3664）。
4. `bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py` 回 L_CharSelect → `select_scene_check` PASS → `log_scan` 0；删除 `Saved/LXJLoginAccount.txt`。
5. 文档 + 门禁 + 提交 + handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py
# 期望：PREFLIGHT: ready
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# 期望：Live coding succeeded（PID 3664 不变）
bash Tools/uepy.sh Tools/login_scene_check.py
# 期望：LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode ... actors=62
bash Tools/uepy.sh Tools/login_panel_check.py
# 期望：LOGIN_PANEL: PASS failures=0 | INFO state server-list; ...（默认 unchecked）
# 真实 Slate：Click 连接 → Type 账号 lxjtester → Click 保存账号 → 日志 persisted=1 len=9 → 读 Saved/LXJLoginAccount.txt == lxjtester
#   → StopPIE/StartPIE → 连接 → Snapshot textbox "lxjtester" + checkbox checked + 日志 saved account restored (len=9)
#   → login_panel_check：LOGIN_PANEL: PASS failures=0 | INFO state connect-dialog; ... 保存账号 checkbox checked (saved account restored)
#   → Click 保存账号 → 文件删除、checkbox unchecked → 日志 saved account deleted=1
#   → Click 游戏官网/账号注册 → 日志带 https://mx.moyoi.cn/index.html / http://passport.moyoi.com/reg.ftl
#   → Click 退出 → 日志 server list exit clicked -> QuitGame → PIE 停止
bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py
# 期望：L_CharSelect loaded=True actors=62 camera 2624,-1853,156
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：三个空行为的真实接线（`UKismetSystemLibrary::LaunchURL` / `FFileHelper` 文件读写 / `QuitGame`）；默认态与恢复态；文件内容 == dummy 账号；
  checkbox 勾/取消；restore after PIE restart；RunPanelCheck 默认 PASS 与 restore 态 PASS；`log_scan 0`；恢复 `L_CharSelect`。
- 盲区：URL 来源是官方公开启动器页的「进入官网/注册账号」链接（不是恢复出的 `MT_BtnCNFunc` 原代码，可能有跟踪参数差异）；
  没有验证浏览器是否真的打开成功（`LaunchURL` 没有返回值，只记日志/调用）；持久化位置 `Saved/LXJLoginAccount.txt` 是工程自选（原客户端
  `MT_CheckBoxIDSaveFunc` 的实际写盘格式/位置未知）；只存账号名；没有网络登录/账号校验/二级密码校验；取消仍 disabled；退出在 PIE 里只是停 PIE。
  只改 cpp（无 UCLASS 重编）；未重启编辑器（pid 3664）。

## 止损

同一问题两轮没有新证据就停下写卡点报告；不得改阈值/删检查。若 `LoginURL` 打开失败照样记录失败，不改实现口径降低要求。
若 `.h` 必须改（类布局变）→ 停：改走 `editor_restart.py` 合法流程（本卡当前不需要）。

## 交接

- 完成后：写 `Saved/scratch/lxj561_section.md` → `py Tools/handoff.py --spec Saved/scratch/handoff_lxj561.json`（带 `session`）。
- 收尾：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/harvest_skill.py --check`。

## 结果（≤5 行）

- 完成：`LXJLoginWidget.cpp` 三处空行为接线（不改 .h → 只 Live Coding 3 次成功，pid 3664）：游戏官网 `https://mx.moyoi.cn/index.html`、账号注册 `http://passport.moyoi.com/reg.ftl`（`UKismetSystemLibrary::LaunchURL`）；保存账号 ↔ `Saved/LXJLoginAccount.txt`（`FFileHelper`；勾选写/取消删/登录再写/NativeConstruct 恢复）；服务器列表 退出 → `QuitGame`。`RunPanelCheck` 原 `!IsChecked()` / Id 空 两条默认态断言 → 状态感知（恢复态 PASS）。
- 实测（浮窗 PIE + SlateInspector）：Type `lxjtester` → `textbox "lxjtester"`；Click checkbox → `persisted=1, len=9`、文件 `[lxjtester]`；Stop/Start PIE → `saved account restored (len=9)`、`checkbox [checked]`、`LOGIN_PANEL PASS … checkbox checked (saved account restored)`；点登录 → `saved account on login = 1 (len=9)` + `state second-password` PASS；取消勾选 → `deleted=1`、文件消失、PASS unchecked；再重启默认空/unchecked PASS；Click 退出 → `server list exit clicked -> QuitGame` → `no PIE world`，editor pid 3664 仍活。
- 证据：截图 `Saved/Screenshots/LXJ561_login_saved_account.png`（1,655,071 B，1286×760，账号 lxjtester + 勾选）；`L_CharSelect` 已恢复 62 actors camera 2624,-1853,156；`SELECT_SCENE PASS`；`log_scan 0`；`Saved/LXJLoginAccount.txt` 测后删；`Assets/Map/log_allowlist.json` +1 自己的空 ref 探针失误（count 1）；`PREFLIGHT: ready`。
- 盲区：URL 来自官方公开 launcher1 页链接（不是恢复 MT_BtnCNFunc 原函数）；保存位置/格式自选（原 MT_CheckBoxIDSaveFunc 未知），只存账号名、无密码/二级密码；无网络登录/校验；取消仍 disabled；`QuitGame` 在 PIE 只停 PIE。证据：NEXT-SESSION §603、CREATION-SCENE-RESEARCH §54。
