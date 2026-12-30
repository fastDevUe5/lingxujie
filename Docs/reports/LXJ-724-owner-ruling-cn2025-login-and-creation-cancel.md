# LXJ-724（owner 2026-12-30 裁决落地）登录按 CN2025 固定源 + 三条行为偏差按原版改 — 报告

> 任务卡：`Docs/tasks/LXJ-724-owner-ruling-cn2025-login-and-creation-cancel.md`（状态 `done`）
> 日期：2026-12-30 ｜ 执行：`lead` ｜ 基线：`b9897f56`（LXJ-723 指针提交）
> 依据：owner 2026-12-30 18:25 裁决（原文见 `Docs/workflow/current.json` 的 `owner_instruction`）。

## 1. 裁决要点 → 本块落地

| 裁决 | 落地 |
| --- | --- |
| 版本来源统一以研究区固定源 CN2025 为准；登录界面用 `IDDlg.bin` 坐标（N3 y=32/60/31/59；宽 196 vs 197）；2026 已装版仅作参考 | `LXJLoginWidget.cpp` 登录面板几何改 CN2025：对话框 197x150、标题条 197x19、plate 197x150（atlas 框 (702,0)-(899,150)，`SetWidthOverride(197.f)`/`SetSize(FVector2D(197.f,150.f))`）、labels y=42/74、editboxes y=41/73、`RunPanelCheck` 全部期望值与 INFO 报告同步；顶部按钮/保存账号/16+ 徽章仍是 2026 已装参考的 extras（CN2025 脚本无这些元素），账本注明来源。 |
| 登录「取消」按原版禁用 | 保持 `Cancel->SetIsEnabled(false)`（实现不变），注释改为 owner 裁决口径；账本 `button.end` 由 `deviation_registered` 改 `matched` 并写裁决备注。 |
| 创建「检测」重名按钮按无服务端场景禁用 | 保持禁用；账本 `block.238` 保留 `deviation_registered`，备注改为 owner 裁决口径（registered_in LXJ-724）。 |
| 创建面板「取消」按原版“直接关闭对话框”，不弹“保存+重置”确认框 | 新增非反射方法 `ULXJFlowSubsystem::CancelCharMake()`：`AcceptOfflineFrontendEvent(CreationCancelled, MakeOfflineFrontendFacts(false), TEXT("CancelCharMake"))` 成功后 `TravelTo(SelectMap())`；`ULXJCreationWidget::OnCancelClicked()` 只调 `Flow->CancelCharMake()`，删掉原来的 `NotifyOfflineFrontend(...)` + `ResetSelection()`。离线前端机 `CreationCancelled` 行由 Stay 改 Travel：`CharacterCreation -> CharacterSelect`。 |
| 重新生成 P3/P4 账本与门禁 PASS | `Tools/original_import/p3_frontend.py`：TRANSITIONS 行改 Travel、`RULE_COUNTS = {"Entry": 4, "Stay": 10, "Travel": 10}`、binding `creation.cancel` marker 改 `Flow->CancelCharMake();`；重跑 `--assemble` 重生 `p3-frontend-plan.json`/`p3-frontend-ledger.json`。`p4_ui_alignment.py`：登录清单改为 CN2025 基线（`char_login_layout.json` + 2026 参考 `login_ui_layout.json` 仅补 extras）；账本 `p4-ui-alignment.json` 重生（matched=63、deviation=3）。 |
| `ServerListDlg.bin` / `NumberPad.bin` 本轮保持“未知/未验证”，另开小卡，能解就解不能解标 blocked | 34 行保持 `screenshot_derived`，未宣称固定源已对齐；新开 LXJ-725 小卡（调研见本报告 §7 与 NEXT-SESSION 767 之后的工作块）。 |

## 2. 修改 / 新增文件

