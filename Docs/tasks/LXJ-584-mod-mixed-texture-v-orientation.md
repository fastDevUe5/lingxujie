# 任务卡：LXJ-584（map_rebuild · 同类问题全量审计：MOD 混合 TIF/TGA 不能整模型翻 V —— 17 竹子按材质翻、旧 97 对象同步修正）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`map_rebuild`；基线提交：`c3246d9`（owner 2026-12-27：「嗯，这次是怎么做对了的呢？看看其它地方是否还有类似问题」）。

## 唯一目标

把 LXJ-583 的教训（用 **固定客户端原始数据 + 独立贴图/参考锚点** 验证，而不是只看导出与渲染自洽）
扩展到其它 MOD 道具消费者，并修掉发现的同类错误：

1. **17 图在用模型 `baboo_01..04`**：同一个 MOD 同时有 **TIF 叶卡**（`Bamboo_Branch_*.tif`，需 `1−v`）
   和 **TGA 树皮**（`bamboo_bark_*.tga`，实际 DDS，客户端加载不翻、应 raw）。当前
   `export_mod_gltf.build_gltf` 对整个模型只给一个 V 方向（`flip_v=True`），树皮被多翻一次。
   给静态导出器加 **按材质/面组的 V 方向**（`flip_v=None`）：每个 primitive 用属于它自己的
   TEXCOORD 版本。把那 4 个竹子 glTF 重生成并重导，17 图按机位实拍确认叶/竿都正确。
2. **旧 97 选角对象（当前关卡未使用）**：`fire`/`star_001`/`wood_lamp01` 的材质是 TGA→DDS，
   当前 glTF 也是全局 `1−v`；同时它们是 1-based `dwIndex` 材质表，glTF 还是 LXJ-582 之前导的。
   用修好的共享导出器 + LXJ-582 的 `dwIndex` 查表重新生成静态 glTF、布局 JSON 和两个动画 glTF，
   保证将来若恢复 97 时数据是对的。
3. **新全量审计门禁** `Tools/audit_mod_uv_orientation.py`：按 primitive→材质→贴图格式，核对
   glTF 实际用到的 UV 是否等于该材质应有的 MOD raw/`1−v`。覆盖 103 道具、17 objects/scatter、
   94 login_mang、97 static/anim；把 17 竹子这种混合模型也纳入。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §625
- `Docs/MAP-TEXTURE-V-TRUTH-17.md`（固定客户端 TIF 分支翻行、TGA 走 DDS 不翻）、
  `Tools/build_character.py:208–238`（TIF 纹理层 `tif_to_png.convert(..., flip=True)` 的既有先例）
- `Tools/export_mod_gltf.py`（`build_gltf` 的 UV/primitive 循环）、
  `Tools/replica_map_objects.py`（17 objects）、`Tools/replica_map_scatter.py`（自定义全 TIF）
- `Tools/prepare_select_scene97_objects.py` / `prepare_select_scene97_anim.py`（旧 97）
- `Tools/audit_prop_uv_orientation.py`（LXJ-583 的 103 专用审计）、
  `Saved/scratch/lxj584/audit_other_uv.py`（本轮只读盘点）、`Saved/scratch/lxj584/check_stm_formats.py`

## 关键证据

- **17 bamboo 材质格式**：`objects_plan.json` 里 `baboo_01..04` 的材质集合是 `{tif,tga}`；
  其余 6 个模型全是 `.tif`；17 scatter 4 个全 `.tif`。当前所有 10 个 objects glTF 都与 MOD
  `1−v` 100% 匹配（`audit_other_uv.py`）。**混合模型用同一个全局方向不可能同时服务 TIF 和 TGA**。
- **固定客户端加载规则**：`MAP-TEXTURE-V-TRUTH-17.md` / `replica_map_convert.py` 的
  `client_tif_slots`（17 STM 按材质槽只翻 TIF，其它 raw）；`build_character.py` 对 TIF 在**纹理层**
  翻行。17 MOD 的 TIF 材质在本项目从 `ReplicaTexture` 导入时**未翻行**，故 TIF primitive 需要
  UV `1−v`；TGA→DDS 与客户端 DDS loader 一样不翻行，故必须 raw。
- **旧 97**：`fire`/`star_001`/`wood_lamp01` 的 MOD 材质名都是 `.tga`；当前 glTF 100% 是 `1−v`。
  `97_titan_mang` 是 `.tif`，当前 flip 正确。`check_material_index_other.py` 显示
  fire/star_001/wood_lamp01 `dwIndex = n..1`（1-based），LXJ-582 之后重导会修正材质归属。
