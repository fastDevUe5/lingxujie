# 任务卡：LXJ-582（character · 马头用了货担图集 —— MOD 面组→材质索引差一，按 dwIndex 查表修正）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`b5e6cd3`（LXJ-581 done 后，owner 2026-12-27：「马好像还是有问题，看是不是老毛病uv没有正确」）。

## 唯一目标

修掉 `20_horse_01/02` 的 **106 面马头** 被分到 `20_camel_01 add`（货担图集）材质的问题：
`export_mod_gltf.build_gltf` / `prepare_103_prop_anim` 用 `len(records)-1-group_mtl` 推材质记录，但 MOD 材质记录的
`FILE_MATERIAL_HEADER.dwIndex` 是 **8..1（1-based 倒数）** → 引擎 `pMtlList->GetMaterial(dwMtlIndex)` 直接按 `dwIndex` 查表。
改为按记录的 `dwIndex == group_mtl` 选记录 → 马头回到 `b_horse01`/`b_horse02`；只重导受影响的 SK/SM → 三图重建 → 三 check → 重烤 Shipping → 真启动截图。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §623
- `Tools/export_mod_gltf.py`（`parse_materials`、`build_gltf` 第 482/672 行）、`Tools/prepare_103_prop_anim.py`（244–263、516–528）、`Tools/prepare_103_props.py`
- `Tools/build_creation_scene.py`（`import_anim_prop` 已存在就复用 → 重导前要删旧 SK 资产）
- `Saved/scratch/lxj582/*`（本轮的证据：`horse_uv_eval.py`、`mod_mtl_audit_all.py`、`mod_dwindex_read.py`、`dwindex_mismatch_all.py`）

## 关键证据

- 蒙皮 UV 像素检验：`b_horse01` raw (u,v) 与截图相关 0.762 vs flip_v −0.259；`b_horse02` 0.581 vs −0.076；
  8 种 UV 变换里 (u,v) 最好 → **不是 V 倒**。`camel` 只有 0.248（弱，但 raw 仍比 flip 0.008 高；且 UV 覆盖到螺旋/木箱）。
- 按 primitive 覆盖：`prim2`（106 三角，z −1.30..−0.91 = 马头）被分到 `20_camel_01 add`；把它的 UV 裁到两张图：
  `camel` → 螺旋卷垫+木箱纹；`b_horse01` → 白鬃毛/橙皮 → 应是后者。
- MOD：8 条材质记录 dwIndex = [8,7,6,5,4,3,2,1]；record[0,1]=camel（dwIndex 8,7），record[2..7]=b_horse01（6..1）。
  引擎 `CMeshObject::Initialize` → `pMtlList->GetMaterial(m_pFaceGroup[i].GetMtlIndex())` 直接查；
  `CoModel::ReadFile` → `m_MaterialList.SetMaterial(&mtl, mtl.GetIndex())` 按 dwIndex 存表。
- 全 MOD 扫描：dwIndex 形态 89 个是 n..1（1-based）、176 个是 n−1..0（0-based）；按 dwIndex 查表对 0-based 与旧公式等价，
  对 1-based 才差一。103 的 8 个 MOD 受影响：两匹马各 1 组（马头）、`login_tree00` 6 组（103_tree00↔103_tree01 贴图名变；其余 29 组只换同纹索引）。
- 旧 `verify_prop_yaw_maps` 只验 yaw 不验材质。

## 允许修改

- `Tools/export_mod_gltf.py`（`parse_materials` 加 `index`、`build_gltf` 材质索引按 dwIndex 查表）
- `Tools/prepare_103_prop_anim.py`（`old_index` 同样按 dwIndex 查）、**若 regenerate 后需要**：`prepare_103_props.py` 文案
- 重新生成的 `Saved/CharMakeProps/gltf/*.gltf`（8 个）与 `Saved/CharMakePropAnim/gltf/*.gltf`（7 个）、plan/ledger 的哈希
- 重导受影响 SK/SM 资产（删旧→Interchange 重导）、重建 `L_Login`/`L_Select`/`L_CharMake`、重烤 Shipping
- 文档：本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lessons、`Saved/scratch/lxj582/*`、截图

## 禁止

- 不改 UV（本轮已证 (u,v) 正确）；不改 yaw/位置/scale；不改灯光/相机/几何/贴图像素；不改 97/17/94 的已建资产（共享导出器只改公式；不重建那些图）
- 不凭猜改：改后必须验证马头 primitive 的材质名 = b_horse0x，并且三 check / log_scan / preflight / audit_data。

## 执行步骤

