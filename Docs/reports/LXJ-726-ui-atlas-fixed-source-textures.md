# LXJ-726 服务器列表 / 二级密码两层：固定源 atlas 贴图与 BTNTEXT 三态前景色

- 任务卡：`Docs/tasks/LXJ-726-ui-atlas-fixed-source-textures.md`
- 基线提交：`3d9c2cab`（LXJ-725 handoff 指针）
- 结论：服务器列表与二级密码两层的底板、表头、列表悬停、按钮三态、关闭 X 全部改用固定源 atlas 区域；按钮文字按 `#BTNTEXT` 三态 RGB 着色；几何不变，P4 账本门禁仍 PASS。

## 1. 固定源与解码（只读研究区）

- 固定源文件和研究区解码结果沿用 LXJ-725：`client/Image/InterfaceScript/ServerListDlg.bin`（1726 B，sha256 `44707b1e…7ef921`）与 `NumberPad.bin`（6270 B，sha256 `2c7f0323…0ae950`），经 `mhfile_codec.decode_record()` 解出 CP949 文本。
- 本块新增探针：`Saved/AgentScratch/lxj726_ui_token_probe.py`（临时脚本，不入库），输出 `Saved/AgentScratch/lxj726_probe_out.txt`：`decoded ok=220 fail=0`，逐条抽出 `#BASICIMAGE`/`#HEADIMAGE`/`#LISTOVERIMAGE`/`#BTNTEXT`/`#PRESSIMAGE` 等。
- **图像元组首数字是图像索引，不是宽高**：`#HEADIMAGE (484,580,684,600)` 被 LXJ-725 误读为起点 0 的 580×116；真实 atlas 区域是 `(484,580)-(684,600)` 200×20。`#LISTOVERIMAGE (1016,257,1017,267)` 是 1×10 条。`#BTNTEXT` 首数字是文本 id，后 9 个数字是 normal / over / press 三组 RGB。
- 裁剪核对：`Saved/AgentScratch/lxj726_atlas_crops.py` 按新矩形从 atlas 裁 15 块拼成 `Saved/AgentScratch/lxj726_atlas_contact.png` 并肉眼核对，矩形与图面一一对应（蓝条底板、深色表头、1×10 悬停条、按钮三态、关闭 X 三态、编辑框）。

### 1.1 服务器列表（`ServerListDlg.bin`）

| 元素 | 固定源（atlas 像素，texture 1024×1024） | 实现位置 |
| --- | --- | --- |
| 底板 `#BASICIMAGE (253,0,0,252,50)…` 整图 | `(253,0)-(504,389)` 251×389 | `ServerListPlate` @0,0,251,389 |
| 表头 `#HEADIMAGE` | `(484,580)-(684,600)` 200×20 | `ServerListHead` @30,30,200,20 |
| 列表悬停 `#LISTOVERIMAGE` | `(1016,257)-(1017,267)` 1×10（行按钮 brush 拉伸到 200×25，hover 与 press 同图） | `ServerListRowHover`（`ServerRow%dButton` 样式） |
| 连接按钮三态 `#PRESSIMAGE` | normal `(702,209)-(777,227)` / over `(702,228)-(777,246)` / press `(702,249)-(777,267)`（75×18） | `Button_ServerConnect` 样式 |
| 连接 `#BTNTEXT 472` | normal `255 255 220` / over `255 255 150` / press `255 255 0` | 文字三态前景色 |
| 连接点击音 `BTNCLICKSOUND 53` | `interface/in_button_ok` | `LoginSetButtonClickSound` |
| 退出 `#BTNTEXT 473` | normal `225 225 225` / over `255 255 150` / press `255 255 0` | 文字三态前景色 |
| 退出点击音 `BTNCLICKSOUND 54` | `interface/in_button_cancel` | `LoginSetButtonClickSound` |

### 1.2 二级密码（`NumberPad.bin`）

