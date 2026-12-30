# LXJ-704（P0-08）HFL/MTL/STM 残余消费点静态闭合报告

日期：2026-12-30
状态：`done`（残余问题已按证据闭合或显式 holdout；**不是 P0 阶段门通过**，也不代表运行时语义已证）
输出契约：`Docs/recon/hfl-material-consumer-contracts.json`
封闭 schema：`Docs/recon/hfl-material-consumer-contracts.schema.json`
只读审计：`Tools/audit_hfl_material_consumer_contracts.py`

## 1. 范围、输入与硬边界

- 只读静态分析；输入为研究区固定 DLL 与既有 A09/A08/A07 证据、`Docs/recon/a-material.md`、P0-05 材质合同。临时 Ghidra 反编译输出仍在 `Saved/AgentScratch/a-material/`（不入库）。
- 固定 DLL sha256（审计实时重算）：
  - Geometry `8d97819b1a5380ee40c534e9ea4c859576dbee65f82943a249b5e6a78a10579f`
  - Renderer `75d65e76f5a21b0c06e3bcb485927e5c88c8cd75d5c64fbf1ef78b43ec91ff70`
  - Executive `520b3752e744199e2c206c144a364b49547f6aa52d2d7960104ea0c5aae22439`
  - FileStorage `2e5b92148916fe1e6932595febd9f06e811cf1bec1763bd6be8603f180e54ef3`
- 证据文件 sha256（审计实时重算）：`a09.json 1b911ad3…118a2`、`a08.json 7bf7eeb8…6d1d326`、`a-material.md 92de1603…5d3dc`、`material-texture-contracts.json f2879ddb…8d8153`。
- 未联网、未运行原客户端/官方服、未绕过反作弊、未修改研究区固定源/原始字节；未改 UE Content/C++/Python、未删/迁移方块工程验证资产。

## 2. 本轮闭合项（有直接反汇编证据）

### A08-C6 升格 verified：HFL 贴图名 → Renderer 贴图加载链

1. Geometry `FUN_6300c1f0`（0x6300c1f0，`geom_dump.txt:7048–7083`）：HFL 贴图表按 `params_3 * 0x82` 复制到 `this+0x40`，并调用接口对象 vtable+0x1c：`(**(code **)(**(int **)(param_1 + 0x14) + 0x1c))(*(int **)(param_1 + 0x14),param_2,param_3)`。单槽更新 `FUN_6300c260`（0x6300c260）走 vtable+0x20。
2. Renderer `FUN_64007b00`（0x64007b00，`render_dump.txt:4464–4537`）接管该表：逐槽 `param_0x82`，名称指针 `pCVar5 = param_2 + 2`，对每槽调用 `FUN_64013aa0(..., entry, pCVar5, ..., 1,1,1)`；失败打印 `Fail to Load TilePalette, TextureFile Not Found %s` 后继续下一槽。
3. `FUN_64013aa0`（0x64013aa0）做去路径 + ASCII 小写缓存查找；miss 调用 `FUN_64013670`。

结论：A08-C6 原“HFL/地形贴图名字到 Renderer 加载调用点未追到”的残余已闭合；**Executive 的去重/token 处理不在这个子声明内**。该链不证明 UV、混合、层数或运行时显示。

### A08-C7 升格 verified：缺失贴图终局（已到达路径）

- `FUN_64013670`（0x64013670）：解码/装载失败路径跳到 `LAB_64013a61` 返回 `local_278`；`local_278` 初始为 0，只有成功才 `operator_new(0xb4)`。失败返回 NULL。
- `FUN_64013aa0`：仅当 `local_108 != 0` 才 `FUN_64006020` 写描述符并返回 1，否则返回 0，调用方描述符保持原值。
- `FUN_64005ff0`：描述符首字段为 0 时直接 return（安全 no-op）；故 HFL 调色板缺图时该槽保持零初始化，循环继续并打印错误。
- `FUN_64011f80`（0x64011f80）：slot1 加载失败调用 `FUN_64013270`（用首次创建的默认纹理对象 `this+0x34`）；slot6 失败调用 `FUN_64013340`（从默认对象的 +4 纹理建 `this+0x44`）；slot3 在该函数内没有显式 fallback。
- 边界：以上是已反编译到的 HFL 调色板与 `FUN_64011f80` 材质 key 路径；不证明 MTL/STM 解析端的终局，也不证明 GPU 实际显示。

## 3. 未闭合项（显式 holdout，runtime_admitted=false）

