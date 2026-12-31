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

## 8. 逐对象 hide/show 实测 + 来源条目哈希 + 地面材质（2026-12-31 01:05，owner m00566）

**触发**：owner 要求不要只查 103.stm/103.map/103.hfl，按对象/材质分组用隐藏对比定位截图里两条纵向路缘，确认 `MX_LZ_103_DOOR00` 没被误当路缘，区分 CN2025 与 2026，Map.pak 锁说清哪步 blocked，并核查地面材质贴图是否也不对。

### 8.1 逐对象隐藏对比（实测，编辑器内只读临时隐藏，结束已还原 hide=[]）

- 基线（`Saved/AgentScratch/lxj851_login_base.png`，相机 loc (19621.267,-896.823,419.001) pitch 5.916 yaw -98.946）：正对牌坊广场，粉色龙纹石板 + 两条纵向浅色路缘 + 段端石墩，与 owner 截图同场景。
- 只隐藏 `MX_LZ_58_EVENT_WALL01`（`lxj851_login_hide58.png`）：**两条路缘与段端石墩完全消失**，牌坊、树、角色、地面不变；仅余两条深紫细线。→ 路缘几何 = `MX_LZ_58_EVENT_WALL01`（固定源 `103.stm` 的 `58_event_wall01`），原版事实 + 实测。
- 只隐藏 `MX_LZ_103_DOOR00`（`lxj851_login_hidedoor00.png`）：仅牌坊中央两扇红门消失，路缘原样在。→ `MX_LZ_103_DOOR00` 是牌坊门板，**不是**路缘；此前把隐藏门板当成定位路缘的设想已排除。
- 隐藏 `MX_LZ_103_DOOR00 + 103_WALL00 + 103_HOUSE00`（`lxj851_login_hidedoor00_wall00_house00.png`）：牌坊两翼建筑/围墙消失，路缘仍在。
- 俯视相机（loc (18980,-1500,1500) pitch -88 yaw 90）同一组：`lxj851_top_base.png` 基线；`lxj851_top_hide58.png` 路缘全消失；`lxj851_top_hidedoor00.png` 与基线一致；`lxj851_top_hideterrain.png` 地面 `MX_LZ_103_TERRAIN` 消失后只剩路缘悬空。
- 隐藏后残留的两条深紫细线归因（导入器推断，对照 8.3 贴图原始 DDS）：HFL tile table 在路缘位置用 `tile_103_floor02`/`tile_103_floor03`，这两张源 DDS 自身右侧画有深紫竖带（见 8.3）；路缘几何正常盖在其上，隐藏路缘后露出的紫线是**原版贴图自带**，不是缺失几何、也不是阴影。
- 临时脚本：`Saved/AgentScratch/lxj851_set_hide.py`（set_is_temporarily_hidden_in_editor）、`lxj851_hide_shot.py`（CaptureViewport 临时相机，不改编辑器相机；每次结束恢复 hide=[]）。编辑器 PID 5652，世界 `/Game/Maps/L_CharSelect`（62 actors），未改任何资产。

### 8.2 来源条目 / PAK / 哈希（固定源 CN2025 实测，只读）

- 固定源 `C:\Users\tk\Desktop\moxiang-study\client\Map.pak`：size=637,009,180，sha256 `35ef6454d64eaa1c1edd3362e9571ca209327793d5e64c18a3d10ba4942d6899`（stated 4381 条）；`Tools/read_2026_pak.py --pak <Map.pak> --match "103.*" --out Saved/AgentScratch/d40b_pak2025_map_103.json`：
  - [286] `103.stm` payload=1,963,870 sha256 `44206aa07b1887058344a6cc481348eb3087a53225606c33393e08ef572bd074` → 路缘几何 `58_event_wall01`（Object4440 + Object4441）出处。
  - [283] `103.hfl` 1,184,392 sha256 `60333632dc3326728014b61d4a530d6f3d6c53ac62601606b706b35b236e45c9`；[285] `103.map` 5,577 sha256 `dd71cb72fc44b202ad341f7565cc09fb4cd06ce7690b6c8ccb49a7de856aa4ab`；[287] `103.vch` 1,115,136 sha256 `95a7a6d549d5cd07f5c9e0ce4b127d231ca8270fa2162fd2fec4f52482beed06`；[288] `103.vcl` 189,420 sha256 `3549ce54e45284d782f6988ede8eee79c5dffe64d447f09750ad3e359768cf4e`；[284] `103.lm` 0。
  - `--match "*58_event_wall01*"`（`d40b_pak2025_map_58.json`）：[1154] `58_event_wall01.dds` 43,816 sha256 `bfc019f32f99549ad6aae86d8420b112610c8d935158467119c278daf70d96a8`；研究区已提取副本同名同大小同 sha256。
