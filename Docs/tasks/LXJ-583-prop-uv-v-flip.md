# 任务卡：LXJ-583（character · 103 MOD 道具 UV 的 V 方向 —— 马头白耳尖 = 多翻一次 V；按贴图格式 DDS/TGA raw、TIF flip）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`c829615`（LXJ-582 done 后，owner 2026-12-27：「还是不对，请继续修正，不要猜」）。

## 唯一目标

修掉 103 的 MOD 道具在导出时多做的一次 UV V 翻转。`20_horse_01/02` 的头部（prim2）在 MOD 里是
**u 0.000–0.230 / v 0.563–1.000**，正对 `b_horse01/02` 贴图左下角的栗棕色马脸；导出器写成
`v' = 1 − v`（0–0.440）后采到上半部的白色腿毛，于是马头看起来是「白耳尖」。
`export_mod_anim_gltf.py` 早先已为人物去掉这个翻转（同格式字符集，`.mod` 的 UV 已是左上原点）；
103 的静态（`export_mod_gltf.build_gltf`）与动画（`prepare_103_prop_anim`）仍保留 `1.0 - v`。
但 **TIF 贴图是 bottom-up 存储，必须保留 flip**（`build_character.py:214` 已写明并用
`tif_to_png.convert(..., flip=True)`）；DDS/TGA 才用 raw。本轮按**贴图格式**逐模型选择：
马/花（DDS/TGA）raw，树/灯（TIF）flip；重生成 8 个静态 + 7 个动画 glTF，全量重导 103 道具资产，
重建三图、三 check、重烤 Shipping、真启动对照参考 01。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §624
- `Tools/export_mod_gltf.py`（`build_gltf`，UV 行 429–438）、`Tools/prepare_103_props.py`（263）、
  `Tools/prepare_103_prop_anim.py`（470–473、701）
- `Tools/export_mod_anim_gltf.py` 583–587（同一格式的已修先例：**must NOT be flipped**）
- 贴图 `Saved/ReplicaTexture/png/Map/b_horse01__dds.png`、`b_horse02__dds.png`
- 证据 `Saved/scratch/lxj582/{horse_uv_ancestry.py,head_only_uv_test.py,ship_horses_after_fix_4x.png,ref_ears_8x.png,ref_vs_ship_full.png}`

## 关键证据

- **MOD 原始 UV（`export_mod_anim_gltf.parse_mod` 实读）**：
  `20_horse_01/02` obj30 `horse-01` 组 6（马头，106 面 / 78 顶点）u [0.000..0.230] v [0.563..1.000]，
  位置 y 97.8..167.3 z −130.1..−91.1；obj0 货担材质组 8/7 是 camel 图集。
- **导出 glTF 的 UV**（`verify_dwindex_fix.py` / 头部 UV 命中）：u ≤ 0.235、v ≤ 0.44，正好对应 MOD 的
  `(u, 1−v)`。所以头部当前渲染到 `b_horse01` 贴图左上白色粗毛区（`tex_b_horse01_3x.png`），
  而贴图左下（u 0..0.23, v 0.56..1.0）是带笼头的完整栗棕色马脸。参考 01 耳尖放大也为栗棕（`ref_ears_8x.png`）。
- **历史口径**：`export_mod_anim_gltf.py:583-587` 注释与 `NEXT-SESSION` §? 已记 `sm_dress01` 人物因
  「V 轴多翻一次」外观全乱，人物导出器已改 raw。103 MOD 走的是另一套导出器，仍留 `1.0 - v`。
- **旧测试的局限**：LXJ-582 的 `horse_uv_eval` 里 “raw” 是**导出后**的 UV，对截图相关 0.848，
  只证「渲染与导出自洽」，没证「方向相对 MOD 原始 UV 正确」；这轮必须用 MOD 原始 UV 对贴图/参考验证。
- **同类范围**：103 的 8 个静态 MOD 道具（`login_flower00/01/02/03`、`login_tree00`、`login_light00`、
  `20_horse_01/02`）与 7 个动画 glTF（含 tree、light、flowers、horses）都调用上述两处 UV 写点。
- **TIF 先例（LXJ-583 实测）**：一刀切 raw 后 Shipping 的树冠出现大块深色长条、花变稀疏；恢复
  tree/light 的 flip 后树与参考 01 一致。`build_character.py:214`：
  `.tif ... is stored bottom-up relative to the mod UVs, so rows flip`。故规则不是全局 raw，
  而是 **DDS/TGA raw、TIF flip**（103：`b_horse0x.tga`/`flower00.TGA` → raw；`103_tree00/01.TIF`、
  `103_daco00.TIF` → flip）。

## 允许修改

- `Tools/export_mod_gltf.py`：`build_gltf` 增加显式 UV 方向参数（默认保持旧行为），支持 raw `(u,v)`。
- `Tools/prepare_103_props.py`：新增 `needs_tif_v_flip(records)`，按实际贴图扩展名选择 UV 方向；
  `Tools/prepare_103_prop_anim.py`：动画及静态子调用共用同一规则。
- 新增机器门禁 `Tools/audit_prop_uv_orientation.py`（按 TIF/DDS·TGA 规则对 8 static + 7 anim glTF
  核对 MOD 原始 UV 覆盖率）。
- 重新生成的 `Saved/CharMakeProps/gltf/*.gltf`（8）、`Saved/CharMakePropAnim/gltf/*.gltf`（7）与 plan/ledger 哈希。
- 重导 103 道具的静态 SM 与骨骼 SK 资产（只删 103 道具自己的资产，不动材质母版/其他地图）；
  重建 `L_Login` / `L_CharSelect` / `L_CharMake`；重烤 Shipping。
