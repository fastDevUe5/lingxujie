# 任务卡：LXJ-556（character · 服务器列表对话框按 owner 截图 01 重建，L_Login 的初始界面）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`f87e0df`（LXJ-555 交接指针，NEXT-SESSION §597）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

owner 说「按建议继续」→ 做 **服务器列表**（登录前第一屏，owner 截图 01）。固定 `ServerListDlg.bin` 仍是
`unknown_aes_key_version_15042016`（CN2025 与 live 2026 同 sha `44707b1e…`，blocked），所以按 owner 截图 01 的像素测量在
`ULXJLoginWidget` 里做 UMG（与 LXJ-555 同一 `/Game/UI/Login` 贴图/atlas），不改场景/机位：

1. 新建 `Assets/UI/login_ui/server_list_layout.json`（owner 01 截图测量 + 样本文案，记来源/哈希）：
   - 对话框 **251×388**，中心锚 (0.5,0.5) alignment (0.5,0.5)、offset **(0,−27)**（截图 x 596..846 / y 229..616 @1440×900）；
   - 标题「服务器列表」@ dialog (14,3)，约 22px；表头条 dark navy 200×20 @ (30,30)，文字「服务器名称」居中；
   - 4 行：编号 x≈30、名字 x≈98，行 top = **82, 107, 132, 157**（25px 间距）；样本文案
     `1 剑啸苍穹(新服)`（选中，黄）/ `2 群雄逐鹿` / `3 金戈铁马` / `4 卧虎藏龙`（未选，白）；
   - 按钮 `连接` @ (41,349) / `退出` @ (139,349)，约 **74×19**，复用登录按钮 atlas 56×19 拉伸；`连接` 文字偏黄、`退出` 白。
   - 服务器名/数字是 owner 截图上的样本值（不是固定数据表；没有网络/服务器列表服务）。
2. `ULXJLoginWidget` 的 `BuildTree()` **新增服务器列表层** `ServerListSize`（初始可见；`LoginDialogSize` 初始 Collapsed）：
   - 背景用 `T_CharMakeAtlas` 的 196×150 对话框 plate 分两截拉伸：title strip (702,0)-(898,20) → 251×29，body (702,20)-(898,150) → 251×359
     （atlas plate 是旧版对话框底图，只有这块 196×150；这是「同风格近似」，记盲区）；表头用深色 UBorder（采样 (14,23,33)）；
   - 4 行：编号 + 名字 `UTextBlock`（名字/编号色 选中=黄、其他=白）+ 行透明 `UButton`（`ServerRow0..3Button`，OnClicked 绑
     `OnServerRow0..3Clicked` → `SelectServer(i)` 更新颜色 + `UE_LOG`）；
   - `Button_ServerConnect`（文字 `连接`）→ `OnServerConnectClicked`：隐藏服务器列表、显示原 `LoginDialogSize`（Connections 面板）；
     `Button_ServerExit`（文字 `退出`）→ `OnServerExitClicked`：只 `UE_LOG`（不做退出/关编辑器）；
   - 状态成员 `SelectedServerIndex`（默认 0，首行黄）；初始服务器列表可见、连接面板 Collapsed。
3. `RunPanelCheck` 扩成**状态感知**：断言服务器列表 251×388/中心锚 (0,−27)、标题/表头/4 行文本与行按钮绑定、按钮位置与文本、
   `ServerListSize` 与 `LoginDialogSize` 的可见性互补（初始=列表可见/连接面板隐藏）；其余 LXJ-555 断言保持。无 PIE 时也读得到。