- 材质贴图同源：编辑器只读探针 `d40b_mat_inst.py`（`Saved/AgentScratch/d40b_mat_inst.json`）→ `MX_LZ_58_EVENT_WALL01` 的材质 `M_LZ_103C_58_EVENT_WALL01` 是 MaterialInstanceConstant，parent `/Game/Moxiang/M_LZ_103C_ARCH_Baked`，BaseTex override = `/Game/Moxiang/58_event_wall01`（即上条固定源 DDS），Gain=1.0。→ 路缘几何与贴图都是固定源同一资产，没有借用 2026、没有借用他物。
- 其他固定源 PAK 扫描（`Saved/AgentScratch/d40b_other_paks.py` → `d40b_other_paks.json`，patterns 103.* / 103_* / 103* / *58_event_wall01* / *event_wall01*）：Character.pak 7102 条、Effect.pak 1729、monster.pak 3235、NPC.pak 422、Pet.pak 619、Titan.pak 264 全部 matched=0；只有 Map.pak matched=28（上述 103.* 6 条 + 22 个 `103_*.dds/tif` + `58_event_wall01.dds`）。→ 固定源里与路缘相关的条目只在 Map.pak。
- 2026 版 `C:\MoyoI\新墨香\Map.pak`（size 676,286,092）：**只读打开仍 blocked**——`PAK_BLOCKED ... PermissionError [Errno 13] Permission denied` exit=3，`MHClient-Connect.exe` pid 19040 仍在运行；未尝试绕过/提权/复制。因此“2026 版 103 条目是否与 2025 相同/有差异”**未查明**，不是“2026 无此资产”。已能读的 2026 散文件：`Resource\Map\103.ttb` sha256 `DB0E7911…` 与 2025 相同、`Map103.bmhm` sha256 `245B9CB4…` 与 2025 相同（仅地图元数据，不代表 Map.pak 内容）。
- 归属：原版事实（固定源条目/哈希/隐藏实测）；导入器推断（紫线来自源瓦片贴图）；2026 Map.pak = blocked / needs_owner。

### 8.3 地面材质贴图核查（实测，回应 owner“地面材质贴图可能也不对”）

- 素材链哈希（`Tools/prepare_103_ground.py` 内置校验、`Saved/CharMakeGround/ledger.json`）：103.hfl `60333632…`、103.vch `95a7…`、tile_58_00.dds `aaa54614…`、tile_103_floor01.dds `197ffa47…`、floor02 `0b993eac…`、floor03 `b37d1251…`；产物 atlas sha `dfb7bd26…`(512×512，4 个 64×64 瓦片 slot0..3)、index `238ba4af…`(256×256)、macro `6cda5377…`、shade `ecc5bbfa…`(513×513)。均通过内置 sha 校验，未漂移。
- 源 DDS 解码均值：tile_58_00 (134,131,116) 为灰石（slot0，64135 cells，登录画面不可见）；tile_103_floor01 (184,155,149) 粉灰龙纹石板；floor02 (159,136,138) 右侧约 1/3 有深紫竖带；floor03 (184,155,149) 右缘也有深紫竖带。见 `Saved/AgentScratch/d40b_tile_*_x8.png` 与 `d40b_tiles.py`。
- HFL 选片（256×256 tile table，登录相机可见区 x88..101 / z3..11）：col93=slot2、col95=slot3（各 16 cells 全域，可见区各 9），其余=slot1；可见区计数 {slot1:108, slot2:9, slot3:9}，方向全 0。slot2/3 的列正好压在路缘石下方，紫带与路缘对齐 → 选片与参考截图（路缘外侧细暗线）一致。注：报告 L103 写“可见区都落在 slot1”不精确（漏了路缘下方 18 格 slot2/3），但不影响结论。
- 材质实测（`Saved/AgentScratch/d40b_material.py` → `d40b_material.json`）：`/Game/Moxiang/M_LZ_103_GroundTile` 当前 `shading_model=MSM_UNLIT`、OPAQUE、SURFACE、two_sided False、70 expressions、4 个 TextureSample 引 `T_LZ_103_GroundAtlas/Index/Macro/Shade`；贴图 512×512 TC_DEFAULT sRGB / 256×256 TC_HDR Linear Nearest / 256×256 sRGB / 513×513 TC_HDR Linear，与导入记录一致。`T_LZ_103_GroundAtlas` 贴图内容（`ground_103_atlas.png`）四格与源 DDS 对应。
- **文档/状态不一致（必须修）**：`Docs/reports/LXJ-741-login-ground-and-sign.md` L102 写“Unlit 试验无效，已回滚 DefaultLit”，但后续提交 `f552e467`（12-31 00:33，`Tools/build_charmake_ground.py` 注释 L57–63 `"unlit": True`）又把 103 地面材质建为 UNLIT（烘焙 shade 走 Emissive），当前编辑器实测确实是 UNLIT。→ 报告 L102/L105 过时（L105 的“固定 103 载荷无几何”也已被 D40 撤销）。是否应回 DefaultLit 或保持 UNLIT：**未查明/待对照**，需要原客户端同视角参考图或授权运行原客户端才能裁；本轮不改材质。
- 结论（带盲区）：地面贴图/选片/shade/材质绑定数据层均与固定源一致（查了什么：DDS 像素、HFL 索引、ledger sha、材质/贴图只读属性；盲区：未启动原客户端逐像素对比最终渲染，UNLIT vs DefaultLit 的视觉对错未定）。
- 复现：`py Saved/AgentScratch/d40b_tiles.py`、`bash Tools/uepy.sh Saved/AgentScratch/d40b_material.py`、`bash Tools/uepy.sh Saved/AgentScratch/d40b_mat_inst.py`、`py Saved/AgentScratch/d40b_other_paks.py`；隐藏对比 `py Saved/AgentScratch/lxj851_hide_shot.py login`。

