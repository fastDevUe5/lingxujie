# 任务卡：LXJ-696（原版角色 clean 样张导入）

> owner：lead；执行级别：L2 核心。
> 状态：`done`（与 `current.json.status` 一致；指针提交由 `Tools/handoff.py` 写入）。
> scope：`original_asset_vertical_slice_import`；基线提交：`787e21d8`。
> 本卡是合同：只做第一条原版角色样张链路，不扩成全地图、不改运行时代码。

## 唯一目标

用原版 `boss01.chx` 的清洁闭包（`boss_01.mod` + `boss01_stand.anm` + `boss_mob01.dds`）走“确定性转换 → UE 官方 Interchange 导入 → 专用本地样张关卡”的完整样张，得到可读回的 SkeletalMesh（66 骨）、AnimSequence（`boss01_stand`）、Texture2D/材质，并在关卡中显示该原版角色、能播放一条原版动画；不得用占位几何冒充原版。

**范围校正**：owner 同意的初稿把 `m_donew.chx` 称作角色，但实测 `m_donew.mod` 只有 2 根骨骼、7 个效果网格块，`m_donew.anm` 是 `bil-eff-ball*/eff-lane*/eff-elec*` 特效动画，不是人形。LXJ-695 报告只证明它和 `boss01.chx` 是引用闭包完整，并没有说它是角色。故本卡改用同为 clean 闭包、确为 66 骨骨骼角色的 `boss01.chx`；`m_donew` 保留为后续特效样张，不混入角色验收。

## 先读

- `Docs/workflow/current.json`
- `Docs/reports/LXJ-695-original-asset-consumer-semantics.md`
- `Docs/recon/a02.json`（BLK-002 零权重）、`a04.json`、`a05.json`（ANM 轨道与 0xFFFFFFFF）、`a08.json`（同 stem DDS 优先）
- `Tools/export_mod_anim_gltf.py`（已验证的 .mod/.anm → glTF 转换器）
- `Docs/MOD-TO-UE-PIPELINE.md`（官方 Interchange/AssetImportTask 路径）

## 允许修改

- 新增 `Tools/lxj696_convert.py`、`Tools/lxj696_import.py`、`Tools/lxj696_verify.py`（可复用旧转换器/官方 API，不重写格式知识）
- 新增 `Assets/Moxiang/ue_import/LXJ696/` 的转换中间件（文本/日志；大二进制按 `.gitignore` 不入库）
- 新增 `Content/OriginalClient/Boss01/`、专用样张关卡 `Content/Maps/L_OriginalClientBoss01.umap`（资产本体不入库，可由工具重建）
- 新增 `Saved/LXJ696/` 源哈希、转换/导入/读回/截图证据
- 新增 `Docs/reports/LXJ-696-original-client-boss01-sample.md`、更新本卡、由 `Tools/handoff.py` 更新 `Docs/workflow/current.json` 与 `Docs/NEXT-SESSION.md`

## 禁止

- 不联网、不运行官方服、不运行原客户端、不绕反作弊；运行原客户端做对照必须先单独申请。
- 不修改 `Tools/build_level.py`、现有 `L_NewClient_*` 方块场景、C++ 玩法与既有资产；占位只可留作自动化测试夹具，不入本样张画面。
- 不自产角色/动画/贴图替代原版，不悄悄重置零权重或补齐未解析轨道；未解析的字段/轨道如实登记。
- 不同时改多处；同一问题两轮无新证据即停并写卡点报告；不批量保存（本次 ≤12 资产，GUI/commandlet 都可，但优先 commandlet）。

## 执行步骤

1. 解析 `boss01.chx` 声明（1 模型、20 动作），冻结 `boss_01.mod`、`boss01_stand.anm`、`boss_mob01.dds` 的 SHA-256 和各自长度；确认 DDS 有同 stem 对应。
2. 用 `export_mod_anim_gltf.py` 的已验证解析产出 `boss01_stand.gltf/.bin`；核对 66 骨、16 mesh、材质槽数、动画通道/轨道、时长与顶点/权重统计，并记录 BLK-002 零权重等真实边界。
3. 用 `AssetImportTask`（不钉 factory，走 Interchange）导入 `/Game/OriginalClient/Boss01`；创建并绑定 `boss_mob01` 材质/Texture2D，读回资产类与骨骼/动画信息。
4. 创建/复用专用 `L_OriginalClientBoss01`，放置 1 个 SkeletalMeshActor 播放 `boss01_stand`；不触碰占位关卡。用官方命令/编辑器截图或渲染路径留下证据。
5. 跑读回验收、截图检查、`log_scan`、`preflight`；写报告与交接并提交；不继续扩到全地图或全角色。