4. 验证：UCLASS 布局变（新增 UPROPERTY/UFUNCTION/成员）→ `editor_restart.py --action close --reason "UBT full build: ... LXJ-556"`
   → `bash Tools/build_all.sh --skip-level` → `Result: Succeeded` → `EditorGuard.ps1 -Action restart` → `SetupLayout` → `login_scene_check`
   → 浮窗 PIE → `login_panel_check` → `LOGIN_PANEL: PASS failures=0`（初始态）→ SlateInspector Snapshot 看到服务器列表（标题/表头/4 行/按钮）
   → 截图 `Saved/Screenshots/LXJ556_server_list_pie.png` → 真实 Slate 点第 2 行 → 日志 `LOGIN: server row 2 selected` → Snapshot 确认
   （可截图 `LXJ556_server_list_row2.png`）→ 点 `连接` → 日志 `LOGIN: server connect -> login dialog` → Snapshot 看到连接面板
   (`连接/账号/密码/登录/取消/游戏官网/账号注册/保存账号`) → 再 `login_panel_check` PASS（连接态）→ 截图 `LXJ556_after_connect_pie.png`
   → `StopPIE` → `lxj540_restore_view.py` 恢复 `L_CharSelect` 62 actors camera `2624,-1853,156` → `select_scene_check` PASS → `log_scan RESULT 0`。
5. 文档（CREATION-SCENE-RESEARCH 新节、CREATION-PLAN、SCENE-ARCHITECTURE 3.1 HUD 列、任务卡、NEXT-SESSION、current.json）→ 门禁 → 提交 → handoff。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §597（LXJ-555）、`Docs/CREATION-SCENE-RESEARCH.md` §51。
- `Source/LingXuJie/LXJLoginWidget.h/.cpp`（LXJ-555 版：196×150 N3 面板/登录条/徽标/保存账号）。
- owner 01 截图 `Docs/reference/login_flow/01_server_list.png`；本轮只读测量 `Saved/scratch/lxj556_scan*.py`、
  `Saved/scratch/lxj555_ui/serverlist_grid.png`、`serverlist_buttons_zoom.png`。

## 允许修改

- `Source/LingXuJie/LXJLoginWidget.h/.cpp`（只登录面板；新增服务器列表层+三个控件组+状态机）。
- 新增 `Assets/UI/login_ui/server_list_layout.json`（文本）。
- 文档：`Docs/CREATION-SCENE-RESEARCH.md`、`Docs/CREATION-PLAN.md`、`Docs/SCENE-ARCHITECTURE.md`、本卡、`Docs/NEXT-SESSION.md`、
  `Docs/workflow/current.json`；`Saved/scratch/lxj556_*`、`Saved/Screenshots/LXJ556_*`。
- 生成不入库：`Content/Maps/L_Login.umap` 不删不动；不改场景。

## 禁止

- 不改研究区；不改 `Assets/Map/*`、`Docs/reference/*`、`Assets/UI/char_*`、`Assets/UI/login_ui` 既有 4 文件；
- 不改 `L_CharMake`/`L_CharSelect`/`L_ReplicaMap17`/`LingXuJie`、场景脚本、GameMode、机位/日光；不改创建/选角面板；不改 `log_allowlist`；
- 不做真实服务器连接/网络/登录，不把 owner 凭据写盘；`ServerListDlg.bin` 仍是 blocked，不假装解出脚本；不宣称服务器列表是动态数据；
- 不 `taskkill`/`Stop-Process`；只在 UCLASS 布局变时合法关一次编辑器并重启；不跑 `RunGame.ps1`。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`Status.ps1` 记录起始（pid 14840 / L_CharSelect 62 / camera 2624,-1853,156）。
2. 写 `Assets/UI/login_ui/server_list_layout.json`（251×388 / offsets / 4 行 / 2 按钮 / 样本文案 / 截图来源与测量）。
3. 改 `LXJLoginWidget.h/.cpp` → 关编辑器 → UBT `--skip-level` → `Result: Succeeded` → 重启 → `SetupLayout`。
4. `login_scene_check` → 浮窗 PIE → `login_panel_check`（初始态）→ Snapshot/Screenshot → 点行2 → 点连接 → Snapshot/Screenshot →
   `login_panel_check`（连接态）→ `StopPIE` → `lxj540_restore_view.py` → `select_scene_check` → `log_scan`。
