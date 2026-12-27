# 任务卡：LXJ-592（character · 创建角色 07 场景：空站位与镜头取景距离）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`303fa92`（owner 2026-12-27：「还是不正确啊，人的位置站到凳子后面去了，有些景不全，是不是镜头太近了？」）。

## 唯一目标

按原作 `Docs/reference/login_flow/07_charmake_male.png` 重新对齐 `L_CharMake` 的站位与固定取景：
角色脚下不再被桌凳遮挡、灯笼与房间两侧更完整入画；先查桌凳占地并移站位，再按实测调整取景中心高度。

## 先读

- `Docs/workflow/current.json`、`Docs/tasks/LXJ-591-charmake-camera-composition.md`
- `Docs/reference/login_flow/07_charmake_male.png`、`Saved/Screenshots/LXJ591_pie_charmake_offset0.png`
- `Tools/build_creation_scene.py`（`CHAR_SPOT`、`CHARMAKE_CAMERA_*`）
- `Source/LingXuJie/LXJCharMakePawn.cpp`（`ApplyCamera`）、`Source/LingXuJie/LXJFrontEndModes.cpp`（`StartPlay`）
- `Saved/AgentScratch/lxj592_room_objects.py`（103 右屋桌凳占地清单）

## 允许修改

- `Tools/build_creation_scene.py`（仅 `CHAR_SPOT`、与真实 PIE 镜头同步的 `CHARMAKE_CAMERA_*`）
- `Tools/charmake_scene_check.py`（仅同步预览站位期望值）
- `Source/LingXuJie/LXJCharMakePawn.cpp`（仅取景目标高度/距离系数）
- `Source/LingXuJie/LXJFrontEndModes.cpp`（仅同镜头相关注释/参数）
- `Docs/tasks/LXJ-592-*.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`、`Docs/NEXT-SESSION.md`
- `Saved/AgentScratch/*`、`Saved/Screenshots/*`（不入库证据）；重建后的 `L_CharMake` 与 Shipping 产物（不入库）

## 禁止

- 不改 UV/贴图/材质/光照/角色默认服装/UI/桌凳几何；不改 `L_CharSelect`/`L_Login`。
- 不重建或调整其他关卡；不关闭/重启编辑器（仅 Live Coding 或 uepy 重建当前 L_CharMake）。
- 不宣称前景栏杆/灯笼/助手气泡已修；每次只验证一个变量后再继续。

## 执行步骤

1. 站点：查清 `CHAR_SPOT=(3660,-1992)` 落在 `103_light00` 凳 Object19 占地 (x3643..3699,y-2007..-1959)。试 `(3600,-1885)`、`(3590,-1992)` 会逼近前景栏杆并遮挡角色，均放弃；最终保留 y=-1992、只把 x 左移到 `(3625,-1992)`，与 Object19 留 18cm 间隙且仍在过道内。
2. 镜头：实测相机高仅 131cm 时近处栏杆顶(113cm)落在画面中部。把 `ApplyCamera()` 取景目标高度系数由 0.55 改为 0.65（相机升至约 147cm），角色全身入画、灯笼有顶部空间；保留 FOV50 与 0.60 距离公式不改，Live Coding → PIE 截图对照。
3. StopPIE → `charmake_scene_check.py` → 恢复 `L_ReplicaMap17` 默认视角；同步 builder 编辑器机位与文档；预检/交接。

## 验收命令与期望

```bash
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0 ... actors=65 ... preview=True
powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1
# 期望：Live coding succeeded
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Saved/AgentScratch/lxj590_check_view.py
# 期望：VIEW_NOW loc=(8950,-6200,3900) yaw=0.0 pitch=-2.0
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/log_scan.sh
# 期望：RESULT: 0
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：PIE 实际相机/角色站位渲染、场景检查；对照原作 07 的站位遮挡与画面占比。
- 盲区：Shipping 内创建画面需重烤后真启动目视；本卡不保证前景栏杆与更多灯笼/助手气泡完全一致，未完成项如实列明。

## 止损

同一问题两轮没有新证据就停止写卡点报告；不靠改阈值/删除检查掩盖。

## 交接

- 完成后把证据写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`；收尾 `bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`。

## 结果（≤5 行）

- 提交：见本卡工作提交（LXJ-592）；验收：`Live coding succeeded`；`CHARMAKE_SCENE: PASS failures=0 actors=65 ... preview=True`。
- 改动：`CHAR_SPOT` x 3660→3625（离 Object19 凳 18cm）；`ApplyCamera` 目标高度 0.55→0.65 身高；builder 编辑器机位同步为实测 PIE 相机 (3406.5,-1574.4,146.6)。
- PIE 截图 `Saved/Screenshots/LXJ592_pie_spot3625_aim065.png`：角色居中且全身入画，橙色大柱在左中，顶部两盏灯笼、左右桌椅均在画面内；默认蓝袍按 LXJ-511 保留。
- 偏差与风险：原作 07 右下角橙色前景木栏杆经放大确认是覆盖底部条带的 2D 前景层，尚未实现（独立任务）；顶部灯笼细节/助手气泡仍缺；未重烤/未真启动 Shipping。
- 完整证据：`Docs/NEXT-SESSION.md` 第 634 节。
