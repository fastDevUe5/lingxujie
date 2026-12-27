# 任务卡：LXJ-581（character · L_Login 两匹马「侧身」复核 —— 固定数据 + UE 骨骼都证明朝 −Y，不是 yaw bug）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`67b19a4`（LXJ-580 done 之后，owner 2026-12-27「继续」）。

## 唯一目标

对 next_candidates 第一项「L_Login 两匹马仍侧身对镜头（参考 01 是背影）」给出可复现的定论：
用固定客户端数据（`103.map` 的 `rotation_4` + MOD 顶点）与 UE 实际骨骼判清马头朝向，是否要把 actor yaw 改 ±90°。
固定数据证明当前正确 → **不改资产**，关闭该候选并留下证据；若错才修。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §622（最新）
- `Docs/tasks/LXJ-544-map17-103-prop-yaw.md`、`Tools/verify_prop_yaw_maps.py`、`Tools/prepare_103_props.py`
- `Saved/CharMakeProps/plan.json`（马的两行）、`Saved/CharMakePropAnim/gltf/20_horse_0x.gltf`
- `Saved/scratch/lxj579/horses_ref_vs_ours.png`、`Docs/reference/login_flow/01_server_list.png`

## 允许修改

- `Docs/tasks/LXJ-581-horse-facing-verified.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lessons（需要时）、`Saved/scratch/lxj581/*`
- **无资产改动**（plan / glTF / 关卡 / 相机 / 灯光都不动）

## 禁止

- 不改 actor yaw / plan / 生成器（除非固定数据真的显示有错）；不改相机、光照、几何；不重摆、不重烤、不跑 Shipping。
- 不把「参考里看不到头」当成改 yaw 的唯一理由。

## 执行步骤

1. preflight ready → 写卡 + current.json in_progress → 认领提交。
2. 读马的两行：`client_rotation [0,1,0,3.12]` → `research_yaw_deg 178.7628` → actor yaw `1.2372`；`[0,1,0,3.09999]` → `177.6169` → `2.3831`；scale/location 同 plan。
3. 固定数据判朝向：对 anim glTF 的静止姿态做蒙皮，取 `Bip01 Head` (gltf z≈−0.95, 高 1.42) / `Bip01 Tail` (z≈+0.89) → 模型本地前向 = glTF −Z；用 `verify_prop_yaw_maps.rodrigues` 的 row-vector 约定把 (0,0,−1) 过 `rotation_4` → 客户端结果 (0.0216,0,0.9998)，`client→UE (x,−z,y)` → **(0.0216, −0.9998) ≈ −Y**。
4. UE 侧实测：load `L_Login` → 两马 actor yaw 1.237/2.383、scale 一致；`get_bone_transform`（世界）`Bip01-Head` 在 actor 的 −Y ≈163.5 cm、`Bip01-Tail` +Y ≈123–154 cm、高 247/204 → 与固定数据一致（背对 yaw=−90 的相机）。
5. 反证：`max_transform_error` 当前 yaw = **0.006 / 0.007 cm**；+90° / −90° = 243.5 / 269.2 cm；+180° = 450.0 / 490.1 cm → 任何 ±90 改动都会违背固定数据。
6. 结论：**不是 yaw bug**。截图里看到的「头在左边」是 −Y 纵深投影靠向画面中心（透视；相机→马射线偏 ~26° 离轴）＋姿态相位；登录相机本身是 LXJ-554 注明的截图拟合近似。不改资产。恢复 editor L_CharSelect 默认机位。
7. 卡结果 / NEXT-SESSION 新节 / handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py                                        # PREFLIGHT: ready
py Tools/verify_prop_yaw_maps.py                             # PROP_YAW_MAPS: PASS ... new_max_error_cm=0.0060 old_max_error_cm=575.910
py Tools/audit_arch_uv.py                                    # ARCH_UV_ORIENTATION: PASS (20/20 recorded; raw=8; verified=20; default_unverified=0)
py Tools/audit_data.py                                       # skill doc : matches FIXED_PAYLOAD_17
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Saved/scratch/lxj581/ue_horse_bones_list.py  # Head 在 actor −Y 163.5 cm, Tail +Y 123..154 cm
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py  # LOGIN_SCENE: PASS failures=0 ... actors=62
```

## 覆盖范围与盲区

- 覆盖：固定数据 row-vector 前向计算、蒙皮静止姿态头/尾骨、UE 世界骨骼实测、当前/±90° 的客户端变换误差、参考 01 与 Shipping 图重读。
- 盲区：相机不是固定数据（LXJ-554：构图测量+试拍）；不能证明逐像素一致；动画相位不同 → 头有时探出有时被货担挡；未改任何资产。

## 止损

两轮无新证据就停；任何时候不改资产。

## 交接

- `py Tools/handoff.py --spec Saved/scratch/lxj581/handoff_spec.json`

## 结果（≤5 行）

- 结论：两匹马「侧身」是 2D 透视误读 —— 固定数据 row-vector 前向 (0.0216,−0.9998)=**−Y**；UE `Bip01-Head` = actor + (8.9,−163.5,247)（−Y）、`Tail` +Y。**不是 yaw bug，无资产改动**。
- 反证：client-transform 误差 当前 **0.006/0.007 cm**；±90° 243.5/269.2 cm；+180° 450.0/490.1 cm。相机→马射线偏 **26.1° 离轴**，纵深位移投影靠画面中心（头在左≠侧身）。
- 验收：`verify_prop_yaw_maps PASS new 0.0060`、`audit_arch_uv PASS (20/20; raw=8; verified=20; default_unverified=0)`、`audit_data matches FIXED_PAYLOAD_17`、`login_scene_check PASS actors=62`、`PREFLIGHT ready`、lessons=145（L145）。
- 提交：`2130d73`（L145）/ `ecf56eb`（认领）；未改 plan/glTF/关卡/相机/灯光，未重烤；editor 已回 L_CharSelect。
- 完整证据：`Docs/NEXT-SESSION.md` §623 / `Saved/scratch/lxj581/*`。
