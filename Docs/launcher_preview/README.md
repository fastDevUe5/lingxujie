# 新墨香 启动器 · 本地复刻预览（LXJ-558 · 已退役，仅作图对照）

> **已退役**：owner 2026-12-26 指正「不是叫你复刻客户端吗？怎么搞成了网页的形式」→ 交付改为原生 Win32 可执行
> **`Launcher\LXJLauncher.exe`**（LXJ-559，见 [`Docs/LAUNCHER.md`](../LAUNCHER.md) / [`Launcher/README.md`](../../Launcher/README.md)）。
> 本目录的 HTML 只保留作作图/量测对照，不再是交付物；下面的内容仅记录当时的 HTML 版。
>
> **LXJ-560 追加**：owner 又指出 03 截图里的蓝是她的纯色**桌面透出来**的，不是窗口底色。原生 exe 已改 `WS_EX_LAYERED` + `LWA_COLORKEY`
> 真透明、不填蓝；**本目录 HTML 的 `#0063B1` 填充只是已退役对照件的桌面替身，不代表窗口底色**（别照抄）。

**怎么看**：双击本目录的 [`index.html`](index.html)（或 `open_preview.cmd`）用浏览器打开。它显示原生 1149×667 的启动器（= `bg.tga` 尺寸；你给的附件被聊天端归一化成 1142×658，同一套布局）。
不需要联网，也不需要启动 UE 编辑器。**这是本地复刻预览，不是官方程序。**

## 内容与来源

| 部分 | 来源 | 说明 |
| --- | --- | --- |
| 窗口 1149×667、7 个控件坐标/尺寸 | 固定 CN2025 `moxiang-study/client/Image/Autopatch/CN/skin.txt`（GBK，850 B） | 1 dialog / 4 button / 1 progressbar / 1 combobox / 1 htmlview；解码副本 [skin.decoded.txt](skin.decoded.txt)，常量 [launcher_layout.json](launcher_layout.json) |
| 背景立绘/黑面板/底部厂牌 | `bg.tga` 1149×667 → `assets/bg.png` | `bg.tga` 的纯红 (255,0,0) 是窗口色键 → 透明；HTML 对照件曾用 `#0063B1`（owner 03 截图 (5,5) 采样）当桌面替身填底——**LXJ-560：那是她的桌面，不是窗口底色**；原生 exe 不填蓝、改 `WS_EX_LAYERED` 色键透明 |
| 进入游戏按钮 | `GameStart.tga` 585×68 = 3×195×68 三态 | 位置 (887,495) 195×68（skin `start`）；hover/active 用第二/第三态 |
| 关闭/最小化 | `Close.tga` / `Minimization.tga` 48×16 = 3×16×16 三态 | (1112,155) / (1082,155) |
| 进度条 | `bar.tga` 565×14 | (507,445)；截图里是“更新完成”的满条 |
| 分辨率下拉 | `Resolution.tga` 153×20；`scrollbar.tga` | (517,539) 152×20 闭合框；下拉选项列表是**示意**（固定 skin 只给 `size 152 100`，没给选项文本） |
| 窗口模式 checkbox | `Choice.tga` 40×20 = 未选 20×20 + 选中 20×20 | (681,539) 20×20；截图里是勾选态，预览默认勾选 |
| 资讯区 (456,178) 678×204 | 官方公开启动器页 `http://mx.moyoi.cn/launcher1/index.html` 的本地镜像 → [board/](board/) | 2026-12-26 抓取（25 个文件 381,342 B：html/css/js/图片；4 张幻灯片图也从 img.moyoi.cn 下载到 `board/imgmoyoi/` 并改写成本地路径）。横幅是抓取当天官网内容，可能跟 owner 10 月截图里的“策马踏新程”不同；悬停/幻灯片可看；外链仍指向官网 |
| 文字：更新完成 / CMK26122301 / 打击私服…共建墨香 / 窗口模式 / 1440 X 900 | owner 截图 03 | 固定 skin 不含这些文字（启动器绘制在控件旁的动态文案）；位置按截图量取 |

## 点起来会怎样

- **进入游戏**：hover/按下切 3 态图；点击只弹一条提示（本地预览不启动游戏客户端）。
- **关闭 / 最小化**：hover/按下切三态；点击只弹提示（不会真的关/最小化浏览器）。
- **分辨率下拉**：可展开并选中（只改显示，不写入任何游戏配置）；选项为示意。
- **窗口模式**：可勾选/取消（只改预览的勾选态）。
- **资讯区**：官方镜像页的导航/新闻/幻灯片可看；点外链会打开官网（目标 `_blank`）。
- 没有做：真正的自动更新/版本校验/启动游戏/进程检测/账号保存——这些没有固定实现证据，预览只复刻**看得见的启动器界面**。

## 重新生成 / 验证

```powershell
py Tools/prepare_launcher_preview.py --check
# 期望：LAUNCHER_PREVIEW_PREPARE: PASS (8 TGAs -> docs/launcher_preview/assets PNG; bg keyed 251777 px; skin 7 controls; window 1149x667)
```

`Tools/prepare_launcher_preview.py` 从固定 CN2025 的 `skin.txt` + 8 张 TGA 纯 Python 重算 `assets/*.png`、`skin.decoded.txt`、`launcher_layout.json`（`--check` 逐字节复算）。
`board/` 是抓取的官方网页镜像，不随 prepare 重算。

## 截图

- 预览整窗（Edge headless 1149×667）：`Saved/Screenshots/LXJ558_launcher_preview.png`
- 对照 owner 原图：`Docs/reference/login_flow/03_launcher.png`（聊天端归一化 1142×658；同一布局）