| holdout | 来源 | 状态 | 未证内容 |
| --- | --- | --- | --- |
| H09-UV | A09-C6 | hypothesis_only | HFL 地面 UV 推导/顶点布局 |
| H09-BLEND | A09-C7 | blocked | HFL 地面贴图采样、UV 变换、多层/混合 |
| H09-ORIENT | A09-C7 | blocked | direction 0..3 到 UV 旋转/世界朝向 |
| H08-DRAW | A09-C5 | hypothesis_only | 通用 palette draw helper 是否就是 HFL 地面 draw |
| H08-MTL-STM | A08-C8 | blocked | MTL/STM 贴图字段到 Renderer 加载链 |

### A09-C6 / A09-C7（UV/混合/层数/朝向）

- 复核 `FUN_630127e0`（0x630127e0，`geom_dump.txt:11238…`）：入参 `(this, tile_word, dir/filter, param_3)`；只处理 tile record 的 x/y 点、共享 occupancy grid 与 4 个 parity 子表（`(x&1)|((y&1)<<1)`），未生成 UV，未发 draw。`FUN_63012c80` 是 2-bit tile paint/edit。
- 复核 `FUN_64008130`（0x64008130）→ `FUN_64007930`（0x64007930）→ `FUN_6400f6e0`（0x6400f6e0）：`64007930` 返回 palette descriptor；`6400f6e0` 仅做渲染/采样状态设备调用，无顶点/UV 输出；`64008130` 是通用 palette draw helper，HFL ground 使用未证。
- `FUN_63008670`、`FUN_6300d7c0`、`FUN_630111e0`、`FUN_63017810` 等调用点未提供 HFL ground 的 UV/混合/层数/方向到世界朝向证据。保留 blocked，不按“名字像/通用 helper”升格。

### A08-C8（MTL/STM）

- 新查到 Geometry/Executive 的 `"STM"` 类工厂注册（`FUN_63008cb0`，0x63008cb0：`lstrlenA("STM")` 后 `_VBHInsert_16` 注册，建 0x35c 对象）与归一化类缓存查找（`FUN_63009080`，0x63009080：去路径 + 小写 + VBH select，new 0xb8 对象）。
- 这两处是类工厂/缓存，不是贴图加载：不含 `FUN_64013aa0`/`FUN_64013670` 调用，也未证明 MTL/STM 贴图字段经由此链到 Renderer。C8 继续 blocked。

## 4. 覆盖、盲区与证据等级

- 覆盖：A09 旧 7 条 + A08 旧 8 条来源状态的逐条对齐；新反汇编调用链；DLL/证据哈希；schema/source-status/runtime holdout 门禁；9 个篡改负例。
- 盲区：无原客户端执行、无 GPU/音频、无运行时绑定；未证明 HFL ground 的最终 UV/混合/层数/方向语义；未定位 MTL/STM 的贴图字段消费；不证明 UE 导入或渲染结果。
- 证据等级：`measured`（Ghidra 反编译与哈希、门禁输出）叠加既有 `reproduced/verified` 静态证据；不提升为运行时事实。

## 5. 验收命令与证据（2026-12-30 实跑）

```text
py Tools/audit_hfl_material_consumer_contracts.py --all
HFL_MATERIAL_CONSUMER_CONTRACT: SELF-TEST 9 false promotions rejected
HFL_MATERIAL_CONSUMER_CONTRACT: PASS (A09+A08 residual; closed_or_explicit_holdout; runtime_admitted_false)

py Tools/audit_material_texture_contracts.py --all
MATERIAL_TEXTURE_CONTRACT: SELF-TEST 8 false promotions rejected
MATERIAL_TEXTURE_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)

py Tools/audit_bin_staging_audio_contracts.py --all
BIN_STAGING_AUDIO_CONTRACT: SELF-TEST 18 false promotions rejected
BIN_STAGING_AUDIO_CONTRACT: PASS (2 contracts; false-promotion negatives rejected)

py Tools/audit_recon_evidence.py
RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)

py Tools/audit_original_client_plan.py
ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11

py Tools/preflight.py
PREFLIGHT: ready (log 0, workflow 0, retro 0, handoff 0, kb status 0)
```

## 6. 偏差、风险与下一步

- 偏差：卡要求“至少 6 个负例”，实际实现并拒绝 9 个；schema/审计为本卡专用只读工具，没有复用 P0-05 大而全 schema 的验证器逻辑。
- 风险：A08-C6/C7 升格仅限上述已到达的函数链；任何将 HFL UV/混合/层数/朝向或 MTL/STM 贴图链当作已验证、或直接进入 P1/P2 正式导入的用法都应被 holdout 门禁拒绝。
- 下一步：P0-09（LXJ-705）补 A11 + C02 残余的 UI 树/锚点/层级/事件边界；然后 P0-10 B 类 needs_owner 表，最后 P0-11 阶段门。P0 阶段门前不得宣称 A09/A11 已完整闭合。
