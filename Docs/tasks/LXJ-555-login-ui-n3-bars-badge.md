# 任务卡：LXJ-555（character · 登录前 UI 补齐：登录条 + 16+ 徽标 + 连接面板 `IDDlg_N3`（保存账号 / 游戏官网 / 账号注册））

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`e4a3163`（LXJ-554 交接指针，NEXT-SESSION §596）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

owner 2026-12-26 同意「登录条 + 16+ 徽标 + 连接面板新控件」，并授权用桌面的官方《新墨香》安装（`C:\MoyoI\新墨香`）做**参照**。
本卡只补 `L_Login` 的 UI 皮肤与控件（不改场景/机位/GameMode，不改角色创建/选角面板）：

1. `Tools/prepare_login_ui_n3.py`（只读源：live 2026 `Image/InterfaceScript/IDDlg_N3.bin`、`image_msg.bin`、`image_path.bin`、`Image/2D/6.tif`，
   以及 `Docs/reference/login_flow/01_server_list.png`）→ `Assets/UI/login_ui/`：
   - `IDDlg_N3.decoded.txt` + `login_ui_layout.json`（196×150；标题 170 连接；标签 23/24 账号/密码 @y32/60；两个 editbox @(58,31)/(58,59,120,21)；
     登录/取消 37,114 / 107,114 56×19 原 atlas；**上置两按钮** `MT_BTN_SITE` (25,−30,70,21) / `MT_BTN_REGIST` (102,−30,70,21)，
     atlas normal/over (700,692)-(770,713)、press (700,734)-(770,755)，文本 1198 游戏官网 / 1199 账号注册（CN2025 image_msg 已有）；
     **`$CHECKBOX MT_CB_IDSAVE` (24,86,16,16)**，page 201 → `image_path` 第 201 行 `./image/2D/6.tif`，
     `#CHECKIMAGE` (751,18)-(769,36) 选中 / `#CHECKBOXIMAGE` (751,0)-(769,18) 未选 / `#SETCHECK 0`；
     文本 1698 保存账号（只在 live 2026 image_msg 有，CN2025 无）；上置按钮文字色 225,225,225）。
     → 与 owner 截图 02 的像素测量（对话框 196×150、checkbox 16×16 @ y86、顶按钮 70×21 @ y−30）一致。
   - `T_LoginCheckbox.png` = 固定 CN2025 `2D/6.tif`（page 201，uncompressed 4-sample 1024²）decoded 后裁 18×36 两条（上=未选，下=选中，RGBA）。
   - `T_AgeBadge.png` = owner 01 截图右上 16+ CADPA「适龄提示」裁剪（RGBA，圆角外透明）；尺寸/位置来自截图测量
     （原图 x 1317..1414 / y 45..168（含窗口标题条 24px）→ 内容坐标 top 21, right margin 27 → 屏幕右上 (−27, 20)，97×124）。
2. `Tools/build_login_ui.py`（编辑器内，官方 `AssetImportTask` + `TextureFactory`，同 `build_helper_ui.py`）→
   `/Game/UI/Login/T_LoginCheckbox`、`/Game/UI/Login/T_AgeBadge`（TEXTUREGROUP_UI / TMGS_NO_MIPMAPS / TC_EDITOR_ICON / sRGB；幂等）
   → `LOGIN_UI_TEXTURES: PASS ...`。
3. `Source/LingXuJie/LXJLoginWidget.h/.cpp`（需 UBT 全编：新增 UPROPERTY/UFUNCTION → `editor_restart.py --action close` + `build_all.sh --skip-level`）：
   - 按 `IDDlg_N3` 更新：对话框 196×150；标签 y32/60；editbox y31/59（x58,w120,h21）；登录/取消位置不变；点声音不变。
   - 新增 `LoginBarTop` / `LoginBarBottom`（同 LXJ-506 创建面板：`/Game/UI/CharMake/T_LoginBarTop/Bottom`，顶部 128、底部 −128 拉伸全宽）。
   - 新增 `LoginAgeBadge`（`/Game/UI/Login/T_AgeBadge`，右上锚点 (1,0)、alignment (1,0)、position (−27,20)、size 97×124）。
   - 新增 `Button_Site` / `Button_Register`（`游戏官网` / `账号注册`；atlas 新 rect；点击只 `UE_LOG`，未证官方 URL 不擅自联网/开浏览器）。
   - 新增 `LoginSaveAccount`（`UCheckBox`，style 用 `T_LoginCheckbox` 两条 18×18 → 16×16 显示；默认未选 `SETCHECK 0`），旁边
     `LoginSaveAccountText`「保存账号」@ (43,84)，点击/切换只改内存状态 + `UE_LOG`（无账号持久化，不写盘）。
   - `RunPanelCheck` 更新断言（新几何、上置两按钮、checkbox 默认未选且可切、两登录条、徽标、新文本）。
