# AGENTS.md — 灵虚界（LingXuJie）

任何 agent 进入本工程先读这一份。它是 CoinRush 项目验证过的约定，按本工程改写了名字。

## ⛔ 原作资产唯一真源与归因约束（2026-12-31 owner，最高优先；每张任务卡开工前先读）

**复刻主基准 = 本机已装 2026 版客户端 `C:\MoyoI\新墨香`（`CNMX26122301 15090101`；owner 2026-12-31 会话指令「要，基准选2026已装版」，见 DECISIONS D41，修订 D38）。研究区固定源 CN2025 降为“等价解码证据源”：与 2026 逐字节相同的条目（已证 `Map.pak` 4,381 条共享、`Effect/NPC/Titan` 全量零差异）可沿用其解码/提取证据；2026 独有条目（`Character +386` / `monster +23` / `Pet +17` / `Map +117 xmas*`）必须只读从 2026 包提取并单列“2026 差异条目”（记录 来源 PAK／条目／大小／SHA-256／版本），不得用 2025 载荷冒充。原版资产（`.mod`/`.anm`/`.tga`/`.chx`/`.bin`/`.pak`/地图/材质/贴图）是唯一真源；新客户端只做只读消费／确定性导入。跨版本不得混用：不得用 CN2025 载荷冒充 2026 版，也不得用 2026 版载荷冒充固定源；2026 独有条目不得写成固定源 verified。**

**全局路线与进度：`Docs/plans/replica-global-plan.md`（M0–M3 里程碑 + 证据三级 + 运行时观察协议）；唯一覆盖矩阵 `Docs/REPLICA-COVERAGE.md`（机器台账 `Docs/plans/replica-coverage.json`，门禁 `py Tools/replica_coverage.py --check`）；运行时观察申请 `Docs/plans/runtime-observation-checklist.md`。**

1. **禁止修改／替换原资产**：不得改原版载荷，不得造替身，不得冒充版本/基线。**允许只读消费 2026 版 `Map.pak` 等资产并记录来源 PAK／条目／大小／SHA-256／版本**（证据见 `Docs/reports/LXJ-742-installed-2026-baseline.md`）；固定源缺失项的补充必须在报告中单独列为“2026 补充项”。
2. **先归因再动手**：画面／行为／坐标／动画／UI 与参考不一致时，先归因到**导入器／消费端／坐标系／相机／光照／材质绑定／色彩空间／版本差异**，不得通过改原资产或换资产来“对齐画面”。
3. **基准里没有就如实记录**：固定源 CN2025 确实不存在的几何／资源，如实写“固定源无此资产”（地面/几何类 owner m00309 指定写法“2025 无此几何”）；2026 版只读可取得范围内确实不存在的，如实写“2026 版无此资产 / 2026 也无此几何”，不再猜替身。**不得用替身台基／占位资产冒充**，不得用 CN2025 固定源载荷冒充 2026 版，也不得用 2026 版载荷冒充固定源；跨版本差异必须标明，不得跨版本移植原包。**固定源缺失项按 owner 2026-12-31 m00148 / m00309：2026 版若有的，作为“2026 补充几何”只读提取并导入，报告明确版本来源（PAK/条目/SHA-256/版本）；2026 也没有的，如实记录无此几何，不再找替身。** **⚠️ 反例（D40）：103 灰石路缘不是缺失项 —— 它是固定源 `103.stm` 的 `58_event_wall01`（Object4440/4441），早已导入为 `MX_LZ_58_EVENT_WALL01` 显示在 `L_CharSelect`；此前“固定源无 103 路缘”是误判，已撤销。下“基准没有”结论前必须查遍全部导入组（含 58_event_wall01），并做隐藏对比截图，不得只凭“20 组/36 对象”就断言。**
4. **只读访问边界**：`Map.pak` 等原版资源只读访问允许，记录条目名／哈希；`PermissionError` 或保护边界标 `blocked`，**不得绕过、不得提权、不得修改原包**。
5. **共享资产默认不改**：共享 master／全地图材质／全局配置默认禁止修改；如确需修，只能在导入器／新客户端侧做局部映射，并记录证据（改了什么、影响哪些场景、为什么不能改共享层）。
6. **小事自主决定并记录；下列必须停**：运行原客户端、联网、绕过保护、改原资产 → 必须停下等 owner 批准。
7. **每条结论必须标注归属**：`原版事实` / `导入器推断` / `新客户端自定义`；没验证的不得写成 verified。
8. **任务卡强制字段**：卡头必须写 `> 原资产修改：`否``（或 `是` 并附 `owner 批准：<出处>`）。`py Tools/preflight.py` 对缺字段或“是”但无 owner 批准的卡判失败（`PREFLIGHT: blocked`）。

## 接续入口（轻量，2026-12-08 起；借鉴 Wuxia 的 current.json + 任务卡）

新会话、或人只说“继续”时，**按这个顺序读，不要通读 NEXT-SESSION**：

1. **`Docs/workflow/current.json`** —— 唯一“现在做什么”的机器可读真源：
   `status`、`last_completed`（含提交与验证）、`next_task{id,file,objective}`、`blocked`。
   `status: done` 时 `next_task` 为空、必须列 `next_candidates`（有序 scope + 依据）；选定下一张卡后
   才改成 `status: ready/in_progress/blocked` + `next_task`。`py Tools/next_task.py` 只读研究区
   dispatch，列 ready/blocked scope 与工程任务卡的对应关系（谁还没有卡）。
2. **`next_task.file` 指向的任务卡**（`Docs/tasks/<ID>.md`）：唯一目标、允许/禁止改的文件、
   可复制验收命令与精确预期、覆盖与盲区、止损条件。**卡是合同不是报告**：卡末结果 ≤5 行 +
   指向 NEXT-SESSION 节号，完整证据写 NEXT-SESSION／报告文件；卡头 `> 状态：\`...\`` 第一个反引号
   单词必须等于 `current.json.status`（`preflight` 检查必填小节、状态一致、验收有 fenced 命令块；
   卡头还必须有 `> 原资产修改：\`否\``（若 `是` 必须附 `owner 批准：…`，否则 `preflight` 失败）；
   完成提交时卡可以先改 `done`，随后 `handoff.py` 的指针提交把 `current.json` 改成 `done`）。
3. **`Docs/NEXT-SESSION.md` 最新一节**：先 `Select-String '^## '` 定位标题，再按行范围 read。
4. 任务卡点名的源码／文档，只读相关范围。
5. **全局进度**：`Docs/REPLICA-COVERAGE.md`（覆盖矩阵唯一进度真源；`py Tools/replica_coverage.py --check` 期望 `REPLICA_COVERAGE: PASS ...`）；路线以 `Docs/plans/replica-global-plan.md` 为准（M0–M3 里程碑 + 证据三级 + 观察协议）。

**规矩不变**：下面的硬规则、验收纪律、每块收尾写 NEXT-SESSION + `git commit` 全部照旧；
`current.json` 只是指针，不复制历史，**未提交的指针不算状态**。
收尾用一条命令：`py Tools/handoff.py --spec Saved/scratch/handoff.json` —— 它写 NEXT-SESSION 新节
（节号自动 +1）、重写 `current.json`、按 `preflight` 同一套规则校验，再提交
`Docs/NEXT-SESSION.md` + `Docs/workflow/current.json` 的指针提交；工作提交必须已经完成
（工作区不干净会拒绝）。spec 字段见 `Tools/handoff.py` 头注释。
`py Tools/preflight.py` 会检查 `current.json`、卡合同（必填小节／状态一致／验收命令块）、
`done` 时的 `next_candidates`、`blocked` 字段形状。
**批量资产规则（LXJ-464 实测）**：>12 条资产或整域导入/保存，先在编辑器内 ≤12 条 pilot，全量用
官方 `UnrealEditor-Cmd.exe -run=pythonscript`（关闭 GUI 编辑器）；GUI 编辑器批量保存会生成缩略图，
在 8 GB 卡上以 GPUCrash 挂掉（164 条处）。见 `Docs/tasks/TEMPLATE.md` 与 `Docs/WORKFLOW-CORE.md`。

