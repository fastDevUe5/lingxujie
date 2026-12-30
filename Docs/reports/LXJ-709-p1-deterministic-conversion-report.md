# LXJ-709（P1-02）确定性转换与 2/2 可重复性 — 报告

日期：2026-12-30
阶段：P1 确定性导入管线
证据等级：转换与哈希对账为 `reproduced`（本机可重复复算）；**未达到** UE 导入/读回或运行时 `measured`。

## 结论

用既有 `Tools/export_mod_anim_gltf.py` 把固定源集合中 2 个契约子集（`boss01_stand`、`m_donew_base`）转换为 glTF/bin 中间件。每个 job 在隔离目录内以相同 basename 跑两次独立子进程，两次输出 SHA-256 一致；账本与 4 个输出文件重跑后逐字节一致。只写 staging 临时区，**没有调用 UE、没有写 Content、没有生成替代资产**；`m_donew` 的 0 条动画轨道保留为未证语义。

## 输入、计划、工具（固定源真源）

- 正式源清单：`Assets/OriginalClient/manifests/source-manifest.json`
  - SHA-256 `8da28742a69bb716b318321e2f59de9887863d1eb8df6910b9c40719b88770a2`
  - 21 个正式源文件、2 个根、1 个未解析 candidate-only（`boss_mob01.dds` 禁止成为输入）。
- 转换计划：`Assets/OriginalClient/manifests/conversion-plan.json` + 闭集 schema `conversion-plan.schema.json`
  - SHA-256 `a652654fd343da831449b3a12271945109430530334f756b6f400cc974d82eb8`
  - policy：2 次独立运行、相同 basename、逐字节比较、拒绝 candidate、holdout 非空、staging=true、formal_import_admitted=false。
- 工具：
  - `Tools/export_mod_anim_gltf.py` SHA-256 `2c8a6f1871c6d581fa2039349fdcae6a1a3ef3d40e7a7dfd5ef31811fbfffcc4`
  - 新包装器 `Tools/original_import/convert.py` SHA-256 `06606183a460f0d93de0a4ff0f36cf18fa6132ce4882a33e96e3219a51fdd5b6`

| job | 正式输入（相对固定源根） | 输入 SHA-256 |
|---|---|---|
| `boss01_stand` | `extracted/monster/boss_01.mod` | `6de13b1571e9b8760ff7a99de40ba57f958c5ee41d0b4d6f87f01c42d5268ef2` |
| `boss01_stand` | `extracted/monster/boss01_stand.anm` | `9a84ac3acc8937b99676f92be5dff79c0c46b9598c359be6a409943480088320` |
| `m_donew_base` | `extracted/Character/m_donew.mod` | `324400b6128b93e5b8b9785e982269ff31feba19ab6e8afa0ca3d816f088598c` |
| `m_donew_base` | `extracted/Character/m_donew.anm` | `a92ba6de2a9268afc7fb04c7293e1e8f4297656f853b1162e0a350cece45a906` |

> 路径与 SHA 逐项对应账本 `jobs[].inputs`；写入前由 `convert.py` 按 manifest 校验，`audit_conversion.py` 独立复算。

## 实现

- `Tools/original_import/convert.py`
  - 读 plan、source manifest，校验 manifest/exporters 哈希与输入来源、角色（MOD/ANM）、candidate 拒绝。
  - 每 job 在 `Saved/OriginalClient/p1-02/jobs/<job_id>/run1|run2/` 以同一 `${output_basename}.gltf` 启动 exporter；两次相同 basename 才能比较（不同 basename 会让 glTF buffer URI 不同）。
  - 比对两次 glTF/bin 哈希与字节数，逐字节一致后只复制到 `Assets/OriginalClient/converted/<output_relative_dir>/`。
  - 写 `Assets/OriginalClient/manifests/conversion-ledger.json`：plan/manifest/exporter/wrapper 哈希、输入、两次 run、输出哈希/字节数、glTF 统计、determinism、staging/holdout/flags。失败即非零退出，不写通过账本。
- `Tools/original_import/audit_conversion.py --all`
  - 独立复算并校验 plan/manifest/exporter/wrapper/输入/输出/两次 run/统计/glTF buffer/路径隔离与 staging/holdout。
  - 运行 12 个假通过负例，全部拒绝。负例覆盖：输入哈希篡改、缺正式 manifest/candidate 注入、run 分叉、输出 glTF/bin 篡改、统计不符、formal=true、staging=false、holdout 空、jobs 少/多/重复、路径越界、wrapper 哈希篡改、零动画轨道被宣称已证。