### 8.4 下一步 / 待 owner

- 路缘无需补缺、无需改几何/材质：固定源 `103.stm` 的 `58_event_wall01` 早已在 `L_CharSelect` 正常显示（hide-test 已证）；D40 维持，D39 撤销。
- 2026 `Map.pak` 只读比对仍 blocked（`MHClient-Connect.exe` pid 19040 持有文件；关闭原客户端进程/退出登录器需 owner 决定，不绕过）。
- 地面：文档 stale 行（LXJ-741 L102/L105）待改；UNLIT 是否与原客户端一致需 owner 授权运行原客户端或提供同视角参考截图（`needs_owner`）。不改共享 master、不改原资产。

## 9. 2026 Map.pak 解阻后只读全量比对（2026-12-31 11:10，owner「继续」，原资产修改：否）

- **解阻**：`py Saved\AgentScratch\check_lock.py` → `MHClient-Connect.exe` / `MHExecuter.exe` / `MHAutoPatch.exe` 都不再运行，2026 安装根 7 个 `.pak` 全部 `OPEN OK`（Map.pak 676,286,092，head `0100000092110000`）。本卡 blocked 解除；全程只读，不复制、不改包、未启动原客户端。
- **版本**：`C:\MoyoI\新墨香\MHVerInfo.ver`（21 B）文本 `CNMX26122301 15090101`。Map.pak 容器内**没有** `MHVerInfo.ver` 条目（探针 `version_entry=None`）——原卡验收里“打印 VERSION: …”来自独立文件，不是 pak 条目。

### 9.1 两版 Map.pak 容器事实（只读，`Tools/read_2026_pak.py`）

| 项 | 固定源 CN2025 | 2026 已装版 |
| --- | --- | --- |
| 路径 | `C:\Users\tk\Desktop\moxiang-study\client\Map.pak` | `C:\MoyoI\新墨香\Map.pak` |
| size | 637,009,180 | 676,286,092 |
| sha256 | `35ef6454d64eaa1c1edd3362e9571ca209327793d5e64c18a3d10ba4942d6899` | `586198911242f72fe7b5d7a647c1b7210d84023eb4d7ca2ce55a1c7038501602` |
| entries | 4381 | 4498 |
| 容器 | 92 B 头 / 32 B 记录头 / 精确到 EOF | 同布局，解析通过（exit 0） |

报告文件：`Saved/AgentScratch/lxj743_probe_2026_map.json`、`lxj743_probe_2025_map.json`（14 条匹配项含 payload sha256）；全条目 payload 哈希 `lxj743_fulled_2026_map.json`、`lxj743_fulled_2025_map.json`；diff `lxj743_inventory_diff.json`、`lxj743_inventory_diff_full.json`。

### 9.2 103.* / 路缘 / 登录相关 14 条：两版 payload SHA-256 全一致

