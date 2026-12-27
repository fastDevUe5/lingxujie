# 任务卡：LXJ-591（character · 创建角色 07 场景构图：角色取景偏移）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`c887eec`（owner 2026-12-27：「你看原作这个创建角色 的场景图，请继续修复」）。

## 唯一目标

按原作 `Docs/reference/login_flow/07_charmake_male.png` 修正 `L_CharMake` 固定镜头的水平构图：
角色回到画面中线附近、左侧粗木柱不再紧贴左边缘；本卡只做这一个单变量改动，不改 UV、材质、默认服装或 UI。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 631 节（LXJ-589）
- `Docs/reference/login_flow/07_charmake_male.png` 与 `Saved/Screenshots/LXJ590_pie_charmake_raw.png`
- `Source/LingXuJie/LXJCharMakePawn.cpp` `ApplyCamera()`、`Source/LingXuJie/LXJFrontEndModes.cpp` `ALXJCharMakeGameMode::StartPlay`
- `Saved/AgentScratch/lxj591_project.py` 机位预测、`Saved/AgentScratch/lxj591_pie_probe.py` PIE 实际相机读回

## 允许修改

- `Source/LingXuJie/LXJCharMakePawn.cpp`（仅 `ApplyCamera()` 的取景偏移）
- `Docs/tasks/LXJ-591-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`
- Shipping 重新打包产物（`Saved/Package/Shipping/...`，不入库）

## 禁止

- 不改 UV 规则/贴图/材质/光照/角色默认服装/关卡布局；不改 `OrbitYaw`、`OrbitPitch`、`FOV`、取景距离算法。
- 原所作 07 的红金甲是另一套装备；`23000` 轻罗衣蓝袍是已验默认（LXJ-511），不因此改默认外观。
- 不改前景栏杆/灯笼/助手气泡（独立功能，另卡）；不宣称它们已修。
- 不擅自关闭编辑器；不重启；用 Live Coding 编译 C++，不重建关卡（本轮只改 C++）。

## 执行步骤

1. 用 `lxj591_pie_probe.py` 读回 PIE 真实相机与角色位置，用 `lxj591_project.py` 预测 `CharacterScreenOffset` 30→0 的画面位移。
2. 修改 `CharacterScreenOffset`，`Tools\live_compile.ps1` 编译；StartPIE 截图并与原作并排对照。
3. StopPIE → `Tools/charmake_scene_check.py` → 恢复 `L_ReplicaMap17` 默认视角；按需重烤 Shipping 使启动器包含 C++ 改动。

## 验收命令与期望

```bash
powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1
# 期望：Live coding succeeded
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0 ... actors=65 preview=True
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：PIE 实际渲染的固定创建镜头构图（角色/粗柱与画面中线关系），Live Coding 编译成功，场景检查通过。
- 盲区：前景木栏杆（几何在网格内但当前机位把它推出画面外，需独立构图/前景道具卡）；顶部灯笼数量不足；
  助手气泡文字/图标差异；默认服装非参考图红金甲（已验证默认蓝袍）。以上本卡均未改、未宣称已修。
  Shipping 内创建画面需重烤后真启动目视；若仅 PIE 验收则不宣称 Shipping 已目视。

## 止损

同一问题两轮没有新证据就停止并写卡点报告；不靠改阈值/删除检查掩盖。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：`__COMMIT__`；验收：`Live coding succeeded`、`CHARMAKE_SCENE: PASS failures=0`；偏差与风险：仅调 `CharacterScreenOffset` 30→0，动画/UV/材质/服装未动；前景栏杆/灯笼/助手气泡未修。
- 完整证据：`Docs/NEXT-SESSION.md` 新节 / `Saved/Screenshots/LXJ591_pie_charmake_offset0.png`
