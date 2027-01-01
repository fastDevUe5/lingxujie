# LXJ-783 · 选角中央地席（seat4）盘腿 Before 动画更正：m037/w037 → m041/w041

> 原资产修改：`否`（只读固定源 CN2025 `Character.pak` 的 `.anm`（经 `Tools/prepare_seated_anims.py` 提取导出 45 clip，含新 m041/w041）；只改工程 Source/Tools/Docs 与 Content 导入动画资产 `SeatedMalem041`/`SeatedFemalew041`）
> 日期：2027-01-01　触发：owner「这样，你核对下中央盘腿看是否有问题。」
> 任务卡：`Docs/tasks/LXJ-783.md`；相关：LXJ-602（seat4 初次配 m037）、LXJ-770/LXJ-781/LXJ-782（SelN 状态机/到达态/站位槽与拾取）。

## 1. 结论：有问题，坐姿 Before clip 配错了

- **现象（对照参考 05 与 owner 2026 原版五角色图 `orig5_1440x900.png`）**：参考中央地席角色盘腿坐地、**上身直立、抬头面向镜头、双臂外展双手搭在两膝上**；本工程到达画面中央席（m037）**低头俯身、双手合在腹前**——姿势明显不同（放大对照 `Saved/scratch/lxj782_center/cmp_center_4x.png`：左参考 / 右本工程）。
- **根因（编号来源误配）**：LXJ-770 把同引擎参考源码 luna-plus `Motion.h` 旧注释块里的 Sel5 编号 `37/42/2/40` 当成 CN2025 `man.chx` 槽号直用（槽 37=m037.anm）。实测固定源数据：
  - 姿态连续性（端帧→首帧骨骼旋转角/关节位移，`Saved/scratch/lxj782_center/` 分析）：`m041 末→m042 首` 均值 **0.01°**（位移 0.11 cm）；女 `w040→w041` 0.04°、`w041→w042` 0.04°；男 `m040 末→m041 首` 身体骨连续（仅布料骨 Bone17–20 差 10.7°）。而 `m040 末→m037 首` 均值 **46.8°**（最大 140° 手）、女 `w040→w037` **61.0°**（最大 179°）——**m037 接不上 042/002/040 这条链**。
  - `m037/w037` 与 `m038/m039`（男 60/50/15 帧）自成另一套「坐→起」家族：`m037 末→m038 首` 0.22 cm、`m039` 与 m037 同姿；与选角 Sel5 的 042/002/040 无关。
  - 姿态几何（`all_male.gltf` 采样）：`m037` 双手间距仅 **24.8 cm**（合于腹前）、颈椎→头倾角 22–27°（低头）；`m041` 双手间距 **71.8 cm**（搭两膝）、头 9–15° 直立、60 帧 2.0 s 循环。参考中央角色双手分开搭膝 → 与 m041 一致。
  - 编号关系：CN2025 `man.chx` 槽 40→m040.anm、41→m041.anm、42→m042.anm、2→m002.anm；**40/41/42 正是「坐下 / 盘腿待机 / 起身」三连** + m002 站立待机（AfterStop）。luna-plus Motion.h 的 37/42/2/40 是 LUNA 自家编号（061226 测试改号），不等同 CN2025 槽号。
- **其余 Sel5 段不变且核对无误**：After=m042（坐→站，实测 1.0 s）、AfterStop=m002（站立待机 0.8 s，与参考 06 选中后中央站姿一致）、Back=m040（站→坐 0.83 s；女 w042/w040 各 2.0 s）。After/AfterStop/Back 的编号本来就对，错的只有 Before。

## 2. 修复

- `Source/LingXuJie/LXJFrontEndModes.cpp`：`SELECT_SEAT_SPECS[4]` BeforeMotion `TEXT("037")` → `TEXT("041")`（女同号 → `SeatedFemalew041`）；注释同步（man.chx 40/41/42/2 家族、根偏移底界 m041 1.047 m / w041 1.063 m，ActorZ 公式 105/107 不变）。
- `Tools/prepare_seated_anims.py`：`MALE_CLIPS` 加 `m041`、`FEMALE_CLIPS` 加 `w041`（保留 `m037/w037` 为已导入候选），docstring 记更正。
- `Tools/build_seated_anims.py`：`EXPECTED` 43 → **45**（加 `SeatedMalem041`/`SeatedFemalew041`，保留 `SeatedMalem037`/`SeatedFemalew037`）；`Tools/build_seated_anims.sh` 注释与期望 `expected=45`。
- 导入：`py Tools/prepare_seated_anims.py` → `SEATED_ANIMS extracted 45 clip(s) … : PASS`；关编辑器（`editor_restart.py --action close --reason "LXJ-783 seat4 Before clip m041/w041: seated anims commandlet import and editor build"`）→ `bash Tools/build_seated_anims.sh` → `SEATED_IMPORT: PASS expected=45 missing=[] wrong_skeleton=[]`（`SeatedMalem041` len 2.00 / `SeatedFemalew041` len 2.00）→ `bash Tools/build_all.sh --skip-level` Succeeded → `EditorGuard -Action restart`（pid 2540）+ `SetupLayout` + `lxj745_restore` + `reset_view`（L_Character，8950,-6200,3900 yaw 0 pitch -2）。
- 文档：`Docs/SKILL-MAP-RECON.md` 选角段（seat4 m041/w041、Sel5 家族 041→042→002/040、45 clip），覆盖矩阵 M0.SELECT.SCENE，本报告，卡 LXJ-783，retro L196。

