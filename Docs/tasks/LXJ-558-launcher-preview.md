# 任务卡：LXJ-558（character · 启动器本地复刻预览：固定 CN2025 skin.txt + 8 张 TGA + owner 截图 03 + 官方 launcher1 页镜像）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`069a08b`（LXJ-557 交接指针，NEXT-SESSION §599）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。
> **已退役（2026-12-26）**：owner 指正「不是叫你复刻客户端吗？怎么搞成了网页的形式」——HTML 不是客户端。本卡的网页版本只留作图对照；
> 交付改为原生 Win32 可执行 `Launcher\LXJLauncher.exe`，见 LXJ-559（`Docs/tasks/LXJ-559-native-launcher.md`）。

## 唯一目标

owner：「启动器，做好后并告诉我位置，我也能方便查看」。做一个**双击就能看的本地启动器复刻预览**（不是 UE 场景、不是官方程序）：

1. 交付位置：`Docs/launcher_preview/index.html`（+ `launcher.css` / `launcher.js` / `assets/` / `board/` / `README.md` / `open_preview.cmd`）。
   用浏览器打开即见 1149×667 启动器（`bg.tga` 原生尺寸；owner 附件被聊天端归一化成 1142×658，同一布局）。
2. 真实素材来自固定 CN2025 `moxiang-study/client/Image/Autopatch/CN/`：
   - `skin.txt`（GBK 850 B）：dialog `main` / fontface 宋体 12 / `start` (887,495,195×68, GameStart.tga) / `close` (1112,155,16×16,
     Close.tga) / `minimize` (1082,155,16×16, Minimization.tga) / `probar` (507,445,565×14, bar.tga) / `resolution` (517,539,152×100,
     Resolution.tga left/center/right + scrollbar.tga) / `full` (681,539,20×20, Choice.tga style1) / `htmlview board`
     (456,178,678×204, url `http://mx.moyoi.cn/launcher1/index.html`)；解码副本 `skin.decoded.txt` + 常量 `launcher_layout.json`。
   - 8 张 TGA 由新工具 `Tools/prepare_launcher_preview.py` 纯 Python 转 RGBA PNG → `assets/`；`bg.tga` 的纯红 (255,0,0) 是窗口色键 →
     alpha 0（251,777 px），窗体底色 `#0063B1`（owner 截图 03 采样 0,99,177）。`--check` 逐字节复算（TGA 哈希、PNG 字节、layout）。
3. owner 截图 03 的文字（固定 skin 没有）：`更新完成`、`CMK26122301`、`1440 X 900`、`窗口模式`字样已在 bg.tga 里（**不重复画**，
   首发无头截图曾画出两行标语 → 已删 `.slogan` 与重复的窗口模式文本）。`更新完成` (507,419) / 版本号右侧 (930..1055,419) 白灰字 13px；
   进度 `bar.png` 覆盖背景空槽 → “更新完成”满条；`窗口模式` 勾选态默认 checked。
4. 资讯区：把官方公开启动器页 `http://mx.moyoi.cn/launcher1/index.html` 镜像到 `board/`（2026-12-26 抓取：index/css/3 js/banter 图/
   hover 图/img.moyoi.cn 4 张幻灯片图 → 25 文件 381,342 B；绝对 img.moyoi.cn 路径改写为 board/imgmoyoi/），iframe 放 (456,178) 678×204。
   **页面横幅按抓取当天官网（与 owner 10 月截图里的“策马踏新程”不同，正文/新闻是同一批 10 月内容）；主站外链仍打开官网**。
5. 交互（纯本地预览）：`进入游戏` 三态图 hover/pressed + 点击只弹 toast「预览：不启动游戏客户端」；`关闭`/`最小化` 三态 + toast
   （不真的关/最小化浏览器）；分辨率下拉（选项**示意**，仅改显示）；窗口模式 checkbox 可勾/取消（仅勾选态）；资讯区链接照旧开官网。
   页面下方（窗口外）有非官方预览说明；窗口内不出现多余预览字样。
6. 验证：`py Tools/prepare_launcher_preview.py --check` → `LAUNCHER_PREVIEW_PREPARE: PASS (... window 1149x667)`；
   `msedge --headless=new --window-size=1149,667 --screenshot … Docs/launcher_preview/index.html` → `Saved/Screenshots/LXJ558_launcher_preview.png`
   （1149×667，目视：蓝色底+立绘+黑面板+资讯区+满红条+窗口模式+三态按钮；无重复标语）；`--dump-dom` 检查元素存在；
   资源引用/超链接相对路径全部存在；`preflight ready`、`log_scan RESULT 0`、`audit_tooling clean`。
7. 文档：`Docs/NEXT-SESSION.md` 新节 + `creations` 相关（`Docs/CREATION-PLAN.md` LXJ-558 条 + 新增 `Docs/LAUNCHER.md` 说明），本卡 done，current.json；提交 + handoff。
   UE 工程本卡不改（`L_Login`/`L_CharSelect` 不动，编辑器 pid 3664 保持）；不动研究区/合成外网；不再关/重启编辑器。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §599、`Docs/CREATION-SCENE-RESEARCH.md` §53、owner 03 截图。
- 研究区 `client/Image/Autopatch/CN/skin.txt`（GBK）与 8 张 TGA；`Saved/scratch/lxj558_*`（本次测量/镜像/眼检）。
- `Tools/prepare_charmake_atlas.py` 的 PNG-writer 机制（沿用 stdlib struct/zlib）。

## 允许修改

