# LXJ-745：登录场景 PIE vs Shipping 色差归因（2026-12-31）

> 归属：**导入器推断 + 实测**（`measured`）；`原版事实`：无；`新客户端自定义`：无（本轮未改任何资产、材质、配置、源码）。
> 原资产修改：`否`。基线：`fade7eed`（LXJ-744 done）。结论：**C1「Shipping 比 PIE 暗 15–25」是跨内容状态对比造成的误判；同状态同位置 PIE 与 Shipping 无渲染色差，无需修复。**

## 1. 结论

- 用**当前内容状态**（LXJ-797 之后：UNLIT 地面 + 重做 tile PNG + Unlit 花瓣材质）在本机 PIE 重拍登录场景（`Saved/Screenshots/LXJ745_pie_login_1440.png`，1440×900），与真 Shipping 截图 `Saved/Screenshots/LXJ797_packaged_login.png`（1440×900）按同像素网格对比：
  - 地面带（x520..920，y790..824）均值：PIE `(123.0, 95.4, 59.7)` vs SHIP `(123.0, 95.3, 59.7)`，差 `(0.0, -0.1, 0.0)`；
  - 地面逐行均值（x520..920，y792..822）差 ≤ 0.4/255；中心列 x=700/720 逐点差 ≤ 2/255；
  - 纯场景区域（天空、屋顶、木门、左右墙、灯笼、匾额）在排除 UMG 覆盖后差 ≤ 1/255；较大差异全部落在 Shipping 的 UMG 元素（右上 16+ 标、服务器列表对话框、底部黑条）覆盖区。
- 因此 `fix-color`（修 Shipping 色差）**撤销，无需修复**：不修改材质、曝光、后处理或配置。
- 现存的、真实待办是**相对原参考**的画面差异（见 §6），与 PIE/Shipping 渲染路径无关。

## 2. 误判是怎么来的（时间线，`git log --format='%h %ci %s'` + 文件 mtime）

| 时间 (2026-12-31) | 事件 | 来源 |
| --- | --- | --- |
| 00:13:41 | 旧 PIE 截图 `Saved/AgentScratch/lxj781_pie_ground_unlit.png` 写入（round6 拿它当 PIE 基线） | 文件 mtime |
| 00:15 前后 | 地面材质回退 Lit 再改 | NEXT-SESSION §790–§792 |
| 00:17:57 | `Content/Moxiang/M_LZ_103_GroundTile.uasset` 最终重存 | 文件 mtime |
| 00:32:54 | `Assets/Moxiang/tiles103/ground_103_{macro,shade,atlas,index}.png` 重新生成 | 文件 mtime |
| 00:33:28 | `c5375db8` LXJ-741 round5 | git log |
| 00:33:58 | `f552e467` "LXJ-741: 103 ground material UNLIT…"（本卡基线前最后的内容提交） | git log |
| 00:35:06 | Shipping 截图 `Saved/Screenshots/LXJ741_packaged_connect_dialog.png` 写入 | 文件 mtime |
| 00:35:38 / 00:35:44 | `69d7760d` / `70a95189` LXJ-741 round6（写出「PIE (184,174,156) vs Shipping (153,138,112)」） | git log |
| 11:08:11 | `bbe16239` LXJ-797 Unlit 独立花瓣材质 + Shipping 自动截图 | git log |

结论：round6 的 PIE 截图拍在**旧材质状态**（00:13:41，之前），Shipping 截图拍在**新状态**（00:35:06，之后）——两张图不是同一内容，颜色差来自中间那次材质/tile 重做，而非 PIE 与 Shipping 运行时不同。

## 3. 同状态复拍（可复现）

前置：编辑器运行中、MCP 8000 就绪（`powershell -ExecutionPolicy Bypass -File Tools\Status.ps1` → `editor: running`、`mcp 8000: listening`、`level: /Game/Maps/L_Character`）。

```bash
"C:\Program Files\Git\bin\bash.exe" -lc 'cd /c/Users/tk/Desktop/lingxujie && source Tools/env.sh && py Saved/AgentScratch/lxj745_pie_run.py'
```

流程（脚本在 `Saved/AgentScratch/`，Saved 不入库）：StopPIE → uepy 载 `/Game/Maps/L_Login`（`lxj731_load_login.py`）→ MCP `StartPIE`（`PlayMode_InEditorFloating`，`warmupSeconds 3`）→ 等 10s → 在 PIE 世界挂 slate post-tick 回调，等 60 tick 后发 `HighResShot 1440x900`（`lxj745_pie_shot.py`）→ 轮询 `Saved/Screenshots/WindowsEditor/HighresScreenshot*.png` → 拷贝为 `Saved/Screenshots/LXJ745_pie_login_1440.png` → StopPIE → 载回 `/Game/Maps/L_Character` → `Tools/reset_view.py` 还原默认视角 → 打印状态。