- **其它已核对**：103 props 15/15 通过 `audit_prop_uv_orientation.py`；17 scatter 全 TIF；
  17 STM 按 TIF 槽翻；94 login_mang 是 `.tif` + flip、正确；97 arch STM 旧资产未验收，列为盲区。
- **可见面**：17 竹子的叶卡是 TIF（flip 正确），树皮是 TGA。修后必须确认叶子仍正常、树皮只改
  V 方向、几何/摆放/材质不变。

## 允许修改

- `Tools/export_mod_gltf.py`：支持 `flip_v=None` 按材质/primitive 选 V，保留 `True/False` 旧调用。
- `Tools/replica_map_objects.py`：17 objects 调用 `flip_v=None`。
- `Tools/prepare_select_scene97_objects.py`：调用 `flip_v=None`；相关 97 生成文件重写。
- 重新生成：`Saved/ReplicaMapObjects/17/gltf/*.gltf`、`objects_plan.json`、`conversion.json`、
  `ledger.json`；`Assets/Moxiang/ue_import/select_scene97/*.gltf`（6）与
  `Assets/Map/scene97/97_objects_layout.json`、`97_anim_layout.json`。
- 删除/重导 17 objects 的静态网格资产（现有 10 个 SM，`--reimport` 原地替换），不删材质/贴图。
- 新增 `Tools/audit_mod_uv_orientation.py`；`Docs/SKILL-MAP-RECON.md`、文档/教训/截图/scratch。
- 如需要，重建 `L_ReplicaMap17` 验收机位；不改 17 的摆放/yaw/材质/贴图像素，不改 103 场景。

## 禁止

- 不改 103 已验收的 per-format/材质索引修复（只审计，不重导 103 资产）。
- 不改 17 scatter 的自定义 UV（全 TIF，正确）；不改 97 arch STM、94 planes、17 STM 的已核规则。
- 不凭扩展名直接猜未验证的贴图方向：17/97 的规则必须由**固定客户端加载语义 + 材质格式**支撑，
  并最终有 17 实拍；97 旧资产只做数据侧一致性校验，不声称已有视觉验收。
- 不靠改门禁/阈值让审计通过；不改 yaw/几何/相机默认位。

## 执行步骤

1. 写卡 + current.json `in_progress` → 认领提交。
2. `export_mod_gltf.build_gltf(..., flip_v=None)`：先确定每个面组的材质记录与 TIF/非 TIF；
   为需要的方向建 TEXCOORD accessor；primitive 的 `TEXCOORD_0` 用该面组的版本；
   `True/False` 保持旧行为。写只读/单元级自检（17 bamboo 的 TGA primitive 变 raw，TIF 保持 flip）。
3. `replica_map_objects.py` 传 `flip_v=None`；`py Tools/replica_map_objects.py --convert` →
   只应改变 4 个 bamboo 的 TGA 面组 UV 并更新 plan/ledger 哈希；TIF 模型 UV 集合不变。
4. 写并跑 `Tools/audit_mod_uv_orientation.py`（覆盖 103/17/97/94），期望全 PASS；若旧 97 报错，
   按同一共享导出器修正并重生成 97 objects/anim。
5. 编辑器内 `replica_map_objects.main --reimport`（用 scratch 包装设 sys.argv）重导 10 个 17 objects；
   确认 17 mesh assets 10/10、MIC 19/19、placement verify。
6. 编辑器重建 `L_ReplicaMap17` 或直接加载它；PIE 机位（竹丛近景 + 旧默认机位）拍前后图，
   确认叶卡/竹竿、无新日志；恢复默认视图 `8950,-6200,3900 yaw 0 pitch -2` 或既定默认位。
7. 回归：`audit_arch_uv`/`prepare_103_props --verify`/`prepare_103_prop_anim --verify`/三 scene check/
   `log_scan`/`preflight`/`audit_data`（103 资产不动）；`prepare_select_scene97_objects --check`、
   `prepare_select_scene97_anim --check`；更新任务卡/NEXT-SESSION/lesson/handoff。
8. 如改动被 Shipping 打包的 17 内容：按 0d 重烤 Shipping + 真启动（否则在报告中明确未重烤原因与包新鲜度）。

## 验收命令与期望