## 产品目标与原型边界（2026-12-27 owner 确认，见 DECISIONS D28/D29；2026-12-30 owner 校准见下）

- **【2026-12-30 owner 校准，当前第一目标，最高优先】现阶段就是复刻原作客户端，验收标准是“跟原作一样”**：
  功能、流程、数值、UI、画面/镜头、操作手感都要对照复刻主基准（研究区固定源 CN2025；固定源缺失项按 owner m00148 只读 2026 版按需补缺并单列“2026 补充项”）；不得用“像不像原作不是验收标准”或
  “发行期去原作化”来削弱当前复刻验收，也不得自行把目标改成原创重实现、原创竖切片或只做规格提取。
  owner 已明确要求“校准目标锁定复刻跟原作一样的客户端”，后续会话不得再跑偏。
- **最终目标 = 低成本、高效开发出可独立发行、版权风险可控的新 3D 游戏产品**；复刻原作只是原型验证与技术复用手段。
- **“像不像原作”不是验收标准（仅适用于后续发行阶段，2026-12-30 校准后不再适用于当前复刻阶段）**：
  发行期才默认不再做像素级画面/镜头还原；当前复刻阶段按“跟原作一样”验收，不写“对齐参考图像素”只在发行阶段成立。
- **原型期可更多参考原作的功能、流程、数值、数据结构与操作手感**，用复刻基准（固定源 CN2025 + 单列的 2026 补充项）做对照；但最终美术、名称、Logo、
  UI、文本、音效、代码必须原创、采购或明确可商用。原型原素材只放在隔离的原型区并在清单登记来源/授权/替换状态；
  发行包不得含原作素材或未清除的原作标识。
- **版权风险如实披露**：工具与文档可以登记来源、做替换门禁与审计，但不能代替法律意见，不得向人承诺“法律零风险”。
- 资产/关卡改动优先做数据驱动、可批量替换的结构；不再为了“更像”而改动已验证的 UV/镜头/数值基线。

## ⛔ 最高优先级硬规则（2026-11-26 定，违反过多次，不再容忍）

**0. 【2026-12-01 人新增，最高优先】实现任何功能一律用 UE5 官方推荐做法。**
研究区、旧文档、别人的示例**只提供参照（数值/素材/行为）**，**不能作为实现方式的依据**。
开工前先回答三个问题并写进块记录：
1. 官方为这件事提供的机制是什么？（**引擎源码 → 官方文档 → 实测**，顺序见硬约束 0）
2. 它官方叫什么（类/函数/资产类型）？给出源码位置（文件:行）；
3. 我们现在的做法与它差在哪？**按官方的改，不按"能跑就行"的改。**

**已知必须按官方的几处（本工程现状 → 官方做法）：**

| 领域 | 现在 | 官方做法 | 源码位置 |
| --- | --- | --- | --- |
| 界面 | `AHUD` + Canvas 手绘（`ALXJHUD`/`ALXJCharMakeHUD`） | **UMG**（`UUserWidget`）；要在场景里可见就用 `UWidgetComponent` | `UMG/Public/UserWidget.h`；`UMG/Public/Components/WidgetComponent.h:338/:344` |
| 输入 | `APlayerController::IsInputKeyDown` 逐帧轮询 | **Enhanced Input**（`UInputAction` + `UInputMappingContext` + `UEnhancedInputComponent`） | `EnhancedInput/Public/EnhancedInputComponent.h`；`InputAction.h`；`InputMappingContext.h` |
| 数据表 | 脚本生成 C++ 数组头（`LXJCreationData.h`/`LXJCharMakeOptionsData.h`） | **`UDataTable` + `FTableRowBase`**，或 `UPrimaryDataAsset` | `Engine/Classes/Engine/DataTable.h` |
| 分部件（发型/脸/武器） | 手工 attach 骨头（已改为 leader pose） | **`SetLeaderPoseComponent`**（5.1 前叫 MasterPose） | `Engine/Classes/Components/SkinnedMeshComponent.h:1884` |
| 场景/流程 | 一图一 GameMode + `UGameInstanceSubsystem`（已符合） | 保留 | `WorldSettings.h:634`、`GameInstance.h:440` |
| 角色预览 | 独立关卡 + 相机（符合）／需要嵌界面时 | `SceneCaptureComponent2D` → RenderTarget | `Engine/Classes/Components/SceneCaptureComponent2D.h:80/:288` |

**做地图/关卡相关的活，先读 [Docs/MAP-RECONSTRUCTION-SOP.md](Docs/MAP-RECONSTRUCTION-SOP.md)。**

**逆向/格式/素材的问题，去研究区查，不要在工程里重新分析：**
`C:\Users\tk\Desktop\moxiang-study\AGENTS.md` + `Docs\capability-report.md`。
研究区有自己的 git 和自己的规则（不碰 UE、不碰 MCP）。**两个工作区单向：研究 → 工程。**

1. **编辑器：可以自己启动，不许擅自关闭。**
   启动/重启用 `Tools\EditorGuard.ps1 -Action restart`（会等到 MCP 8000 端口就绪）；
   自检用 `-Action check`；重建用 `Tools\RebuildInEditor.ps1`（编辑器内重建）；
   验证用 MCP `StartPIE`。**关掉前必须问一句**——人可能正开着看画面。
   编辑器没开不是"待办"，是**该启动的信号**：要跑重建/验证就直接拉起来，不用请示。
2. **绝对不许用 `Tools\RunGame.ps1` 做日常验证**——它第 144 行会 `Stop-Process` 掉编辑器
   再起游戏，这就是"编辑器老被莫名关掉"的真凶。只有人明确说要整屏截图时才用。
3. **绝对不许改编辑器和内容浏览器的尺寸/位置。**
   - **每次 `EditorGuard -Action restart` 之后必须跑 `Tools\SetupLayout.ps1`** ——
     重启拉起来的编辑器默认是**最大化**的，不跑就等于改了尺寸（2026-11-26 又犯过一次）。
   - 布局：编辑器 `0,0 1494×864`、内容浏览器 `0,870 1494×516`、聊天 `1500,646 1040×740`。
   - 任何时候发现窗口不对，**只跑 SetupLayout，不要手动拖拽、不要最大化、不要双击标题栏**。
   - 截图前也跑一次，确保画面比例和平时一致。
