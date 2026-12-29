# 任务卡：LXJ-668（gameplay_integration）

> 状态：`done`（`ready | in_progress | blocked | done` 必须是第一个反引号单词；`preflight` 会与 `current.json.status` 核对）。
> scope：`gameplay_integration`；基线提交：`b5e358c0`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。结果最多 5 行 + 指向 NEXT-SESSION 节号。

## 唯一目标

为 LXJ-666 留白的玩家命中/闪避/暴击输入（`Accuracy` / `Avoid` / `CriticalRate` / `CriticalDamageRate` / `CriticalDamagePlus`，参考 `[Server]Map/CharacterCalcManager.cpp:596-780` 的 `CalcCharAccuracy/CalcCharEvasion/CalcCharCriticalRate/CalcCharCriticalDamage`）做**数据源取证**：核对参考公式依赖（`GAMERESRCMNGR->GetBaseStatus(race, byClass).mDexterity.mPlus`、`CPlayer::GetDexterity()` 的 `m_charStats`、`m_HeroInfo.Dex`），并在 CN2025 固定源逐类检索这些数据是否存在（5031 个安装包散件、17752 个 PAK 记录、110 个 CMHFile 表、37 个客户端二进制）。产出 `Docs/reports/LXJ-668-player-stats-source.md`（证据表 + 可复制命令 + 精确期望）与给 owner 的决策选项。**不改源码、不改数据、不建表、不重建关卡。**

## 先读

- `Docs/workflow/current.json`；`Docs/NEXT-SESSION.md` 第 709 节
- `Docs/reports/LXJ-666-combat-formula.md`（第 34-46 行输入取值表、第 63-76 行盲区）
- 参考源码 UTF-8 副本：`Saved/scratch/lxj667_stats/CharacterCalcManager.cpp.utf8.txt:310-780`、`:1384-1400`；`Player.cpp.utf8.txt:3599-3696`、`:4234-4255`；`GameResourceManager.cpp.utf8.txt:6333-6510`
- 研究区：`C:\Users\tk\Desktop\moxiang-study\Docs\capability-report.md:405`、`:737-738`；`Reports/archive-files.jsonl`；`Reports/pak-entries.jsonl`；`Reports/format-records.jsonl`
- 工程：`Docs/AUTHORITATIVE-TABLES.md:197-207`；`Assets/Data/item_schema.json`、`Assets/Data/CharMake_SelectOption.csv`

## 允许修改

- `Docs/tasks/LXJ-668-player-stats-source.md`（本卡）
- `Docs/reports/LXJ-668-player-stats-source.md`（新建报告）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`

## 禁止

- 不改 `Source/`、`Content/`、`Config/`、`Tools/`、`Assets/Data/`（本块只取证，不写代码、不建表、不改数值）。
- 不接玩家 `Accuracy/Avoid/CriticalRate/CriticalDamage*`；不把旧版参考（luna-plus）的任何假定数值当 CN2025 数据写进文件；不猜 35 张 blocked 表的 AES 密钥。
- 不重建关卡、不重烤 Shipping、不关/重启编辑器；不扩大任务；同一问题两轮没有新证据就停。

## 执行步骤

1. `py Tools/preflight.py`（ready）→ 本卡 `in_progress` + `current.json.next_task` 指到 LXJ-668，提交建卡。
2. 逐行核对参考依赖链：`CharacterCalcManager.cpp:318/356/608/657/703` → `GetBaseStatus`（`GameResourceManager.cpp:6333-6510` 读 `./System/Resource/CharacterBaseStatus.bin`，按 race/class 填 `mVitality/mDexterity/...`）→ `CPlayer::GetDexterity()`（`Player.cpp:4234-4253`，`m_charStats.mDexterity.mPlus` 来自 `CalcCharStats` `CharacterCalcManager.cpp:1396` = `pHeroInfo.Dex`，由 `SetDexterity/AddDexterity` 写入，服务端角色数据）。
3. 在 CN2025 固定源检索：`archive-files.jsonl`（5031 行，Resource/*.bin 110 个）无 `CharacterBaseStatus`/`BaseStatus`；`pak-entries.jsonl`（17752 行，扩展名仅媒体类、无 `.bin`）无命中；110 个 CMHFile 表 75 解码 + 35 blocked（未知密钥，无该表）；37 个客户端 exe/dll 无 `CharacterBaseStatus`/`Dexterity`/`m_charStats` 字符串；`capability-report.md:405`「主客户端可执行体不在安装包内」、`:737-738`「唯一候选 MHClient-Connect.exe 受 Themida/WinLicense 保护」；`CharMake_SelectOption.csv` 8 个选项键无种族/职业（只有性别/发型/脸/衣/鞋/武器）。
4. 写报告（结论 + 实测证据表 + 可复制命令与期望 + 盲区 + owner 决策选项 A/B/C）。
5. 收尾：跑门禁，写报告，卡改 `done`，`Saved/AgentScratch/lxj668_handoff.json` → `py Tools/handoff.py --spec ...`。

## 验收命令与期望

```powershell
py Tools/preflight.py
# 期望：PREFLIGHT: ready