## 实际验收输出（可复制）

```bash
py Tools/original_import/convert.py
# P1_CONVERSION: PASS jobs=2 runs=2/2 outputs=4 deterministic=2/2 staging_only=2 formal_import_admitted=0

py Tools/original_import/audit_conversion.py --all
# P1_CONVERSION_AUDIT: SELF-TEST 12 false claims rejected
# P1_CONVERSION_AUDIT: PASS jobs=2 outputs=4 deterministic=2/2 staging_only=2 formal_import_admitted=0

py Tools/audit_original_import.py --manifest-only
# ORIGINAL_IMPORT_P1: MANIFEST PASS sources=21 roots=2 candidate_only=1 unresolved=0
# ORIGINAL_IMPORT_P1: SELF-TEST 15 false promotions rejected

py Tools/preflight.py
# PREFLIGHT: ready
```

**重复运行证明**：先快照账本 + 4 个输出（共 5 文件）的 SHA-256，再运行 `convert.py` 后对账，结果 `P1_RERUN_IDENTICAL: True files= 5`。两次账本一致也意味着账本内 `checks`/`runs`/`outputs` 与 wrapper 哈希一致。

> 过程记录：第一次用 PowerShell `>` 保存快照，PS 5 写成 UTF-16 BOM，导致比较脚本 `UnicodeDecodeError`；改用 Python/ASCII 输出后比较成功。该失败仅属于验证脚本的编码问题，转换器本身在两次运行中都返回 PASS。

## 账本与输出（staging 中间件）

账本 SHA-256：`660de14b7c7a54b5e3e13b549d13e4988237384b6c090f2c8cfc7311bc78c613`

| job | 输出（相对 `Assets/OriginalClient/converted/`） | 字节 | SHA-256 | 统计 |
|---|---|---:|---|---|
| `boss01_stand` | `monster/boss01/boss01_stand/boss01_stand.gltf` | 105662 | `1351095f1aec30448de1999ea7685c70acd684194ffa6b3737d8f551abb85f38` | nodes 67 / meshes 1 / materials 41 / animations 1 / skins 1 / primitives 41 / channels 52 / joints 66 / verts 4205 / tris 1710 |
| `boss01_stand` | `monster/boss01/boss01_stand/boss01_stand.bin` | 165784 | `918b52644e9b352bd94ffeff2c12c7e55be363f23139c2636ddbcd1a491236de` | buffer 字节数与 glTF `buffers[0].byteLength` 一致 |
| `m_donew_base` | `character/m_donew/m_donew_base/m_donew.gltf` | 14439 | `a2c358ca4506864de7f87cba8f45771006c1a80621ad5994480fc524c9a6bd48` | nodes 3 / meshes 1 / materials 4 / animations 0 / skins 1 / primitives 7 / channels 0 / joints 2 / verts 280 / tris 384 |
| `m_donew_base` | `character/m_donew/m_donew_base/m_donew.bin` | 20416 | `a52c1ca1501d1b56701c6d734ec2c90f31c34315fdb1e80334e9be836fcf0dd2` | buffer 字节数与 glTF 一致 |

两个 job 的 flags 均含 `deterministic_runs`、`staging_only`、`formal_import_not_admitted`；`boss01_stand` 有 `animation_present`，`m_donew_base` 有 `anim_zero_tracks_unproven`。两个 job 的 holdout 非空，均 `formal_import_admitted=false`。

## 边界与未证事项

1. **不证明 UE 导入/读回**：本卡只到 staging glTF/bin；没有打开编辑器、调用 Interchange、写 Content 或生成 `.uasset`。
2. **不证明 UE 端骨骼/材质槽映射或运行时动画**：只证明导出的 glTF 结构统计与源/工具哈希对账；蒙皮权重 BLK-002 在 UE 中的影响未测。
3. **`m_donew` 0 tracks 不是动画已验证**：只说明此 ANM 无轨道且输出为静态网格边界；没有证明其游戏语义，flag 保留 `anim_zero_tracks_unproven`。
4. **candidate-only 不入输入**：`boss_mob01.dds` 仍为 candidate-only，不能借本卡转换或导入它。
5. **只覆盖 2 个固定源子集**：其余固定源与 P1 阶段总门尚未完成。

## 下一步

P1-03（LXJ-710）：官方 UE headless 隔离导入 pilot + provenance，保持 ≤12 条 pilot、staging/holdout、身份/哈希对账，先验 2 个转换 job 的 glTF/UE 资产读回；不得用自产资产替换。然后继续 P1-04/P1-05/P1-06，阶段总门通过或真正 blocked 才停。
