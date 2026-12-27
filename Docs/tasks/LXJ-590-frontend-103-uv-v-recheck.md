# 任务卡：LXJ-590（character · 角色/选角/创建 103 场景 UV-V 方向复核与修复）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`6d175d9`（owner 2026-12-27：「继续修复角色 场景，有些地方好像UV的问题老毛病又犯了」）。

## 唯一目标

用固定客户端 103 源（`103.stm`、`103.vcl`、`103_*.DDS/PNG`）和原作截图
（`Docs/reference/login_flow/01_server_list.png`、`05_char_select.png`、`07_charmake_male.png`）
复核角色相关的 103 arch 各材质组 UV-V 方向；修正被 LXJ-580 用 PIE 截图自证循环确认的 flip_v；
重建 `L_CharMake` / `L_CharSelect` / `L_Login` 并让画面里的大柱、桌凳、楼梯木纹方向/明暗与原作一致。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 631 节（LXJ-589）
- `Tools/prepare_creation_scene103_arch.py` 的 `RAW_UV_SLUGS` 与注释
- `Assets/Map/scene103/103_arch_uv_orientation.json`
- `Tools/audit_arch_uv.py`

## 允许修改

- `Tools/prepare_creation_scene103_arch.py`、`Assets/Map/scene103/103_arch_uv_orientation.json`
- `Tools/audit_arch_uv.py`（只加证据/门禁，不放宽）
- `Docs/tasks/LXJ-590-*.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`
- 由导出器重新生成的 `Assets/Moxiang/ue_import/creation_scene103_arch/*.gltf`、
  `Assets/Map/scene103/103_arch_colors.json`、对应 UE 资产 `SM_LZ_103C_*`

## 禁止

- 不改相机/机位/UI/光照/角色网格/材质图；不改测试阈值或删检查。
- 不把「PIE 截图和当前渲染一致」当成 UV 正确的证据（LXJ-580 循环验证已出错）；
  每组必须有固定客户端贴图/顶点色 + 原作截图或可见语义的证据。
- 全类清单：20 组逐组给状态和证据；未验的写 `default_unverified`，不得写 verified。
- 不擅自关闭编辑器；不重启；单资产 pilot 在编辑器里做，批量保存走官方 commandlet/脚本。

## 执行步骤

1. 逐组复核当前 20 组的 flip_v/raw 规则；先以 `103_light00` 为 pilot（大柱/桌凳明显反色）。
2. 修改 `RAW_UV_SLUGS` 与登记表 → `py Tools/prepare_creation_scene103_arch.py` → `--check`。
3. 编辑器内 `--reimport-arch <slug>` 逐个替换 pilot 资产；重建三张地图；跑 scene check。
4. PIE 截图对照原作；验收后更新文档、Shipping 包新鲜度/重烤（如需要启动器验证）。

## 验收命令与期望

```bash
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0 ... actors=65 preview=True
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py
# 期望：SELECT_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：按原作截图复核当前机位能看到（或原作中可辨认）的 103 arch 材质组；门禁确保登记表、
  `RAW_UV_SLUGS`、glTF 与导出器一致。
- 盲区：室外 B 组可能不在本轮 PIE 机位内，无法凭当前截图复核；只能按固定源/语义证据复核；
  未验证的组不得宣称已修正。Shipping 需重烤后才能验证启动器包内效果。

## 止损

同一组连续两轮没有新证据就停止并写卡点报告；不靠改阈值/删除检查掩盖。

## 交接

- 完成后更新 `Docs/NEXT-SESSION.md` 新节与 `Tools/handoff.py`，提交并确认 preflight。
- 最终编辑器回 `L_ReplicaMap17` 默认观察位（8950,-6200,3900 yaw 0 pitch -2）。

## 结果（≤5 行）

- 根因：LXJ-580 用当前 PIE 截图自证 flip_v 属循环证据；103_light00 实际应为 raw（橙木大柱/深色桌凳，对应原作 05/07），已改 RAW 集、登记表、glTF 并单资产重导 SM_LZ_103C_103_LIGHT00。
- 其余 9 组继承的 flip_v 结论已降级 `default_unverified`（不做无依据翻转）；`audit_arch_uv.py` 行：`ARCH_UV_ORIENTATION: PASS (20/20 recorded; raw=9; verified=11; default_unverified=9)`。
- 三图重建/scene check 全 PASS；PIE 截图 `LXJ590_pie_select_raw.png`、`LXJ590_pie_charmake_raw.png` 与原作对照；Shipping 重烤 exit 0、PACKAGE FRESH、真启动截到登录（`LXJ590_shipping_login.png`）；Shipping 内角色创建未走完（系统输入审批超时）。
- 完整证据与盲区见 `Docs/NEXT-SESSION.md` 第 632 节；audit_data / retro / preflight / audit_tooling 全绿。
