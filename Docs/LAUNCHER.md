# 启动器（LXJ-558 · 本地复刻预览）

## 在哪看

**双击打开**：`Docs/launcher_preview/index.html`（或 `Docs/launcher_preview/open_preview.cmd`，用默认浏览器打开）。
整窗 1149×667（`bg.tga` 原生尺寸；owner 的附件 `Docs/reference/login_flow/03_launcher.png` 被聊天端归一化成 1142×658，同一套布局）。
这是**本地复刻预览，不是官方程序**；打开网页即可，不需要联网/编辑器。

- 目录说明：[`Docs/launcher_preview/README.md`](launcher_preview/README.md)
- 预览截图：`Saved/Screenshots/LXJ558_launcher_preview.png`（1149×667，Edge headless）

## 来自哪

| 部分 | 固定来源 |
| --- | --- |
| 窗口/7 控件坐标尺寸/字体 | CN2025 `moxiang-study/client/Image/Autopatch/CN/skin.txt`（GBK 850 B）→ [skin.decoded.txt](launcher_preview/skin.decoded.txt) / [launcher_layout.json](launcher_preview/launcher_layout.json) |
| 背景、按钮三态、进度条、下拉、checkbox | 同目录 8 张 TGA（bg 1149×667、GameStart 585×68=3 态、Close/Minimization 48×16、bar 565×14、Resolution 153×20、Choice 40×20 两态、scrollbar）→ `Docs/launcher_preview/assets/*.png`；`bg.tga` 的纯红是色键 → 透明，#0063B1 = owner 03 截图像素 |
| 更新完成 / CMK26122301 / 1440 X 900 / 窗口模式文字 | owner 03 截图；`窗口模式` 与标语已在 bg.tga 里（不重复画） |
| 资讯区 (456,178,678×204) | 官方公开页 `http://mx.moyoi.cn/launcher1/index.html` 的本地镜像 → `Docs/launcher_preview/board/`（2026-12-26 抓取，25 文件 381,342 B） |

## 能点什么

- `进入游戏`：hover/pressed 三态图 + toast「本地复刻预览：不启动游戏客户端」。
- `关闭` / `最小化`：三态 + toast，不真的关/最小化浏览器。
- 分辨率下拉：展开/选择（选项**示意**，固定 skin 未给列表）；窗口模式 checkbox：可勾/取消（只改勾选态）。
- 资讯区：官方镜像页（导航/新闻/幻灯片），外链仍开官网。没有做真正的自动更新/版本校验/启动/进程检测。

## 复算与验证

```powershell
py Tools/prepare_launcher_preview.py --check
# 实测：LAUNCHER_PREVIEW_PREPARE: PASS (8 TGAs -> docs/launcher_preview/assets PNG; bg keyed 251777 px; skin 7 controls; window 1149x667)
```

`Tools/prepare_launcher_preview.py` 纯 Python（stdlib struct/zlib）重算：skin 解码、8 TGA→RGBA PNG、bg 色键（251,777 px 变 alpha 0）、
`launcher_layout.json`（源哈希 + 控件常量）；`--check` 逐字节复算。`board/` 是抓取的官网镜像，不在这个脚本里重算。

## 盲区

- HTML 预览 ≠ Win32 启动器：不启动游戏、不更新、不检查版本、不真的最小化/关闭、不改系统设置。
- 分辨率下拉的 6 个选项是示意；真实列表未从固定数据取得。
- 资讯镜像页是 2026-12-26 的官网（横幅与 owner 10 月截图的“策马踏新程”不同；新闻还是那批 10 月内容）；Edge 字体下右侧日期列换行与 IE 略有不同。
- `scrollbar.tga` 只转存为素材（未做自定义滚动条）；`MHCN.ini` 不透明未解；没有逐像素对照（owner 附件归一化尺寸不同）。
