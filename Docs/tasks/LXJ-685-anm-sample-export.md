# 任务卡：LXJ-685（可验证的复刻就绪 · `.anm` 冻结样本只读导出与独立工具验证）

> owner：`lead`；执行级别：`L1 核心`。
> 状态：`done`
> scope：`research_recon`；基线提交：`1080b5a7`。
> **本卡是合同**：只读解析 1 个已冻结 `.anm` 样本（`monster.pak#247:l807_07.anm`），把派生 glTF 2.0 与 manifest JSON 导出到临时目录，并用仓库外的独立工具（Khronos glTF Validator 2.0.0-dev.3.10 + Node.js v26.13.1）打开核对帧数/通道/关键帧/哈希与报告一致；不写盘解包原载荷（不导出 `.anm` 原字节）、不进入批量提取、不运行游戏/编辑器、不修改研究区、不修改 `Docs/blockers.md`，`BLK-001`/`BLK-002` 保持 open。

## 唯一目标

在只读逆向已收口的基础上完成 `.anm` 一个冻结样本的“可验证的复刻就绪”证据：`Docs/recon/replica-ready-685-anm-export.md` 记录冻结样本（PAK/索引/名称/大小/SHA-256）、只读解析器、导出物（glTF/manifest）字节数与 SHA-256、结构投影规则、canonical 哈希、独立工具安装/验证命令与期望、实际输出、覆盖与盲区；H1/H2/H3 判定（限本卡覆盖范围）；写本卡、handoff 写 `Docs/NEXT-SESSION.md` 新节与 `current.json`，然后停止。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 第 728 节
- `Docs/recon/anm-structure-sampling.md`（LXJ-677 冻结样本 `l807_07.anm` 来源）
- `Docs/recon/anm-full-structure-scan.md`（LXJ-678 的 ANM 头/块/key 布局）
- `Docs/recon/replica-ready-684-tga-export.md`（上一卡报告格式）
- `Docs/blockers.md`（仅只读核对 `BLK-001`/`BLK-002` 仍为 open）

## 允许修改

- `Docs/tasks/LXJ-685-anm-sample-export.md`
- `Docs/recon/replica-ready-685-anm-export.md`
- `Docs/workflow/current.json`（仅通过 handoff）
- `Docs/NEXT-SESSION.md`（仅通过 handoff 追加新节）
- `Saved/AgentScratch/lxj685_*.py` / `lxj685_*.js`（只读导出/验证脚本，不入库）
- 临时目录 `%TEMP%\lxg-replica-ready\lxg685\`（导出物，不入库）与 `%TEMP%\lxg-verify\`（独立验证器临时安装，不入库）

## 禁止

- 不提取/不写盘解包任何原 payload（脚本只写派生 glTF/manifest）；不运行原作 exe/dll/游戏；不启动编辑器；不进入批量提取。
- 不修改研究区 `C:\Users\tk\Desktop\moxiang-study` 任何文件；不修改 `Docs/blockers.md`；不关闭 `BLK-001`/`BLK-002`；不修改既有 LXJ-677/678 报告与其他既有结论。
- 不把未覆盖的 ANM 分支（`scale`/`animated` 轨非零、其余 4,052 个 `.anm`、运行时播放/骨骼权重/秒换算语义）写成已验证；不把导出 glTF 验证写成游戏内动画系统验证；不把临时目录文件当入库产物。

## 预注册核对项（判定只用 verified / hypothesis_only / blocked）

- **H1（样本冻结一致）**：以研究区只读台账重新核对样本 PAK/索引/名称/载荷大小/载荷 SHA-256，读取前后未变；只读读取不写原载荷。满足则 `verified`，否则 `blocked`。
- **H2（导出物可重现且尺寸/哈希自洽）**：本卡独立实现的 ANM 解析器与 glTF 投影走完该样本全部 51 块、35 条轨道、735 个关键帧，导出 glTF/manifest 到临时目录；报告期望块中的头字段、块数、帧数（21，span 0..20，speed 30）、objects_with_keys 25、position 210 / rotation 525、轨道/通道/采样器 35、tick span 160..3360、导出物字节数/SHA-256 与 manifest 自洽；canonical 哈希与导出 glTF 一致；重复运行字节不变。满足则 `verified`，否则 `hypothesis_only`。
- **H3（独立工具核对一致）**：仓库外 Khronos glTF Validator 2.0.0-dev.3.10 用 `validateBytes` 打开导出 `.gltf` 无错误；Node.js v26.13.1 独立解码 glTF 的 accessor，得到 nodes=51、animations=1、channels=35（translation 10 / rotation 25）、samplers=35、关键帧 total=735（210/525）、每通道 21、tick span 160..3360，times/pos/rot 三个 canonical 哈希与报告一致；且 Node 独立解析源载荷得到相同计数与哈希；验证脚本不 require 导出器、不 import 研究区解析器。满足则 `verified`，否则 `hypothesis_only`。

## 执行步骤

1. 读第 728 节、`anm-structure-sampling.md` 与 `anm-full-structure-scan.md` 的相关段，不改写既有结论。
2. 写 `Saved/AgentScratch/lxj685_export_anm.py`（自带只读 PAK 读取 + 独立 ANM 解析 + glTF 2.0 投影，不 import 研究区模块），运行并记录样本身份、头字段、块链、关键帧计数、canonical 哈希、导出物字节数/SHA-256。
3. 写 `Docs/recon/replica-ready-685-anm-export.md`（含 `LXJ685-EXPECTED` 期望块与独立工具验证命令/期望）。
4. 安装独立验证器到临时目录（`npm install --prefix "%TEMP%\lxg-verify" gltf-validator@2.0.0-dev.3.10`），写 `Saved/AgentScratch/lxj685_verify_anm.js`：从报告期望块取期望，重读冻结记录并独立解析源载荷，Khronos validator 打开 glTF，Node 解码 glTF accessor 重算计数/哈希，核对 manifest；运行期望 `ANM_VERIFY: PASS`（exit 0），把实际输出写回报告。
5. 卡改 `done`，工作提交（报告+卡）后 handoff 写新节并提交指针；跑门禁；停止，不自动进入最终定性/批量提取/运行游戏。

## 验收命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
node Saved\AgentScratch\lxj685_verify_anm.js
# 期望关键行（exit 0）：
# ANM_VERIFY: tool=gltf-validator/2.0.0-dev.3.10 node=v26.13.1 report=replica-ready-685-anm-export.md
# ANM_VERIFY: source monster.pak#247 name=l807_07.anm payload_bytes=25120 sha256_match=true bytes_match=true
# ANM_VERIFY: source_parse blocks=51 objects_with_keys=25 tracks=35 keys=735 (position=210 rotation=525) frames=21 ticks=160..3360 parsed_bytes=25120 hashes_match_report=true
# ANM_VERIFY: export gltf bytes=32715 sha256_match=true bytes_match=true manifest bytes=14487 sha256_match=true bytes_match=true
# ANM_VERIFY: manifest schema=lxj685-anm-export-v1 fields_match=true blocks_in_manifest=51
# ANM_VERIFY: validator result errors=0 warnings=0 infos=51 hints=0 truncated=false ...
# ANM_VERIFY: gltf nodes=51 animations=1 channels=35 (translation=10 rotation=25) samplers=35 media="2.0" ...
# ANM_VERIFY: keyframes total=735 translation=210 rotation=525 per_channel=21 frames_reported=21 ticks=160..3360
# ANM_VERIFY: PASS
```