| 文件 | 性质 | 说明 |
| --- | --- | --- |
| `Source/LingXuJie/LXJLoginWidget.cpp` | 修改 | 登录几何 CN2025 + RunPanelCheck 期望/INFO + 注释；取消保持禁用 |
| `Source/LingXuJie/LXJFlowSubsystem.h` / `.cpp` | 修改 | 新增 `bool CancelCharMake();`（非 UFUNCTION，不改 UCLASS 布局） |
| `Source/LingXuJie/LXJCreationWidget.cpp` | 修改 | `OnCancelClicked()` 调 `Flow->CancelCharMake()`，去掉 ResetSelection |
| `Source/LingXuJie/LXJOfflineFrontend.cpp` | 修改 | `CreationCancelled` 行 → `CharacterSelect / Travel` |
| `Source/LingXuJie/Private/Tests/LXJOfflineFrontendTests.cpp` | 修改 | Stay 11→10 / Travel 9→10；FirstRunPath 创建取消后断言回 CharacterSelect 并可再次 CreateRequested |
| `Tools/original_import/p3_frontend.py` | 修改 | 状态机行/计数/binding marker；`--assemble` 重生 plan+ledger |
| `Tools/original_import/p4_ui_alignment.py` | 修改 | 登录面板源以 CN2025 为基线；自测负例 `panel-status-tamper` 改篡改 `server_list`（login_dialog 现已 matched，篡改它不再改变计算值） |
| `Tools/char_cancel_prefill_evidence.py` | 修改 | 裁决后口径：取消体检查 `Flow->CancelCharMake();` 且无 `ResetSelection`（先剥 `//` 注释）；新增 `CancelCharMake`（CreationCancelled + `TravelTo(SelectMap())`）检查；脚本解码数检查由 `155/220` 改为 `220/220`（研究区 `mhfile_codec` 2026-12-29 恢复密钥后已全解，文件数仍 220）；判定输出 `verdict=owner_ruling_2026-12-30` |
| `Assets/OriginalClient/manifests/p3-frontend-plan.json` / `p3-frontend-ledger.json` | 重生 | 工具输出 |
| `Assets/OriginalClient/manifests/p4-ui-alignment.json` | 重生 | 63 matched / 34 screenshot_derived / 3 deviation_registered |
| `Docs/tasks/LXJ-724-*.md`、本报告、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json` | 新增/更新 | 卡片（结果 ≤5 行）、报告；NEXT-SESSION 767 与指针由 `handoff.py` 提交 |

**未改**：`Source/**` 的其它文件、`Tools/audit_original_replica.py`、既有测试删除、任何 Content 资产、`ServerListDlg`/`NumberPad` 34 行的来源状态。

## 3. 验收证据（2026-12-30 18:36 重跑，全部真实输出）

```text
$ py Tools/original_import/p4_ui_alignment.py --check --self-test
ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=63 reference_conflict=0 screenshot_derived=34 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested
PANELS: login_dialog=matched server_list=screenshot_derived second_password=screenshot_derived char_select=matched char_make=deviation_registered
SELF-TEST: PASS (baseline clean; 15 negative cases detected; strict rejects non-matched)
rc=0

$ py Tools/original_import/p3_frontend.py --check
ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24 guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 b_needs_owner=10 unapproved_b_claims=0
rc=0

$ py Tools/char_cancel_prefill_evidence.py
CANCEL_PREFILL_EVIDENCE: PASS cancel=CMID_CharCancel/CM_CharCancelBtnFunc/text224=取消 make=CMID_CharMake/CM_CharMakeBtnFunc/text50=创建 delete_confirm12=确定要删除该角色吗？ cancel_confirm_msgs=0 editbox_default_text=0 cancel_scripts=1/220 defaults=height50+width50+man_hair_active1 main_exe=absent project_cancel=CancelCharMake project_prefill=none verdict=owner_ruling_2026-12-30
INFO scripts=220/220 decoded cancel_scripts=1 make_scripts=1 edit_size=present sex_default_text=0 woman_hair_active0=yes gauge_max=100
rc=0

$ py Tools/preflight.py
PREFLIGHT: ready

$ bash Tools/log_scan.sh
RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)

$ bash Tools/audit_tooling.sh
RESULT: 0 workflow problem(s)
RESULT: clean
```

同块早先的编译/测试证据（LXJ-724 执行期间）：
- `powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1` → `Live coding succeeded`（18:30:36）。
- 编辑器关闭后：`bash Tools/build_all.sh --skip-level` → build succeeded（18:31:59）。
- `powershell -ExecutionPolicy Bypass -File Tools\RunTests.ps1`（重建磁盘模块之后）→ 185 passed, 0 failed, `ALL TESTS PASSED`；`OfflineFrontend` 相关测试全 Success。

## 4. 覆盖范围与盲区

- 覆盖：登录 15 行几何（CN2025 值）、`button.end`/`block.238`/`block.262` 状态与备注、`CreationCancelled` 状态机行与 binding 锚点、FirstRunPath 测试、P3/P4 两个门禁与 P4 自测、`char_cancel_prefill_evidence.py` 静态校验。
- 盲区：未重跑 PIE 运行时 UI 读回（沿用 LXJ-722 证据；`RunPanelCheck` 的 C++ 期望已改但本块未再进 PIE 打印 INFO 行）；未验证原版 `CMID_CharCancel` 在真实客户端引擎里的行为（依据 owner 裁决与原版按钮契约记录）；未验证 `ServerListDlg.bin`/`NumberPad.bin` 与固定源对齐（转 LXJ-725）；不覆盖美术/字体渲染像素相似度。

## 5. 教训（本块新出现，已处理）

1. **Live Coding 只改编辑器内存**：执行 Live Coding 后直接跑 `RunTests.ps1`（commandlet）跑的是磁盘上的旧模块 DLL，得到旧测试结果（4 failures）；必须先 `bash Tools/build_all.sh --skip-level` 让磁盘模块更新，再跑测试（185 passed）。
2. `Tools/editor_restart.py --action restart` 只在编辑器**运行中**可用；编辑器未运行时输出 `editor is not running - nothing to restart`，此时走 `Tools\EditorGuard.ps1 -Action restart`（规则 1）并补 `Tools\SetupLayout.ps1`。
3. 门禁自测负例不能写死“某行一定是非 matched”：`panel-status-tamper` 原篡改 `login_dialog`→`matched`，基线改为 matched 后不再触发检测；应改成篡改当前仍为非 matched 的面板（`server_list`）。
4. PowerShell 下调 `bash -c '长脚本含引号/分号'` 会被改写，脚本要落到 `Saved/scratch/*.sh` 再执行（本块 `run_accept_724.sh`）。

## 6. 结论

owner 2026-12-30 裁决全部落地：登录面板按 CN2025 固定源对齐、三条行为偏差按原版口径处理、P3/P4 门禁 PASS；34 行 `ServerListDlg.bin`/`NumberPad.bin` 保持 `screenshot_derived` 直到 LXJ-725 给出解码与对照。

## 7. 移交 LXJ-725 的初步事实（调研，未入账）

- 研究区 `C:\Users\tk\Desktop\moxiang-study\Tools\mhfile_codec.py` 头注释：版本基 `15042016` 的 AES-256 密钥已于 2026-12-29 从已安装客户端内存密钥表恢复（`KEY_MOYOI_HEX = "590A34E294F093234CEA"`，AES-256-ECB）。实测 `ServerListDlg.bin`（sha256 `44707b1e57627f3e5a002ae36f5fc0e77a5ac417004f8d627d43fd59087ef921`，1711 bytes 解码）与 `NumberPad.bin`（sha256 `2c7f03237d4bece05f52317088c084c99adfb9eb5f0f69f36195bd2d000ae950`，6248 bytes 解码）现均 `decoded`。旧 JSON 里“blocked unknown_aes_key_version_15042016”的说明已过时。
- 初读两份脚本：`ServerListDlg.bin` 给 `#POINT 385 200 251 389`、`#OFFSET 0 -50`、`LISTCTRL #POINT 30 30 200 350 #HEADHEIGHT 23 #BODYHEIGHT 25`、两个按钮 `40 350 75 19` / `140 350 75 19`（与现截图量测 251x388 / 0,-27 / 41,349,74,19 / 139,349,74,19 不同）；`NumberPad.bin` 给 `#POINT 412 379 196 200`、`#OFFSET 0 -30`、`#EDITBOX 38 35 120 21`、数字键 3 列 x=31/81/131、3 行 y=65/90/115、37x20（现量测 195x210 / 1,-26 / 37,33,124,23 / 30+50c,64+25r,38x20）。固定源与现 34 行有实质差异，需在 LXJ-725 逐行定级。