3b. **每次操作结束，必须把编辑器视口恢复到默认观察位 —— 不许留在我自己的临时视角。**
   **人是一直盯着编辑器视口看的。我为了截图把相机挪到墙里、贴地、或地下，
   干完活就拍屁股走人，人打开就是一屏黑 —— 这是反复被批评的事。**

   **固定默认视角（兰州广场，正对红牌坊）：**
   ```
   位置 (8950, -6200, 3900)   yaw 0   pitch -2
   ```

   **⚠️ 必须用这个命令还原，不能用 CaptureViewport：**
   ```powershell
   powershell -ExecutionPolicy Bypass -File Tools\RebuildInEditor.ps1 `
       -Script Tools\reset_view.py -TimeoutSeconds 60 -WaitPattern 'VIEW: camera now'
   ```
   **`EditorAppToolset.CaptureViewport` 的 `captureTransform` 只对那一张截图生效，
   不改编辑器相机 —— 2026-11-26 犯过：截图好看，人的编辑器里还是黑的。
   真正改相机的是 `UnrealEditorSubsystem.set_level_viewport_camera_info()`，
   已封装在 `Tools/reset_view.py`。**

   **规则：**
   - **每批截图做完、或每次重建之后，最后一步必须跑 `Tools/reset_view.py`。**
   - 临时视角（墙内、地下、俯视 90°、极近距离）**只能用于这一次截图**，用完立刻还原。
   - **判断标准：如果人现在切到编辑器，看到的应该是一张能认出来的兰州街景。**
     看不清、发黑、全是墙 —— 就是没还原。


4. **一次只改一样**：改完 → `RebuildInEditor` → 读日志 → **MCP 截图** → 一句话结论 → 问下一步。
   **不许一口气改材质+布景+光照。**
5. **改坏了先还原到上一个可用状态**，不要在上一步的基础上继续试。
6. **用证据定位，不要猜**：先看 `Saved\Logs\LingXuJie.log` 的 `[LingXuJie]` 行和
   `Player ready at V(...)`，再读 `Source/LingXuJie/*.cpp`。同一个问题连试两次没成就停下重推。
   **宣告「工具/环境坏了」之前，先证明两件事**：调用真的执行了（日志有对应行）、前置条件满足
   （世界上下文 / 焦点 / 配置）。证明不了就记「未查明」，**不许写成「不好使」**。
   （2026-11-27 教训：截图 API 被判「不落盘」，实际是在编辑器世界调，截图要游戏视口；
   MCP「老超时」其实是 `level_ops` 每次重建跑三遍——都是调用方的错。）
   **读引擎日志用 MCP，不要打开「消息日志 / Message Log」窗口：**
   ```powershell
   '{"category":"","pattern":"LingXuJie","maxEntries":20}' | Set-Content Saved\mcp_args.json -Encoding ASCII
   powershell -ExecutionPolicy Bypass -File Tools\mcp.ps1 `
       -Toolset "EditorToolset.LogsToolset" -Tool "GetLogEntries" `
       -ArgsFile "Saved\mcp_args.json" -OutFile "Saved\mcp_log.txt"
   ```
   参数：`category` 留空=全部类别；`pattern` 正则（必填）；`maxEntries` 从末尾取几条。
   **开那个窗口会挡住视口、打断自动化点击，没有任何好处。**
   **检查方法**：`Tools\Status.ps1` 的 `windows:` 行必须是 `none`；出现 `message log` 就用
   `PostMessage(WM_CLOSE)` 关掉、再 `SetupLayout` 重排（机器检查，不靠记性，见 gotcha #124）。
7. **每一步都要给图片**，不要只描述。截图用 MCP `CaptureViewport` + `Tools\mcp_capture.py`。
8. **PIE 开着时建不了关卡**（`new_level -> False`），重建前先 `StopPIE`。
9. **每个块收尾必须更新 `Docs/NEXT-SESSION.md`**（写"做到哪、怎么验证的、下一步"），
   然后 `git commit`。**这是每个块的固定一步，不是"收工时"的判断**——
   判断会漏，清单不会。**上下文会被自动压缩，只有写进文件的东西才不丢。**
   别等人的提醒：一个块做完、验证完、截图完，就顺手写。
   **⚠️ 验证纪律**：写进文档 / 清单 / SOP 的操作步骤，后面必须跟一条
   **可复制的验证命令 + 期望输出**；当时没验证的标 `⚠️ 未验证`。
   **没有验证的步骤等于没写** —— `Docs/ASSETS.md` 第 7 节"已核实 / 待核"就是模板。
   **`Docs/NEXT-SESSION.md` 已分卷**：主文件只留最近 15 节，更早的在 `Docs/sessions/`。
   **手改要采集成 delta**（官方 5.8 PCG 的 manual editing / Data Overrides 模型，NEXT-SESSION 307/308）：
   在编辑器里挪/转/调灯之后跑 `bash Tools/capture_tweaks.sh`，差异写进
   `Assets/Map/hand_tweaks.json`（`generated` + `set` + **必填 note**），`build_level` 最后一步重贴。
   **不采集 = 下次重建就丢**；delta 不合法会让重建 **exit 4**；
   `generated` 与当前构建结果不符时打 `TWEAKS: BASE MOVED`（基线已变，要复核）。
   **新增/删除 actor 不走 delta**，必须写进构建器。
   **每次重建/长操作后跑 `bash Tools/log_scan.sh`，期望 `RESULT: 0`**（NEXT-SESSION 319）。
   它按"最后一次重建"切分、折叠 callstack、去重计数，并对照 `Assets/Map/log_allowlist.json`；
   白名单条目**带数量上限**，第 N+1 次仍然报警。**只能加"查清了的"**，查不清就写"未查明"。
9b. **重建是"清零重造"，不是"更新"；重建后必须看 MANIFEST 的 `LOST` 与 `CHANGED`。**
   `build_level.ensure_empty_level()` 在重建前会 `destroy_actor` 掉**场景里所有 actor**，然后只重造
   "代码里写了怎么造"的东西。**只存在于 `.umap` 里的（手摆的 actor、编辑器中手动改的显示属性）重建后一律不回**，
   而 `.umap` 现在**已经入库**（见硬约束 5 的例外 + `Tools/snapshot_scene.sh`），没回来的东西可以 `git checkout <commit> -- Content/Maps/LingXuJie.umap` 拿回文件，
   但**拿回文件不等于拿回意图**——下一次重建还会按代码重造（NEXT-SESSION 282/300）。
   - **"做完"= 写进 `Tools/build_*.py`，或写在资产属性上**；只在 `.umap` 里摆过 = 没做完；
   - 清单记录 **label / class / 位置 / 材质 / 解析后的 `BaseTex` / 灯参数**，重建后自动对账；
   - **`LOST` = 命令失败**：丢失清单写成 `Saved/level_manifest_lost.json`（为空时删掉），
     `build_level.sh` / `build_all.sh` 门禁它并 **exit 3**；有意删除用 `--allow-lost`，
     `--check-manifest` 可不重建只查上次；
   - **`CHANGED` = 必须逐条看**：外观变化（换材质/换贴图/改灯参数）写进
     `Saved/level_manifest_changed.json` 并由重建脚本打印。它不判失败（材质改动本来就合法），
     但**草地采到树皮就是这么漏的**——"名字、位置、类都不变、只换了贴图"；
   - **出现 `LOST` 必须当场处理**：要么承认是有意删除（写进提交信息），要么是回归、当轮修掉。
     不允许"下次再说"或"靠截图以后发现"。
10. **不再输出「断点卡片」**（2026-11-27 人明确说：不用每次回复末尾贴，
    只要能保证每次会话接上就行）。**接续只靠第 9 条**：把"做到哪 / 怎么验证的 / 下一步"
    写进 `Docs/NEXT-SESSION.md` 并 `git commit`。想临时看断点状态可以用
    `python Tools/breakpoint.py`，结果留在自己这边，不必贴进回复。
11. **人手动创建的文件，一律不许动 —— 包括桌面上看着像杂物的。**
   - 清理只清**我自己生成的**东西（日志、缓存、临时脚本、构建产物）。
   - 人的文件哪怕只有一行、哪怕名字叫「新建 文本文档.txt」，**也是他的东西**。
     看到有内容，**先说一句"这个我能收进工程吗"，等回答**，不要自己搬、不要自己删。
   - 2026-11-26 犯过：把人桌面上的 `新建 文本文档.txt`（9 个符箓名 + 一条边界规则）
     移进工程并删了原件，被明确批评。**已原样还原（233 字节校验一致）。**

12. **自动化的焦点规则（2026-11-26 23:00 人已放宽）：**
   **人明确说过："你在进行操作的时候可以优先抢占焦点。"**
   **所以 `RebuildInEditor.ps1`（激活编辑器 + 点控制台 + 粘贴 + 回车）从现在起是常规手段，
   可以放心用；不需要再为了"不抢焦点"绕路。**
   **但下面三条不变：**
   - **不许改编辑器和内容浏览器的尺寸/位置**（规则 3）；
   - **操作完必须把视口还原到默认观察位**（规则 3b）；
   - 能走 MCP 就不走键盘——不是怕抢焦点，而是 **MCP 更快、更不容易被对话框挡住**。

   **优先顺序（从上到下，能停在前一层就不要往下）：**

   | 优先 | 手段 | 为什么 |
   | --- | --- | --- |
   | **1** | **MCP 工具调用** | 跑在编辑器进程内，最快，不受对话框影响 |
   | **2** | **UI Automation 按名字点按钮** | 不依赖坐标 |
   | 3 | 控制台键入（`RebuildInEditor.ps1` / SlateInspector） | **已允许抢焦点**，但慢、会被模态框挡住 |
   | 4 | 坐标点击 | 仅当上面都不行，且日志里要明说 |

   **已修好的（2026-11-26）：**
   - `SetupLayout.ps1`：删掉 `SetForegroundWindow`，改用 `SWP_NOACTIVATE`；
     清理遮挡窗口从 `SW_MINIMIZE` 改为 `SW_HIDE`（后者不激活任何窗口）
   - `EditorGuard.ps1`：关崩溃报告器/恢复包，改成先 `PostMessage(WM_CLOSE)`，
     坐标点击只在 WM_CLOSE 无效时兜底

   **自查命令：**
   ```powershell
   python Tools/audit_focus.py
   ```
   **它会列出所有 `SetForegroundWindow` / `mouse_event` / `SendKeys` 的**调用**（自动排除 DllImport 声明）。
   新增脚本后跑一次。**

13. **清理是"到点算一次"，不是每块收尾都清。**（2026-11-27 定，工具 `Tools\Cleanup.ps1`）
   **默认只算不删，`-Apply` 才动手；每次 `-Apply` 会往 `Saved\cleanup.log` 追加一行。**

   - **触发**：`Saved` ≥ **1.2 GB** 或截图 ≥ **600 张** 时才算一次（脚本自己会报这两条）。
     **平时不用管**，更不要在每块收尾时顺手删——那会变成仪式，还会把证据删掉。
   - **白名单**：只动 `Saved\Screenshots`、`Saved\Logs`、`Saved\Autosaves`、`Saved\Crashes`、
     `Saved\Shader*`、`Saved\learn_ab*`、`Saved` 根目录的散件（txt/json/png/jpg/bmp/log）。
     **`Content / Assets / Binaries / Config / Source / Docs / Tools / .git` 一律不碰**；
     `Saved\Config`、`Saved\SaveGames`、`Saved\Collections` 也排除。
   - **保留**：14 天内的东西永远不动；截图另外保最新 120 张、日志保最新 15 个
     —— 那是文档里指着的证据。想立刻回收就调小 `-KeepDays`（脚本会先算给你看）。
   - **`Intermediate\Build`（约 4.2 GB）只能显式 `-IncludeIntermediate`**，且编辑器必须关；
     删一次 = 下次整编，**不要为了省几个 GB 日常清**。
   - **`.git\lfs`（约 5.5 GB）不在这条规则里**：要先 push 再 `git lfs prune --verify-remote`，
     是一次性、人拍板的动作。**没 push 就 prune = 删掉只在本地的资产，不可恢复。**
   - **一次性脚本不进 `Tools`**：新写的临时脚本放 `Saved\scratch\`（`Saved/` 不入库），
     `Tools` 只放会反复用的工具 —— 见 `Tools/README.md`。

0. **每一块开工前先做“资料调研”（人 2026-11-29 定，硬规则）**
   不先调研就动手 = 返工。做任何一块（角色 / 地图 / 特效 / 怪物……）前，先在研究区
   `C:\Users\tk\Desktop\moxiang-study` 把这一块的**完整信息**找齐：
   ① 客户端怎么定义它（如 `man.chx`）；② 具体哪些文件（模型/贴图/动画/表）；
   ③ 数量与命名规则；④ 现有文档里已经有的结论（不重复逆向）。
   **产出写成资料表**（例：`Docs/CHARACTER-ASSETS.md`），每条带出处 + 复现命令 + 期望输出；
   没验证的标 `⚠️`。然后才动手，并且动手时**对着表核对**。

0c. **任务开工前先过日志门禁（硬约束，2026-11-29 人要求）**
   每次执行任务前先跑 `py Tools/preflight.py`，它把两道门合成一个结论：
   日志（`log_scan.py`：硬失败 + 新错误/警告）与工作流（`audit_workflow.py`：违规模式 + 重启频率）。
   - **`PREFLIGHT: blocked` 就不许开新活**：先处理日志里报的问题，再做其他。
   - **处理方式优先官方：引擎源码（`Engine/Source`）→ 官方文档 → 实测**（与硬约束 1.0 一致）；
     用绕路掩盖不算解决；查不清就写“未查明”，不得写成“不好使”。
   - `pre-commit` 钩子同样会跑它；想知道现在阻在哪：`py Tools/preflight.py`（不加参数会列出问题）。

0d. **打包新鲜度门禁（硬约束，2026-12-26 LXJ-572 人反馈「启动后灯笼还是乱的」新增）**
   启动器 `进入游戏` 拉起的是 `Saved/Package/Shipping/Windows/...`（**烤过的旧副本**），不是编辑器里的
   `Content/*.uasset`。改了 Content 资产/关卡/配置/源码之后，**编辑器/PIE 对了不等于启动器对了**：
   **任何启动器/Shipping 验证之前先跑 `py Tools/check_package_freshness.py`**（期望 `PACKAGE FRESH`）；
   若是 `PACKAGE STALE` 就先关编辑器重烤：`py Tools/editor_restart.py --action close --reason "..."`
   → `powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping` → 重启编辑器
   （`EditorGuard.ps1 -Action restart` → `Tools\SetupLayout.ps1`）→ 重新载 L_CharSelect 复位相机。
   有「保存内容」模态框时用 CUA 读窗截图 → Tab 聚焦「不保存」→ Enter（不保存旧的脏标记）。
   最后必须**真启动打包客户端截图**才算验完（编辑器里看到的和启动器看到的不是同一份）。

0e. **同类问题全量表（硬约束，2026-12-27 人：「你是不是只改了部分，没改全……经验并没有起到作用」）**
   同一个根因通常有多个成员（同管线/同批纹理/同系列组）。**不允许只修用户点名的那一个、把剩下的
   叫「默认」**。逐次打补丁已连续漏掉 house00→door00/01→bukkung_01→wall00 四轮。
   - **先拉全类清单**（例：103 arch 实有 20 组，登记表 `Assets/Map/scene103/103_arch_uv_orientation.json`），
     每个成员一行：当前规则（raw / flip_v）+ 状态（`verified` / `default_unverified`）+ 证据。
   - **逐项用证据收口**：ray→命中物体→插值 UV→固定图源取样；hide-test 归属；字/结构/像素对照。
     没证据的只能写 `default_unverified`，汇报必须写「已验 N / 未验 M（名单）」，不得说成已验证。
   - **机器门禁必须跟着**：规则集合（`RAW_UV_SLUGS`）必须等于登记表 raw 集；`py Tools/audit_arch_uv.py`
     期望 `ARCH_UV_ORIENTATION: PASS (20/20 recorded; ...)`，`--strict` 在还有未验组时 exit 1。
     新增/修改规则集却没同步登记表 → 门禁 FAIL。
   - 教训只有变成「全类清单 + 每项证据状态 + 门禁」才算数；只写一条 retro 文字不算。

## 开工流程（新会话第一件事，读文件前不要动任何东西）

0. **`Docs/LEARNING-INDEX.md` —— 唯一入口。** 按"你要做什么"查到该读哪一篇。
   **不要凭记忆，不要重新推导已经写下来的结论。** 那份索引里还有一份"已掌握结论清单"，可以直接当速查表。
   **判断"某个功能有没有开"之前，先跑 `python Tools\audit_project_config.py`** ——
   它输出 92 个配置键 + 来源文件。两次判断错误（"Lumen 是零""107 个遗留资产"）
   都是**凭印象不读文件**造成的，见 gotcha #78。
1. 读 `Docs/DECISIONS.md` —— 已定的决策 + 已作废的条目（2026-11-27 方向重置过，先看文件头）。不要重新论证，不要"我觉得更好的方案"。
2. 读 `Docs/ASSETS.md` —— 哪些资产已导入、哪些在 Fab 库、署名要求。**不要再去 Fab 找包。**
3. 读 `Docs/PLAN.md` —— **当前唯一计划**（先复刻墨香：范围、五块、复刻完成定义）。
4. 旧 `P0-DESIGN.md` / `P0-ROADMAP.md` / `BACKLOG.md` / `P0-LAYOUT.md` **已作废**，不要按它们领任务。
5. 读 `Docs/NEXT-SESSION.md` —— **取编号最大的那一节**（目前是第 139 节：最后一块硬边是数据里的 1 格土带），
   那里是"上次停在哪"。**更早的在 `Docs/sessions/` 分卷里**（1–66 节）。

**动手写任何工具/脚本之前，先读 `Docs/UE-TOOLSET-MAP.md` ——
引擎自带 217 个工具，很可能已经有了，别重复造。**

**然后按这一条做，做完再领下一条**。禁止一次改三样东西（材质 + 布景 + 光照）；
每步都要 `Tools/RebuildInEditor.ps1` 重建 + 截图 + `git commit`。

**最常见的两种"幻觉"，先自查**：

- 想摆原创园林/城门/池塘/贴花 → 复刻期不做原创布景（`Docs/PLAN.md`），D8 已作废；
- 想重开一套新架构、新目录、新脚本 → 见 `DECISIONS.md` D12，关卡真源是
  `Tools/build_level.py` + `Assets/Map/p0_world.json`，**不要另起炉灶**。

## 协作风格（和人配合的方式，不是可选项）

人（项目所有者）已经明确要求过下面这些，照做：

1. **先说要做什么，再动手**。一句话说清"这一步改什么、预期看到什么"，不要闷头改完再解释。
2. **一次只做一个块**：改完 → 重建 → **截图** → 一句话结论 → 再问下一步。不要一口气改材质+布景+光照。
3. **每一步都给出可验证的证据**：日志行（如 `Done. N actors`）、截图路径、提交号。**没验证就不许说"做好了"。**
4. **图片放在回复里**，让人直接看到画面，不要只描述。
5. **做错了直接认**，说明原因 + 怎么修。不要悄悄重做、也不要找借口。
6. **不要反复试错刷屏**：同一个问题连续两次没成，停下来分析原因，而不是继续换参数硬试。
7. **不要为了自己方便改人的环境**（窗口尺寸/位置、编辑器开关、关卡之外的设置）。
8. **不确定就问一句**，尤其是"要不要花时间/花钱/改方向"这类决策。
9. **回答用中文、简短、先说结论**；技术细节放在结论之后。
10. 人说过"太慢""太乱""太花哨"时，**先减东西**，不要加东西。
11. **长操作前后各跑一次 `Tools\EditorGuard.ps1 -Action check`**（编译/重建/游戏/批量 py）；
    "日志没有输出 / 没有 Done" 时**先查崩溃**（Crash Reporter 会静默挡住一切自动化，见 gotcha #61），不要闷头重试。
12. **官方路径失败时：先诊断，再问人，不要自己下结论**（2026-11-27 人提的，采纳）。
    官方提供的方式一般是"有前提条件"的正确做法 —— 失败通常是**前提没满足**（世界上下文 / 焦点 /
    配置 / 参数），不是官方错了。
    **同一个官方路径失败两次、或诊断不出原因时**，停下来发一条「卡点报告」等人一起想办法：
    - 官方路径是什么（出处：引擎源码 / 文档）
    - 我做了什么（命令 / 调用 / 参数）
    - 证据（日志行、截图、返回码）
    - 我怀疑的 2–3 个原因（按可能性排序）
    - 建议的下一步 A / B

    **不许把"我没跑通"写成"官方不好使"**，也不许自己换一条非官方绕路后不吭声。
    （2026-11-27 的实例：截图 API 在编辑器世界调没文件 —— 官方没错，是我没选对世界上下文；
    当时应该先说"它可能要游戏视口，我试一下 PIE"，而不是记成"两条路都不落盘"。）

## 0. 环境事实

| 项 | 值 |
| --- | --- |
| 引擎 | Unreal Engine **5.8.4**，`C:\Program Files\Epic Games\UE_5.8`（未在启动器登记） |
| 工程 | `C:\Users\tk\Desktop\lingxujie\LingXuJie.uproject`（仓库根 = 工程根） |
| 工具链 | VS2026 Community（MSVC 14.52），引擎自带 dotnet 10 |
| 阶段 | 复刻期：墨香 17 号图（兰州）垂直切片，复刻完成后才谈调整 |

## 0.5 窗口布局（2560×1440）

**这就是人现在实际在用的布局**（2026-11-22 确认："以后窗口大小位置就差不多这样"），
随时可重跑 `Tools\SetupLayout.ps1`（`-DryRun` 只打印不移动）：

| 窗口 | 位置 | 尺寸 |
| --- | --- | --- |
| 编辑器（视口 / 主工作区） | 0, 0 | 1494×864 |
| 内容浏览器（浮动，就在编辑器下面） | 0, 870 | 1494×516 |
| Fab / 浏览器（Edge） | 1500, 0 | 1040×640 |
| DeepSeek Harness（聊天窗） | 1500, 646 | 1040×740 |

- 结构：**左列 = 编辑器 + 内容浏览器上下叠**，右列 = 浏览器在上、聊天在下；
  间距统一 6 px，底部都停在 1386（工作区 1392 减去 6），**没有任何窗口压到任务栏**。
- 屏幕是 2560×1440，工作区高 1392（任务栏约 48）。窗口不能超过工作区，否则底部状态栏/控制台被切掉、自动化点不到。
- 截图前先跑一次布局脚本；某个窗口没找到就跳过，不报错。
- 编辑器视口截图优先用 MCP 的 `EditorAppToolset.CaptureViewport`（干净、无 UI 遮挡），而不是整屏截图。
- 模态框（Fab 的 `Select a version`、`保存内容`、`恢复包`）会挡住一切自动化点击，见 gotcha #42/#43。
- 别把窗口位置改小了"顺手"挪回去：人是按这个布局看画面的，挪之前先问。
- **绝对不要为了自己的方便改窗口尺寸**（2026-11-23 又犯了一次：为了让 Fab 面板拉出右栏，把编辑器撑到 2200×1380，
  人看着很不舒服）。Fab 面板右栏被裁掉时，正确做法是 **把 Fab 标签页拖出来浮动/铺满、或按 Ctrl+滚轮缩放页面**，
  实在不行就问一句；**永远不要动编辑器的尺寸和位置**。

## 0.55 美术风格：古风（硬性，不用再提醒）

**一切视觉产出必须是东方古风 / 仙侠**，这是项目前提，不是每轮再确认的选项。

- 建筑与环境：飞檐、木构（柱/枋/窗棂）、夯土墙、青瓦/黛瓦、石台基、竹木、苔石、灯笼。
  参考分寸：唐/宋建筑比例 + 修仙氛围，不要日式鸟居/和风庭院，不要欧美中世纪/哥特。
- 配色：黛青、赭石、朱砂、月白、青金；金色只做点缀（灵光、器物边饰），不要大面积金属感。
- 材质：写实 PBR（官方 Megascans 优先），拒绝卡通/toon（已否掉，见 gotcha #50）、拒绝低模平涂。
- 道具与植被：中国/东亚题材优先；Fab 里优先挑 `region: Asia` / 中式园林 / 稻田竹篱这类。
  拿不准先问一句，别先做完再改。
- UI/HUD：毛笔感字体、暗底 + 细金边、竖排或仿篆刻标题；不要现代扁平卡片式按钮。
- 特效：灵气=青白流光、法术=符箓/剑气，不要科幻激光、霓虹。

## 0.6 画质与体积预算

- **贴图上限 2K**：`Config/DefaultDeviceProfiles.ini` 里把 World / NormalMap / Character 组锁到 2048，
  Specular / Effects 锁到 1024。1080p/60 的目标下 4K 只是浪费下载时间和显存。
- **Fab 下载一律选「中质量」**（=2K）。4K 版单套材质 50 MB 上下，2K 只要十几 MB，
  下载/导入时间差好几倍（`Mossy_Stone_Walkway` 就是误选了高质量，50.1 MB）。
- 帧预算目标：1080p / 60 fps / Frame ≤ 16.6 ms。**性能数字必须在编辑器完全关闭时测**（见 gotcha #47）。
> **接手新会话先读** [Docs/NEXT-SESSION.md](Docs/NEXT-SESSION.md)：当前状态、待办、环境速查。

## 1. 硬约束

0. **先查官方文档再动手**，顺序是：**本机 `Engine/Source` 源码 → 官方文档 → 实测**。
   能力地图与 API 出处见 `Docs/UE5-OFFICIAL-REFERENCE.md`。
   **🔴 找不到 API 时最快的办法：读引擎自带工具的实现** ——
   那 217 个工具只能调用**真实存在**的方法，所以它们本身就是最好的 API 示例
   （例：`SceneTools.merge_actors` 内部调 `StaticMeshEditorSubsystem.merge_static_mesh_actors`）。
1. 不要双击 `.uproject`，用命令行/`UnrealEditor.exe <upath>` 启动。
2. **改 C++ 默认走 Live Coding，不重启编辑器**（2026-11-29 人提醒，实测见 NEXT-SESSION 324）。
   `powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1`（=编辑器内 Ctrl+Alt+F11），
   实测 6–10 秒、**PID 不变、世界与相机全保留**，判据是日志 `Live coding succeeded`（**不是 DLL 时间戳**，
   Live Coding 不重写 DLL）。
   **只有三种情况才关编辑器走 UBT**：① 新增/删除 UPROPERTY/UFUNCTION/UCLASS 成员（类布局变化）；
   ② Live Coding 返回 `failed` 且原因不是代码错误；③ 打包或跑 commandlet（含自动化测试/DataValidation）。
   那些情况用 `bash Tools/build_all.sh --skip-level`。打包一律走 `Tools\Package.ps1`。
   **只改 C++ 就只编译，不要重建关卡**：`BuildAll.ps1 -SkipLevel`。`BuildAll` 不带参数 = 编译 **+ 重建关卡**，
   而重建会先清空场景里所有 actor（NEXT-SESSION 283/284）——**为编译付这个代价是没必要的**。
   只有改了 `Tools/build_*.py` 或数据时才需要重建关卡。这一步的端到端验证见第 284 节（⚠️ 待验证）。
2b. **编辑器重启：合理需要即可重启（owner 2027-01-02 取消次数上限：「编辑器重启限制取消吧，只要合理需要就可以」）**
   重启会丢掉世界状态、相机、PIE 和进行中的资产操作，所以**唯一合法入口不变**：
   `py Tools/editor_restart.py --reason "..."`（必填理由；记入 `Saved/editor_restarts.json`）。
   - **次数上限已取消**：原「1 小时内超过 3 次直接拒绝」与 `audit_workflow.py` 的 3 次/小时报警都撤销；
     `py Tools/editor_restart.py --status` 只列最近 60 分钟的记录（可见性，不设限）。合理需要（磁盘整编、
     静态 const 表改动、类布局变化、commandlet、打包、清锁等）都可以重启，理由写清楚原因。
   - **改 C++ 默认仍走 `Tools/live_compile.ps1`**（Live Coding，6–10 s、同 pid、世界保留）；静态 const 表 /
     类布局变化 / commandlet / 打包照旧走磁盘 `bash Tools/build_all.sh --skip-level` + 重启（理由含 "compile"
     只提示不拒绝）。
   - **不得在脚本里直接 `taskkill` / `Stop-Process` / `EditorGuard -Action restart`**（仍只允许经
     `editor_restart.py` 调用；`audit_workflow.py` 继续拦脚本内直接重启）。
   - 重启后照旧：`Tools/SetupLayout.ps1`（+ 需要时 `lxj745_restore.py` / `Tools/reset_view.py`）。

3. 同一时间只允许一个 agent 操作编辑器；MCP 会话在编辑器重启后需重连。
4. **命令行工具一律以 Git 生态打底（2026-11-29 人定："以后命令工具尽量用 git 工具生态"）。**

   | 层 | 用什么 | 例子 |
   | --- | --- | --- |
   | 外壳 / 进程胶水 | **Git Bash `.sh`** | `build_all.sh`、`build_level.sh`、`run_tests.sh`、`capture_cameras.sh`、`doctor.sh` |
   | 逻辑 / JSON / HTTP / 审计 | **Python**（引擎自带 3.11，`Tools/env.sh` 导出 `LXJ_PY`） | `mcp.py`、`level_manifest.py`、`audit_*.py` |
   | Win32 窗口 / COM | PowerShell（**唯一允许写 `.ps1` 逻辑的场合**） | `EditorGuard`、`SetupLayout`、`CloseEditor`、`Status` |

   **结论必须带“证据覆盖范围 + 盲区”**（gotcha #156）：写“已完成/已验证”时必须说清
   ① 查了什么；② 它能覆盖什么；③ **它看不到什么**。**“没报错” ≠ “验证过”**，推断不许写成已验证。
   文档里记过的坑必须有一条机器检查守着；做不到就在收尾时明说“这条只能靠人看”。
   - **工具层只当启动器（人 2026-11-29 强调）**：我的命令入口是 `pwsh -Command`，所以
     **改文件用 `write`/`edit` 工具、读文件用 `read` 工具**，不要用 `Set-Content`（带 BOM）和 `Get-Content`（当 ANSI 读会乱码）；
     那一层只留**一条启动命令**（`bash Tools/xxx.sh` 或 `py 文件.py`），不写任何逻辑。
   - **在编辑器里跑 Python 一律用 `Tools/uepy.sh 文件.py`**（一条命令送进 `run_python`，代码不经 shell 字符串）；
     **禁止把代码当字符串传**（`--code` / `python -c` / heredoc 全部不要），
     今天因此写坏文件三次。临时脚本放 `Saved/scratch/`，跑完就丢。
   - **Python 一律用 `py`**（`Tools/bin/py`，`env.sh` 已把它加进 PATH）：永远解析到引擎自带的 3.11，
     并把 `/c/...` 自动转成 Windows 路径。**禁止裸写 `python`/`python3`**：机器上有三只，PATH 那只是 Store 占位符（gotcha #153）。
   - **每个 `.sh` 第一件事 `source Tools/env.sh`**（PATH、`MSYS_NO_PATHCONV=1`、`LXJ_PY`、`log/die/need`）；
   - **路径规则两条，方向相反**：cygwin 工具（Git `usr/bin` 的 sed/grep/rm）用 `/c/...` 即可；
     **原生程序**（`jq`/`7z`/`make`/`python.exe`/`cmd`/UE 的 exe）**必须 `cygpath -w`**
     （gotcha #151）；而 `/Game/...` 这类 UE 路径靠 `MSYS_NO_PATHCONV=1` 保住（gotcha #150）；
   - **不要用 `python -c "..."` 从 PowerShell 双引号里传脚本**——`$` 会被 PowerShell 展开
     （2026-11-29 因此两次写坏文件）。要打补丁就**写成文件再执行**；
   - **`.ps1` 一律无 BOM 纯 ASCII**（PS 5.1 把无 BOM UTF-8 当 ANSI）。这条有机器检查：
     ```bash
     "C:\Program Files\Git\bin\bash.exe" Tools/audit_tooling.sh
     # 期望：最后一行为 RESULT: clean（exit 0）；新增脚本后跑一次
     ```
   - 工具是否齐：`Tools/doctor.sh` 期望 `RESULT: all present`。Git 自带 364 个（sed/awk/grep/find/
     xargs/diff/patch/unzip/xxd/base64/file/less/tar/ssh…）；`jq`/`make`/`python`/`7z` 是后来用 winget
     装的（`env.sh` 已把它们加进 PATH）。
5. **大资产不进 git，但关卡文件在里面**（2026-11-27 定，2026-11-29 加例外）：
   **例外：`Content/Maps/LingXuJie.umap`（467 KB，走 LFS）入库** —— 它是唯一丢了就回不来的文件，
   `Tools/snapshot_scene.sh` 在快照变化时把它和 `Assets/Map/level_snapshot.json` 一起提交；
   恢复：`git checkout <commit> -- Content/Maps/LingXuJie.umap`（编辑器里已加载的关卡需重开才看得到）。
   其余仍然全部不入库（Content 共 4.9 GB，可重建/可重下）：
   **`Content/` 整目录、`Assets/` 下所有二进制（png/jpg/obj/bin/glb/dds/hdr/fbx…）一律不入库**，
   由 `.gitignore` 挡住。**只提交文本**：源码、文档、工具、`.gltf`/`.json`（`build_level.py` 要读的参数与引用）。
   **理由**：Fab 有账号就能重下、墨香源文件在研究区、`Content/` 由 `build_level.py` 重建 ——
   而 5.2 GB 走 LFS 也照样超 GitHub 免费额度、照样推不上去（gotcha #120/#122）。
6. 不提交 `Binaries/ Intermediate/ Saved/ DerivedDataCache/ .vs/`。
7. 改完 C++ 必须跑 `Tools\BuildAll.ps1`，确认关卡仍能生成。
8. **提交在本地，推送按里程碑**：每个可验证的小步都 `git commit`（提交信息写清改了什么 + 怎么验证）；
   **推送由预算钩子把关**（安装：`bash Tools/install_hooks.sh`）：
   `Tools/git_push_guard.sh` 会算出本次推送带多少 LFS 字节，**单文件 >20 MB 或合计 >50 MB 就拦下**，
   并列出文件清单；要绕过就 `git push --no-verify` 并在提交信息里写明原因。
   它**链在 Git LFS 钩子前面**（`.git/hooks/pre-push.lfs` 保留），所以 LFS 上传不受影响。
   **不要每步都 `git push`**——完成一个大的迭代/里程碑（例如 M0.3 全部收口）再推一次远程。
   **大资产已不在 git 里（硬约束 5），所以 `main` 是正常可推的。**
   2026-11-27 把远程 `main` 重建成"只有文本"的新历史：
   **旧的 236 个提交（含 5.2 GB LFS）留在本地分支 `archive-lfs`，永不推、也不要 push 它**
   （推会被 `GH008` 拒，gotcha #120）。**想回收那 5.5 GB 空间，删掉 `archive-lfs` 再 `git lfs prune`。**
9. **编辑器默认不开，但由人决定关不关**：日常闭环是 `BuildAll`（编译 + Python 生成关卡）→ `RunTests` → `RunGame` 截图，
   全程不需要编辑器 GUI。只有要用 MCP / 手摆资产 / 调蓝图时才开编辑器，
   开之前确认没有构建任务（Live Coding 互斥体会让 `BuildAll` 失败）。
   同一工程别开两个实例（抢 `Saved/` 与资产锁）。
   **agent 不要自己关编辑器**：人可能正开着看画面/调东西，关掉就看不见了。
   需要关（例如要跑 `BuildAll`、要删被锁的资产）时**先问一句**；人不在、又非关不可时才自己动手，
   并在回复里说明为什么关、怎么重开。
   （编辑器开着时，它加载过的 `.uasset` 会被锁住，`Remove-Item` 报"文件正由另一进程使用"；
   关编辑器的正确姿势见 gotcha #51。）

## 2. 命令

```powershell
powershell -ExecutionPolicy Bypass -File Tools\BuildAll.ps1     # 编译 + 生成关卡（.ps1 现在只是转发到 build_all.sh）
"C:\Program Files\Git\bin\bash.exe" Tools/build_all.sh --skip-level   # 只编译，关卡不动（改 C++ 用这个）
powershell -ExecutionPolicy Bypass -File Tools\BuildLevel.ps1   # 只生成关卡（需关编辑器）
bash Tools/capture_tweaks.sh    # 采集手改为 delta（Assets/Map/hand_tweaks.json），写好 note 再提交
bash Tools/log_scan.sh         # 读日志：最后一次重建之后的硬失败 + 新错误/警告，期望 RESULT: 0
bash Tools/validate_assets.sh   # 官方 DataValidation commandlet（无编辑器的 CI 路径，44-77s）
bash Tools/audit_frames.sh      # 20 视点画面回归（静默渲染 + 量出的阈值）
py Tools/audit_tweaks.py        # 校验 delta 文件（label/note/字段），exit = 问题数
powershell -ExecutionPolicy Bypass -File Tools\live_compile.ps1   # 改 C++ 后编译（Live Coding，不重启编辑器）
bash Tools/uepy.sh Tools/rebuild_in_editor.py   # 先 reload 全部 builder 模块再重建（否则跑的是旧代码，gotcha #155）
powershell -ExecutionPolicy Bypass -File Tools\RebuildInEditor.ps1  # 编辑器常开时在内部重建
bash Tools/install_hooks.sh     # 安装 pre-push 预算钩子（新机器/新克隆跑一次）
powershell -ExecutionPolicy Bypass -File Tools\SetupLayout.ps1      # 摆好编辑器/Fab/聊天窗的位置
powershell -ExecutionPolicy Bypass -File Tools\Status.ps1           # 一屏自检：编辑器/MCP/关卡/相机/git/磁盘
powershell -ExecutionPolicy Bypass -File Tools\Cleanup.ps1          # 清理 Saved（默认只算不删，-Apply 才删）
powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action check    # 编辑器/MCP/模态框/崩溃自检
powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action dismiss  # 点掉 Crash Reporter / 恢复包
powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action restart  # 崩了就重启并等 MCP 端口
powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action watch    # 常驻：每 20s 自检，点掉模态框，新崩溃才重启
powershell -ExecutionPolicy Bypass -File Tools\EditorGuard.ps1 -Action stop     # 停掉常驻自检
powershell -ExecutionPolicy Bypass -File Tools\RunGame.ps1 -Seconds 20
powershell -ExecutionPolicy Bypass -File Tools\RunTests.ps1
powershell -ExecutionPolicy Bypass -File Tools\Package.ps1 -Config Shipping
powershell -ExecutionPolicy Bypass -File Tools\VerifyPackage.ps1
powershell -ExecutionPolicy Bypass -File Tools\MakeRelease.ps1 -Version v0.0.1
```

**改 Python 工具集不用重启编辑器**（2026-11-27 核实）：MCP 调 `LingXuJieTools.reload_tools()`，或编辑器控制台 `py "Tools/reload_tools.py"`；注册后 MCP 自动看到新工具。
日常诊断用 `run_python(code)` 代替往控制台敲命令。**只有 C++ 改动才走 Live Coding / 重启。**
（源码依据见 NEXT-SESSION 第 87 节。）

## 3. 代码地图

| 文件 | 职责 |
| --- | --- |
| `Source/LingXuJie/LXJGameMode.*` | GameMode（默认 Pawn = `ALXJCharacter`，HUD = `ALXJHUD`） |
| `Source/LingXuJie/LXJCharacter.*` | 玩家角色：越肩相机、冲刺/闪避/滑翔、技能输入、死亡回城 |
| `Source/LingXuJie/LXJCombatComponent.*` | 三个技能、灵力、冷却、伤害倍率（等级/装备加成落在这里） |
| `Source/LingXuJie/LXJHealthComponent.*` | 生命值、受伤数字、死亡事件（玩家/怪/木桩共用） |
| `Source/LingXuJie/LXJProgressComponent.*` | 经验与等级、升级加点、击杀结算 `GrantKillReward` |
| `Source/LingXuJie/LXJMonster*.{h,cpp}` + `LXJMonsterBrain.h` | 怪物基类、灵兽/邪修子类、纯函数状态机 |
| `Source/LingXuJie/LXJProjectile.*` | 邪修的远程法术弹 |
| `Source/LingXuJie/LXJItems.*` / `LXJPickup.*` | 物品表/掉落表；掉落物与自动拾取 |
| `Source/LingXuJie/LXJInventoryComponent.*` | 背包（堆叠）+ 武器/护甲槽 + 属性汇总 |
| `Source/LingXuJie/LXJHUD.*` | Canvas HUD：血/灵/技能栏/等级经验/掉落提示 |
| `Source/LingXuJie/LXJGround.*` | 程序化地面（高度场参数存关卡，几何在加载时自建；见 gotcha #59） |
| `Source/LingXuJie/Private/Tests/*.cpp` | 自动化测试（15 条，`Tools\RunTests.ps1`） |
| `Tools/build_level.py` | 关卡 + 材质 + 怪物生成（幂等重建） |
| `Content/Python/lingxujie_tools/validators.py` | 存档即校验（官方 DataValidation）：桶贴图绑定 / masked / 2K 预算，启动时由 `init_unreal.py` 注册 |
| `Tools/build_character.py` | 角色：导入 glTF → 7 张贴图 → 15 个材质槽 → 广场放一个看效果（P2，幂等） |
| `Tools/RunGame.ps1` | 起游戏、按 `-Sequence` 打输入、截图、读日志 |
| `Tools/PublishRepo.ps1` | 首次发布/换远程仓库（带 LFS 与体积预检） |

## 4. 完成定义

1. `BuildAll.ps1` 退出码 0，日志出现 `[LingXuJie] Done. N actors`；
2. `RunGame.ps1` 能截到非黑画面；
3. 玩法改动用 `-Sequence` 验证；
4. 改到逻辑必须跑 `RunTests.ps1` 且全绿；
5. 提交信息写清“改了什么 + 怎么验证的”；
6. **`Docs/NEXT-SESSION.md` 的最新一节已更新**（做到哪 / 怎么验证的 / 下一步），并已 `git commit`。
   **这一条和 1–5 平级，不是一个可以跳过的收尾动作。**

## 5. 已知坑

全部在 [`Docs/UE5-Gotchas.md`](Docs/UE5-Gotchas.md)（**158 条**）：继承 CoinRush 的 27 条（Live Coding 互斥、
LFS、MCP 会话失效、Smart App Control 拦 UBT、打包版 ProjectSavedDir 等），
加上 P0 阶段新增的 #28–#124（Canvas HUD 伤害数字、相机 yaw、UE5.8 编译两则、actor 清单排查、
agent 沙箱弄坏 UBT、SpawnActor 朝向、状态机"巡逻≠回家"、近战判定三连坑、自动曝光洗白画面、
多平行光竞争、程序化地面不进存档、Python 烘 StaticMesh 撞断言、崩溃报告窗口挡自动化、
编辑器内重建复用旧模块、重建后截图只有影子、Python 建材质的 Clamp 引脚、
**#65 CaptureViewport 不改视口相机、#66 PowerShell 把 `[Server]` 当通配符、
#67 PIE 开着建不了关卡、#68 墨香 OBJ 的 Y 会被取反、
#116 组件 override 优先于资产材质槽、#117 沙箱里 try/except 抓不住工具报错、
#118 CaptureViewport 必须传 annotations、#119 PowerShell 字符串不是字符串、
#120 GitHub 用 GH008 拒绝缺 LFS 对象的推送、#121 从快照分支切回 main 不能用 checkout -f、#122 LFS 不是"大资产进 git"的解药、#123 StopPIE 后相机跑到地底、#124 消息日志被布局恢复回来**），
再加地面重做期的 #129–#134（**.hfl 头里有 fFaceSize/fTileSize、客户端地面 UV 是格内局部坐标（全局镜像 = 乱拼）、
`TC_VECTOR_DISPLACEMENTMAP` 索引图采样恒 0 要用 `TC_HDR`、判断数据/采样错的两个最小实验、
客户端地面本来就没有 tile 混合、别拿 2005 截图当色彩标定、未经同意不要加「改进」**）。**新坑继续追加**。

**能力地图与 API 出处在 [`Docs/UE5-OFFICIAL-REFERENCE.md`](Docs/UE5-OFFICIAL-REFERENCE.md)：**
我们这台 5.8.4 有哪些 MCP 工具集、视口相机的权威 API（引擎源码核实）、
**怎么用 Python 写自己的 MCP 工具集**（官方路径，比往控制台敲键盘可靠得多）、
以及查 API 的正确顺序（**先查本机引擎源码，再查官方文档，最后才实测**）。

系统知识在 [`Docs/UE5-Knowledge/`](Docs/UE5-Knowledge/README.md)。

## 6. 不要做

- 不把玩法逻辑写进蓝图（设计前提是 C++ + Python；蓝图只做胶水）；
- 不在构建产物目录手改文件；
- 不在没跑测试的情况下提交回合/数值逻辑。

## 14. 技能文档 `Docs/SKILL-MAP-RECON.md` 必须与人（和代码）同步

**这是本项目的"地图复刻技能"，新人（或新会话）只看它就能按正确流程干活。**

- **凡是改动流程/判据/白名单/管线**，同一个块里必须同步更新它；
- 判据漂移会**自动报警**：`python Tools/audit_data.py` 最后一行
  `skill doc : matches FIXED_PAYLOAD_17` —— 显示 `OUT OF DATE` 就是没同步（旧 OBJ/V-flip 检查已随研究区重建退役，见 NEXT-SESSION 486 / LXJ-466）；
- 每个块收尾（第 9 条）里加一步：跑一次 `audit_data.py`，确认这行是 `matches`。

- 类目沉淀：一类对象验证通过后，在 `Docs/NEXT-SESSION.md` 该节标题加 `[CLASS:类名]`，
  并在正文写一行「结论：…」，然后跑 `python Tools/harvest_skill.py` 自动更新技能文档的类目表；
  收尾时用 `python Tools/harvest_skill.py --check` 确认是 `up to date`。

## 15. 角色外观：五层验收，不许跳层（2026-11-30 定）

**背景**：角色外观连续返工，根因不是贴图，而是槽位写回无效、零法线、鞋的记录步长/绑定空间。
详细流程、事实表、工具用法见 [Docs/CHARACTER-PIPELINE.md](Docs/CHARACTER-PIPELINE.md)。

**硬性顺序**：
1. 轮廓（`Tools/render_silhouettes.py`）；
2. 骨骼/法线（`Tools/mod_inspect.py`，要求 `zero=0`）；
3. 材质槽（`bash Tools/uepy.sh Tools/character_check.py`，要求 `TOTAL: OK`，不得有 `MaterialInstanceConstant`）；
4. 块覆盖（`M_DebugBlock0..5` 纯色）；
5. UV/绑定（UV 盒、参考并排）。

**规则**：
- **同一层连续两次没结论，停下来写测量报告**（卡在哪层、证据、下一步 A/B），不许继续换贴图/参数；
- **不许用颜色判断对错**，颜色只做最后确认；
- **不许为清日志重启编辑器**；重启只允许类布局、Live Coding 失败、打包/commandlet；
- **不许改已被网格引用的材质**（`!IsRooted()`），只能新建材质资产；
- 每次涉及外观的提交，必须带一条**可复现命令 + 期望输出**（`mod_inspect` 的 `RESULT` 或 `character_check` 的 `TOTAL`）。

## 16. 协作工作流：每块沉淀一条可执行教训（2026-11-30 定）

**目标**：不靠人反复提醒，让流程自己变好。

- 开工先读 [`Docs/WORKFLOW-CORE.md`](Docs/WORKFLOW-CORE.md)（由 `Tools/retro.py report` 生成）；
- **证据分级（2026-11-30 强化，防止自我改进误导）**：
  - `measured`：直接测量到数值/行为；
  - `reproduced`：换一次环境/命令仍得到同样结果；
  - `observed`：只看到现象（日志/截图），原因未证明；
  - `hypothesis`：只是推测。
  **只有 `measured`/`reproduced` 才能写 `enforced`；`observed` 只能 `documented`；**
  **`hypothesis` 只能 `debt`，永远不会成为规则。** 宁可写“未查明”，不许把推测写成规则。
- 每块收尾，如果出现了新的错误/返工，必须加一条教训：
  ```bash
  py Tools/retro.py add --area character|workflow|map \
      --title "一句话" --evidence "日志/测量/截图" \
      --rule "以后怎么做" --check "可复现命令 -> 期望输出" \
      --repro "复现命令" --second-check "独立验证（不同工具/数据路径）" \
      --evidence-level measured|reproduced|observed|hypothesis \
      --status enforced|documented|debt
  py Tools/retro.py report
  ```
- **`enforced` 必须同时有 `check`、`repro`、`second_check`**；缺一个就 `retro.py check` 报错。
  `second_check` 必须是**不同工具或不同数据路径**得到的独立证据；做不到就把该条降为 `documented`。
- `py Tools/preflight.py` 已把 `retro.py check` 并入第三道门：教训文件不合法就 **blocked**；
- 同一 area 的 `enforced` 教训达到 3 条时，`py Tools/retro.py stats` 会要求合并成一个硬门禁，不能只堆文档；
- **不要手改 `Docs/WORKFLOW-CORE.md`**，它每次由 `report` 重新生成。
