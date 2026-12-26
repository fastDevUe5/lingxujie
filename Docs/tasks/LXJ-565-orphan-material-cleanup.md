# 任务卡：LXJ-565（character · 清掉 3 个无引用实验材质 → 6 条 Shipping cook warning 归零）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`5009a6e`（LXJ-564 完成，NEXT-SESSION §606）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

在编辑器内用官方 `UEditorAssetSubsystem::DeleteAsset` 删掉 3 个 2026-11-30 遗留实验材质
`/Game/Moxiang/Skeletal/Characters/m_character_stand/Materials/{M_Char_m_moomyung_dds,M_LowSet_Armor_rot90,M_LowSet_Armor_uvswap}`
（LXJ-491 已核实 `get_referencers` 为空，来源 `Saved/scratch/{moomyung_dds,rot90_test,uvswap_test}.py`），删掉
`Assets/Map/log_allowlist.json` 中对应 3 条；重打 Shipping 后 cook 不再有这 3 个 `Failed to compile Material`
warning（`Success - 0 error(s), 6 warning(s)` → `Success - 0 error(s), 0 warning(s)`），其它资产/关卡/相机不变。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §606 与 §491 记录（`Select-String 'M_Char_m_moomyung_dds'`）。
- `Assets/Map/log_allowlist.json` 这 3 条（`Failed to compile Material`，recorded 2026-12-16 LXJ-491）。
- 来源：`Saved/scratch/moomyung_dds.py`、`rot90_test.py`、`uvswap_test.py`；`Saved/Logs/package_cook.log` 254–268、537–552 行。
- 引擎：`Engine/Source/Editor/UnrealEd/Private/Subsystems/EditorAssetSubsystem.cpp:795-814`
  （`DeleteAsset` → `ObjectTools::ForceDeleteObjects`）；`EditorScriptingUtilities/.../EditorAssetLibrary.cpp:339`。
- `Saved/scratch/lxj565_probe.py` / `lxj565_probe_out.txt`（本轮只读基线）。

## 允许修改