```powershell
py Tools/preflight.py                                         # PREFLIGHT: ready
py Tools/audit_mod_uv_orientation.py                          # MOD_UV_ORIENTATION: PASS (all live/legacy MOD glTFs)
py Tools/audit_prop_uv_orientation.py                         # PROP_UV_ORIENTATION: PASS (15/15 glTFs; raw=11 flip=4; problems=0)
py Tools/replica_map_objects.py --verify-inputs               # PASS
py Tools/replica_map_objects.py --verify                      # OBJECTS_PLAN_VERIFY: PASS
py Tools/prepare_select_scene97_objects.py --check            # SELECT_SCENE97_OBJECTS_PREPARE: PASS
py Tools/prepare_select_scene97_anim.py --check               # SELECT_SCENE97_ANIM_PREPARE: PASS
py Tools/prepare_103_props.py --verify                        # PROPS_PLAN: PASS
py Tools/prepare_103_prop_anim.py --verify                    # PROP_ANIM: PASS
py Tools/verify_prop_yaw_maps.py                              # PROP_YAW_MAPS: PASS
py Tools/audit_arch_uv.py                                     # ARCH_UV_ORIENTATION: PASS (20/20; raw=8; verified=20; default_unverified=0)
py Tools/audit_data.py                                        # skill doc : matches FIXED_PAYLOAD_17
bash Tools/log_scan.sh                                        # RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：所有**当前生成/在用的 MOD 道具 glTF**（103、17 objects/scatter、97 old static/anim、94 login_mang）
  的 primitive→材质→UV 方向审计；17 bamboo 混合模型修复与重导；97 旧对象规则/材质索引同步修正；
  17 实拍（如果可加载）。
- 盲区：97 arch STM 的 18 组旧资产未验收（当前关卡不用）；17 STM 的 105 个桶已有 TIF 槽规则但本轮不重验
  所有 TGA 视觉效果；103 arch 的 20/20 已验但非 MOD 路径；无原版客户端同机位逐像素参考，17 实拍只能与
  既有项目和格式/数据证据交叉验证。

## 止损

两轮无新证据就停；不改坏已通过的 103/17 scatter；改坏回滚 `c3246d9`；不靠删除/放宽审计通过。

## 交接

- `py Tools/handoff.py --spec Saved/scratch/lxj584/handoff_spec.json --allow-dirty`

## 结果（≤5 行）

- 审计：所有 MOD 道具消费者 **36/36 glTFs、354 primitives PASS（raw=156 flip=198）**；103 道具 15/15、17 scatter 4/4 全 TIF、17 STM 本就有按 TIF 槽翻、94 `login_mang` TIF flip 正确；**17 `baboo_01..04` 是混合 TIF 叶卡+TGA 树皮**（旧全局 flip 让树皮错），旧 97 `fire`/`star_001`/`wood_lamp01` 是 TGA 全局 flip 且 1-based 材质未重导。
- 修：`export_mod_gltf.build_gltf(..., flip_v=None)` 按面组材质/primitive 选 TEXCOORD（TIF→`1−v`，DDS/TGA→raw），`replica_map_objects.py` 使用；17 的 4 个 bamboo 分别为 prims/raw/flip = 01:6/3/3、02:6/3/3、03:4/1/3、04:12/9/3。新增 `audit_mod_uv_orientation.py` 逐 primitive 实际索引顶点→材质→格式审计。
- 验证：17 objects `--convert`、编辑器 `--reimport`（10/10 mesh、MIC 21/21）、`--verify`（121 placements、287 actors、OBJECTS_VERIFY PASS）；同机位实拍 `LXJ584_bamboo_after_per_material.png` 与基线一致；旧 97 静态/动画重新生成且 `--check` PASS；preflight ready、audit_data matches FIXED_PAYLOAD_17、103 三 check PASS、log_scan 0、lessons=148 (L148)；编辑器最终 L_CharSelect。
- 提交 `c367d8b`；**Shipping 包未重烤**：Content 17 mesh 更新后 `PACKAGE STALE`（包 13:22:57，输入 13:38:28）；本轮 1h 内已 3 次 close，`editor_restart.py --action close` 被限流拒绝，故未强关编辑器。下一次启动器验证前先在 14:04 后按 0d 重烤并重跑真启动；15.5min 的 stale 是唯一未收口项。
- 盲区：旧 97 arch STM 18 组未做视觉/格式审计（当前关卡不用）；17 STM 105 桶只复用既有按 TIF 槽规则，未重验全部；无原版客户端 17 同机位参考帧；17 实拍为同相机基线对照+格式/数据证明。
