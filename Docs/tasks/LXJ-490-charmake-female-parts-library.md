# 任务卡：LXJ-490（character · CREATE-004 女性创建部件库 + 男女发型/脸型表修正）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`7b7aa4c`（LXJ-489 指针）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果最多 5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

产出并导入**女性创建预览部件库** `Content/Moxiang/Skeletal/CreationPartsW/**`：base = `w_body01`+`w_hand01`+`w_shoes01`+`w23250`+`w27250`（7 个持械站姿 clip），8 发型 = `w_hair01..05,w_hair_11,w_hair_12,w_hair_13`，8 脸型 = `w_face01..08`（共 17 个部件）；同时把男性发型第 6–8 项按固定客户端 `HairList_M` 修正为 `m_hair_11/12/13` 并导入 `CreationParts`。部件表由 `Tools/creation_part_lists.py` 从固定客户端 `man.chx/woman.chx`、`HairList_M/W`、`FaceList_M/W`、`ItemList`、`ModList_M/W` 读回并写入 `Assets/UI/character_creation_parts.json`。**本卡不改运行时代码**（GameMode/面板的性别切换属于下一张卡 LXJ-491）。

## 官方机制三问

1. **官方机制**：固定客户端给的只是数据源（chx/list/ItemList/ModList）；实现仍是既有官方路径：glTF 导出用 `Tools/export_mod_anim_gltf.py`，官方 Interchange 导入由 `UAssetImportTask`（`Tools/build_creation_parts.py`），多 clip 仍由 glTF 的多个 animation 经 Interchange 生成 `UAnimSequence`；女性 base 的 192 条重复骨链由导出器 `--rig` 按骨名重索引到 96 骨女性 rig（`export_mod_anim_gltf.py` 既有机制，修其 3-tuple bug）。
2. **官方名字**：`UAssetImportTask`、`Interchange`（无新引擎 API）；数据侧 `HairList_M/W`、`FaceList_M/W`、`ItemList`、`ModList_M/W`、`woman.chx`；`USkeletalMesh` / `UAnimSequence` / `USkeleton`（读回类型）。
3. **与官方差**：项目当前 `HairList_M` 的古早结论是 male 选项 5–7 = `m_hair_11/12/13`，但现有 `CreationParts` 用 `m_hair06..08`；女性库尚不存在、女性表 `AssetPath` 为空，且 `w_body01` 有 192 条重复骨链（权重用第二链）。按固定客户端读回的表建库，不凭文件名猜。

## 先读

- `Docs/workflow/current.json`、本卡、`Docs/NEXT-SESSION.md` 第 530 节（最新）。
- `Docs/CREATION-PLAN.md`（CREATE-004）、`Docs/CHARACTER-EXTRACTION-CHECKLIST.md`（列表/物品表口径）、`Docs/CHARACTER-ASSETS.md`。
- `Tools/export_creation_parts.py`、`Tools/build_creation_parts.py`、`Tools/export_mod_anim_gltf.py`、`Tools/lxj_sources.py`、`Tools/build_character.py`（材质/TWO_SIDED/WEARABLE）、`Tools/import_creation_base.py`。
- 固定客户端：`C:/Users/tk/Desktop/moxiang-study/client/Resource/Client/{HairList_M,HairList_W,FaceList_M,FaceList_W,ModList_M,ModList_W}.bin`、`.../client/Resource/ItemList.bin`、`.../extracted/Character/{man,woman}.chx`、`.../extracted/Character/w_*.mod`（女性部件与贴图）。
- 研究区 `.scratch/decode_known.py`（simple/AES 解码算法；本项目只对这四个小列表与 ItemList/ModList 复用，CRC 必须通过）。

## 允许修改