1. preflight → 写卡 + current.json in_progress → 认领提交。
2. 改 `export_mod_gltf.parse_materials` 读 `dwIndex`（payload+1436）；`build_gltf` 两处 `index = len(model_materials)-1-group_mtl` 改为按 `record["index"] == group_mtl` 查（缺失才回退旧式）。
   `prepare_103_prop_anim.py` 同改。写 `Saved/scratch/lxj582/verify_dwindex_fix.py` 复核：两马 head 组 → b_horse0x。
3. `py Tools/prepare_103_props.py`、`py Tools/prepare_103_prop_anim.py`；看 gltf 变更只应是预期模型（马、tree00）。
4. StopPIE（当前 PIE 还开着）。删旧 SK 资产（`20_horse_01`、`20_horse_02`、`login_tree00`）→ `build_creation_scene.py`/`build_login_scene.py`/`build_select_scene.py` 三图重建（import_anim_prop 见缺失会重导）。
   如静态 SM_LZ_103_PROP_* 的 gltf 也变了 → 也要重导（看 build 代码能否自动/需删旧）。
5. 三 check PASS；`log_scan RESULT 0`；audit_arch_uv / prepare --check / audit_data / preflight 照旧。
6. PIE 近距拍马头（可从近距视角），确认毛色/脸不是 camel 螺旋；对照参考 01。
7. 重烤 Shipping（0d）：close→Package.ps1 Shipping→EditorGuard restart→SetupLayout→L_CharSelect→三 check→PACKAGE FRESH→真启动截图 `LXJ582_shipping_login_fixed.png`→关→回 L_CharSelect。
8. 文档：卡结果 / NEXT-SESSION §624 / lessons / handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py                                        # PREFLIGHT: ready
py Tools/audit_arch_uv.py                                    # ARCH_UV_ORIENTATION: PASS (20/20 recorded; raw=8; verified=20; default_unverified=0)
py Tools/prepare_creation_scene103_arch.py --check           # PASS
py Tools/verify_prop_yaw_maps.py                             # PASS new 0.0060 old 575.910
py Tools/audit_data.py                                       # skill doc : matches FIXED_PAYLOAD_17
py Tools/check_package_freshness.py                          # PACKAGE FRESH
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py   # LOGIN_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py  # SELECT_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py # CHARMAKE_SCENE: PASS failures=0
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh      # RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：蒙皮 UV 数值检验（raw vs flip vs 8 变换）；primitive 覆盖与 UV 裁剪；MOD dwIndex 实读 + 引擎源码查表语义；全 MOD dwIndex 分布；
  修后 gltf 复核/重导/三图重建/三 check/重烤/真启动。
- 盲区：没有固定客户端原图逐像素；`login_tree00` 6 组贴图互换的观感未做参考逐像素；其他 175 个 1-based MOD（未建资产）只做了规则/计数审计，没有重建验证。

## 止损

两轮无新证据就停；改坏回滚 `b5e6cd3`；不靠改阈值/删门禁。

## 交接

- `py Tools/handoff.py --spec Saved/scratch/lxj582/handoff_spec.json`

## 结果（≤5 行）

- 结论：**不是 UV 倒**（b_horse01 raw 相关 0.762 vs flip −0.259）；真因是 **MOD 材质索引差一** —— 106 面马头（prim2）被分到 `20_camel_01 add` 货担图集；改按材质记录 `dwIndex`（[8..1]，1-based）直接查表。
- 修：`export_mod_gltf.parse_materials` 读 dwIndex + `record_index_for_group` 查表（build_gltf + write_sidecar）+ `prepare_103_prop_anim` 同改；全 265 MOD：89 个 1-based / 176 个 0-based → 旧 `len−1−gm` 只对 0-based 对，影响 347 个面组。
- 重生成：马 static+anim gltf 的 `prim2` → `b_horse01/02`；`login_tree00` 30×tree00+6×tree01（同类 6 组）；删旧 SK（3 模型）→ 三图重建 PASS（3 created anims）→ 三 check PASS → `log_scan 0`。
- 验收：`audit_arch_uv PASS`、`prepare --check PASS`、`verify_prop_yaw_maps PASS`、`audit_data matches FIXED_PAYLOAD_17`、`PREFLIGHT: ready`、lessons=146 (L146)；重烤 Shipping ucas **13:06:09**、`PACKAGE FRESH`、真启动 pid 18104 @13:07:13 1456×939 → `LXJ582_shipping_login_fixed.png`（白耳尖棕色马头）。
- 提交：`@@WORK@@`；证据 `Docs/NEXT-SESSION.md` §624 / `Saved/scratch/lxj582/*`（`horse_before_after_close.png`、`horse_head_fixed_4x.png`）。