- 文档：本卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、lessons、`Saved/scratch/lxj583/*`、截图。

## 禁止

- 不改 yaw/位置/scale/几何/贴图像素/灯光/相机；不动 103 建筑（另一条 STM/arch 路径已有 20/20 UV 登记）。
- 不为 103 之外的图重建资产（`export_mod_gltf` 默认行为保持不变，97/17/94 等只记录为待核）。
- 不凭猜改：必须先验证「MOD 原始 UV + 贴图能找到马脸」「修后马头显示栗棕脸」，再走全类重建。

## 执行步骤

1. preflight（已 ready）→ 写卡 + current.json `in_progress` → 认领提交。
2. 写只读探针 `Saved/scratch/lxj583/verify_mod_uv_mapping.py`：读 MOD 原始 UV 与导出 glTF UV，
   证明 v_gltf = 1−v_mod；把头部原始 UV 裁到 `b_horse01/02` 贴图，保存图像确认马脸/笼头/眼睛。
3. 改代码：`build_gltf(..., flip_v=True)` 参数；`needs_tif_v_flip` 判定 103 每个模型的方向，静态/动画
   都传入；重生成 glTF，核对两马头部 UV 变为 v 0.563..1.0，材质仍为 `b_horse01/02`（不退 LXJ-582）。
   一刀切 raw 后发现树回归，改为 per-format 并只重导 TIF 的 tree/light。
4. 关掉闲置 PIE（如有）；删除 103 道具 7 个 SK 文件夹与实际使用的静态 SM（`login_flower03`）→ 三图重建（`build_login_scene.py`、
   `build_select_scene.py`、`build_creation_scene.py`）→ 三 check → `log_scan`。
5. PIE 同机位拍马（19800,−3600,250 → 20240,−4420,120）对照参考；也可用 Shipping 实拍。
6. 0d：close → `Package.ps1 -Config Shipping` → EditorGuard restart → SetupLayout → L_CharSelect → 三 check →
   `PACKAGE FRESH` → 真启动截图 `LXJ583_shipping_login_fixed.png` → 关 → 回 L_CharSelect。
7. 收尾：本卡结果、NEXT-SESSION 新节、lesson（论据：MOD 原始 UV 与贴图/参考，不用自洽相关代替正确性）、
   `py Tools/handoff.py --spec Saved/scratch/lxj583/handoff_spec.json --allow-dirty`、push。

## 验收命令与期望

```powershell
py Tools/preflight.py                                        # PREFLIGHT: ready
py Tools/audit_arch_uv.py                                    # ARCH_UV_ORIENTATION: PASS (20/20 recorded; raw=8; verified=20; default_unverified=0)
py Tools/audit_prop_uv_orientation.py                        # PROP_UV_ORIENTATION: PASS (15/15 glTFs; raw=11 flip=4; problems=0)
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

- 覆盖：103 MOD 原始 UV 与导出 UV 对照（马头，raw 距离 0.000000）、贴图区域裁图、参考 01 耳/头与货担
  螺旋纹；TIF 先例与 per-format 规则；修后 8 静态 + 7 动画 glTF 逐模型 UV 复核（audit 15/15）；
  全量重导/按格式恢复、三图重建、三检查、日志门禁、Shipping 重烤与真启动。
- 盲区：其他地图（97/17/94）同一导出器默认仍 flip、未重建验证（只列候选）；103 其他道具（树/花/灯/货担）
  的 UV 方向有机器审计与参考观感，未逐 primitive 与固定客户端做像素锚定；7 个动画模型的旧静态 SM
  资产未使用/未重导（实际场景只用 1 个静态 SM `login_flower03`）；人物/建筑不在本轮。

## 止损

两轮无新证据就停；改坏回滚 `c829615`；不靠改阈值/删门禁；不用「渲染与导出自洽」代替「与 MOD/参考一致」。

## 交接

- `py Tools/handoff.py --spec Saved/scratch/lxj583/handoff_spec.json --allow-dirty`

## 结果（≤5 行）

- 结论：马头白耳尖 = 103 道具导出多翻了一次 V。MOD 头部原始 v **0.5635–0.9995**（贴图左下栗棕马脸），旧 glTF 写成 **0.0005–0.4365**（白色腿毛）；534 个 UV 对 MOD `(u,1−v)` 的距离为 **0.000000**。LXJ-582 的“自洽相关 0.848”只证明渲染与导出自洽，未证明方向正确。
- 规则：DDS/TGA（`b_horse0x.tga`/`flower00.TGA`）→ raw；TIF（`103_tree00/01.TIF`、`103_daco00.TIF`）→ flip；依据 `build_character.py:214` TIF bottom-up 与实测树冠回归。`export_mod_gltf.build_gltf(flip_v=...)` + `prepare_103_props.needs_tif_v_flip` + `prepare_103_prop_anim` 同规则。
- 实现：重生成 8 static + 7 anim glTF；新增 `Tools/audit_prop_uv_orientation.py` → **PASS 15/15（raw=11 flip=4）**；重导 7 SK + `login_flower03` SM（tree/light 按 TIF 恢复 flip）→ 三图 PASS、三 check PASS、`log_scan 0`。
- 验收：Shipping ucas **13:22:57**、`PACKAGE FRESH`；真启动 pid 16344 → `LXJ583_shipping_login_final.png`（马为带笼头棕脸/棕耳、货担螺旋纹与参考一致，树恢复细枝密花）；三 check 复跑 PASS、`PREFLIGHT: ready`、lessons=147 (L147)。
- 提交：`799ecb0`；证据 `Saved/scratch/lxj583/*`、`Saved/Screenshots/LXJ583_shipping_login_final.png`、`Docs/NEXT-SESSION.md` §625。
