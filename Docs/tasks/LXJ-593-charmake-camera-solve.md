# 任务卡：LXJ-593（character · 创建角色 07 构图：相机与角色落点按原作图反解）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`55852ca`（owner 2026-12-27：「位置还是不对啊，你不要自己瞎猜，之前不是有原版的资源……为什么到目前为止还是弄不好 是不是应该先停下来……先复刻完我们在修改作品 还是现在边设计边开发？」）。

## 唯一目标

用固定客户端 103 房间几何、原作 07 截图的五组地标像素与角色脚底像素，严谨求解
`L_CharMake` 的固定相机与角色落点；不靠猜参数、不改几何/UV/材质/默认服装，PIE 实测相机与解一致、
场景检查 PASS、重烤 Shipping。

## 先读

- `Docs/workflow/current.json`、`Docs/tasks/LXJ-592-charmake-framing-and-clear-spot.md`
- `Docs/reference/login_flow/07_charmake_male.png`
- `Source/LingXuJie/LXJCharMakePawn.cpp`（`ApplyCamera`）、`Source/LingXuJie/LXJFrontEndModes.cpp`（`StartPlay`）
- `Tools/build_creation_scene.py`（`CHAR_SPOT`、`CHARMAKE_CAMERA_*`）、`Tools/charmake_scene_check.py`
- `Saved/AgentScratch/lxj593_fit_landmarks.py`（五地标拟合）、`Saved/scratch/lxj593_obj/B1_char_vs_ref.png`

## 允许修改

- `Source/LingXuJie/LXJCharMakePawn.cpp`（`ApplyCamera` 取景比例/目标高度/屏幕偏移/FOV）
- `Source/LingXuJie/LXJFrontEndModes.cpp`（`ALXJCharMakeGameMode::StartPlay` 镜头常量与角色朝向）
- `Tools/build_creation_scene.py`（`CHAR_SPOT`、`CHARMAKE_CAMERA_*`、`STANDIN_YAW`、相关注释）
- `Tools/charmake_scene_check.py`（仅同步 `SPOT` 期望值）
- `Docs/tasks/LXJ-593-*.md`、`Docs/workflow/current.json`、`Docs/workflow/lessons.json`、`Docs/NEXT-SESSION.md`
- `Saved/AgentScratch/*`、`Saved/Screenshots/*`（不入库证据）；重建后的 `L_CharMake` 与 Shipping 产物（不入库）

## 禁止

- 不改 103 几何/UV/贴图/材质/灯光/UI/桌凳/栏杆；不改 `L_CharSelect`/`L_Login`、不换默认蓝袍。
- 不凭亮度/倒角评分直接选镜头（此前得到假最优）；不套用台服旧版源码相机（CN2025 房间坐标不一致）。
- 不同时改多个变量后不读回；不在 GUI 编辑器批量保存资产。

## 执行步骤

1. 量测参考 07 与 `103.stm` 固定世界地标：柱基接缝、桶座、茶壶座、table21 左后/左前角，用
   `lxj593_fit_landmarks.py` 求解相机；离线渲染与参考并排目视复核，弃掉只对亮度评分好但构图错的候选。
2. 用参考脚底像素沿求解相机射线与地面 `z=0` 求交得角色落点 `(3632,-1954,0)`；写入
   `CHAR_SPOT`、`STANDIN_YAW=-156.35` 与 `StartPlay` 的 orbit/char yaw；`ApplyCamera` 改为固定
   16:10 设计比例取景（避免 16:9 PIE 视口与 16:10 Shipping 构图漂移）、目标高度 `0.674*身高`、
   屏幕偏移 `7.7cm`、FOV `44.39`，实测读回相机与解差 <2 cm。
3. 同步 `charmake_scene_check.py` `SPOT`；Live Coding → 重建 `L_CharMake` → PIE 截图/相机读回 →
   StopPIE → 重烤 Shipping → 恢复 `L_ReplicaMap17` 默认视角（8950,-6200,3900 yaw0 pitch-2）→ 文档/教训/交接。

## 验收命令与期望

```bash
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0 ... actors=65 ... preview=True
powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1
# 期望：Live coding succeeded
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh
# 期望：RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' -lc "cd /c/Users/tk/Desktop/lingxujie && source Tools/env.sh && py Tools/preflight.py"
# 期望：PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' -lc "cd /c/Users/tk/Desktop/lingxujie && source Tools/env.sh && py Tools/check_package_freshness.py"
# 期望：PACKAGE FRESH
```

## 覆盖范围与盲区

- 覆盖：五地标拟合（加权 RMS 9.24px）、PIE 相机读回 <2cm、角色落点反投影、场景检查 PASS、
  `LXJ593_pie_charmake.png` 与参考 07 并排对照、Shipping 重烤 freshness。
- 盲区：Shipping 内创建/选角流程本次未真启动目视（只重烤并验 freshness）；原作右下角橙色
  前景木栏杆经放大为 2D 覆盖层，未实现；顶部更多灯笼细节/助手气泡未做；默认蓝袍是已核对默认，
  参考红金甲是另一套装备，不据此改默认外观。

## 止损

同一问题两轮没有新证据就停止写卡点报告；不靠改阈值/删除检查掩盖。

## 交接

- 完成后把证据写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`；收尾 `bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`。

## 结果（≤5 行）

- 提交：见本卡工作提交（LXJ-593）；验收：`Live coding succeeded`；`CHARMAKE_SCENE: PASS failures=0 actors=65 preview=True`；PIE 相机 `(3430.48,-1476.65,166.52)` yaw -66.37 pitch -7.34 FOV 44.39，与解差 <2cm；`PACKAGE FRESH`。
- 改动：焦距/取景改为 16:10 设计比例、FOV 44.39、目标高度 0.674 身高、屏幕偏移 7.7cm；`CHAR_SPOT=(3632,-1954,0)`、角色朝向 -156.35，`StartPlay` yaw -66.37 pitch -7.34；检查器同步站位。
- 证据：`Saved/Screenshots/LXJ593_pie_charmake.png`（PIE 1286×760）与 `Docs/reference/login_flow/07_charmake_male.png` 对照，左中橙柱、桶桌/茶壶桌、双灯笼与居中全身角色位置对齐。
- 偏差与风险：Shipping 已重烤 fresh 但未真启动目视流程；2D 前景栏杆、更多灯笼/助手气泡仍缺；角色默认蓝袍保留（参考红金甲为另一装备）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 635 节。