- 新增 `Tools/creation_part_lists.py`（解码固定客户端表、写/校验 `Assets/UI/character_creation_parts.json`、校验部件 .mod 存在、打印输入 SHA-256）。
- `Tools/export_creation_parts.py`（读 manifest、male/female 两库、`--library`、`--only`、`--check`、女性 base `--rig`/脸 `--bones`、clips 校验）。
- `Tools/build_creation_parts.py`（读 manifest、`--library`、`--only`、每库目标路径与动画读回；默认仍 male）。
- `Tools/lxj_sources.py`（仅给 mod/texture 增加研究区 `extracted/Character` 回退；项目自身来源仍优先）。
- `Tools/export_mod_anim_gltf.py`（仅修 `--rig` 对 3 元组 `bone_records` 的 unpack bug，保留第 3 字段）。
- `Tools/build_character.py`（仅 `TWO_SIDED_PARTS` 加 `w_hair`、`WEARABLE_PARTS` 加 `w23250,w27250`；另加 `ensure_material` 的 `does_asset_exist` 守卫：首次导入新材料时 `load_asset` 会记 "LoadAsset failed ... Asset Registry" 并让 commandlet exit 1，重跑才干净；不改材质规则）。
- 新增薄包装/命令脚本：`Tools/import_creation_female.py`、`Tools/import_creation_male_hair.py`、`Tools/import_creation_libraries.sh`（commandlet 路径；uepy 无 argv）。
- `Assets/UI/character_creation_parts.json`、`Assets/Moxiang/ue_import/batch/creation/*.gltf`（文本，入库；.bin 不入库）。
- `Content/Moxiang/Skeletal/CreationPartsW/**`、`Content/Moxiang/Skeletal/CreationParts/m_hair_11|m_hair_12|m_hair_13/**`（不入库；旧 `m_hair06..08` 保留不删）。
- 本卡、`Docs/CREATION-PLAN.md`（CREATE-004 状态）、`Docs/CHARACTER-ASSETS.md`（第 11 节女性部件表）、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Saved/scratch/` 验证脚本/日志。

## 禁止

- 不改 `Source/LingXuJie/**`（运行时性别切换/站姿/缩放联动留给 LXJ-491）；不改 `L_CharMake`/`L_ReplicaMap17` 或相机；不改玩家角色资产、地图、UI 字体、创建流程、旧 `Creation` 库；不删 `m_hair06..08`。
- 不批量在 GUI 编辑器里导入/保存 >12 资产：女性库 17 glTF 必须走官方 `UnrealEditor-Cmd.exe ... -run=pythonscript`（先确认编辑器已关闭）；先按规则做 ≤12 的 pilot 或直接 commandlet，报告里写清。
- 不靠猜文件名：表必须从固定客户端列表读回；CRC 不过就停；不得把 `_lod2` 后缀当模型名；不修改/重命名研究区文件。
- 不关/重启编辑器去“清日志”；不跑 `RunGame.ps1`；不靠改白名单/阈值/删测试掩盖错误。

## 执行步骤

1. `py Tools/creation_part_lists.py --write`：解 `HairList/FaceList`（simple）、`ItemList/ModList`（AES-256-ECB，空 key，openssl）、`man.chx/woman.chx`；写出 `Assets/UI/character_creation_parts.json`（两库 base/hair/face/rig/dest + 输入文件 SHA-256），并校验 34 个 .mod 全存在；`--check` 期望一致。
2. 修 `export_mod_anim_gltf.py --rig`（3 元组保形重映射）；`Tools/lxj_sources.py` 加研究区 `extracted/Character` 的 mod/texture 回退；验证 `w_body01` 用 `--rig w_hair01` 导出的 glTF 为 96 骨、权重重映射数 >0、fallback 记录为 0（允许少量 head fallback 但必须打印）。
3. `export_creation_parts.py` 改为读 manifest：女性导出 `creation_base_w`（7 clip，`--rig w_hair01`）+ 8 女性发型 + 8 女性脸型（`--bones w_hair01`），男性只导 `m_hair_11/12/13`（单 clip）；`--check` 验证 34 个 glTF 与 base 7 clip。
4. 关闭编辑器，跑 `bash Tools/import_creation_libraries.sh`（两次官方 pythonscript：女性库 17 部分 + 男性 m_hair_11/12/13；日志落 `Saved/Logs/`）；重开编辑器。
5. 读回：`bash Tools/uepy.sh Saved/scratch/check_creation_parts_libraries.py`（不依赖运行时）→ 女性 17 个 SkeletalMesh、7 个 base clip + 8/8 单 clip、材质槽已赋值（非 importer 默认/WorldGrid）、男性 3 个新发型；期望 `CREATION_PARTS_LIBRARIES: PASS`。
6. 门禁与收尾：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/harvest_skill.py --check`；卡改 done、提交、handoff。

## 验收命令与期望

```bash
py Tools/creation_part_lists.py --check
# 期望：CREATION_PART_LISTS: PASS（male/female hair/face/base 与固定客户端一致，34 个 .mod 存在）

py Tools/export_creation_parts.py --library female
py Tools/export_creation_parts.py --library male --only m_hair_11,m_hair_12,m_hair_13
py Tools/export_creation_parts.py --library all --check
# 期望：各部件 ok ... clips=...；--check 末行：34 part glTF(s) present（female base clips=7）

# 先关编辑器（commandlet 规则）：
py Tools/editor_restart.py --action close --reason "commandlet: import female creation parts library and male hair_11..13"
bash Tools/import_creation_libraries.sh
# 期望日志/末行：FEMALE_LIBRARY_IMPORT: PASS（17 of 17 part(s) imported ... 7 animation(s) ...）
#               MALE_HAIR_IMPORT: PASS（3 of 3 part(s) imported ...）

# 重开编辑器并恢复布局/关卡后：
bash Tools/uepy.sh Saved/scratch/check_creation_parts_libraries.py
# 期望：CREATION_PARTS_LIBRARIES: PASS ... female parts=17 base_anims=7 hair=8 face=8 male_hair=3 slots_ok=...

bash Tools/log_scan.sh
# 期望：RESULT: 0

bash Tools/audit_tooling.sh
# 期望：RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：固定客户端列表与物品表读回（含 CRC/哈希）、两库部件表 manifest、女性 17 部件 glTF（96 骨 rig 重映射/7 clip）、男性 m_hair_11/12/13 glTF、官方 commandlet 导入与资产读回（网格/动画/槽材质）、导出 `--check`、日志/工具/数据门禁。
- 盲区（未验证不得声称）：**运行时性别切换/显示尚未接（LXJ-491）**；女性部件在 PIE 中的外观/站姿/缩放/贴图观感未验；`w_face07/08` 与女性贴图在固定客户端里是否角色正确未做同机位对照；女性 base 的 `--rig` 重映射是否与客户端逐顶点一致未验证；女性头发双面/衣摆外推规则仅按现有材质规则加前缀，未做 PIE 目检；未做 Shipping cook。

## 止损

同一问题两轮没有新证据就停，写卡点报告（官方路径、命令、证据、怀疑原因 A/B/C）；不得用改阈值/删测试/白名单或猜列表掩盖。`--rig` 若证明有更多 bug 先记录，不在本轮扩成导出器重写。commandlet 失败保留日志与失败资产清单，不删资产强行通过。

## 交接

- 完成后：结果写进 `Docs/NEXT-SESSION.md` 新节（`handoff.py` 的 `session.body_file`），再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作 `238ec7f`（handoff 指针 `588a033`）；验收：`CREATION_PART_LISTS PASS`、`export --check 34 part glTF(s) present`、`FEMALE_LIBRARY_IMPORT PASS / MALE_HAIR_IMPORT PASS`、`CREATION_PARTS_LIBRARIES PASS female_parts=17 base_anims=7 hair=8 face=8 male_hair=3 slots_ok=27`；门禁 `log_scan 0 / preflight ready / audit_tooling clean / audit_data matches`。
- 偏差与风险：首次 commandlet 对新材质先 `load_asset` 产生 `LoadAsset failed` 且引擎 exit 1（已加 `does_asset_exist` 守卫，重跑 exit 0）；男性发型 6–8 资产已修正但运行时数组仍指旧 `m_hair06..08`（LXJ-491）；女性运行时显示未接。
- 完整证据：`Docs/NEXT-SESSION.md` 第 531 节 / `Saved/scratch/`。
