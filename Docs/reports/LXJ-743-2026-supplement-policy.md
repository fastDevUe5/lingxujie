# LXJ-743：2026 已装版“按需补缺”口径落地 + 103 灰石路缘只读比对阻塞记录

- 日期：2026-12-31（Asia/Shanghai）
- 依据：owner 指令 m00148（00:50 收到）；`DECISIONS.md` D38（修订 D37）
- 原资产修改：无。未改原客户端、未改任何 `.pak`、未启动/关闭原客户端、未联网。

## 1. 口径（owner m00148 原文要点）

> “同意按需以 2026 已装版补缺，但主基准仍为固定源 CN2025。固定源缺失的 103 灰石路缘，允许只读读取 2026 版 Map.pak 对应条目做差异比对与补充导入；每条记录来源 PAK/条目/SHA-256/版本，报告中单独列为‘2026 补充项’，不写成固定源 verified。…不造替身、不改原资产、不跨版本移植原包。”

落地（D38）：

| 项 | 2026-12-31 00:50 之前（D37） | 现在（D38） |
| --- | --- | --- |
| 主基准 | 本机已装 2026 版客户端（唯一基准） | **研究区固定源 CN2025** |
| 2026 版角色 | 唯一复刻基准 | **按需补缺来源**（仅固定源缺失项，owner 授权后只读比对与补充导入） |
| 补充项写法 | — | 报告中单独列“2026 补充项”，每条带来源 PAK / 条目 / 大小 / SHA-256 / 版本；**不写成固定源 verified** |
| 红线 | 不改原资产、不绕过保护、运行/联网 needs_owner | 不变（+ 不造替身、不跨版本移植原包） |

已改文件：`AGENTS.md`（原作资产约束 1/3 + 产品目标第 1/3/4 条）、`Docs/DECISIONS.md`（D37 标注被 D38 修订、新增 D38）、`Docs/workflow/current.json`、`Docs/tasks/LXJ-743.md`。

## 2. 当前阻塞状态（实测，2026-12-31 00:51 / 首次 00:50）

- `MHClient-Connect.exe` pid 19040 仍在运行（`C:\MoyoI\新墨香` 客户端连接进程，占用所有 pak）。
- `Tools/read_2026_pak.py` 以 `rb` 只读打开 `C:\MoyoI\新墨香\Map.pak`：`PermissionError [Errno 13]`，输出 `PAK_BLOCKED`，exit 3（不重试、不绕过）。
- `py Saved\AgentScratch\check_lock.py`：7 个 2026 `.pak` 全部 `OPEN FAIL PermissionError [Errno 13]`。
- 有界搜索（`C:\MoyoI`、桌面、Downloads、Documents、研究区）只找到安装根 7 个包与研究区 CN2025 7 个包，**未见 owner 提供的 2026 只读副本**。
- 结论：**103 灰石路缘的 2026 版只读比对仍为 blocked / needs_owner**。解阻条件：owner 关闭原客户端（含 `MHClient-Connect.exe`）或提供 `Map.pak` 只读副本并告知路径。

## 3. 只读探针 `Tools/read_2026_pak.py`（新增，未验证 2026 容器）

- 只读：源 `.pak` 仅以 `rb` 打开；`PermissionError`/`OSError` → `PAK_BLOCKED`/`PAK_ERROR`（exit 3/2），不绕过；容器结构不符 → `PAK_FORMAT_ERROR`（exit 4）。
- 容器规则沿用研究区 `Tools/pak.py` 已记录的 CN2025 SS3D 布局（92B 包头、32B 记录头、精确到 EOF）。
- 输出：PAK 整体 SHA-256 / 大小 / mtime、`MHVerInfo.ver` 条目与文本、匹配条目（名/序号/偏移/大小/payload SHA-256），可 `--extract` 把匹配项复制到工作区（不动源）。
- 验证 1（工具自身，CN2025 研究区 `NPC.pak`，PATH 中 `py`）：
  `py Tools\read_2026_pak.py --pak "C:\Users\tk\Desktop\moxiang-study\client\NPC.pak" --match "*.chx"` → 输出 `ENTRIES: declared=422 matched=79 matched_bytes=7058`（容器解析通过）。
- 验证 2（2026 Map.pak）：`py Tools\read_2026_pak.py --pak "C:\MoyoI\新墨香\Map.pak" --match "103.*" --out Saved\AgentScratch\lxj743_probe_2026_map.json` → `PAK_BLOCKED … PermissionError [Errno 13]`，exit 3；报告 `result=BLOCKED`。
- 盲区：2026 版 pak 是否与 CN2025 同容器布局**未验证**（被锁），格式不同会如实报 `PAK_FORMAT_ERROR`。

## 4. 既有事实（固定源，引用不改写）

- 固定源 CN2025 103 无灰石路缘几何（`103.stm` 20 组、`103.map` 36 对象、`103.hfl` 高度全 0、tile index 无路缘槽）→ 记“固定源无此几何”，参考来自 2026 live 客户端；blocked 于不造替身/不跨版本移植。见 `Docs/reports/LXJ-741-closeout-2026-12-31-round7.md`。
- 2026 版本串：`MHVerInfo.ver` = `CNMX26122301 15090101`（`Docs/reports/LXJ-742-installed-2026-baseline.md`）。2026 `Map.pak` 大小 676,286,092，mtime 2026-12-18 13:42:40（固定源 CN2025 `Map.pak` 637,009,180，2024-10-28）。

