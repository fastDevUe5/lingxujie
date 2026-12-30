# LXJ-741 登录场景地面差异 · 第四轮（2026-12-31 凌晨）

状态：**ground blocked（未查明根因，待 owner 动作）**；本轮**资产零改动**（仅还原上轮 Unlit 实验残留并提交 check 期望修正，提交 `313f2a43`）。

## 归属

- 原版事实：已装客户端 `C:\MoyoI\新墨香\Map.pak` 仍被另一进程占用（IOException），只读不可用；`Resource/Map/103.ttb` 全 0 不是 tile 图。
- 导入器事实：`Tools/build_creation_scene.py`（HEAD）已用 `ARCH_MASKED_SLUGS=("103_daco00","103_daco01","54_nanju_water00")` 的 masked 父材质修复酒旗黑框；HEAD 的 `Tools/charmake_scene_check.py` / `login_scene_check.py` / `select_scene_check.py` 缺 masked 期望（上轮未提交）。本轮补齐并提交 `313f2a43`；工作区干净。
- 新客户端事实：`M_LZ_103_GroundTile` 资产为上轮已还原的 `MSM_DEFAULT_LIT`（未重烤，打包可执行仍是 2026-12-30 22:57 的 unlit-回滚后版本）。

## 本轮排除的假设

1. **login 地图不是登录背景**：`Saved/AgentScratch/lxj830_login_scene_probe.py` / `lxj831_login_stm_detail.py` 解析研究区 `login.hfl/login.stm`：108 张 tile（`t10_h_f_01` 等）、128×128 cell_grid 全 0、11 个材质（`b_j_dol01/b_j_tree02/man_03/59_bosswall` 等）、84 个候选坐标对象；`login_ch.tif` 是盔甲角色站土丘、`login_bg.dds` 是天空、`login_mang.tif` 是蝉 → 与参考「天安楼室外」无关，排除。
2. **地面索引方向/翻转**：`Saved/AgentScratch/lxj840_grid_transforms.py` 按相机模型把参考内容行 800–822 反投到地面 cell，8 种查表变换：A（原样）全为 slot1 floor01，均值 (179.2,154.8,147.1)；B–H（transpose/各翻转）全为 slot0 `Tile_58_00`，均值 (135.4,132.8,117.8)；参考带均值 (187.2,155.8,150.0) → 索引方向正确（A 最接近），翻转假设排除。
3. **macro-only 假设（H4）**：`lxj841_band_stats.py` 实测参考带每行 std≈24–26（有花纹）；预测 macro std=0（纯色 184,155,149），detail std≈19、均值 (179,155,147) → 参考带不是纯 macro；data 预测的 detail 均值接近参考。

## 剩余未查明（hypothesis）

- 色彩/亮度：打包图 `Saved/Screenshots/LXJ740_packaged_connect_dialog.png` 地面行 800–822 均值 (88,53,20)…(126,89,53)，darkfrac 0.48–0.81，亮部均值 (162–181,118–134,73–93)；参考同段 (176,153,142)…(194,158,154)，无暗像素 → 我方地面仍偏暖偏暗（B 通道 73–93 vs 参考 141–154）。数据链（预测均值 179,155,147）却与参考接近 → 问题指向材质/着色/色彩空间/全局曝光（H7）或斜视角过滤平滑（H8），**均未证实**。
- 取景：我方门底比参考低约 8px（对齐 dy≈-9px），地面可见带 801–823 行（约 23 行），参考从 793 行起、32 行 + 浅灰路缘石条带 → 相机高度/俯仰/路缘石块归属（疑 103_daco00 石件）另案。
- 版本差异（上一轮推断）：已装 `Map.pak` 676,286,092 B vs 固定源 637,009,180 B，仍待 owner 关闭占用进程或提供只读副本后只读比对 `103.*`。

## 复现命令 / 期望

```powershell
git show --stat 313f2a43        # 3 files changed (3 scene checks), masked master expectation
py Tools/preflight.py           # 见本轮 handoff 校验
```
