# LXJ-698 报告：P0-02 来源身份与引用闭包契约

- 任务卡：`Docs/tasks/LXJ-698-p0-source-contracts.md`
- 范围：`original_client_consumer_contracts`；P0-02 / C01-C02
- 结论：**合同与 fail-closed 审计通过**。只冻结已测来源证据，不等同于运行语义、身份解析或 UE 导入。

## 交付

| 文件 | 作用 |
| --- | --- |
| `Docs/recon/consumer-contracts.schema.json` | 两份合同的结构合同；嵌套对象与封闭字段 |
| `Docs/recon/consumer-contracts.json` | C01 来源身份/引用闭包与 C02 已证边界/holdout |
| `Tools/audit_consumer_contracts.py` | 只读校验；核对冻结源字段、证据 sha256，并执行四个防提升负例 |

证据引用：C01 `Docs/recon/c-c01.json` sha256 `d8222cb35f0b5cc1e9ff71a4fd172266fd1b207754216ae08acfe1272571b3fc`；C02 `Docs/recon/c-c02.json` sha256 `3336f9b726bfec6795246db7ecc340c54f21b4e821da48cda6cf1ccc8b9961db`。

## C01：来源与闭包

- 四个根通过机器契约固定：`boss01.chx`、`m_donew.chx` 为 `verified`、闭包完整、可进入后续导入门；`3.map`、`17.map` 都是 `partial`，**不得进入正式导入**。
- 两个 verified 根冻结 **21 个**必需文件的 identity、logical path、字节数与 sha256（boss01 16 个＋m_donew 5 个）；另冻结 `source_manifest_sha256`。
- 两地图的根哈希已验证，但递归闭包含缺失／歧义引用，因此“根可识别”不等于“闭包完整”。全局 unresolved 记录 3245 条；按节记录 hfl_texture 6657、mod 17、motions 57、object 22、stm_material 1519、texture 65。
- 65 个同 stem DDS 只登记为 **candidate_only**：`identity_resolution=false`、`may_bind_as_source_identity=false`、运行未执行。候选名单不能替代逐字节身份证据。
- 导入门同时要求根身份/哈希、闭包完整、unresolved=0、无提取文件哈希失败且每个必需节点通过哈希。缺失或歧义引用一律 fail-closed，不自产资产替换。

## C02：已证边界与 blocked

- 已证：`boss01.chx`（1 模型、20 动作、全部解析）与 `m_donew.chx`（2 模型、动作计数）的来源身份与结构；`3.map` 26 行／9 个不同源名，`17.map` 137 行／16 个源名。仅作为后续 staging 依据，`admitted_for_runtime=false`。
- 明确未建立：材质绑定、动作名到动画时间、帧/单位比例常数、地图旋转应用。它们不能从结构解析结果推出。
- Holdout：UI 877 条记录（ui_image 539、interface_script 220、minimap_metadata 54、ui_data_table 37、mouse_cursor 10、patcher_asset 8、patcher_text 5、launcher_config 2、launcher_icon 1、launcher_config_opaque 1；coverage decoded 565／partial 312），无控件 rect、锚点或 text ID；宠物 55 份 CHX 仅有语料计数，无逐宠物绑定。两者标记 `blocked`、`runtime_admitted=false`。

## 审计与负例

`Tools/audit_consumer_contracts.py` 不联网、不改资产，核对 schema、evidence 哈希、C01 四根精确字段、admitted 门限、21 个文件逐字段、unresolved 计数和 DDS 隔离；C02 核对两角色、两地图、UI/宠物 holdout 与不允许提升的 runtime claims。对副本运行并要求拒绝：

1. C01 将 partial 根提升为 admitted；
2. C01 将 DDS 候选提升为身份解析；
3. C02 将 blocked UI 提升为 runtime admitted；
4. C02 将宠物 holdout 提升为运行消费。

首次运行暴露合同实例含 schema 未允许的 `$schema` 键，已删除实例键而非放宽 schema。随后补入 21 个源文件 provenance，重新通过全部验收。

## 验证

```text
py Tools/audit_consumer_contracts.py --gap C01
CONSUMER_CONTRACT: PASS C01 (contract_only; roots verified=2 partial=2; dds_candidates=65 candidate_only)

py Tools/audit_consumer_contracts.py --gap C02
CONSUMER_CONTRACT: PASS C02 (contract_only; verified_boundaries recorded; blocked holdouts kept)

py Tools/audit_consumer_contracts.py --all
CONSUMER_CONTRACT: PASS (2 contracts; fail-closed negatives rejected)

py Tools/audit_recon_evidence.py
RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)

py Tools/audit_original_client_plan.py
ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
```

## 覆盖范围与盲区

- 覆盖：上述命令实际证明 schema/冻结字段/证据摘要/已选源数据一致，以及四个禁止提升的副本被拒绝。
- 看不到：原客户端运行时绑定、动画采样与材质槽解释、完整地图引用闭合、C02 的 UI 布局与宠物语料、任何 UE 资产行为。
- 证据等级：身份、哈希和计数为已有源证据 + 本次只读复核；合同通过属于工具实测。运行语义仍是 `contract_only`，不宣称完成 UE 消费实现。
- 边界：未联网、未运行原客户端、未绕过反作弊、未改 UE Content 或方块工程验证资产。

## 下一步

P0-03（LXJ-699）：材质/贴图与两阶段查找契约。
