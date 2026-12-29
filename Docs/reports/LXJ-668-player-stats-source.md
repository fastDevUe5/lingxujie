# LXJ-668 报告：玩家命中/闪避/暴击输入的数据源取证

任务：`Docs/tasks/LXJ-668-player-stats-source.md`。本块只取证：**不改源码、不改数据、不建表、不重建关卡**。

## 结论（先给）

1. **CN2025 固定源里找不到**玩家 `Accuracy / Avoid / CriticalRate / CriticalDamageRate / CriticalDamagePlus` 的输入数据源：参考公式依赖的 `CharacterBaseStatus.bin`（种族/职业基础属性）不在安装包里（110 个 CMHFile 表、5031 个散件、17752 个 PAK 记录都没有它），`m_HeroInfo.Dex`（服务端角色数据）也不在客户端安装包里；主客户端可执行体缺失、唯一候选受 Themida/WinLicense 保护（研究区 `Docs/capability-report.md:405`、`:737-738`）。
2. 参考 `luna-plus` 仓库本身**只读 `CharacterBaseStatus.bin`、不带数据**（参考源码 `GameResourceManager.cpp:6333-6350` 是唯一读取处；仓库里按名/按内容都搜不到这个文件/表名）→ 也不能从参考仓库借数值。
3. 因此玩家侧继续按 **LXJ-666 的现状 = 0**（未接，卡内声明）；本块不改代码。三种走法见「给 owner 的决策选项」，需要 owner 选 A/B/C。

## 1. 问题回顾（LXJ-666 留下的空白）

`Docs/reports/LXJ-666-combat-formula.md:44-47` 的输入表写明玩家侧下列输入「参考初值 0（依赖 BASE_STATUS 与 Dexterity 公式，原型数据没有来源）| 未接（卡内声明）」：

| 输入 | 当前值 | 当前后果（LXJ-666 报告 `:58-60`） |
| --- | --- | --- |
| 玩家 `Accuracy` | 0 | `ACC=85+0-Avoid(0)=85` → 玩家每击 **85% 命中**，怪 15% 闪避 |
| 玩家 `Avoid` | 0 | ACC=85+0-0=85 → 怪 85% 命中（玩家暂不闪避） |
| 玩家 `CriticalRate` | 0 | 永不暴击 |
| 玩家 `CriticalDamageRate` / `CriticalDamagePlus` | 0 / 0 | 无意义（不暴击） |

## 2. 参考公式依赖什么（已逐行核对，参考源码 CP949 → UTF-8 副本 `Saved/scratch/lxj667_stats/*.utf8.txt`）

| 输入 | 参考取值 | 依赖链 | 出处（参考源码行） |
| --- | --- | --- | --- |
| `Accuracy` | `pPlayer->GetAccuracy()` | `CalcCharAccuracy`：`GetBaseStatus(race, byClass).mDexterity.mPlus`（基础敏捷）+ `GetDexterity()`（当前敏捷）+ 等级 + 职业常数（`Job[0]` 1→14、2→18、3→11、4→15）+ Passive/Buff/ItemOptionStats/SetItemStats 的 %/+ 汇总：`((DexRate*0.6 + (baseDex-30)/1000 + Level*const/15000)*100*(1+pct/100))+plus` | `CharacterCalcManager.cpp:596-643`（`GetBaseStatus` `:608`、职业常数 `:618-624`、总式 `:638-639`）；`Player.cpp:3599`、`:4234-4253` |
| `Avoid` | `pPlayer->GetAvoid()` | `CalcCharEvasion`：**同一公式**，用 `stat.mDexterity.mPlus` + `GetDexterity()` + 等级 + 同职业常数 + Passive/Buff/ItemOptionStats/SetItemStats 的 Avoid/Evade 汇总 | `CharacterCalcManager.cpp:645-691`（`:657`、`:687-688`）；`Player.cpp:3604` |
| `CriticalRate` | `pPlayer->GetCriticalRate()` | `CalcCharCriticalRate`：物暴用 `stat.mDexterity.mPlus` + `GetDexterity()`（`45*DexRate + (baseDex-25)/5 + pct + plus/45`）；法暴另用 `stat.mIntelligence.mPlus`/`stat.mWisdom.mPlus` + `GetIntelligence()`/`GetWisdom()` | `CharacterCalcManager.cpp:693-750`（`:703`、`:720`、`:747`）；`Player.cpp:3686` |
| `CriticalDamageRate` / `CriticalDamagePlus` | `pPlayer->GetCriticalDamageRate()` / `GetCriticalDamagePlus()` | 来自 `Passive`/`Buff`/`ItemOptionStats`/`SetItemStats` 汇总（`fPercent`/`fPlus`），见 `CalcCharCriticalDamage` 签名 | `CharacterCalcManager.cpp:753-780`；`Player.cpp:3691`、`:3696` |
| 基础属性 `mDexterity.mPlus` | `float(pHeroInfo.Dex)` 写入 `m_charStats.mDexterity.mPlus` | `CalcCharStats(CPlayer*)` | `CharacterCalcManager.cpp:1388`、`:1396` |
| 基础属性表 | `GetBaseStatus(RaceType, BYTE byClass)` 查 `m_CharBaseStatusInfoMap`，未找到返回空 `PlayerStat`（全 0） | `LoadCharBaseStatusInfo()` 读 `./System/Resource/CharacterBaseStatus.bin`（文本：Race 块 Human/Elf/Devil → Fighter(1)/Rogue(2)/Mage(3) → str/dex/vit/int/wis） | `GameResourceManager.cpp:6333-6495`（路径 `:6350`）、`:6497-6510` |
| 运行时写入 | `SetDexterity` / `AddDexterity` 写 `m_HeroInfo.Dex` | 角色数据来自服务端 | `Player.cpp:749`、`:1106`、`:4234-4253` |