4. 验证：`bash Tools/uepy.sh Tools/login_scene_check.py`（L_Login 103 口径仍 PASS）→ 浮窗 PIE → `bash Tools/uepy.sh Tools/login_panel_check.py`
   → `LOGIN_PANEL: PASS failures=0`；SlateInspector Snapshot/Screenshot → `Saved/Screenshots/LXJ555_login_pie.png`（README 版面对照）；
   `StopPIE` → `Saved/scratch/lxj540_restore_view.py` 恢复 `L_CharSelect` 62 actors camera `2624,-1853,156`；`log_scan RESULT 0`。
5. 文档（CREATION-SCENE-RESEARCH 新节、CREATION-PLAN、SCENE-ARCHITECTURE 3.1 HUD 列、任务卡、NEXT-SESSION、current.json）→ 门禁 → 提交 → handoff。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §596（LXJ-554）、§585（LXJ-543 按钮声音）、§547（LXJ-506 登录条）、
  `Docs/CREATION-SCENE-RESEARCH.md` §50。
- `Source/LingXuJie/LXJLoginWidget.h/.cpp`、`LXJCreationWidget.cpp` BuildTree 的登录条段（LXJ-506）、`Tools/login_panel_check.py`、
  `Tools/login_scene_check.py`、`Tools/build_helper_ui.py`（UI 贴图导入模式）、`Tools/prepare_login_ui.py`（L122 解码 IDDlg 模板）。
- 本轮只读探查：`Saved/scratch/lxj555_live_ui/IDDlg_N3.bin.txt`（live 2026 解码）、`live2026_image_msg.txt`、`cn2025_image_msg.txt`、
  `cn2025_image_path.txt`（index 201 → `image/2D/6.tif`）、`Saved/scratch/lxj555_ui/`（量测 crop）。

## 允许修改

