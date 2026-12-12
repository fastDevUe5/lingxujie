# 任务卡：LXJ-458（cook 覆盖门禁：复刻资产会不会进包）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`ready`；基线提交：`ccc09e7`。派发依据：`Docs/workflow/current.json` 可选项 ②
> （owner 2026-12-12 回“按你建议继续”）。
> 交接预算：默认不超过 15 行，完整证据写磁盘并给路径。

## 唯一目标

用**引用图 + 打包设置**这条可复核的机器判据，回答一个问题：
**下一次 cook/打包，`/Game/Replica/Textures`（7,135）与 `/Game/Replica/Audio`（467）会不会进包？**

输出 `COOK_INCLUSION: EXCLUDED | INCLUDED` 与证据计数；**不跑 cook、不跑打包、不改打包设置**。
如果结论是 EXCLUDED，就把“cook 后数据未核对”这条盲区改写成**已测量的事实**，而不是继续挂着。

## 先读

- `Docs/workflow/current.json`、本卡、`Docs/REPLICA-ASSETS.md` §5/§7。
- `Config/DefaultGame.ini`（`DirectoriesToAlwaysCook` 现在只有 `/Game/Materials`）。

## 官方 UE 机制三问（实现前必须按官方做）

1. **官方机制/源码位置**：
   - cooker 的入口集合 = 要 cook 的地图/内容 + 打包设置里显式声明的目录
     （`UProjectPackagingSettings::DirectoriesToAlwaysCook`，
     `Engine/Source/Developer/DeveloperToolSettings/Classes/Settings/ProjectPackagingSettings.h:568`；
     `bCookAll` 在同文件 `:465`），再沿**硬/软引用闭包**收集包
     （`UAssetManager::ModifyCook` 负责把 primary asset 扫描路径并入）。
   - primary asset 扫描规则来自 `UAssetManagerSettings::PrimaryAssetTypesToScan`
     （引擎默认见 `Engine/Config/BaseGame.ini:254-255`：`Map` 只扫 `/Game/Maps`、
     `PrimaryAssetLabel` 扫 `/Game`，**两者 `bIsEditorOnly=true`，不把资产拉进 build**）。
   - 引用图查询：`IAssetRegistry::GetDependencies`，Python 暴露为
     `AssetRegistry.get_dependencies(package_name, options)`。
2. **官方叫什么**：`unreal.AssetRegistryHelpers.get_asset_registry()`、
   `get_dependencies`、`unreal.AssetRegistryDependencyOptions`、
   `unreal.load_class` + `unreal.get_default_object`（`ProjectPackagingSettings` / `AssetManagerSettings`
   没有 Python 类，只能按 `/Script/...` 类路径取 CDO）。
3. **我们与官方的差**：到现在为止只有一句“cook 后数据未核对”的盲区声明，**没有任何机器检查**；
   也没有人回答过“打包会不会把 7,602 个复刻资产带上”。本卡把它变成一条 1 分钟可跑的门禁。

## 允许修改

- 新增 `Tools/replica_cook_gate.py`（只读；纯 `unreal` + 账本）。
- `Docs/tasks/LXJ-458-cook-inclusion-gate.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、
  `Docs/REPLICA-ASSETS.md`（只改 §5/§7 的 cook 盲区那一行）。

## 禁止

- 不跑 `Tools\Package.ps1`、不跑 cook/UAT commandlet、不关编辑器（打包要关编辑器，见硬规则 1）。
- 不改 `Config/` 的 `DirectoriesToAlwaysCook` / `bCookAll`：要不要把 `/Game/Replica` 加进去
  是 owner 的**体积决策**（约 +600 MB），本卡只给证据与选项。
- 不改资产/关卡/材质/相机/窗口；不把 `EXCLUDED` 写成“打包已验证”。

## 执行步骤

1. 前置：`py Tools/preflight.py` 不是 `blocked`；编辑器在跑、MCP 可用。
2. 账本：读 454/455 两本账（7,602 行），得到复刻资产集合。
3. 资产注册表：取 `/Game` 全部资产，分成 replica / non-replica。
4. **反向引用扫描**：对每个 non-replica 包取依赖（硬+软+editor-only+game 全开），
   统计指向 `/Game/Replica/` 的边；记录前 5 个 referencer。
5. **设置**：读 `ProjectPackagingSettings` 的 `bCookAll`、`DirectoriesToAlwaysCook`、
   `DirectoriesToNeverCook`，以及 `AssetManagerSettings` 的 `PrimaryAssetTypesToScan`。
6. 判定：任一 always-cook 目录覆盖 `/Game/Replica`、或 `bCookAll=True`、或存在 referencer
   → `COOK_INCLUSION: INCLUDED`；否则 `EXCLUDED`。`COOK_GATE: PASS` 只表示**证据完整**，
   不表示“排除是想要的”。
7. 收尾：写本卡结果 + `NEXT-SESSION` 第 479 节 + `current.json`，`git commit`。

## 验收命令与期望

```bash
py Tools/preflight.py
# PREFLIGHT: ready

