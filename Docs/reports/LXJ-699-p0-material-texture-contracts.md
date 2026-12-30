# LXJ-699 报告：P0-03 材质/贴图状态与两阶段查找契约

- 任务卡：`Docs/tasks/LXJ-699-p0-material-texture-contracts.md`
- 范围：`original_client_consumer_contracts`；P0-03 / A01、A07、A08
- 结论：**三份静态契约与 fail-closed 审计通过**。只冻结已有静态证据的规则、边界和 holdout，不等同于运行绑定、上传终局、调用点闭合或 UE 导入。

## 交付

| 文件 | 作用 |
| --- | --- |
| `Docs/recon/material-texture-contracts.schema.json` | A01/A07/A08 封闭结构合同；固定枚举、数组长度、必需字段与 `additionalProperties:false` |
| `Docs/recon/material-texture-contracts.json` | A01 槽/旗标/阶段、A07 格式/alpha/采样状态、A08 两阶段查找及残余调用点 holdout |
| `Tools/audit_material_texture_contracts.py` | 只读校验 schema、证据哈希、冻结 claim 状态、样张字段、统计与 8 个防提升负例 |
| `Docs/tasks/LXJ-699-p0-material-texture-contracts.md` | 任务合同与结果 |

## 冻结证据

合同记录并校验以下证据路径的 sha256：

| 证据 | sha256 |
| --- | --- |
| `Docs/recon/a01.json` | `433d95055326315613dd6f7d9e9ec1bd0b88130fea35de1e415ec75d89526429` |
| `Docs/recon/a07.json` | `066e0a33eac333d1dee444769fca884bf88a7911cdafc7a1d5fbfb6f7afe1303` |
| `Docs/recon/a08.json` | `7bf7eeb805fe7ae9f90801c2548774ed2f2c16816c1c1883cc829abbf6d1d326` |
| `Docs/recon/c-c01.json`（A08 候选隔离支持证据） | `d8222cb35f0b5cc1e9ff71a4fd172266fd1b207754216ae08acfe1272571b3fc` |

## A01：材质槽、旗标与阶段

- 合同固定 MOD material 记录：marker `0x00F00000`、块长 `0x5a4`（1444）、10 个 128-byte name slot、geometry 只保留 slot `1/9/8`；renderer key `0x1a0`，三个描述符来源偏移为 `key+0x1c/+0x9c/+0x11c`，旗标在 `key+0x19c`。
- 固定材质名/索引/旗标偏移与 `face group` 使用 material `index` 字段；固定 MOD flag：`0x100` double-sided、`0x10000000` emissive、bits `0/1/2` 对应 blend words `0x2000000/0x4000000/0x8000000`；固定 texture flag `0x10000000` 的 blend/alpha-test 状态；固定设备初始两条 stage 的 coord/color/alpha 状态。
- 参考样张 `ev_w_santa_yellow.mod` 的两材质（`W_229_s` flag `0x1`、`W_228_b` flag `0x101`）只从 TGA sidecar 样例取证；审计逐项核对名称、flag、非空 slot、DDS sidecar 存在性。该样张**不覆盖** slot8/9、additive、ALPHATEST 或画面输出。
- 保持 `hypothesis_only`：descriptor→stage 的确切映射（A01-C8）、D3D8 vtable 成员名（A01-C9）；holdouts：A01-H1/H2 为 `hypothesis_only`，A01-H3 为 `unproven`。没有任何材质运行绑定或像素输出断言。

## A07：格式、alpha 与采样状态

- 固定查找入口先试同 stem、lowercase `.dds`（`DDS ` magic 与 DXT1–DXT5），再按大小写不敏感 `.tga/.TGA`、`.tif/.TIF` 分派，未知扩展名追加 `.tga`。
- TGA 只记录 24-bit uncompressed truecolor → R5G6B5，不记录 32-bit/RLE/调色板/CPU alpha；TIF 记录 tag `0x152`、8-bit、photometric 2 与 B,G,R,A 缓冲，finalize 的 mode 2/mode 4 输出结构；DDS 只做 DXT1–5 GPU decode，DDS flags 为 0。记录无 colour-key、无 decode/upload 的 sRGB/linear 转换，以及设备初始化/2D setup 的 filter/addressing/alpha 数值。
- 保持未证并写入 holdout：TGA/DDS zero flag 对自动 alpha-test 的推论（A07-C7）、D3D enum 名称（A07-C11）、state-block 名称（A07-C12）为 `hypothesis_only`；TGA/TIF 上传终局格式、DDS 头与 mip/cube、3D alpha ref、运行状态与硬件 gamma 等按原证据保留为 `unproven`/`untested`（共 9 条 holdout）。**没有把 TGA 扩展写成 32-bit/RLE/调色板，也没有宣称 TGA/TIF 上传格式已经证明。**

## A08：两阶段查找与残余调用点