实测输出（期望）：
- `load: {"returnValue":"LXJ731 LOAD_LOGIN True\n"}`
- `StartPIE: None`
- `shot: {"returnValue":"LXJ745_SHOT: registered\n"}`
- `SHOT OK 2682693 bytes`
- `restore-level: ... LXJ745 RESTORE_L_CHARACTER True`
- `state: world=/Game/Maps/L_Character.L_Character camera loc=(8950.0,-6200.0,3900.0) yaw=0.00 pitch=-2.00`（编辑器回 L_Character 默认视角、PIE 已停）

截图：`Saved/Screenshots/LXJ745_pie_login_1440.png`（1440×900，2,682,693 bytes，sha256 `de36121e35f781d60c6a096770b334c1675418ee753ad1d446859e4107cf5abf`），HighResShot 无 UMG，纯场景；`Saved/Screenshots/LXJ797_packaged_login.png`（1440×900，真 Shipping 截图，含 UMG）。

## 4. 像素对比（`Saved/AgentScratch/lxj745_fresh_cmp.py`）

```bash
"C:\Program Files\Git\bin\bash.exe" -lc 'cd /c/Users/tk/Desktop/lingxujie && source Tools/env.sh && py Saved/AgentScratch/lxj745_fresh_cmp.py'
```

期望输出（节选，已实测）：
```
sizes: PIE 1440x900 ch4 | SHIP 1440x900 ch4 | REF 1441x921 ch4
sky_left: PIE (25.1,111.1,179.5) SHIP (25.1,111.1,179.6) diff (0.0,0.0,0.1)
canopy_left: PIE (149.3,119.1,94.7) SHIP (149.1,118.7,94.0) diff (-0.2,-0.4,-0.7)
door_wood: PIE (123.7,35.4,0.3) SHIP (123.6,35.4,0.3) diff (-0.1,0.0,0.0)
wall_left: PIE (72.7,61.3,38.0) SHIP (72.7,61.3,38.1) diff (0.0,0.0,0.1)
ground_band_c: PIE (123.0,95.4,59.7) SHIP (123.0,95.3,59.7) diff (0.0,-0.1,0.0)
```

有差区域（均为 UMG 遮盖或小区域，非渲染差异）：
- `sky_right diff (27.1,8.5,-9.8)`：Shipping 右上 16+ CADPA 标（UMG）覆盖；
- `door_wood_l diff (-7.5,9.3,14.1)`：服务器列表对话框（UMG）左边遮住 x580..860 / y190..610；
- `ground_left / ground_right`（我取的 y800..830 含 Shipping 底部 UMG 黑条 y≥824；PIE 无 UMG 故为真实地面）；
- 整帧 `mean_abs_diff (10.25,7.82,7.76)` 因未完整屏蔽 UMG 元素，**不作结论依据**。

地面逐行均值（x520..920，y792..822）：PIE 与 SHIP 每行差 0.0–0.4（例 y800 `(115.1,92.2,53.5)` vs `(115.0,92.3,53.7)`；y812 `(139.8,114.7,87.0)` vs `(139.9,114.5,87.0)`）。y≥824 SHIP 为 UMG 底条 `(93,93,93)/(47,47,47)`。

## 5. 覆盖范围与盲区

- 覆盖：当前内容状态下 PIE（HighResShot，无 UMG）与真 Shipping 自动截图的同尺寸逐区域/逐点/逐行像素比对；文件 mtime + git 时间线溯因。
- 盲区：
  - 只比了一帧（登录初始画面）、一个分辨率（1440×900）；没有覆盖动态花瓣飘落、动画帧间差、其余场景或关卡。
  - PIE 截图无 UMG，因此 UMG 覆盖区域无法比对（不是缺陷，只是范围）。
  - `Saved/AgentScratch/` 脚本不入库（Saved 被忽略），复现需现场脚本；截图证据在 `Saved/Screenshots/`（亦不入库），本报告记录了 sha256 与数值。
  - 本轮未重烤 Shipping、未改任何 Content/Source/Config：`check_package_freshness` 无需因本卡重跑（内容未变）。

## 6. 现存真实差异（另立候选，未在本卡处理）

- 参考图 `Docs/reference/login_flow/01_server_list.png` 为 1441×921 且含 Windows 标题栏（内容区相对截图有约 +21 px 垂直偏移），**不能直接与非偏移的 1440×900 截图做同坐标区域均值**。本轮脚本的 REF 区域均值仅作记录，**不作为 C2 结论**。
- 待办：先按场景地标对齐参考与截图几何，再量化并归因：整体亮度/饱和度（地面颜色观感偏暗偏橙）、酒旗（酒牌）偏移、门板宽 282 vs 270。这些在 round6 / LXJ-741 收口中列为独立候选，均需重新对齐后验证，不得把旧数值当已验证事实。