关键点：**参考里这四个数不是全由表算出**——`CalcCharAccuracy` 等先要 `GAMERESRCMNGR->GetBaseStatus(race, byClass)`（外部文本表），再加 `GetDexterity()`（运行时角色数据，`m_charStats.mDexterity.mPlus` 由 `m_HeroInfo.Dex` 写入）。上游缺任一个，公式只能返回 0/默认值。

## 3. CN2025 固定源实测（每条都有可复制命令 + 期望输出）

| 来源 | 覆盖面 | 实测结果 |
| --- | --- | --- |
| 安装包散件清单 `Reports/archive-files.jsonl` | **5031 个文件**（2,523,792,160 B，研究区 `Docs/coverage.json`） | 无 `CharacterBaseStatus` |
| 其中 `Resource/*.bin` 散件 | **110 个**（AbilityBaseInfo_N、ItemList、MonsterList、RebornStat、StateInfo、CharMake_SelectOption 等） | 无 `CharacterBaseStatus.bin`、无 `BaseStatus` 任何表 |
| PAK 记录 `Reports/pak-entries.jsonl` | **17752 条**（研究区 `Docs/source-manifest.json` `pak_entries`） | 扩展名全是媒体/模型类（`.dds .mod .anm .chx .tif .tga .chr .mtl .lm .vcl .stm .map .vch .hfl .am2 .uvw .ttb .lfg .ofg .tst .chi .db .cht .tmp .pal`），**没有 `.bin`**；`CharacterBaseStatus` 0 命中 |
| 研究区清单/格式记录全扫 `Reports/*.json`、`*.jsonl` | 含 `format-records.jsonl`、`mhfile-records.jsonl`、`module-surface.json` 等 | `CharacterBaseStatus` 0 命中、`BaseStatus` 0 命中 |
| CMHFile 表库存 `Docs/AUTHORITATIVE-TABLES.md:3` + `Assets/Data` | **110 张** = 75 解码 + 35 blocked（`version_base 15042016` 未知密钥，不猜） | 已接入 78 张里无 `BaseStatus` / `Passive` / `ItemOptionStats`；110 张清单里无 `CharacterBaseStatus` |
| 客户端二进制（递归） | **37 个** `.exe/.dll/.asi/.des` | ASCII 扫描 `CharacterBaseStatus` 0 命中（UTF-16 同样 0；`Dexterity`、`m_charStats` 也 0） |
| 研究区结论 `Docs/capability-report.md` | 主客户端可执行体 | `:405`「主客户端可执行体不在安装包内；`MHClient-Connect.exe` 无网络导入…」；`:737-738`「把 4S 起的 `main_client_absent` 措辞修正为『**没有明文主客户端**：唯一候选 `MHClient-Connect.exe` 受 Themida/WinLicense 保护，是否完整客户端未证明』」 |
| 角色创建选项 `Assets/Data/CharMake_SelectOption.csv` | **8 个选项键** | `CMID_SexType / CMID_ManHairType / CMID_WomanHairType / CMID_ManFaceType / CMID_WomanFaceType / CMID_ClothType / CMID_BootType / CMID_WeaponType`（剑/拳/刀/枪/弓/暗器）——无种族/职业选择项，`GetBaseStatus(Race, byClass)` 连输入枚举都在客户端固定源里缺证据 |
| 参考仓库自身数据文件 | `Saved/AgentScratch/lunaref_full/luna-plus-master` | 按文件名搜 `BaseStatus`/`CharacterBaseStatus` 无；按内容搜 txt/ini/csv/json/sql/xml 无 → 参考只读、不带数据 |

