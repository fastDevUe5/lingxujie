# LXJ-708（P1-01）固定源清单与身份哈希闭包报告

> 日期：2026-12-30；范围：P1 确定性导入管线；执行级别：L2 核心
> 结论：固定首批 clean 样张 `boss01`、`m_donew` 的 21 个源文件已冻结到机器可读清单，全部逐字节 SHA-256 复算一致；`boss_mob01.dds` 保持 `candidate_only`，不进入正式身份。只读审计与 15 个错误提升负例通过。

## 1. 范围与输入

P1-01 只做来源冻结，不做转换、不导入、不改 UE 资产：

- 固定源根：`C:/Users/tk/Desktop/moxiang-study`（只读）。
- 身份与闭包依据：`Docs/recon/consumer-contracts.json` 的 C01 clean 身份集合（2 个样张：`boss01`、`m_donew`），以及 CHX 声明顺序与引用闭包。
- 既有转换/导入工具仅作下阶段参照：`Tools/lxj696_convert.py`、`Tools/lxj696_import.py`、`Tools/lxj696_verify.py`；本卡未执行它们。

**边界**：未联网、未运行原客户端/官方服、未绕过反作弊；未修改固定源或研究区；未导入/生成/替换任何 UE 资产；未删除或迁移方块工程验证资产；B01–B10 保持 `needs_owner`。

## 2. 产出

| 文件 | 作用 |
| --- | --- |
| `Assets/OriginalClient/manifests/source-manifest.schema.json` | 闭集 schema（draft 2020-12 子集），禁止未声明字段 |
| `Assets/OriginalClient/manifests/source-manifest.json` | 首批样张源清单、身份、字节数、SHA-256、格式、证据等级与 CHX 闭包 |
| `Tools/audit_original_import.py` | 只读 manifest 审计（`--manifest-only`），含 15 个错误提升负例 |

### 2.1 固定样张与闭包

| 样张 | 域 | 正式文件 | CHX 声明 | 来源证据 |
| --- | --- | --- | --- | --- |
| `boss01` | `monster` | 16：1 CHX + 1 MOD + 14 ANM | 1 个 MOD 名称；20 个动作引用去重为 14 个 ANM | C01 clean verified |
| `m_donew` | `character` | 5：1 CHX + 2 MOD + 2 ANM | 2 个 MOD / 2 个动作引用 | C01 clean verified |

合计 `samples=2`、`verified_source_files=21`、`unresolved_references=0`。每个正式文件在清单内记录：源相对路径、身份、字节数、SHA-256、格式、角色、`evidence_grade=static_identity_verified`、`formal_identity_admitted=true`；样张记录 `root_identity`、`root_path`、`proposed_ue_root`（仅声明，尚未创建 UE 归一化路径/资产）。

`boss_mob01.dds` 仅在 `candidates_excluded` 出现：`candidate_only`、`formal_identity_admitted=false`、`declared_in_chx=false`，不冒充 C01 已证身份；后续转换/导入若引用它必须 fail-closed。

### 2.2 审计行为（`py Tools/audit_original_import.py --manifest-only`）

审计逐项校验：schema 闭集与类型；固定 `source_root`/`phase`/`card`；C01 契约文件 SHA-256（`640b57ba...f8c4f4`）；C01 clean 根集合恰好为 `boss01` 与 `m_donew`；21 个正式文件逐字节重算 SHA-256 与字节数并与契约/清单一致；CHX 声明顺序和引用闭包；candidate 不得提升、不得被 CHX 声明、不得被静默删除；全局路径不得复用；计数一致。15 个负例覆盖 phase/fixed_source 漂移、candidate 提升/证据升级、formal 降级、未知字段、SHA/大小篡改、role 错配、重复/缺失文件、CHX 动作计数篡改、candidate 省略、样张命名空间域名错误。

## 3. 验收命令与实跑输出

```bash
py Tools/audit_original_import.py --manifest-only
# 期望：
# ORIGINAL_IMPORT_P1: MANIFEST PASS sources=21 roots=2 candidate_only=1 unresolved=0
# ORIGINAL_IMPORT_P1: SELF-TEST 15 false promotions rejected
```

实跑（2026-12-30，工作树）：

- 首次审计因 `set(all_paths) + candidate_paths` 的 `TypeError` 失败；改为 `set(all_paths + candidate_paths)` 后通过（这是工具实现缺陷，不是清单数据失败）。
- 最终：`ORIGINAL_IMPORT_P1: MANIFEST PASS sources=21 roots=2 candidate_only=1 unresolved=0`；`ORIGINAL_IMPORT_P1: SELF-TEST 15 false promotions rejected`，exit 0。
- 说明：`--phase P1 --strict` 尚未实现，当前返回 exit 2；P1 阶段门由 P1-06 实现，不在本卡伪造通过。

## 4. 覆盖范围与盲区

- 覆盖：固定源首批两样张的闭包身份、字节数、SHA-256、格式/角色与 CHX 声明的一致性；候选排除；错误提升拒绝。
- 盲区：不证明 C01 中未选的其它样本或跨 PAK 胜出关系；不证明这些文件经 MOD/ANM 解析器或 UE 官方导入器可读；未做转换/导入/读回/运行时验证；不证明任何 B 行为；不接入 P1 阶段总门。
- 证据等级：`static_identity_verified`（逐字节哈希复算 + 契约引用 + 只读负例），不是运行时保真证据。

## 5. 下一步

P1-02（LXJ-709）：只对清单覆盖的契约子集做确定性转换；同源、同清单、同工具版本连续两次转换，中间件 SHA-256 逐字节一致；保留 holdout/staging 标记与 provenance 映射。P1-01 不启动转换/导入。