## 验收命令与期望

```bash
py Tools/lxj696_convert.py
# LXJ696_CONVERT: PASS bones=66 mesh_blocks=16 primitives=41 verts=4205 tris=1710 materials=41 animation=boss01_stand channels=52 targets=45 duration=2.000s deterministic=True png=512x512
```

```bash
"/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" \
  "C:/Users/tk/Desktop/lingxujie/LingXuJie.uproject" \
  -run=pythonscript -script="C:/Users/tk/Desktop/lingxujie/Tools/lxj696_import.py" \
  -unattended -nop4 -nosplash -nullrhi -NoSound -stdout -FullStdOutLogOutput \
  > Saved/LXJ696/import-commandlet.log 2>&1
# LXJ696_IMPORT: PASS skel=Boss01_Skeleton bones=66 anim=Boss01_Anim material=M_Boss01 level=/Game/Maps/L_OriginalClientBoss01
```

```bash
"/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" \
  "C:/Users/tk/Desktop/lingxujie/LingXuJie.uproject" \
  -run=pythonscript -script="C:/Users/tk/Desktop/lingxujie/Tools/lxj696_verify.py" \
  -unattended -nop4 -nosplash -nullrhi -NoSound -stdout -FullStdOutLogOutput \
  > Saved/LXJ696/verify-commandlet.log 2>&1
# LXJ696_VERIFY: PASS bones=66 slots=41 anims=1 textures=1 materials=1 actor=OriginBoss01
bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
py Tools/preflight.py
# PREFLIGHT: ready
bash Tools/audit_tooling.sh
# RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：单角色闭包的源哈希/格式转换/UE 官方导入/本地关卡显示与一条动画；读回可证明资产类、骨骼数、动画和材质存在。
- 盲区：尚未做原版客户端同屏对照（不运行客户端），不能证明像素/镜头/动作手感完全一致；不验证运行时 A09/A11 等未证实规则；装帧/材质真实参数未全解析。版权按 D32/D33 披露，本样张仅隔离原型区，不承诺可发行。

## 止损

同一问题两轮无新证据即停，保留真实 FAIL 与卡点报告；不得改阈值/删检查/改源数据或绕开官方导入掩盖。需要运行原客户端或进入 B 类观察时停下单独申请。

## 交接

- 完成后：写 `Docs/reports/LXJ-696-original-client-boss01-sample.md` 与 `Docs/NEXT-SESSION.md` 新节；`py Tools/handoff.py --spec Saved/scratch/handoff.json` 写指针提交；`status=done`、`next_task=null`、列 `next_candidates`。
- 收尾复核：`py Tools/preflight.py` → `PREFLIGHT: ready`；`bash Tools/log_scan.sh` → `RESULT: 0 problem(s)`；`bash Tools/audit_tooling.sh` → `RESULT: clean`；`git status --short` 为空。
- 只返回：提交、修改文件、PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 工作提交见 `Docs/NEXT-SESSION.md` 新节；验收：convert/import/verify 均 PASS（66 骨、41 槽、2.000s 动画、1 贴图），`log_scan` 0、`preflight` ready、`audit_tooling` clean。
- 偏差与风险：范围由无效的 m_donew 角色前提改为 clean 闭包 boss01；材质是单贴图样张（41 槽复用 M_Boss01），尚未还原 BLK-002 全参数；未运行原客户端，不能宣称画面/手感一致。
- 朝向修正：按 `build_character.py` 既有约定 roll 90/yaw 180，读回 `actor_location=(0,0,817.1829)`；编辑器已回 `L_Character` 默认视角。
- 完整证据：`Docs/NEXT-SESSION.md` 新节 / `Docs/reports/LXJ-696-original-client-boss01-sample.md`；截图 `Saved/LXJ696/boss01_sample.png`。
