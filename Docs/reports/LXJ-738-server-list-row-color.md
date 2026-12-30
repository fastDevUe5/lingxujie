# LXJ-738 报告：服务器列表选中行色机制查明（版本裁决 + 参考截图硬测量 + 机械门禁）

- 阶段 goal：`goal-eff1ee84-c939-4327-b220-21bd2452de9a`（树 `tree-9da349e79020f74c`「登录UI固定源余项收口」，任务 `listctrl`）
- 范围：`list_ctrl` 选中行色（LXJ-734 遗留的 255,219,0 vs 255,234,0 冲突）；不改 C++，不启原客户端、不联网、不做 B01–B10。
- 结论：**verified**——① 版本裁决：CN2025 `ServerListDlg.bin` 走 `$LISTCTRL -> cListCtrl`，而 `ServerListDialog.cpp:112 RGBA_MAKE(255,234,0,255)` 属于另一版本的 `cListDialog` 路径，**不是 CN2025 基线**；② 参考截图硬测量：选中行带内唯一亮色 `(255,219,0)` × 362 px，整个面板 0 个 `(255,234,0)`，头/未选行只有纯白；③ 实现 `FLinearColor::FromSRGBColor(FColor(255, 219, 0, 255))` 与实测一致、无需改代码；④ 新增纯 stdlib 门禁 `Tools/audit_server_list_color.py`（`RESULT: PASS`），`server_list_layout.json` 的 `selected_color_source` 改写并重钉账簿 sha；⑤ `p4_ui_alignment --check` PASS。

## 1. 版本裁决（为什么 255,234,0 不是基线）

| 事实 | 来源 | 结论 |
| --- | --- | --- |
| CN2025 `ServerListDlg.bin` 唯一一份，1726 B，sha256 `44707b1e…`，脚本用 `$LISTCTRL` | 研究区 `client/Image/InterfaceScript/ServerListDlg.bin`（与 2026 已装版同 sha） | CN2025 的服务器列表控件由 `$LISTCTRL` 创建 |
| `$LISTCTRL` 解析为 `case 8: new cListCtrl`；`$LISTDLG`（case 13）才是 `new cListDialog` | `Saved/AgentScratch/lxj734_utf8/cScriptManager.cpp`（与 `lunaref_ui_utf8` 副本逐行一致） | CN2025 列表控件是 **cListCtrl** |
| `ServerListDialog.cpp`（061209 注释版）把 `GetWindowForID(SL_LISTCTRL)` 强转 `cListDialog*`，并调 `SetShowSelect / SetStyle(LDS_SERVERLIST) / AddItem` | `Saved/AgentScratch/lxj734_utf8/ServerListDialog.cpp` | 这些 API 只存在于 `cListDialog` 路径；`cListCtrl` 没有 → 该 cpp 是 `$LISTCTRL` 之后改用 `cListDialog` 的**另一版本** |
| `ServerListDialog.cpp:112 m_dwColor = RGBA_MAKE(255,234,0,255)` | 同上 | 只适用于兄弟版本路径，**不能**作为 CN2025 cListCtrl 路径的常量 |
| `cReportItem.h:28` RITEM 行文字默认 `0xffffffff`；`cReportItem.h:84` 表头默认 `RGB_HALF(255,255,255)`；`cListCtrl::Render` 无选中改色分支；`m_wSelectOption` 默认 0（hover 才画 LISTOVERIMAGE） | `lxj734_utf8/cListCtrl.cpp`、`cReportItem.h` | 固定源能给白字，**给不出选中黄** → 选中黄取「跟原作一样」的参考截图实测 |

## 2. 硬测量（参考截图，1441×921）

工具 `Saved/AgentScratch/lxj738_measure.py`（Pillow，DSH 运行时 python），输出 `Saved/AgentScratch/lxj738_measure.txt`、`Saved/AgentScratch/lxj738_panel_3x.png`。