(Get-Content C:\Users\tk\Desktop\moxiang-study\Reports\archive-files.jsonl | Measure-Object -Line).Lines
# 期望：5031（安装包散件总数）

(Get-Content C:\Users\tk\Desktop\moxiang-study\Reports\pak-entries.jsonl | Measure-Object -Line).Lines
# 期望：17752（PAK 记录总数）

(Select-String -Path C:\Users\tk\Desktop\moxiang-study\Reports\*.json,C:\Users\tk\Desktop\moxiang-study\Reports\*.jsonl -Pattern 'CharacterBaseStatus' | Measure-Object).Count
# 期望：0（研究区清单/格式记录里没有该表）

Get-ChildItem C:\Users\tk\Desktop\moxiang-study\client -Recurse -File | Where-Object { $_.Extension -in '.exe','.dll','.asi','.des' } | ForEach-Object { $b = [System.Text.Encoding]::ASCII.GetString([System.IO.File]::ReadAllBytes($_.FullName)); if ($b -match 'CharacterBaseStatus') { $_.Name } }
# 期望：无输出（37 个客户端二进制的 ASCII 扫描无命中）

(Get-Content C:\Users\tk\Desktop\lingxujie\Assets\Data\CharMake_SelectOption.csv -Encoding UTF8 | ForEach-Object { ($_ -split ',')[0] }) -join ', '
# 期望：Name, CMID_SexType, CMID_ManHairType, CMID_WomanHairType, CMID_ManFaceType, CMID_WomanFaceType, CMID_ClothType, CMID_BootType, CMID_WeaponType
```

## 覆盖范围与盲区

- 覆盖：CN2025 安装包散件清单、PAK 记录清单、110 个 CMHFile 表库存（75/35）、37 个客户端二进制的 ASCII/UTF-16 字符串、研究区 capability-report 的主客户端结论、客户端角色创建选项表；参考公式依赖链的源码行号。
- 盲区：⚠️ 未反编译 Themidia 保护的 `MHClient-Connect.exe`（加壳 stub），未拿到缺失的主客户端可执行体；未查服务端数据（研究区没有）；`CharacterBaseStatus.bin` 的数值在 luna-plus 参考仓库里也不存在（参考源码只读该文件、不带数据）；CN2025 是否通过线上补丁下发该表未证；字符串扫描只证明明文命中、不能证明加壳/加密段内没有。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖。

## 交接

- 完成后：`Docs/reports/LXJ-668-player-stats-source.md` 写正文；`Saved/AgentScratch/lxj668_handoff.json` → `py Tools/handoff.py --spec Saved/AgentScratch/lxj668_handoff.json`（写 `Docs/NEXT-SESSION.md` 新节 + `current.json` + 指针提交）。
- 收尾：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`matches FIXED_PAYLOAD_17`）、`py Tools/harvest_skill.py --check`（`class register is up to date`）、`py Tools/retro.py check`（`RESULT: OK`）。

## 结果（≤5 行）

- 提交：work commit 见 `Docs/NEXT-SESSION.md` 第 710 节；验收：`py Tools/preflight.py` → `PREFLIGHT: ready`（收尾门禁全过，详见 710 节）。
- 结论：CN2025 固定源无玩家 `Accuracy/Avoid/CriticalRate/CriticalDamage*` 数据源（`CharacterBaseStatus.bin` 不在安装包、主客户端缺失/加壳、参考仓库不带数据）；本块不改代码，玩家侧 0 保留；owner 决策选项 A/B/C 见报告第 5 节。
- 实测计数：散件 5031、PAK 17752、Resource `.bin` 110、清单中 `CharacterBaseStatus` 命中 0、37 个客户端二进制 0 命中、CharMake 8 键无种族/职业。
- 完整证据：`Docs/NEXT-SESSION.md` 第 710 节 / `Docs/reports/LXJ-668-player-stats-source.md`
- 偏差：无（未改代码/数据/关卡；未重建、未重烤）。