bash Tools/uepy.sh Tools/replica_cook_gate.py
# SELFTEST: PASS (9 predicate cases, 0 failures)
# REPLICA_ASSETS: 7602   REPLICA_IN_REGISTRY: 7602   GAME_ASSETS: 12967   NON_REPLICA: 5365
# REPLICA_REFERENCERS: 0   REPLICA_EDGES: 0   DEPENDENCY_READ_FAILURES: 0
# COOK_ALL: False
# ALWAYS_COOK: /Game/Materials, /NNEDenoiser
# NEVER_COOK: (none)
# SCAN_RULE: Map | /Game/Maps | editor_only=True
# SCAN_RULE: PrimaryAssetLabel | /Game | editor_only=True
# COOK_INCLUSION: EXCLUDED
# COOK_GATE: PASS
```

计数必须与实测一致；不一致就保留真实数字并解释，不得改期望值凑数。

## 覆盖范围与盲区

- 覆盖：从“cook 的入口集合 + 引用闭包”这一官方规则出发，证明当前工程里**没有任何包引用**
  复刻资产，且没有 always-cook/scan 规则把它们拉进来；因此默认 cook 不会包含它们。
- 盲区：**没有真的跑 cook/打包**（要关编辑器，本卡不做）；不证明打包管线本身能过；
  不覆盖将来一旦有材质/蓝图/关卡引用后的行为（那时重跑本门禁应变 `INCLUDED`）；
  不覆盖平台 override 里对本卡未读键的改动。
- `COOK_GATE: PASS` 的含义是“证据链完整”，**不是**“打包已通过”。

## 止损

同一问题两轮没有新证据就停：写卡点报告（官方路径、命令、证据、怀疑原因 A/B/C）。
不得用“手动加 always-cook”把 EXCLUDED 改成 INCLUDED 来让门禁好看。

## 交接

- 完成后更新 `Docs/NEXT-SESSION.md` 最新节 + `Docs/workflow/current.json`，再 `git commit`；
  未提交不算完成。
- 只返回：提交号、改动文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（2026-12-12 完成）

**状态：完成（`COOK_INCLUSION: EXCLUDED` + `COOK_GATE: PASS`）。** 新增 `Tools/replica_cook_gate.py`
（只读，约 8 s）：12,967 个 `/Game` 资产里 5,365 个非复刻包**全部扫过依赖**，
指向 `/Game/Replica/` 的边 **0**；打包设置 `bCookAll=False`、`DirectoriesToAlwaysCook` 只有
`/Game/Materials`（项目）+ `/NNEDenoiser`（引擎插件自带）；两条 primary-asset 扫描规则都是
`editor_only=True`。**所以下一次默认 cook/打包不会包含这 7,602 个复刻资产**——不是“漏了”，
而是它们目前没有任何引用，引擎按规则不会带。

### 与卡片的偏差（都有实测证据）

1. **读取入口不是 `unreal.ProjectPackagingSettings`**：该 Python 类不存在，
   改用 `unreal.load_class(None, "/Script/DeveloperToolSettings.ProjectPackagingSettings")`
   + `unreal.get_default_object()` 取 CDO；且 `get_editor_property` 只认 UPROPERTY 原名
   （`DirectoriesToAlwaysCook`，不是 snake_case）。已记入 gotcha #160。
2. **`ALWAYS_COOK` 比项目 ini 多一条 `/NNEDenoiser`**：来自引擎插件配置（NNEDenoiser），
   不是项目加的；项目自己的条目仍然只有 `/Game/Materials`（`Config/DefaultGame.ini:12`，
   `Select-String -Path Config\*.ini -Pattern 'DirectoriesToAlwaysCook'` 可复核）。
3. **多了一条自检**：输出里的 `SELFTEST: PASS (9 predicate cases, 0 failures)` 是卡片没要求的
   ——没有它，`EXCLUDED` 无法排除“谓词写死返回 False”这种可能。自检覆盖 `covers()` 的
   目录边界（`/Game`、`/Game/Material` vs `/Game/Materials`）与 `is_replica()` 的前缀边界
   （`/Game/ReplicaX` 不算复刻）。
4. **本卡没有跑 cook/打包**（按禁止项：要关编辑器，硬规则 1）。`COOK_GATE: PASS` 只表示
   “证据链完整”，不等于“打包已通过”。

### 覆盖与盲区

- 覆盖：以官方规则（入口集合 + 引用闭包）为模型，测量了**当前工程**里没有任何包引用复刻资产、
  也没有 always-cook/bCookAll/扫描规则把它们拉进 cook；谓词自带 9 条自检。
- 盲区：**未真跑 cook/打包**，不证明打包管线本身能过；不覆盖平台 override 里本卡未读的键；
  将来一旦有材质/蓝图/关卡引用或有人把 `/Game/Replica` 加进 always-cook，本门禁应翻成
  `INCLUDED`（重跑即知）。要不要**主动**把 `/Game/Replica` 加进 always-cook（约 +600 MB 包体）
  是 owner 的体积决策，本卡不改。

