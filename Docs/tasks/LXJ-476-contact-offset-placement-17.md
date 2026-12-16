# 任务卡：LXJ-476（map_rebuild · 摆件接地恢复旧已验收规则：HFL − CONTACT_OFFSET − 竹/草下沉）

> owner：`owner 2026-12-16 说“有处竹子的地方还是没有对，我记得以前你有总结过经验你看能否找到线索跟原因，但复刻不应该出现这么明显的问题，这还是20年前的游戏了”`；执行级别：`L2 核心`。
> 状态：`done`（2026-12-16 完成）
> scope：`map_rebuild`；研究区基线：`607c9f4`；工程基线：`bd0b189`（LXJ-475 交接指针）。
> 线索/原因：旧已验收管线（`Tools/place_objects.py`）在 HFL 之外还要减 **CONTACT_OFFSET_CM**（竹 15/35/50/20、
> 灌木 85、树 70/80）和 **竹 −15 / 草 −20**；新管线 LXJ-470/474 全丢了，改成 flags 0x4→HFL / else 表格 y。
> 结果：模型最低点是**叶尖**，竹竿/树干在 15–85 cm 之上 → 全部竹竿悬空；line 23/125 两丛 flags=0 竹被表格 y 埋到地下
> 3.1 m / 25.9 m（LXJ-474 还特意“按客户端”保留了沉没）→ 这就是 owner 现在看到的“竹子还是不对”。
> 结果最多 5 行 + 指向 NEXT-SESSION 节号；完整证据写 `Docs/MAP-OBJECTS-17.md` / `Docs/NEXT-SESSION.md`。

## 唯一目标

恢复 **旧已验收** 的 121 个摆件 z 规则（owner 2005 年原作/旧验收一致的观感，旧文档与人工确认均在此）：

```python
z = surface_height(x, client_z)            # HFL 双线性；全部 121 行都套，不看 flags
ground = z
if "grass" in stem or "baboo" in stem:
    ground -= 20.0 if "grass" in stem else 15.0   # 草遮卡片底边 / 竹遮平底盖
z = ground - CONTACT_OFFSET_CM[stem]       # 竹 15/35/50/20、灌木 85、树 70/80；草 0
```

- 旧证据（研究区/工程只读）：`Tools/place_objects.py` `CONTACT_OFFSET_CM`（竹 `baboo_01/02/03/04 = 15/35/50/20`，
  `basic_bush_01/02 = 85`，`basic_tree_01/04 = 70/80`）、`surface_height()`、`:1015` 竹/草下沉、`:1021` 减 contact offset；
  `Docs/NEXT-SESSION.md` 第 195 节（人确认“竹竿根部全部插入地面/树灌木没有埋太深”）、第 265 节（竹平底盖要再沉 15 cm）、
  第 270 节（地面参考=HFL，最终规则）；旧代码在 270 之后仍保留 contact offset（`616dfa8` 14:44 是最后一次改 `place_objects.py`）。
- 旧常量口径说明：不要拿当前 glTF 的“所有 bark 分块最低点”重算（baboo_02 11.8、basic_tree_01 36.6 等），那不是旧验收用的
  “trunk chunk”口径；旧验收人工确认的是上表常量，按它恢复。当前几何与旧已验收导出逐项相等（LXJ-474 已证），所以常量仍有效。
- 现状数据（LXJ-475 后）：`MX_OBJ_baboo_03_010`（line 23）竿底 `z+50 = 3866` vs HFL 4126 → **−259 cm**；
  `MX_OBJ_baboo_02_112`（line 125）`z+35 = 1184` vs HFL 3738 → **−2554 cm**；
  默认机位那丛 `MX_OBJ_baboo_02_013`（9849.7,-5549.1）竿底 `z+35 = 3781` vs HFL 3746 → **+35 cm 悬空**；
  其余 HFL 竹竿同样 +offset 悬空（baboo_03 最明显 +50），灌木 +85、树 +70/+80。
- 实现：`replica_map_objects.parse_placements`：
  - `contact_offset = CONTACT_OFFSET_CM.get(stem, 0.0)`；`category_sink = 20 if grass else 15 if baboo else 0`；
  - `z = hfl - contact_offset - category_sink` **对所有 121 行**（不再用 `apply_hfield`/表格 y 决定 z）；
  - 仍记录 `flags/apply_hfield/table_y/hfl_cm` 为研究字段；新增 `contact_offset_cm/category_sink_cm/z_rule`；
    可加 `client_rule_z_cm` 与 `z_delta_vs_client_cm` 记录与“客户端 flags 规则”的差异（9 行，line 23/125 等）；
  - `coordinate_contract` 改为旧验收规则 + 说明“有意覆盖 flags 的 z（flags 仅研究/投影）”；
  - `mode_verify_inputs` 打印 `Z_RULE: HFL - CONTACT_OFFSET - SINK`、`CONTACT_OFFSET_CM: ...`、`FLAGS_OVERRIDDEN_ROWS: 9`；
  - `sink counts` 记 `Z_SINK_BAMBOO: 68 / Z_SINK_GRASS: 27`（按模型名统计，实际以计划为准）。