5. 文档 + 门禁 + 提交 + handoff（spec `Saved/scratch/handoff_lxj556.json`）。

## 验收命令与期望

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/uepy.sh Tools/login_panel_check.py
# 期望（PIE L_Login，初始服务器列表可见）：LOGIN_PANEL: PASS failures=0（INFO 含 server list 251x388...）
bash Tools/uepy.sh Tools/login_scene_check.py
# 期望：LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode ... actors=62
bash Tools/uepy.sh Saved/scratch/lxj540_restore_view.py
# 期望：L_CharSelect loaded=True actors=62 camera 2624,-1853,156
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：owner 01 截图测量落盘；服务器列表 UMG（251×388、标题、表头、4 行、选中态、连接/退出）读回；初始可见/连接面板 Collapsed；
  点行 2 真实 Slate 选择 + 日志；点连接切到连接面板 + 日志 + 截图；`login_panel_check` 两种状态 PASS；`LOGIN_SCENE` / `SELECT_SCENE` 回归；
  恢复 `L_CharSelect`；门禁。
- 盲区：`ServerListDlg.bin` blocked（CN2025/live 2026 同 sha），全部几何/文案来自 owner 01 截图测量；服务器名/行数是截图样本（无网络、无服务器
  列表服务、无真实连接）；标题条/底图用旧 196×150 plate 两截拉伸（不是服务器列表原始底图）；表头 UBorder 颜色为采样近似；点 连接 只切 UI
  状态（不连服务器）；退出只记日志；未做二级密码/启动器；未逐像素整屏；未打包/cook。

## 止损

同一问题两轮没有新证据就停下写卡点报告；不得改阈值/删检查/改其它关卡掩盖。UBT 失败先看编译日志；1 小时内重启 ≤3 次。

## 交接

- 完成后：写 `Saved/scratch/lxj556_section.md` → `py Tools/handoff.py --spec Saved/scratch/handoff_lxj556.json`（spec 带 `session`）。
- 收尾：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/retro.py check`。

## 结果（≤5 行）

- 数据：`Assets/UI/login_ui/server_list_layout.json`（owner 01 像素测量 251×388 中心 (0,−27)、标题「服务器列表」、header「服务器名称」、4 行 top 82/107/132/157 样本 `1 剑啸苍穹(新服)` 黄/`2 群雄逐鹿`/`3 金戈铁马`/`4 卧虎藏龙`、连接 41,349 / 退出 139,349 74×19）；`ServerListDlg.bin` 仍 blocked。
- 实现：`ULXJLoginWidget` 新增 `BuildServerList(Root)` + `ServerListSize` 层 + 4 行透明 UButton→`SelectServer(i)` + `Button_ServerConnect/Exit`；`LoginDialogSize` 初始 Collapsed；`RunPanelCheck` 状态感知（`state server-list|connect-dialog`）。UCLASS 布局变 → UBT `Result: Succeeded` (12:28:32) → EditorGuard restart pid 3664 → Live Coding 修状态断言成功（12:30:21）。
- 验证：初始 `LOGIN_PANEL: PASS failures=0 | INFO state server-list …`；真实 Slate Click 行2 → `LOGIN: server row 2 selected` + `LXJ556_server_list_row2_pie.png`；Click 连接 → `LOGIN: server connect -> login dialog` → 再 `LOGIN_PANEL: PASS … state connect-dialog`；截图 `LXJ556_server_list_pie.png`（1,628,082 B）/ `LXJ556_after_connect_pie.png`；`SELECT_SCENE` PASS、`log_scan 0`；恢复 L_CharSelect 62 actors camera 2624,-1853,156；pid 3664 / windows none。
- 盲区：截图测量与样本服务器名（无服务器服务/网络）；底图=旧 196×150 plate 两截拉伸近似、表头色采样近似；连接只切 UI 不连服务器；退出只日志；未做二级密码/启动器；未打包。证据：`Docs/NEXT-SESSION.md` §598、CREATION-SCENE-RESEARCH §52。