| 元素 | 固定源 | 实现位置 |
| --- | --- | --- |
| 窗口底板 | 标题条 `(505,0)-(701,110)` 196×110 + 主体 `(505,244)-(701,344)` 196×100 | `SecondPasswordPlate` @0,0,196,110 + `SecondPasswordBody` @0,110,196,100 |
| 编辑框底图 | `(852,195)-(972,216)` 120×21 | `SecondPasswordBoxBack` @38,35,120,21 |
| 关闭键 | 无文字；normal `(899,133)-(920,152)` / over `(899,113)-(920,132)` / press `(920,113)-(941,132)`，21×19 @175,0 | `SecondPasswordKeyClose`（无 caption UButton） |
| 数字 7 8 9 / 4 5 6 / 1 2 3 | 小键 normal `(702,152)-(739,171)` / over `(702,171)-(739,190)` / press `(702,190)-(739,209)`，37×19；`#BTNTEXT` normal 白 / over 黄 `255 255 0` / press 黄 `255 255 0` | `SecondPasswordKey%d` @31+50c,65+25r,37,20 |
| 0 键 | 宽键 normal `(702,209)-(777,227)` / over `(702,228)-(777,246)` / press `(702,249)-(777,267)`，75×18；`#BTNTEXT 97` normal 白 / over 黄 / press 黄 | `SecondPasswordKey0` @31,140,86,20 |
| 删除 `#BTNTEXT 267` | 小键三态；normal 白 / over 黄 / press 黄 | `SecondPasswordKeyDelete` @131,140,37,20 |
| 确认 `#BTNTEXT 221` | 宽键三态；normal `225 225 100` / over `255 255 0` / press `255 255 0` | `SecondPasswordKeyConfirm` @101,173,67,19 |
| 提示 | 黄 15pt @-390,215,998,20；两行绿 13pt @-390,250 / -390,270（LXJ-725 已定） | 未改 |

## 2. 改动文件

| 文件 | 改动 |
| --- | --- |
| `Source/LingXuJie/LXJLoginWidget.cpp` | 新增 atlas 区域常量与辅助函数（`LoginWidgetMakeThreeStateStyle` / `LoginWidgetApplyButtonTextStyle` / `LoginSetButtonClickSound` 等，约 160 行）；`BuildServerList` 与 `BuildSecondPasswordLayer` 全部改用固定源 atlas 与三态文字色；`RunPanelCheck` 断言同步（检查 `SecondPasswordKeyClose` 不再有文字、三个子面板贴图存在） |
| `Assets/UI/login_ui/server_list_layout.json` | `plate_source` 换成整图 + 表头 + 1×10 悬停条坐标；按钮加 `text_color_rgb`（三态）与 `click_sound`；`unknown_tokens` 移除已查明项并加 `resolved_tokens_lxj726` |
| `Assets/UI/login_ui/second_password_layout.json` | `close` 改为无字三态 atlas；底板来源改两条图；`keypad` 加 `small_key_atlas` / `wide_key_atlas` / 各键 `text_rgb`；`unknown_tokens` 同步 |
| `Assets/OriginalClient/manifests/p4-ui-alignment.json` | 仅重钉 `sources` 中 `LXJLoginWidget.cpp` 与两份 layout JSON 的 sha256（源码改了哈希必须跟着改，否则账本门禁报 5 处 mismatch） |
| `Docs/tasks/LXJ-726-ui-atlas-fixed-source-textures.md` | 新任务卡，状态 `in_progress` → 收尾 `done` |

未改：几何、字体、文案、美术资产、P4 账本面板内容与其门禁脚本。

## 3. 偏差、盲区与决定