- 不改：`cast_shadow`（LXJ-475 保持：116 关 / 5 开 + 4 scatter 关）、几何、贴图、材质、灯光、FX、scatter、106 mesh。
- 验收：plan SHA 新值；`OBJECTS_BUILD/VERIFY` PASS；121 actor 位置读回一致；关卡 286；`LEVEL_MANIFEST_SHA256` 新值；
  lighting/fx/scatter verify PASS；line 23/125 两丛竹在截图里回到地表；默认机位那丛竹竿底进土（不再悬空）；
  截图（默认/门楼/街道/空中 + 竹子两处）；最后默认机位。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 517 节；`Docs/MAP-OBJECTS-17.md` §3/§8。
- `Tools/replica_map_objects.py`（`parse_placements`、`build_plan`、`mode_verify_inputs`、`verify_placements`）。
- 旧口径：`Tools/place_objects.py` `:80-101`（CONTACT_OFFSET_CM）、`:1000-1021`；`Docs/NEXT-SESSION.md` 第 265/270 节、
  `Docs/sessions/NEXT-SESSION-167-216.md` 第 195 节。

## 允许修改

- `Tools/replica_map_objects.py`（仅 z 规则/记录/日志）。
- `Docs/MAP-OBJECTS-17.md`、`Docs/SKILL-MAP-RECON.md`、`Docs/DATA-MAP.md`、`Docs/NEXT-SESSION.md`、
  `Docs/workflow/current.json`、`Docs/workflow/lessons.json` + `Docs/WORKFLOW-CORE.md`、`Docs/tasks/LXJ-476-contact-offset-placement-17.md`。
- 本地不入 git：`Saved/ReplicaMapObjects/17/**`、`Saved/Screenshots/**`、`/Game/Maps/L_ReplicaMap17.umap`（只重摆 121 个 actor 的 z）。

## 禁止

- 不改 flags 的 cast_shadow、不改 scatter（4 个 actor 仍 cast_shadow=false）、不改几何/材质/贴图/灯光/FX/106 mesh。
- 不重导 glTF、不新建资产、不关/重启编辑器、不重建关卡、不跑 `RunGame.ps1`。
- 不“按客户端”把 line 23/125 留在 3.1 m / 25.9 m 地下；不重算/替换旧 CONTACT_OFFSET 常量（用旧验收值）。
- 不做 collision/PlayerStart/PIE；不处理 2 个 smoke CRH 的投影。

## 执行步骤

1. `py Tools/preflight.py`；写卡 + `current.json` `in_progress`。
2. 改 `replica_map_objects.py`：加旧常量与规则；`parse_placements` 计算 `z`；plan/日志；`coordinate_contract`。
3. `--verify-inputs`（检查新日志与计数）、`--convert`、`--verify`。
4. 编辑器 `{"mode":"build"}` 两次（第一次 RERUN_CHANGED 1，第二次 0）→ `{"mode":"verify"}` 两次；
   期望 `OBJECTS_VERIFY: PASS`、`RERUN_CHANGED: 0`、`LEVEL_TOTAL_ACTORS: 286`。
5. 回归：level/lighting/fx/scatter verify；`audit_data.py`、`preflight.py`、`log_scan.sh`、`audit_tooling.sh`、`harvest_skill.py --check`。
6. 截图：默认广场/门楼/街道/空中重拍（`*_before_contact.png` 保留旧版）；line 23、line 125 两处竹（新机位）；
   竹子底部近景（`bamboo_base_before.png` vs 改后）；确认竹竿根部进土、无悬空；结束默认机位。
7. 文档/retro/交接：更新 MAP-OBJECTS §3（旧规则+覆盖 flags 的说明）/§8/§9/§10、SKILL、DATA-MAP；
   L044 改为旧验收 z 规则（flags 0x4 只作研究）；新增 L046（CONTACT_OFFSET 经验，documented）；手交节 518。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_objects.py --verify-inputs