- 新增 `Tools/prepare_launcher_preview.py`、`Docs/launcher_preview/**`（含官方公开页镜像 `board/`）、`Docs/LAUNCHER.md`、本卡、NEXT-SESSION、current.json、
  `Docs/CREATION-PLAN.md` 一条；`Saved/scratch/lxj558_*`、`Saved/Screenshots/LXJ558_*`。
- 不改任何 `Source/`、`Content/`、`Assets/` 已有内容；不改编辑器状态/窗口；不提交 Saved。

## 禁止

- 不写研究区；不把 owner 账号/二级密码写入任何文件；不运行/不修改官方安装；不做真实启动游戏、自动更新、版本校验、进程检测；
- 不改 `Docs/reference/login_flow/*`；不美化掉素材原本的像素；不把启动器说成官方程序；不冒称分辨率列表来自固定数据（是示意）；
- 不重启/关闭编辑器；不跑 `RunGame.ps1`；不 `taskkill`/`Stop-Process`；不动 `log_allowlist`。

## 执行步骤

1. `py Tools/preflight.py` → ready；`py Tools/prepare_launcher_preview.py --check` → PASS。
2. 写 `Docs/launcher_preview/` 的 html/css/js/readme/open_preview.cmd + mirror `board/`（已在 Saved/scratch/lxj558_mirror 抓取）。
3. Edge headless 1149×667 截图 → 看图、去掉重复的标语/窗口模式（第一次渲染发现 bg.tga 已有这两处，HTML 不再画）→ 再截图。
4. `--dump-dom`/资源检查；`git status`；文档；门禁；提交；handoff（`Saved/scratch/handoff_lxj558.json`）。

## 验收命令与期望

```powershell
py Tools/preflight.py
# 期望：PREFLIGHT: ready
py Tools/prepare_launcher_preview.py --check
# 期望：LAUNCHER_PREVIEW_PREPARE: PASS (8 TGAs -> docs/launcher_preview/assets PNG; bg keyed 251777 px; skin 7 controls; window 1149x667)
& 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe' --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 --window-size=1149,667 --virtual-time-budget=5000 --screenshot="C:\Users\tk\Desktop\lingxujie\Saved\Screenshots\LXJ558_launcher_preview.png" "file:///C:/Users/tk/Desktop/lingxujie/Docs/launcher_preview/index.html"
# 期望：1149×667 PNG，画面=蓝色底+立绘+资讯镜像页+满红进度条+窗口模式+进入游戏三态按钮（无重复标语）
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：固定 CN2025 skin 解码/坐标/7 控件常量、8 张 TGA→PNG 纯 Python 可复算（--check）、窗口色键、owner 03 文案位置、官方公开 launcher1
  页 25 文件本地镜像、HTML/CSS/JS 交互（下拉/checkbox/三态按钮/toast）、Edge headless 整窗截图（1149×667）、资源存在检查、门禁。
- 盲区：预览是 HTML 网页，**不是 Win32 可执行启动器**，不做更新/启动/进程/系统最小化/关闭；分辨率下拉选项为示意（固定 skin 不含项）；
  资讯页为 2026-12-26 抓取（横幅与 owner 10 月截图不同；日期列在 Edge 字体下换行与 IE 渲染略不同）；固定 skin 的 `scrollbar.tga`
  只留作素材未做自定义滚动条；`MHCN.ini` 不透明未解；未逐像素对照（owner 附件被归一化 1142×658 vs 原生 1149×667）；不登录官方客户端。

## 止损

同一问题两轮没有新证据就停下写卡点报告；不得改阈值/删检查。若预览页渲染不出来，先看 Edge headless 输出/截图再定位，不改系统字体。

## 交接

- 完成后：写 `Saved/scratch/lxj558_section.md` → `py Tools/handoff.py --spec Saved/scratch/handoff_lxj558.json`（带 `session`）。
- 收尾：`bash Tools/tools`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`。

## 结果（≤5 行）

- 交付位置：`Docs/launcher_preview/index.html`（或 `open_preview.cmd`）；40 文件 959,366 B；原生 1149×667；说明 `Docs/launcher_preview/README.md` + `Docs/LAUNCHER.md`。
- 实现：`Tools/prepare_launcher_preview.py`（纯 Python）→ skin 解码 + 8 TGA→PNG（bg 色键 251,777 px→alpha；#0063B1 采样 owner 03）+ layout json；`LAUNCHER_PREVIEW_PREPARE: PASS (... window 1149x667)`、`--check` PASS；`index.html/launcher.css/launcher.js` 按 skin 坐标布点（start 887,495 195×68；close 1112,155；minimize 1082,155；bar 507,445 565×14；resolution 517,539 152×20；checkbox 681,539 20×20）；资讯区 = 官方公开 launcher1 页 2026-12-26 本地镜像 `board/`（25 文件 381,342 B）；按钮三态+toast（不真启动）、分辨率下拉（示意项）、窗口模式 checkbox（默认勾选）。
- 验证：Edge headless 1149×667 截图 `Saved/Screenshots/LXJ558_launcher_preview.png`（524,505 B）目视通过；`--dump-dom` 见 resolutionLabel/startButton/toast/windowed/launcher.js；index 5 个本地引用 0 缺失；board 无残留外链资源；无重复标语（首次渲染发现 bg.tga 已含标语/窗口模式 → 删 HTML 重复）。
- 盲区：HTML 预览不是 Win32 启动器（不更新/不启动游戏/不真关/不真最小化）；分辨率选项示意；镜像页为抓取当天官网（横幅不同于 owner 10 月截图）；`MHCN.ini` 未解；未逐像素对归一化附件。证据：`Docs/NEXT-SESSION.md` §600、`Docs/LAUNCHER.md`。