| 条目 | 大小 | payload sha256 | 2026 idx | 2025 idx |
| --- | --- | --- | --- | --- |
| 103.hfl | 1,184,392 | `60333632dc3326728014b61d4a530d6f3d6c53ac62601606b706b35b236e45c9` | 247 | 283 |
| 103.lm | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 248 | 284 |
| 103.map | 5,577 | `dd71cb72fc44b202ad341f7565cc09fb4cd06ce7690b6c8ccb49a7de856aa4ab` | 249 | 285 |
| 103.stm | 1,963,870 | `44206aa07b1887058344a6cc481348eb3087a53225606c33393e08ef572bd074` | 250 | 286 |
| 103.vch | 1,115,136 | `95a7a6d549d5cd07f5c9e0ce4b127d231ca8270fa2162fd2fec4f52482beed06` | 251 | 287 |
| 103.vcl | 189,420 | `3549ce54e45284d782f6988ede8eee79c5dffe64d447f09750ad3e359768cf4e` | 252 | 288 |
| 58_event_wall01.dds | 43,816 | `bfc019f32f99549ad6aae86d8420b112610c8d935158467119c278daf70d96a8` | 1118 | 1154 |
| flower00.dds | 11,048 | `6ce55100d73f1c1c9b28885aaab339b592f61fb4007e4857fb54712e4768555c` | 1599 | 1635 |
| login.hfl | 1,100,636 | `5ca405c360049f02df2ac0330ccdeefc4a15ad8a497d9ab1bd757fe1011475e5` | 1892 | 1928 |
| login.lm | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | 1893 | 1929 |
| login.map | 247 | `266a9e93a920dadf8b8b668831702f515982ad59b80e96a33a8086048da45f1c` | 1894 | 1930 |
| login.stm | 842,142 | `d78dac820c6d032aafeec61d3753574cddde7e1b851b8bebea9f5d6479a35d49` | 1895 | 1931 |
| login.vch | 1,115,136 | `96767e7b73576ae5e41f9297d82106673c45c011e737732de5e6bc33cdea68f3` | 1896 | 1932 |
| login.vcl | 80,524 | `3f49ed45deaad7de6ed298ac460c15cf7f6f8225121a7e75026c618f71524854` | 1897 | 1933 |

### 9.3 全量 inventory diff（`Saved/AgentScratch/lxj743_diff_full.py`）

- 共享 4381 条：payload SHA-256 全量逐条比对 **4381/4381 一致，mismatch 0**。
- 2026 独有 117 条（2025 独有 0 条），合计 39,270,477 B，**全部是圣诞活动资源**：`xmas*` 72、`xmas17_*` 39、`xmas01_*` 4，另有 `1_xmas_roof_warm.map`、`17_xmas_roof_warm.map`；无 103/登录相关条目。
- 结论：2026 Map.pak = 固定源 Map.pak + 117 条 xmas 圣诞活动资产（共享条目字节级相同）；**103 与 login 均无版本差异**。

### 9.4 结论（本卡收口）

- **103 路缘**：2026 `103.stm` 与固定源完全相同，同样只有 `58_event_wall01` 路缘几何（早已导入为 `MX_LZ_58_EVENT_WALL01` 并在 `L_CharSelect` 可见，见 §8）。不存在“2026 补充几何”需要导入；D38 补缺机制保留但无适用项，D40 维持（路缘 = 固定源 `103.stm` 的 `58_event_wall01`）。
- **登录资源**：`login.hfl/lm/map/stm/vch/vcl`、`flower00.dds` 2026 与固定源逐字节相同；2026 参考图与固定源 103 登录呈现的差异（浅灰光滑石板、密集亮粉飘落花瓣）**不在 Map.pak 的 103/登录条目里**。可能来自其它 PAK（Effect 等）或运行时/活动（2026 独有 xmas 资产）差异，**未查明**，不写成已验证。
- **归属**：原版事实（两版 Map.pak 只读条目哈希）；只读消费，未改任何原资产。
- **盲区**：Character/Effect/monster/Pet/NPC/Titan.pak 未比对；117 条 xmas 资产只记录名称/大小/哈希，未解析语义、未导入；未启动原客户端。

### 9.5 复现命令与期望

```powershell
py Saved\AgentScratch\check_lock.py
# 期望：7 个 pak 全 OPEN OK（Map.pak len 676286092 head 0100000092110000）
py Tools\read_2026_pak.py --pak "C:\MoyoI\新墨香\Map.pak" --match "103.*" --match "login.*" --match "flower00*" --match "58_event_wall01*" --out Saved\AgentScratch\lxj743_probe_2026_map.json
# 期望：exit 0；SHA256: 586198911242f72fe7b5d7a647c1b7210d84023eb4d7ca2ce55a1c7038501602 size=676286092
#       ENTRIES: declared=4498 matched=14 matched_bytes=7651944；14 条 payload sha256 与 lxj743_probe_2025_map.json 一一相同
py Saved\AgentScratch\lxj743_diff_full.py
# 期望：shared_entries 4381；shared_payload_hash_equal 4381；shared_payload_hash_mismatch 0；
#       only_in_2026 117；only_in_2025 0；only2026_all_xmas true
```