# ... PLACED: 121 / MODELS: 10 / MATERIALS: 21 / APPLY_HFIELD_ROWS: 112 / TABLE_Y_ROWS: 9 / SHADOW_OFF_ROWS: 116 / SHADOW_ON_ROWS: 5
# Z_RULE: HFL - CONTACT_OFFSET - SINK / FLAGS_OVERRIDDEN_ROWS: 9 / INPUTS: PASS
py Tools\replica_map_objects.py --convert
# CONVERT: PASS（新 PLAN_SHA256 记录到文档）
py Tools\replica_map_objects.py --verify
# RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py   # mode build
# OBJECTS_SPAWNED: 121 / PROP_ACTORS: 121 / OBJECT_MISMATCH: 0 / SHADOW_MISMATCH: 0 / LEVEL_TOTAL_ACTORS: 286 / OBJECTS_BUILD: PASS
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_objects.py   # mode verify
# OBJECTS_VERIFY: PASS / RERUN_CHANGED: 0
'{"mode":"level"}' | Set-Content Saved\ReplicaMapImport\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools\replica_map_verify.py
# LEVEL_ACTORS: 106 / LEVEL_PROPS: 121 / LEVEL_FX: 32 / LEVEL_SCATTER: 4 / LEVEL_SCAFFOLD_ACTORS: 23 / LEVEL_MANIFEST_SHA256: <新值> / LEVEL_REOPEN: PASS
py Tools\audit_data.py      # skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools/harvest_skill.py --check   # class register is up to date
```

## 覆盖范围与盲区

- 覆盖：旧 `CONTACT_OFFSET_CM` 常量与旧 placement 代码引用；121 行新 z 的 data 计划；line 23/125 两丛竹、
  默认机位竹、灌木/树/草的接地；UE build/verify 位置读回；关卡/灯光/FX/散射回归；截图。
- 盲区：这是**有意覆盖客户端 flags 的 z**（9 行，其中 line 23/125 竹在客户端按 flags=0 会埋地）：选择旧已验收观感而非
  逐字节复刻客户端 flags；若以后要严格按客户端，可把 `apply_hfield` 规则切回（本卡保留研究字段）。旧 CONTACT_OFFSET 是
  硬编码老常量（非按当前 glTF 重算）；未与原客户端逐帧对比；self-illum/pick/zorder、2 个 smoke、collision/PIE 仍未做。

## 止损

同一问题两轮没有新证据就停，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删检查或非官方绕路掩盖。

## 交接

- 完成后：写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、
  `py Tools/harvest_skill.py --check`（`class register is up to date`）。

## 结果（≤5 行）

- 根因/旧经验：旧验收 z = HFL − `CONTACT_OFFSET_CM`（竹 15/35/50/20、灌木 85、树 70/80）−（竹 15/草 20）；
  LXJ-470/474 丢了两项 offset/sink，并把 flags=0 的 line 23/125 竹按表格 y 埋到 3.1 m / 25.9 m 地下。
  现按旧规则对 **全部 121 行**算 z（有意覆盖 flags 的 9 行）；`Z_RULE / FLAGS_Z_OVERRIDDEN_ROWS: 9 /
  CONTACT_OFFSET_ROWS: 94 / BAMBOO_SINK_ROWS: 68 / GRASS_SINK_ROWS: 27 / TRUNK_CONTACT_CHECK: PASS`。
- 验证：objects `OBJECTS_BUILD / VERIFY: PASS`、`RERUN_CHANGED: 0`、plan SHA `2d69e272272fb3193094683a2cc70a7d9a5284f0d879b6c08380e0a28da5e0b1`、
  ledger `dc9af97a…`；关卡 `LEVEL_PROPS: 121 / LEVEL_MANIFEST_SHA256: da50a3db… / LEVEL_REOPEN: PASS`；lighting/fx/scatter PASS；
  门禁 audit_data/harvest/retro/log_scan/audit_tooling/preflight 全绿。
- 现场：line 125 竹重新出现在地表（`bamboo_line125_after.png`；之前 `bamboo_buried_before.png` 同机位只有红树）；
  默认机位那丛竹竿底从 +35 cm 悬空改为进土（再 −15）；竹 68 丛全部 −15、草 27 丛 −20；相机已还原。
- 盲区：有意覆盖客户端 flags 的 z（line 23/125 等 9 行；plan 保留 client_rule_z_cm 可切回）；CONTACT_OFFSET 为旧人工验收常量
  （非按当前 glTF 重算）；self-illum/pick/zorder、2 个 smoke、collision/PIE 未做。证据见 NEXT-SESSION 第 518 节。