| 带 | 矩形 | 亮色（max(r,g,b)≥140） |
| --- | --- | --- |
| header | (626,258)-(826,282) | 仅 `(255,255,255)` ×261 |
| row1（选中） | (626,283)-(826,308) | 仅 `(255,219,0)` ×362；无 `(255,234,0)` |
| row2 | (626,308)-(826,332) | 仅 `(255,255,255)` ×252 |
| row3 | (626,332)-(826,357) | 仅 `(255,255,255)` ×186 |
| row4 | (626,357)-(826,382) | 仅 `(255,255,255)` ×242 |

- 面板 (596,228)-(847,617) 内黄色像素（R≥200,G≥120,B≤100）：362 个，全部 `(255,219,0)`；G 直方图仅 `219:362`、R 直方图仅 `255:362` → 不是抗锯齿/混合产物，原客户端选中行文字实际输出就是 sRGB `(255,219,0)`。
- 行1 带内无黄色高亮条背景（暗像素为面板半透明底），与 `m_wSelectOption=0` 静止态不画 LISTOVERIMAGE 一致。

## 3. 实现核对（未改 C++）

- `Source/LingXuJie/LXJLoginWidget.cpp:99-103` `LoginWidgetServerRowColor(bool)`：选中 `FLinearColor::FromSRGBColor(FColor(255, 219, 0, 255))`，未选 `LoginWidgetScriptColor(255, 255, 255)`。
- `BuildServerList`：表头/行 `LoginWidgetApplyTextXY(0,0,0)`（TEXTXY 语义见 LXJ-733）；行文字 rect 顶 `57+25*i`、行按钮 `(30, 53+25*i, 200, 25)`；LISTOVERIMAGE 只作 `RowStyle.SetHovered/SetPressed`，不常驻。
- `RunPanelCheck` 已有 `CheckServerRowColor` 读回 sRGB `(255,219,0)`。C++ 无需改动，`LXJLoginWidget.cpp` sha 不变。

## 4. 改动

| 文件 | 改动 |
| --- | --- |
| `Assets/UI/login_ui/server_list_layout.json` | `source.list_ctrl_text.selected_color_source` 改为 LXJ-738 测量+版本裁决全文；`source.blind_spots_lxj731.list_ctrl_text` 改指 LXJ-738 并声明 `(255,234,0)` 非 CN2025 基线 |
| `Assets/OriginalClient/manifests/p4-ui-alignment.json` | `sources.server_list[0].sha256` 重钉为 `a424b92ffa37ff96be0b91148e6fcbd02a103a501f51df795e6ec0ab67caee31` |
| `Tools/audit_server_list_color.py` | 新增纯 stdlib PNG 解码门禁（header/4 行带亮色集合、面板无 255,234,0、layout `selected_color_srgb/selected_color`、C++ 字面量） |

## 5. 门禁（可复制命令 + 期望输出）

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Tools/audit_server_list_color.py
# 期望：header/row1..row4 bright only ...; panel yellow-ish ... colours [(255, 219, 0)]; (255,234,0) px=0
#       RESULT: PASS (...)
py Tools/original_import/p4_ui_alignment.py --check
# 期望：ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=95 ... deviation_registered=5 (exit 0)
```

实跑结果（2026-12-30 22:47 前后）：两条命令均 exit 0，输出与期望一致。

## 6. 盲区

- 门禁证明的是**参考截图字节 + 布局 JSON + C++ 字面量**，不渲染实现；实现的实际 Slate 输出由 `RunPanelCheck` 读回覆盖（LXJ-734 已做，本轮未改代码故未重跑 PIE）。
- 兄弟版本 `(255,234,0)` 与 2026 截图 `(255,219,0)` 的 15/255 green 差仍记作**版本差异盲区**（不冒充查明原因）。
- `py Tools/original_import/p4_ui_alignment.py --check --strict` 仍报 5 项既有 `deviation_registered`（checkbox.box / checkbox.text / char_make block.238/273/294），与本轮改动无关，属既有登记。