- 固定 Renderer cache：去路径 + ASCII lowercase basename、保留扩展名；miss 后 loader 优先同 stem `.dds`，再按原扩展名分派；FileStorage `OpenFile` 只按同一归一化规则查询单张全局 VBH（含扩展名），不替换扩展名、不重试大小写变体。
- 固定材质名链的静态部分：Executive `*MATERIAL_NUM` → Geometry vtable `+0x38` → `FUN_630091e0` cache miss → `operator_new(0x9c)` → `FUN_63018430` loader → `FUN_63001ae0` 读 12-byte 头，按 count 分配 `0x230` 步长记录。**该对象究竟是材质定义文件还是材质表未证明，不将其命名或写入运行时绑定。**
- 保持 `hypothesis_only`：HFL/地形贴图名称 → Renderer 调用链（A08-C6）、缺失贴图终局（A08-C7）；保持 `blocked`：MTL/STM 到 Renderer 的调用点（A08-C8）。holdouts 共 4 条，均 `runtime_admitted:false`。
- A08 引用的 C01 候选隔离保持原样：direct missing `65`、TGA missing `65`、DDS candidates `65`、acceptance `candidate_only_not_identity_resolution`、runtime binding `not_run`。研究区统计 `hfl_texture_refs 6657`、同 stem DDS 候选 `5754`、candidate_missing `903`、cross_pak_unique `37`、same_pak_path `5717`、STM 缺 `1519`、MTL 缺 `65` 只作为研究区证据记录，不是运行解析。**65 条 DDS 候选没有被当成已解析身份。**

## 审计与负例

`Tools/audit_material_texture_contracts.py` 不联网、不改文件、不启动客户端或 UE；它校验 JSON Schema 子集（含内部 `$ref`）、证据存在与 sha256、冻结 claim 状态、holdout 条款、A01 样张派生字段、A08 对 `c-c01.json` 的候选计数/隔离与函数地址锚点。`--all` 对副本执行 8 个负例并要求全部拒绝：

1. A01 `material_binding_executed` 提升为 true；
2. A07 TGA `alpha_channel_used` 提升为 true；
3. A07 `final_tga_tif_upload_format_proven` 提升为 true；
4. A08 `hfl_to_renderer_call_path_proven` 提升为 true；
5. A08 `mtl_stm_texture_to_renderer_proven` 提升为 true；
6. A08 `dds_candidates_are_resolved_identities` 提升为 true；
7. 删除 A01 holdout；
8. 把 A07 holdout 状态改写成 `verified`。

首轮执行失败是审计脚本自己的证据 token 写得过于严格（`key+0x9c`、`ALPHABLENDENABLE`、`with a 4-bit`、`SRCALPHA/INVSRCALPHA` 等不在冻结 claim 原文）；已按冻结证据的原文字符串修正审计 token，**未修改任何冻结源或合同事实**，随后四项验收全部通过。

## 验证

```text
py Tools/audit_material_texture_contracts.py --gap A01
MATERIAL_TEXTURE_CONTRACT: PASS A01 (static_only; slot_flags_stages recorded; runtime_not_asserted)

py Tools/audit_material_texture_contracts.py --gap A07
MATERIAL_TEXTURE_CONTRACT: PASS A07 (static_only; formats_alpha_state recorded; unproven_terminal_holdouts kept)

py Tools/audit_material_texture_contracts.py --gap A08
MATERIAL_TEXTURE_CONTRACT: PASS A08 (static_only; two_stage_lookup recorded; caller_gaps_kept)

py Tools/audit_material_texture_contracts.py --all
MATERIAL_TEXTURE_CONTRACT: SELF-TEST 8 false promotions rejected
MATERIAL_TEXTURE_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)

py Tools/audit_recon_evidence.py
RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)

py Tools/audit_original_client_plan.py
ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11

py Tools/preflight.py
PREFLIGHT: ready

bash Tools/log_scan.sh
RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)

bash Tools/audit_tooling.sh
RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：上述命令实际验证 JSON 结构、证据路径与 sha256、冻结源 claim 状态、holdout 保留、A01 样例字段、A08 的 C01 候选隔离/统计及 8 个禁止提升负例；属于只读工具实测。
- 看不到：原客户端运行时材质/贴图/名字链绑定、D3D/GPU 状态、TGA/TIF 上传终局格式、DDS mip/cube 与未分析格式、HFL/MTL/STM 调用点、缺失贴图终局、像素/alpha 结果；不证明 UE 或方块场景可消费这些契约。
- 证据等级：静态证据来自 `a01/a07/a08`；合同一致性与负例是本次实测；所有未闭合项保持 `static_only`/`holdout`，不宣称 `runtime proven`。
- 边界：未联网、未运行原客户端、未绕过反作弊；未修改 UE Content、方块工程验证资产、研究区冻结证据或 C01/C02 合同。

## 下一步

P0-04（LXJ-700）：几何/蒙皮/零权重/plane 排除契约，含 BLK-002 报告字段，A02 零权重不归一化/不 clamp/不跳过，A03 保持排除，C04 raw bbox 仅诊断且 camera 运行时 blocked。