### 3.1 可复制验证命令与精确期望

```powershell
# 1) 安装包散件总数 → 期望 5031
(Get-Content C:\Users\tk\Desktop\moxiang-study\Reports\archive-files.jsonl | Measure-Object -Line).Lines

# 2) PAK 记录总数 → 期望 17752
(Get-Content C:\Users\tk\Desktop\moxiang-study\Reports\pak-entries.jsonl | Measure-Object -Line).Lines

# 3) 研究区清单/格式记录里的 CharacterBaseStatus 命中 → 期望 0
(Select-String -Path C:\Users\tk\Desktop\moxiang-study\Reports\*.json,C:\Users\tk\Desktop\moxiang-study\Reports\*.jsonl -Pattern 'CharacterBaseStatus' | Measure-Object).Count

# 4) 散件里 Resource/*.bin 数量 → 期望 110；同一条命令把模式换成 'CharacterBaseStatus' 应 0 命中
(Select-String -Path C:\Users\tk\Desktop\moxiang-study\Reports\archive-files.jsonl -Pattern '"path": "Resource/[^"]*\.bin"' | Measure-Object).Count
(Select-String -Path C:\Users\tk\Desktop\moxiang-study\Reports\archive-files.jsonl -Pattern 'CharacterBaseStatus' | Measure-Object).Count

# 5) PAK 记录里有没有 .bin（期望 0 行）→ 说明没有藏在 PAK 里的表
Select-String -Path C:\Users\tk\Desktop\moxiang-study\Reports\pak-entries.jsonl -Pattern '"extension": "\.bin"'

# 6) 37 个客户端二进制 ASCII 扫描 CharacterBaseStatus → 期望无输出
Get-ChildItem C:\Users\tk\Desktop\moxiang-study\client -Recurse -File | Where-Object { $_.Extension -in '.exe','.dll','.asi','.des' } | ForEach-Object { $b = [System.Text.Encoding]::ASCII.GetString([System.IO.File]::ReadAllBytes($_.FullName)); if ($b -match 'CharacterBaseStatus') { $_.Name } }

# 7) 角色创建选项键 → 期望 8 键（Name, CMID_SexType, CMID_ManHairType, CMID_WomanHairType, CMID_ManFaceType, CMID_WomanFaceType, CMID_ClothType, CMID_BootType, CMID_WeaponType）
(Get-Content C:\Users\tk\Desktop\lingxujie\Assets\Data\CharMake_SelectOption.csv -Encoding UTF8 | ForEach-Object { ($_ -split ',')[0] }) -join ', '

# 8) 研究区能力报告的两行原文
Select-String -Path C:\Users\tk\Desktop\moxiang-study\Docs\capability-report.md -Pattern '主客户端可执行体不在安装包内|没有明文主客户端'
```

参考源码依赖链用 UTF-8 副本查看（副本在 `Saved/scratch/lxj667_stats/`，属 `Saved/` 不入库，可用 `iconv -f CP949 -t UTF-8` 从 `Saved/AgentScratch/lunaref_full/luna-plus-master/[Server]Map/` 重建）：

```powershell
Select-String -Path Saved\scratch\lxj667_stats\CharacterCalcManager.cpp.utf8.txt -Pattern 'GetBaseStatus|CalcCharAccuracy\(|CalcCharEvasion\(|CalcCharCriticalRate\(|CalcCharCriticalDamage\(|pHeroInfo\.Dex' | ForEach-Object { "$($_.LineNumber): $($_.Line.Trim())" }
# 期望含：318/356/608/657/703 GetBaseStatus(race, byClass)；596/645/693/753 四个 CalcChar* 定义；1396 char_stats.mDexterity.mPlus = float( pHeroInfo.Dex )
Select-String -Path Saved\scratch\lxj667_stats\GameResourceManager.cpp.utf8.txt -Pattern 'CharacterBaseStatus' | ForEach-Object { "$($_.LineNumber): $($_.Line.Trim())" }
# 期望：6333 LoadCharBaseStatusInfo；6350 file.Init( "./System/Resource/CharacterBaseStatus.bin", "rb" );
Select-String -Path Saved\scratch\lxj667_stats\Player.cpp.utf8.txt -Pattern '::GetDexterity|::SetDexterity|::AddDexterity|m_charStats\.mDexterity\.mPlus' | ForEach-Object { "$($_.LineNumber): $($_.Line.Trim())" }
# 期望：749 SetDexterity / 1106 AddDexterity / 4234 GetDexterity / 4248 m_charStats.mDexterity.mPlus ...
```