## 5. 解阻后要做的第一步

```powershell
py Saved\AgentScratch\check_lock.py
py Tools\read_2026_pak.py --pak "C:\MoyoI\新墨香\Map.pak" --match "103.*" --out Saved\AgentScratch\lxj743_probe_2026_map.json
```

期望：`OPEN OK` / exit 0，打印 `VERSION: CNMX26122301 15090101` 与 `103.*` 条目清单；有路缘几何则再做与固定源逐项差异比对，报告单列“2026 补充项”，是否导入等 owner 确认。

## 6. owner m00309（2026-12-31 00:52）地面问题处理口径 —— D39

> “地面问题按此处理：固定源 103 无灰石路缘记为‘2025 无此几何’；2026 版若有，作为‘2026 补充几何’只读提取并导入，报告中明确版本来源。若 2026 也没有，则如实记录无此几何，不再猜替身。”

| 情形 | 处理 |
| --- | --- |
| 固定源 CN2025 103 无灰石路缘（已实测） | 记 **“2025 无此几何”**（与 D38 的“固定源无此几何”同义，地面问题用该写法） |
| 2026 版 103.* 有该几何 | 作为 **“2026 补充几何”只读提取并导入**，报告明确版本来源：PAK 路径、条目名、大小、payload SHA-256、版本 `CNMX26122301 15090101`，列“2026 补充项”，不写固定源 verified |
| 2026 版也没有 | 如实记录 **“2026 也无此几何”**，不猜替身、不用占位资产 |

00:53 复测：`MHClient-Connect.exe` pid 19040 仍在运行；2026 `Map.pak` 只读打开仍 `PermissionError [Errno 13]`（exit 3），故 2026 版是否有该几何仍**未查明 / blocked / needs_owner**。

## 7. 更正（2026-12-31 01:00，owner m00353，DECISIONS D40）：103 灰石路缘是固定源几何，不是缺失项

- **触发**：owner 00:53 贴出编辑器截图（粉色龙纹石板 + 两条纵向浅色路缘石条带 + 段端石墩），原文“我在编辑器都看到了有固定源，你这不打胡乱说吗？”。
- **现场只读核查（原版事实）**：
  - 打开编辑器里当前关卡（`/Game/Maps/L_CharSelect`，62 个 actor）列清单：`MX_LZ_58_EVENT_WALL01` 存在，mesh `/Game/Moxiang/SM_LZ_103C_58_EVENT_WALL01`，material `M_LZ_103C_58_EVENT_WALL01`，loc=(18980,-1530,1)。
  - 解析固定源 `103.stm`：`58_event_wall01` 由 `Object4441`(128 顶点) 与 `Object4440`(128 顶点) 两半组成。
  - 对 `58_event_wall01` glTF 逐连通块：256 顶点 / 64 个 4 顶点四边形 = **两根纵向路缘石条带**（x∈[187.37,187.71]、[191.90,192.25]，宽 0.34–0.39m，y∈[-0.09,0.07] 高约 0.16m，三段各约 10m：z∈[-31.24,-20.98]、[-20.43,-10.18]、[-9.62,0.63]）+ **段端石墩**（加宽 x∈[187.32,187.76]、[191.85,192.29]，y∈[-0.10,0.11]，长约 0.93m，位于每段两端）。两条路缘相距约 4.53m，与 owner 截图完全一致。
  - 纹理方向：`Tools/prepare_creation_scene103_arch.py` 记录 58 为 raw UV（`RAW_UV_SLUGS` 含 `58_event_wall01`），`raw -> light wall rows`（浅色）。
- **归属**：原版事实（固定源 `103.stm` = `58_event_wall01`，早已导入并摆在 `L_CharSelect`）；导入器推断（此前把它读作“远处地平线细长条带 / event wall”，未识别为 103 路缘石）。
- **更正内容**：§4 的“固定源 CN2025 103 无灰石路缘几何”与 §6 D39 ① 的“记为 2025 无此几何”**撤销**；“103.stm 20 组 / 103.map 36 对象不含路缘”是误判（20 组里第 20 组就是它）。D38 的补缺机制保留，但 **103 路缘这一首例撤回**：固定源已有，禁止用 2026 版载荷替换/补“缺失”。2026 `Map.pak` 只读比对仍 blocked/needs_owner，仅作**版本差异核对**，不再是路缘存在性的前提。
- **用户可见文件**：`MX_LZ_58_EVENT_WALL01` 一直在关卡里可见——此前用 2026 参考截图对比时未认出它是固定源资产，是归因错误，不是资产缺失。
- 复现命令（编辑器内，只读）：`Saved/AgentScratch/lxj743_level_actors.py` → `MX_LZ_58_EVENT_WALL01` 行；`py Saved/AgentScratch/lxj743_one_components.py 58_event_wall01` → 64 块、路缘/石墩包围盒；`py Saved/AgentScratch/lxj743_mtl58.py` → `103.stm` 中 `Object4441`/`Object4440` 属于 `58_event_wall01`。
