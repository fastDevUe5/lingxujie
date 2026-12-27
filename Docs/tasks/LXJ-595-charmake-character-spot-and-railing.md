# 任务卡：LXJ-595（character）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`character`；基线提交：`fdc8038`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 与报告路径。

## 唯一目标

修复创建角色场景的核心可见错误：人物不再压在前景凳子里（落到清空过道），固定相机按原作 07 的实测地标（栏杆、柱基、桶顶）求解并写死；前景木栏杆 `103_pillar02/Fence27` 从 flip_v 改 raw，1440×900 PIE 中呈连续金色木栏杆，并同步重建 L_CharMake/L_CharSelect/L_Login。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（LXJ-593/594）
- `Source/LingXuJie/LXJCharMakePawn.cpp`、`Source/LingXuJie/LXJFrontEndModes.cpp`
- `Tools/build_creation_scene.py`、`Tools/charmake_scene_check.py`
- `Tools/prepare_creation_scene103_arch.py`、`Assets/Map/scene103/103_arch_uv_orientation.json`

## 允许修改

- 上述 C++/Python/登记表/glTF 与 `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、NEXT-SESSION 相关文档。
- `Saved/AgentScratch/` 临时探针与截图；`Content/` 生成资产（重建产物，不入库）。

## 禁止

- 不改已验证的 `103_light00` raw；不盲改其余 8 组 `default_unverified`。
- 不一次性混改 UV + 光照 + 材质增益；不把默认蓝袍换成参考红金甲（LXJ-511 已确认默认是 23000 轻罗衣）。
- 不擅自关闭编辑器（关闭仅用于 Shipping 重烤，遵守 `editor_restart.py`）；不违反窗口布局规则。
- 不修改 `C:\Users\tk\Desktop\moxiang-study` 或人的文件。

## 执行步骤

1. 依据 1440×900 参考客户区地标（Fence27 顶线 (1100,746)-(1438,696)；柱基 Object4434 近左右底角 (170,760)/(398,742)；Cylinder141 顶心 (1010,390)）拟合固定相机；注意 UE 在 16:10 保持 16:9 垂直 FOV（用 UE `project_world_to_screen` 或 `fy=H/(2*tan(fov/2)*9/16)` 标定）。
2. `LXJCharMakePawn::ApplyCamera` 写死解出的相机 `(3432.67,-1376.95,188.33)`、pitch -8.724、yaw -69.04、FOV 44.39；`ALXJCharMakeGameMode::StartPlay` 同步 OrbitYaw/OrbitPitch。
3. `Tools/build_creation_scene.py` 的 `CHAR_SPOT` 改 `(3625,-1895,0)`（离桌凳 >60cm，清空过道），同步编辑器相机 eye/target 与 `Tools/charmake_scene_check.py::SPOT`。
4. `103_pillar02` 加入 `RAW_UV_SLUGS`、登记表改 raw/verified + 证据；`py Tools/prepare_creation_scene103_arch.py` 重导出 glTF；编辑器只重导 `SM_LZ_103C_103_PILLAR02`（pilot 单资产），再重建三张前端地图。
5. 1440×900 PIE 与参考对照；跑三场景检查、日志扫描、audit_arch_uv/audit_data/retro/preflight；重烤 Shipping 并真启动验证（不宣称未目视的部分）。
6. 写 NEXT-SESSION、完成提交、`py Tools/handoff.py --spec Saved/scratch/handoff_lxj595.json` 指针提交。

## 验收命令与期望

```bash
bash Tools/uepy.sh Tools/charmake_scene_check.py
# CHARMAKE_SCENE: PASS failures=0
bash Tools/uepy.sh Tools/select_scene_check.py
# SELECT_SCENE: PASS failures=0
bash Tools/uepy.sh Tools/login_scene_check.py
# LOGIN_SCENE: PASS failures=0
py Tools/audit_arch_uv.py
# ARCH_UV_ORIENTATION: PASS (20/20 recorded; raw=10; verified=12; default_unverified=8)
bash Tools/log_scan.sh
# RESULT: 0
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：1440×900 客户端比例下 PIE 的创建角色构图/人物落点/栏杆入画与 golden wood 贴图；三图重建与场景检查；Shipping 新鲜度与启动验证。
- 盲区：角色模型本身（蓝袍默认 23000）与参考红金甲不同属内容差异，非本轮目标；其余 8 组 `default_unverified`（103_daco01/103_floor00/103_floor01/103_wall01/103_wall02/54_nanju_water00/store_02/wall_inn_04）仍未逐项验证；Shipping 里若无法用鼠标操作到创建界面，只以 `-game` 同关卡同分辨率 1440×900 画面为直接证据并如实说明。
## 止损

- 同一机位连续两轮仍不匹配时停手回写测量与下一步，不继续盲调；本轮机位由 UF 地标拟合与实测 PIE 复核收口。

## 交接

- 写 `Docs/NEXT-SESSION.md` 新节、改本卡和 `Docs/workflow/current.json`，工作提交后用 `py Tools/handoff.py --spec Saved/scratch/handoff_lxj595.json` 做指针提交；未提交不算完成。

## 结果（≤5 行）

- 提交：本轮 LXJ-595 工作提交 + 指针提交；验收：`CHARMAKE_SCENE: PASS failures=0`、`SELECT_SCENE: PASS failures=0`、`LOGIN_SCENE: PASS failures=0`、`ARCH_UV_ORIENTATION: PASS (20/20 recorded; raw=10; verified=12; default_unverified=8)`、`PACKAGE FRESH`、`PREFLIGHT: ready`。
- 核心修复：相机按 1440×900 参考地标重解并写死为固定机位；人物落点改 `(3625,-1895,0)`（清空过道，无凳腿相交）；`103_pillar02/Fence27` 改 raw 后前景木栏杆呈连续金色木纹，05 楼梯栏杆同步正确。
- 偏差与风险：真实 Shipping 内因 Windows 拒绝前台、普通窗口点击被游戏忽略，仍只目视到登录界面；同关卡 1440×900 `-game` 与 PIE 画面已直接目视，不以 Shipping 内创建界面作已验声明。角色蓝袍默认（23000）与参考红金甲是内容差异；其余 8 组 UV 仍未验证。
- 完整证据：`Docs/NEXT-SESSION.md` 最新节（LXJ-595）/ `Saved/Screenshots/LXJ595_pie_pillar02_raw.png`、`Saved/Screenshots/LXJ595_pie_select_pillar02_raw.png`、`Saved/Screenshots/LXJ595_game_1440x900_after.png`。