## 3. 实测（PIE，`PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj783_pie_center.py <sex>`）

名册 = 工程 4 人存档（云娘/甲士/青衫客/陈掌柜，站位 0..3）+ PIE 内经创建流程提交第 5 人（站位 4）；测后工程存档已从 `Saved/scratch/lxj783/pre/` 还原。

```
[女 w041] base4    SELECT_CHAR: PASS seats=4 roster=4 actors=12 names=云娘,甲士,青衫客,陈掌柜
          commit   LXJ783_COMMIT name=女戊 sex=1 ok=True
          arrival5 SELECT_CHAR: PASS seats=5 roster=5 actors=15 names=云娘,甲士,青衫客,陈掌柜,女戊 materials=35/35
                   seat4 女戊 clip=SeatedFemalew041 expected=SeatedFemalew041
          after_mid  seat4 女戊 clip=SeatedFemalew042 expected=SeatedFemalew002
          after_done seat4 女戊 clip=SeatedFemalew002 expected=SeatedFemalew002
          back_mid   seat4 女戊 clip=SeatedFemalew040 expected=SeatedFemalew041
          back_done  seat4 女戊 clip=SeatedFemalew041 expected=SeatedFemalew041
[男 m041] 同上，第 5 人 男戊 sex=0：arrival5 seat4 clip=SeatedMalem041 expected=SeatedMalem041；
          after_mid m042 → after_done m002 → back_mid m040 → back_done m041
```

- 截图：`Saved/Screenshots/LXJ783_pie_center_male.png`（到达：中央席 m041 盘腿直坐、双手搭膝）、`LXJ783_pie_center_female.png`（w041）、`LXJ783_pie_center_male_backdone.png`、`LXJ783_pie_center_female_backdone.png`；检查快照 `Saved/scratch/lxj783/check_*.txt`。
- 同框对照 `Saved/scratch/lxj782_center/cmp_center_m041_samebox.png`（参考 vs 新 PIE）：上身直立、抬头、双手搭膝的轮廓与参考一致（差异仅服装/体型）。

## 4. 归属与盲区

- **原版事实**：man.chx 槽 40/41/42/2 → m040/m041/m042/m002；m041 盘腿直立搭膝 60 帧 2.0 s 循环；m042 坐→站、m002 站立待机、m040 站→坐；段间姿态连续（m041→m042 0.01°、w 0.04°）；参考 05/orig5 中央角色直立搭膝、参考 06 选中后站起。
- **导入器推断**：由姿势几何（手距 24.8 vs 71.8 cm、头倾角）与端首帧连续性判定 Sel5 Before=m041/w041；LUNA Motion.h 编号不直接等同 CN2025 man.chx 槽号。
- **新客户端自定义**：ActorZ 105/107 沿用（m041/w041 网格底 1.047/1.063 m，与原 1.046/1.067 一致）；座位坐标/yaw（2200,-1930,105 / 187.5）未改。
- **盲区**：m041 与 m037 的自由 3D 关键点拟合 RMS 相近（12.2 vs 10.7 px，标注本身有噪声），未据此改座位位置；`m041` 在参考截图中的循环相位未定；男 `m040→m041` 布料骨 10.7° 差异来自固定源本身；`m037/w037` 已导入资产保留未删（候选）；女 `w042/w040` 时长 2.0 s（男 1.0/0.83 s）为固定源原样。

## 5. Shipping 重烤 + 真启动打包客户端

- 关编辑器：`py Tools/editor_restart.py --action close --force --reason "package Shipping after LXJ-783 seat4 Before clip fix m041/w041 (force: 3rd legit close in hour - class layout, Shipping cook, commandlet import; owner waiting)"`（60 分钟限流已 3 次：21:24/21:33/22:02 均为本小时合法关编辑器，按 `--force` 记录原因）→ `powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping`（exit 0，165.3 MB）→ `py Tools/check_package_freshness.py` → `PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 7.4 min)` + `INTEGRITY … (ok)`。
- 真启动打包客户端（1440×900；owner 5 人名册存档 v2，站位 0..4，seat4=test5 男）`PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj783_ship_center.py`：
  - `LXJ783_ship_arrival.png`：五席全 Before；**中央席 test5 盘腿直立坐、抬头、双臂外展双手搭膝（m041）**——与参考 05/orig5 姿态一致（同框对照 `Saved/scratch/lxj782_center/cmp_center_m041_ship_vs_ref.png`）。
  - 点行5 → `LXJ783_ship_row5_mid.png`（m042 起身中）→ `LXJ783_ship_row5_done.png`（中央站起 m002 站立待机，行5 黄字）。
  - 点行1 → `LXJ783_ship_row1_mid.png`（中央 Back m040 坐下中）→ `LXJ783_ship_row1_done.png`（中央回 m041 盘腿直立）；左后席 m292 站起。
  - 存档：本次点击后高亮行=行1 test2（v2 存档，5 人站位 0..4 不变，无增删）。
- 编辑器已重启 `EditorGuard -Action restart`（pid 8236）+ `SetupLayout` + `lxj745_restore` + `reset_view` → Status: L_Character / camera 8950,-6200,3900 yaw 0 pitch -2 / default view yes / windows none。