- 经官方 API 删除上列 3 个 `.uasset`（只这 3 个；备份放 `Saved/scratch/lxj565_backup/`）。
- `Assets/Map/log_allowlist.json`：只删这 3 条 pattern。
- `Saved/scratch/lxj565_*`（probe / backup / handoff spec）。
- 文档：`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、`Docs/CREATION-PLAN.md`（追加一行结论）；
  需要时用 `py Tools/retro.py add/report` 加 lesson。
- 打包会重写 `Saved/Package/Shipping/`、`Saved/Logs/package_*.log`（工具产物，不入库）。

## 禁止

- 不改 C++/关卡/配置/其它资产/贴图/allowlist 其它条目/阈值/`log_scan` 规则；不动 `T_m_moomyung`；
  不删整目录、不改名、不建替代材质；不写研究区；不跑 `RunGame.ps1`；不改 `Assets/UI/*`。
- 不擅自关编辑器：仅允许打包链 `py Tools/editor_restart.py --action close --reason "LXJ-565 packaging: ..."`
  → `Package.ps1 -Config Shipping` → `EditorGuard.ps1 -Action restart` → `SetupLayout.ps1` → 恢复 L_CharSelect 视角。
  reason 不得含 compile 字样。

## 执行步骤

1. `py Tools/preflight.py` → `PREFLIGHT: ready`；`Tools/Status.ps1` 记基线（editor pid 11988，L_CharSelect 62 actors，
   camera 2624,-1853,156，windows none）。—— 已做。
2. `bash Tools/uepy.sh Saved/scratch/lxj565_probe.py`：3 个 Material 存在、`
   get_referencers(pkg, AssetRegistryDependencyOptions(True,True))` 全 0；依赖只有 `T_m_moomyung`（2 个）或 0；
   全 `/Game` 21865 资产没有别的同名路径。—— 已得 `PROBE … refs=0`。
3. 备份 3 个 `.uasset` 到 `Saved/scratch/lxj565_backup/`；uepy 里逐条 `unreal.EditorAssetLibrary.delete_asset(path)`
   （失败若因已加载对象 → `unreal.SystemLibrary.collect_garbage()` 后再删一次，LXJ-467 见过）；打印每条
   `deleted=<bool> exists_after=<bool>`，并确认 `T_m_moomyung` 仍存在。
4. `edit` 删掉 `Assets/Map/log_allowlist.json` 这 3 条；JSON 仍可解析；`bash Tools/log_scan.sh` → `RESULT: 0`。
5. 打包验证：`editor_restart.py --action close` → `Package.ps1 -Config Shipping`（exit 0）→ 检查
   `Saved/Logs/package_cook.log` 无 `Failed to compile Material` 且 summary 为 `Success - 0 error(s), 0 warning(s)`
   → `EditorGuard.ps1 -Action restart` → 等 MCP → `SetupLayout.ps1` → `uepy.sh Saved/scratch/lxj540_restore_view.py`
   → `select_scene_check.py` PASS / actors=62 → `log_scan.sh` 0 → `preflight.py` ready。
6. 写文档（CREATION-PLAN 一行 + NEXT-SESSION 新节 + 本卡结果）→ 门禁（audit_tooling clean、audit_data matches
   FIXED_PAYLOAD_17、harvest_skill --check up to date、retro check OK）→ `git commit` → `handoff.py`。

## 验收命令与期望

```bash
for n in M_Char_m_moomyung_dds M_LowSet_Armor_rot90 M_LowSet_Armor_uvswap; do
  test ! -e "Content/Moxiang/Skeletal/Characters/m_character_stand/Materials/$n.uasset" && echo "GONE $n"; done
# 期望 3 行 GONE M_Char_m_moomyung_dds / GONE M_LowSet_Armor_rot90 / GONE M_LowSet_Armor_uvswap
grep -c 'M_Char_m_moomyung_dds.uasset: Failed to compile Material' Assets/Map/log_allowlist.json
# 期望 0（grep 无匹配 exit 1 属正常）；M_LowSet_Armor_rot90/uvswap 同理
iconv -f UTF-16 -t UTF-8 Saved/Logs/package_cook.log | grep -c 'Failed to compile Material'
# 期望 0（package_cook.log 是 UTF-16LE BOM；直接 grep -a 会假阴性）
iconv -f UTF-16 -t UTF-8 Saved/Logs/package_cook.log | grep 'Success - 0 error(s), 0 warning(s)'
# 期望 1 行：LogInit: Display: Success - 0 error(s), 0 warning(s)
test -e Content/Moxiang/Skeletal/Characters/m_character_stand/Textures/T_m_moomyung.uasset && echo TEXTURE_KEPT
# 期望 1 行 TEXTURE_KEPT
bash Tools/log_scan.sh
# 期望 RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望 PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：3 个实验材质 AssetRegistry hard+soft 引用为 0；删除后磁盘文件不在、贴图保留；allowlist 这 3 条移除；
  Shipping cook 日志中 `Failed to compile Material` 计数为 0 且 summary 0 warning；重启后场景仍 L_CharSelect 62 actors、
  camera 2624,-1853,156、select_scene_check PASS；门禁。
- 盲区：`get_referencers` 只覆盖 AssetRegistry 能解析的引用（同名 load 字符串已 grep 源码/配置为空，但非注册表式的
  运行时动态加载不可完全证明）；只验证 Shipping SM6 cook，不验证其它平台/配置；打包客户端 UI 链路不在本卡范围
  （LXJ-564 已验，未重跑）；cook 之外的其它编辑器日志未逐一比对。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。
若删除后 cook 仍有 warning 或出现新 warning → 先读日志定位，不继续删别的资产；必要时用备份还原这 3 个文件并回滚。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/lxj565/handoff_spec.json`（spec 必须带 `session`）。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、
  `bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、
  `py Tools/harvest_skill.py --check`（`up to date`）、`py Tools/retro.py check`（`RESULT: OK`）。

## 结果（≤5 行）

- 完成：用官方 `unreal.EditorAssetLibrary.delete_asset` 删掉 3 个无引用实验材质（`Saved/scratch/lxj565_delete.py`：3 次 first=True / exists_after=False，`TEX_KEPT True`），`/Game` 资产 21865→21862；`Assets/Map/log_allowlist.json` 删对应 3 条（-18 行，JSON 合法）。
- 验收：Shipping `Package.ps1 -Config Shipping` exit 0；`Saved/Logs/package_cook.log` `Success - 0 error(s), 0 warning(s)`（原 6 warnings、0 errors），`Failed to compile Material` 0（原 3 个材质 × 2 行）；重启后 editor pid 12372，L_CharSelect 62 actors camera 2624,-1853,156，`select_scene_check` PASS，`log_scan` 0，`preflight` ready。
- 证据：`Saved/scratch/lxj565_probe_out.txt`（refs=0）、`lxj565_delete_out.txt`、`lxj565_postcheck_out.txt`（重启后 exists=False、TEX True、资产数 21862）、`Saved/Logs/package_cook.log`。
- 偏差与风险：无（未改 C++/关卡/配置/其它资产；唯一入库改动是 allowlist 3 条）。盲区：AssetRegistry 引用为 0 只覆盖可解析引用；未验证其它平台/配置，未重跑打包客户端 UI 链路。
- 完整证据：`Docs/NEXT-SESSION.md` §607。