实测记录（2026-12-29，本会话实跑，全部匹配期望）：5031 / 17752 / 0 / 110 / 0 / 无输出 / 8 键 / 两行原文；二进制扫描 37 个 recursive（顶层 24 个也在内），`CharacterBaseStatus`、`BaseStatus`、`Dexterity`、`m_charStats` 均 0 命中。

## 4. 结论与边界

- **玩家侧四个输入在 CN2025 固定源里没有数据源证据**。本结论限定在「CN2025 安装包散件 + PAK 记录 + 110 个 CMHFile 表 + 37 个客户端二进制明文 + 研究区能力报告」；不写成绝对不存在（见盲区）。
- 参考公式不能按原始数据在原型期接通：缺 `CharacterBaseStatus.bin`，缺服务端 `m_HeroInfo.Dex`，客户端固定源里也没有种族/职业选项表。
- 若把 `luna-plus` 的公式常数（如职业常数 1→14、2→18、3→11、4→15）或任何手填初值硬塞进玩家侧，都属于**没有 CN2025 出处的取值**，违反 AGENTS.md「产品目标与原型边界」的来源/可替换性要求。因此本块不改代码，LXJ-666 的玩家侧 0 保留。

## 5. 给 owner 的决策选项（下一步）

| 选项 | 做法 | 代价 / 风险 | 需要 |
| --- | --- | --- | --- |
| **A（默认建议）** | 保持玩家 `Accuracy/Avoid/CriticalRate/CriticalDamage* = 0`，在 DECISIONS/NEXT-SESSION 记明「来源缺口，CN2025 固定源无此数据」；等拿到主客户端/服务端真源再按参考公式接 | 玩家 85% 命中、不闪避、不暴击；不影响当前内容可玩性（怪物侧 Attack/CriticalPercent 已接 `DT_Monster`） | owner 同意默认挂起 |
| **B（原型近似，需 owner 拍板）** | 给玩家定一组**原型近似初值**（例如按参考公式反推的命中/暴击初值），在代码里标注「prototype approximation，无 CN2025 出处」并在 DECISIONS 留档；或者从 ItemList 未解释列里挖装备加值 | 会引入无 CN2025 出处的数字；ItemList 44 列 `not_interpreted`（`Docs/AUTHORITATIVE-TABLES.md:197-207`）没有消费路径证据，不能当数据源 | owner 决定并给出可接受范围 |
| **C（换方向）** | 暂停 gameplay_integration，转 `data_tables`（ItemList 44 列未解释列需要 CN2025 消费路径证据）或 `verification`（下次改动后按 `check_package_freshness → 重烤 → VerifyPackage` 复验） | 战斗平衡问题（Lv8-10 怪 def 89-125 vs 玩家攻击 24/39 恒 1，玄铁剑 167 打出 69/53/36）仍待 owner 拍板 | owner 选另一张卡 |

## 6. 盲区（必须如实披露）

- ⚠️ 未反编译 `MHClient-Connect.exe`（Themida/WinLicense 加壳），未拿到缺失的主客户端可执行体；研究区 `capability-report.md:405`/`:737-738` 只证明「安装包内没有明文主客户端」。
- ⚠️ 字符串扫描只证明二进制文件里的**明文 ASCII/UTF-16** 没有命中，不能证明加壳段/加密段内没有这些字符串。
- ⚠️ 未验证 CN2025 客户端如何消费 `CharacterBaseStatus.bin`（该文件不在安装包，代码路径无法验证）。
- ⚠️ 35 张 blocked 表（`version_base 15042016`，未知 AES 密钥）没有解开，不猜；其中是否含角色基础属性表未知。
- ⚠️ 未证 CN2025 是否通过线上补丁/服务端下发该表。
- ⚠️ `ItemList` 的 44 个 `not_interpreted` 列（含 col41..45 元素攻击位置）里是否藏有属性加值未知；本报告不把它们当数据源。
- ⚠️ 参考仓库里按内容搜的是 txt/ini/csv/json/sql/xml 等文本扩展名；若数据放在无扩展名/二进制文件里，这次按内容搜索看不到。