```powershell
cd C:\Users\tk\Desktop\lingxujie
& "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" Saved\AgentScratch\lxj685_export_anm.py
# 期望关键行（exit 0）：
# ANM_EXPORT_GLTF: ... bytes=32715 sha256=03d07a9a...
# ANM_EXPORT_MANIFEST: ... bytes=14487 sha256=0cc5bd9e...
# ORIGINAL_PAYLOAD_FILES_WRITTEN: 0
```

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

```powershell
cd C:\Users\tk\Desktop\lingxujie
bash Tools/log_scan.sh
# 期望：RESULT: 0
```

## 覆盖范围与盲区

- 覆盖：`.anm` 冻结样本 `l807_07.anm`（25,120 B，SHA-256 `f5ce2ed7…`）的只读解析、glTF 2.0 结构投影/manifest 临时导出、字节数/SHA-256/帧数/通道/关键帧计数与 canonical 哈希对账、Khronos validator 打开导出 glTF、Node 独立解码与独立源解析交叉核对。
- 盲区：只覆盖 1 个样本，不代表其余 `.anm`；不验证 `scale`/`animated` 轨（本样本为 0，遇到非零导出器显式失败）；不证明 `ticks` 到秒的换算、`speed` 的运行时含义、animation 的运行时加载/播放/骨骼绑定/循环语义；不证明 position/rotation 数值在游戏中的实际作用；glTF 的 51 条 `NODE_EMPTY` 信息级提示来自纯动画目标节点（无 mesh/children），非错误；临时目录内容不入库，重建需重跑命令并重装 validator（`%TEMP%\lxg-verify`）；`BLK-001`/`BLK-002` 仍未决。

## 止损

同一问题两轮没有新证据就停止并写卡点报告（做了什么/证据/怀疑原因 A/B/C）；不得改阈值、删断言或把未验证结论提升为 verified 以通过验收。

## 交接

- 完成后：卡改 `done`；工作提交先入库（报告+卡）；`Saved/AgentScratch/lxj685_handoff.json` 指向 `LXJ-685`，`py Tools/handoff.py --spec Saved/AgentScratch/lxj685_handoff.json` 写 `Docs/NEXT-SESSION.md` 新节并提交指针（`current.json` status=done，next_task=null，next_candidates 列出最终定性后续卡与依据）。
- 收尾：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）；完成后停止。

## 结果（≤5 行）

- 完成：`Docs/recon/replica-ready-685-anm-export.md` 记录 `l807_07.anm` 只读解析与导出物；H1/H2/H3 全部 `verified`（限本卡覆盖）。
- 导出：`l807_07.anm.gltf` 32,715 B / `l807_07.anm.manifest.json` 14,487 B，写入 `%TEMP%\lxg-replica-ready\lxg685\`；51 节点 / 1 动画 / 35 通道（translation 10、rotation 25）/ 735 关键帧 / 21 帧；`ORIGINAL_PAYLOAD_FILES_WRITTEN: 0`。
- 独立验证：Khronos glTF Validator 2.0.0-dev.3.10 `errors=0 warnings=0 infos=51(NODE_EMPTY) hints=0`；Node.js v26.13.1 独立解码与独立源解析的计数、帧数、tick span、times/pos/rot 哈希全部一致，`ANM_VERIFY: PASS`（exit 0）。
- 边界：未进入批量提取、未运行游戏/编辑器、未改研究区与 `Docs/blockers.md`；`BLK-001`/`BLK-002` 保持 open 未修。
- 完整证据：`Docs/recon/replica-ready-685-anm-export.md` / `Docs/NEXT-SESSION.md` 第 729 节。
