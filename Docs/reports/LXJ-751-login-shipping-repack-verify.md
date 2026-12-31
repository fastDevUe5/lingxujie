# LXJ-751 报告：Shipping 重烤（LXJ-746 后）与真启动登录画面验证

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-751.md`；原资产修改：`否`（只重烤 Shipping 与真启动打包客户端截图；未改 Source/Content/Config/原版资产）。

## 1. 触发

- LXJ-746 重建了 `Content/Maps/L_Login.umap`（2026-12-31 11:47:36），Shipping 包 paks 还是 11:06:17 → `py Tools/check_package_freshness.py` → `PACKAGE STALE ... an input is 41.3 min newer than the cooked paks`。
- owner 2026-12-31 回复「ok, 继续」（同意做 LXJ-751）。

## 2. 做了什么

1. **重烤 Shipping（不关编辑器）**：`powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping` →
   - `== 1/2 Building LingXuJie (Shipping) ==`
   - `Skipping LingXuJieEditor build: running UnrealEditor owns the editor DLLs`（LXJ-740 m01032 结论：官方 UAT `-nocompileeditor`，编辑器保持运行 pid 6088）
   - `== 2/2 Cook / Stage / Pak / Archive ==`
   - `Packaged: ...\Saved\Package\Shipping\Windows\LingXuJie\Binaries\Win64\LingXuJie-Win64-Shipping.exe`；`Executable size: 165.3 MB`；CRT bundled。
2. **新鲜度门禁**：`py Tools/check_package_freshness.py` →
   - `newest in : 2026-12-31 11:47:36 Content/Maps/L_Login.umap`；`inputs scanned: 24009 files`
   - `PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 37.0 min)`
   - `INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok)`
   - `NOTE: mtime check only; does not prove the cooked bytes equal the sources.`
3. **真启动打包客户端截图**：新建 `Saved/AgentScratch/lxj751_ship_autoshot.ps1`（同 LXJ-797 脚本，只改 Shot/Log 路径），运行 →
   - `SHIP pid=5616 exe=...\LingXuJie-Win64-Shipping.exe`
   - `SHOT ok bytes=2136752 path=...\Saved\Screenshots\LXJ751_packaged_login.png`
   - `close requested hwnd=2097332` → `exit=0`
   - 截图由引擎内 `-LXJAutoShot` 钩子（`FScreenshotRequest`，bShowUI=true）落盘，非同桌面抓屏。
4. **截图内容核对**（`Read` 目视 + 像素量测）：
   - `LXJ751_packaged_login.png` 1440×900 RGBA：中央 UMG「服务器列表」（4 行：剑啸苍穹（新服）黄色选中 / 群雄逐鹿 / 金戈铁马 / 卧虎藏龙；连接 / 退出按钮）、上下装饰条、右上 16+ CADPA 标；场景为 103 天安楼（新相机取景：中轴正对、FOV 40 更宽视野，无自造日光/暖调/后处理）。
   - 与 `LXJ746_pie_login_1440.png`（LXJ-746 的 PIE HighResShot，无 UMG）同状态对照：橙色地标 bbox 两侧底部同为 y=532（取景一致）；剔除 UMG 面板/上下条/16+ 标后的场景区：
     - `PIE746 vs PKG751` 左带（x 0–560, y 80–800）`meanAbs=3.602`（`big(>30)=7.36%`）；右带（x 880–1300）`meanAbs=3.781`（`7.59%`）
     - 对照旧包 `LXJ797_packaged_login.png` vs `PKG751`：左带 `meanAbs=94.257`（98.74% big）/ 右带 `94.737`（99.01% big）→ 包确实更新到新 `L_Login`。
   - 剩余 ~7% 大差异像素未逐区归因（推测为漂浮花瓣/粒子帧、薄边缘抗锯齿与 HighResShot 与窗口截屏的细微差异），**未查明细因**，如实记录；不作原版一致的结论。
5. **覆盖矩阵**：`X.PACKAGING.SHIPPING` `implemented → readback_verified`（verify `py Tools/check_package_freshness.py`，expect `PACKAGE FRESH`，evidence LXJ-751）；`STATUS: not_started=5 extracted=3 implemented=8 readback_verified=15 original_verified=0 blocked=2`。计划 §7 第 4 条标完成。
6. **编辑器状态**：全程未关闭；`Tools/Status.ps1`：`editor running (pid 6088)`、`level /Game/Maps/L_Character`、`camera 8950, -6200, 3900 yaw 0 pitch -2.0 default view: yes`、`windows: none`（未动编辑器会话态）。

## 3. 怎么验证的

```bash
py Tools/check_package_freshness.py
# -> PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 37.0 min)
powershell -ExecutionPolicy Bypass -File Saved/AgentScratch/lxj751_ship_autoshot.ps1
# -> SHIP pid=5616 ...; SHOT ok bytes=2136752 path=...\LXJ751_packaged_login.png; exit=0
py Tools/replica_coverage.py --write && py Tools/replica_coverage.py --check
# -> REPLICA_COVERAGE: PASS units=33 m0=8 m1=10 m2=2 m3=7 x=6 unverified_claims=0
#    STATUS: not_started=5 extracted=3 implemented=8 readback_verified=15 original_verified=0 blocked=2
py Tools/audit_original_client_plan.py   # ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/preflight.py                    # PREFLIGHT: ready
bash Tools/audit_tooling.sh              # RESULT: clean
bash Tools/log_scan.sh                   # RESULT: 0 problem(s) worth reading
py Tools/audit_data.py                   # skill doc : matches FIXED_PAYLOAD_17（既有 BLK-001 仍在，非本卡引入）
py Tools/retro.py check                  # RESULT: OK
py Tools/harvest_skill.py --check        # class register is up to date
```

## 4. 覆盖范围与盲区

- 覆盖：Shipping 重烤（官方 UAT，编辑器运行时跳过 Editor 构建，未关编辑器）；`PACKAGE FRESH`（by 37.0 min）+ INTEGRITY ok；真启动新 Shipping exe 并截取 1440×900 含 UMG 登录画面；与 LXJ-746 PIE 场景区（meanAbs 3.6/255）和旧包（meanAbs 94）对照；覆盖矩阵更新；编辑器保持运行、默认视角未变。
- 盲区：
  - mtime 新鲜度**不等于** cook 字节与源码逐字节等价；
  - 只截登录初始一帧（服务器列表），未在打包版里点「连接」进登录对话框/二级密码（编辑器 PIE 有 `LOGIN_PANEL: PASS` 证据）；
  - 场景区约 7% 差异像素的细因未查明；
  - Shipping `bLogFiles=False`，`-log` 不落文件（日志以进程/退出码/PNG 为证）；
  - 不证明与原版一致（`original_verified` 仍 0）。

## 5. 下一步（候选）

1. **loose_files_diff_2026**：散文件 `Resource/Ini/Data/ServerSet` 2025 vs 2026 只读 diff（收口 UI 数据表/配置单元 `pending_diff`）。
2. **diff_entries_2026_triage**：543 条 2026 差异条目用途鉴定。
3. **runtime_observation_owner_review**：owner 按 `Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图。
4. **map19_rebuild**：M1.MAP19.SCENE not_started；LXJ-748 探针 19.* 共享一致 → 用 17 图流程开始 19 图。
5. M1 原型单元升级（战斗/怪物/掉落/成长借原版数据与观察）。