- **数字/删除/0 键的 hover 色是黄**：`#BTNTEXT` 三组 RGB 依次是 normal / over / press，所以 7–9、4–6、1–3、0、删除的 over 与 press 都是 `(255,255,0)`，不是白色。卡片原先写「over 白」，已按固定源更正。
- **确认键 normal 是 `(225,225,100)` 暖黄**，over/press 才是纯黄 `(255,255,0)`；旧实现用 `(1,0.93,0.52)` 近似，本块按固定源改。
- **关闭 X 无文字**：旧实现用 "X" 文本按钮（据 2026 截图），本块按 CN2025 固定源改成纯 atlas 三态图，`RunPanelCheck` 不再查 caption。
- **列表悬停条 1×10 拉伸**：`#LISTOVERIMAGE` 只给 1×10 像素，由行按钮 200×25 拉伸渲染；hover 与 press 共用同一贴图（固定源未给分态）。效果肉眼可见：悬停行整行高亮为浅蓝灰条。
- **底板透明度**：atlas 原图无独立 alpha（TIF RGB），截图中底板呈半透明观感属贴图自身像素；若原版有 `ALPHA` token 另行处理，本块未涉及。
- **未改**：字体族（`FONTIDX` → 现用默认字体）、`TEXTXY`/`TEXTALIGN` 之外的排版细节、服务器行数据与选中色（运行时值）。
- **盲区**：只验证到编辑器内 PIE（`PlayMode_InEditorFloating`）；未重烤 Shipping、未启动器读回；未重跑 `RunTests`（编前编辑器占用 DLL，未关编辑器）。`#TEXTXY`/`SCALE` 已按 LXJ-725 几何，不在本块范围。

## 4. 验证记录（命令 + 实际结果）

```text
py Saved/AgentScratch/lxj726_ui_token_probe.py
  decoded ok=220 fail=0

powershell -File Tools/live_compile.ps1
  Live coding succeeded            （编辑器 PID 5652 不变，两次：改文字色前 / 改二级密码后）

bash Tools/uepy.sh Tools/login_panel_check.py   （PIE L_Login，PlayMode_InEditorFloating）
  LOGIN_PANEL: PASS failures=0
  INFO ... server list 251x389 centre (0,-50): title 服务器列表 @15,3; header 服务器名称 @95,30 120x23;
    rows ...; buttons 连接 40,350 75x19 / 退出 140,350 75x19;
    second password 196x200 centre (0,-30): ... keypad UButton.OnClicked 7 8 9 / 4 5 6 / 1 2 3
    + 0(wide @31,140 86x20)/删除(@131,140 37x20)/确认(@101,173 67x19)/close(@175,0 21x19 no caption);
    atlas plates 251x389 / 196x110+196x100; masked display len=0

PIE 截图（SlateInspector）
  Saved/AgentScratch/lxj726_shot_out.png            服务器列表（整图底板、真实表头、连接/退出三态）
  Saved/Screenshots/lxj726_pie_second_password.png   二级密码（真实底板、10 键、关闭 X 图标、确认暖黄）
  Saved/AgentScratch/lxj726_pie_second_password_panel.png / lxj726_pie_second_hover_panel.png（2x 裁剪）
  已肉眼核对：服务器列表底板来自 atlas 整图；二级密码键盘 7-9/4-6/1-3 与固定源键序一致、关闭键是无字图标。

停止 PIE → 载回 L_ReplicaMap17（LXJ726 LOAD_REPLICA True）→ Tools/reset_view.py
  VIEW: camera now at 8950, -6200, 3900 yaw 0 pitch -2

py Tools/original_import/p4_ui_alignment.py --check --self-test
  ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 reference_conflict=0
    screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested
  SELF-TEST: PASS (baseline clean; 15 negative cases detected; strict rejects non-matched)
```

收尾门禁：

```text
py Tools/preflight.py            → PREFLIGHT: ready
bash Tools/log_scan.sh           → RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
bash Tools/audit_tooling.sh      → RESULT: clean
py Tools/audit_data.py           → skill doc : matches FIXED_PAYLOAD_17（1 条既有研究区输入哈希差异，非本块）
py Tools/harvest_skill.py --check → class register is up to date
```

## 5. 下一步候选

1. `original_client_alignment`：登录对话框其余元素的固定源 atlas（保存账号勾选框、顶部按钮、Logo/年龄提示）；`FONTIDX` 字体映射；`#TEXTXY`/`SCALE` 像素级对齐。
2. 运行时与打包：ESC/悬停路径、重跑 `RunTests`（需 owner 同意关编辑器）、重烤 Shipping 并在启动器读回。
3. LXJ-725 遗留：NumberPad 运行时键序机制（固定源 7-8-9 vs 2026 截图 4-2-3）待研究区查源码/配置。