- 新增 `Tools/prepare_login_ui_n3.py`、`Tools/build_login_ui.py`、`Assets/UI/login_ui/*`。
- `Source/LingXuJie/LXJLoginWidget.h/.cpp`（只登录面板）、`Tools/login_panel_check.py`（如其依赖旧 INFO 文本）。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`、本卡、`Docs/NEXT-SESSION.md`、
  `Docs/workflow/current.json`；`Saved/scratch/lxj555_*`、`Saved/Screenshots/LXJ555_*`。
- 生成不入库：`Content/UI/Login/*.uasset`、`Content/Maps/L_Login.umap`（不动内容）。

## 禁止

- 不写研究区；不改 `Assets/Map/*`、`Docs/reference/*`、`Docs/reference/login_flow/*`、既有 `Assets/UI/char_*`；
- 不改 `L_CharMake`/`L_CharSelect`/`L_ReplicaMap17`/`LingXuJie` 关卡、场景脚本、GameMode、机位/日光；不改 94 留档；
- 不改创建/选角面板；不改 `log_allowlist`；不跑 `RunGame.ps1`；不 `taskkill`/`Stop-Process`；只在 UCLASS 布局变更时合法关一次编辑器并重启；
- 不把 owner 登录凭据写进任何文件/日志；不用 live 实例联网登录做本卡验收（本卡只用它的只读文件 + owner 截图）；不宣称新按钮有真实官网/注册/保存账号功能。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`Tools/Status.ps1` 记录起始（pid 14896 / L_CharSelect 62 / camera 2624,-1853,156）。
2. 写 `Tools/prepare_login_ui_n3.py` → 生成 `Assets/UI/login_ui/{IDDlg_N3.decoded.txt, login_ui_layout.json, T_LoginCheckbox.png, T_AgeBadge.png}`
   （`--check` 复算哈希）→ 打印 `LOGIN_UI_N3_PREPARE: PASS (...)`。
3. 写 `Tools/build_login_ui.py` 并 `bash Tools/uepy.sh Tools/build_login_ui.py` → `LOGIN_UI_TEXTURES: PASS ...`（两张贴图导入 + 属性读回）。
4. 编辑 `LXJLoginWidget.h/.cpp` → `py Tools/editor_restart.py --action close --reason "UBT full build: LXJLoginWidget UCLASS layout (new UPROPERTY/UFUNCTION for IDDlg_N3 controls, bars, badge)"`
   → `bash Tools/build_all.sh --skip-level` → `Result: Succeeded` → `powershell -ExecutionPolicy Bypass -File Tools/EditorGuard.ps1 -Action restart`
   → `Tools/SetupLayout.ps1` → `bash Tools/uepy.sh Tools/login_scene_check.py`（会载入 L_Login）→ 浮窗 PIE → `login_panel_check.py` → 截图 →
   `StopPIE` → `lxj540_restore_view.py` → `Status.ps1`（L_CharSelect 62 / camera 2624,-1853,156 / windows none）。
5. 若截图与 owner 02 有偏差，只调登录面板几何/贴图；两轮不成就停。
6. 文档 + 门禁（preflight、log_scan、audit_tooling、audit_data、harvest_skill、retro check）+ 提交 + handoff（spec `Saved/scratch/handoff_lxj555.json`）。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready
py Tools/prepare_login_ui_n3.py --check
# 期望：LOGIN_UI_N3_PREPARE: PASS (...)
bash Tools/uepy.sh Tools/build_login_ui.py
# 期望：LOGIN_UI_TEXTURES: PASS ...
bash Tools/uepy.sh Tools/login_panel_check.py
# 期望（PIE L_Login）：LOGIN_PANEL: PASS failures=0（含 N3 按钮/复选框/登录条/徽标断言）
bash Tools/uepy.sh Tools/login_scene_check.py
# 期望：LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode ... actors=62
bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py
# 期望：L_CharSelect loaded=True actors=62 camera 2624,-1853,156
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：IDDlg_N3 解码/布局 JSON/文本；checkbox 图集裁片、16+ 徽标裁片哈希；两张 UI 贴图导入与属性读回；登录面板 196×150 新几何、
  上置两按钮、保存账号复选框、登录条、徽标读回；PIE 截图；L_Login 场景回归与 `L_CharSelect` 恢复；门禁。
- 盲区：IDDlg_N3 与 live 2026 `image_msg` 是 owner 授权的**新版官方参照**，不是 CN2025 固定载荷（CN2025 的 `IDDlg_N3` 不存在；
  `1698 保存账号` 只在 live 2026，已记来源）；16+ 徽标是由 owner 截图裁出（无固定原图/无 alpha 源，圆角 alpha 为几何遮罩近似）；
  新按钮的 MT_BtnCNFunc 真实 URL/打开浏览器行为未解（点击只记日志）；保存账号的持久化（MT_CheckBoxIDSaveFunc）未解（只切状态）；
  `Cancel` 仍 disabled（原版 MT_ExitBtnFunc 退出流程未做）；服务器列表/二级密码/启动器不在本卡；未逐像素对照整屏；未做打包/cook。

## 止损

同一个问题两轮没有新证据就停下写卡点报告；不得改阈值/删检查/改其它关卡掩盖。UBT 失败先看 `Saved/Logs/` 编译日志；不反复重启
（1 小时 >3 次会被 `editor_restart.py` 拒）。

## 交接

- 完成后：写 `Saved/scratch/lxj555_section.md` → `py Tools/handoff.py --spec Saved/scratch/handoff_lxj555.json`（spec 带 `session`）。
- 收尾：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/retro.py check`。

## 结果（≤5 行）

- 参照：owner 授权的 live 2026 `IDDlg_N3.bin` 可解（196×150；标签 y32/60；editbox y31/59；上置 游戏官网/账号注册 25/102,−30,70×21；保存账号 checkbox 24,86,16×16 `#SETCHECK 0`；1698 只在 live 2026 image_msg）→ `Assets/UI/login_ui/{IDDlg_N3.decoded.txt,login_ui_layout.json,T_LoginCheckbox.png,T_AgeBadge.png}`；与 owner 02 截图像素测量逐项一致。
- 实现：`prepare_login_ui_n3.py --check` PASS；`build_login_ui.py` → `/Game/UI/Login/T_LoginCheckbox`（18×36，CN2025 page 201=6.tif）与 `T_AgeBadge`（94×119，owner 01 截图裁片）→ `LOGIN_UI_TEXTURES: PASS (2/2)`；`LXJLoginWidget`（UBT `Result: Succeeded`，editor pid 14840）改 196×150 + 新控件 + 登录条 + 徽标 + RunPanelCheck 断言。
- 验证：`LOGIN_PANEL: PASS failures=0` + 新 INFO；真实 Slate Click checkbox `[unchecked]`→`[checked]` 日志 `LOGIN: save account checkbox = 1 (widget state only, not persisted)`；Click site 日志 `LOGIN: button site clicked (official URL not resolved; no browser)`；截图 `LXJ555_login_pie.png`（1,654,413 B）/ `LXJ555_login_checked.png`；LOGIN_SCENE PASS、SELECT_SCENE PASS、log_scan 0；恢复 L_CharSelect 62 actors camera 2624,-1853,156。
- 盲区：IDDlg_N3/1698 是 live 2026 参照非 CN2025 固定；徽标来自截图（几何 alpha 近似）；MT_BtnCNFunc URL / MT_CheckBoxIDSaveFunc 持久化未解（只状态+日志）；Cancel 仍 disabled；服务器列表/二级密码/启动器未做。证据：NEXT-SESSION §597、CREATION-SCENE-RESEARCH §51。
