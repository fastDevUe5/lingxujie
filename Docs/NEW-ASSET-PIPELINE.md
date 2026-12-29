# 全新资产管线设计（2026-12-30）

> 性质：**设计文档**。本轮不启动编辑器、不编译、不运行任何游戏/测试；文中命令凡标 `not_started` / `未实装` / `未验证` 的，均为后续任务卡要交付的内容。
> 依据：owner 2026-12-30 决定（先整理《格式与行为参考规范》并设计新客户端最小原型与全新资产管线；D3–D5 未批准；不启动运行时测试）。
> 配套：[`FORMAT-BEHAVIOR-REFERENCE.md`](FORMAT-BEHAVIOR-REFERENCE.md)（格式与行为参考规范）、[`NEW-CLIENT-MINIMAL-PROTOTYPE.md`](NEW-CLIENT-MINIMAL-PROTOTYPE.md)（最小原型）。

---

## 1. 目标与原则

**目标**：建立一条从**原创/可商用源资产**到**新客户端内容**的端到端管线，做到：可重复、可审计、可替换、版权来源清楚、不依赖旧格式、不依赖旧原型内容。

**原则**：

1. **源头就原创/可商用**：新管线只接收原创、采购（有许可）或明确可商用的源文件；不接收旧格式副本、不接收原作提取物、不接收旧原型 `/Game/Replica/**` 作为输入。
2. **官方优先**：导入/资产生成尽量交给 UE 官方机制（Interchange、`AssetImportTask`、`UDataTable`/`UPrimaryDataAsset`、`UMG`、Enhanced Input）；Python 只负责流程编排与校验，不自行发明二进制格式。
3. **源与产物解耦**：源资产（文本/小体积）随仓库或资产库管理，二进制产物可重建；每条产物在清单里有源文件、哈希、许可以及导入命令。
4. **只入文本**：仓库只提交源资产、清单、脚本、文档；`.uasset` 等二进制按既有规则不入库（可重建/可重下），关卡文件例外按既有规则处理；新客户端内容在发布前由门禁核对。
5. **门禁先于产物**：导入前校验源（格式/尺寸/命名/许可），导入后校验产物（存在/类型/引用/命名空间），发布前校验包（无旧原型、无原作 ID/文件名、清单闭合）。
6. **证据分级**：设计事实、实测结论、推断分别标注；未验证的步骤标 `未验证`。

---

## 2. 管线总览

```
SourceArt/NewClient/<类别>/…            源资产（glTF/PNG/WAV/JSON…）+ 同目录来源登记
        │  ① 源校验（格式、尺寸、命名、许可字段、无旧格式/旧 ID）
        ▼
Assets/NewClient/manifest.json          资产清单（唯一真源：ID、类型、源、哈希、许可、替换状态）
        │  ② 导入（UE 官方：Interchange / TextureFactory / SoundFactory；脚本编排）
        ▼
/Game/NewClient/<类别>/…                UE 资产（待编译/待校验）
        │  ③ 产物校验（DataValidation / 清单对账 / 命名空间扫描 / 2K 预算）
        ▼
Content/NewClient/**（运行时只读这些）
        │  ④ 包校验（Shipping 文件清单、引用闭包、旧内容/旧格式/原作标识 0 命中）
        ▼
发布候选（后续任务）
```

**不做的事**：不把源资产直接放 Content；不在编辑器里手工导入/另存（绕过清单）；不允许导入器静默丢弃不支持的格式；不在本轮执行任何运行时测试。

**角色**：`①源校验 → ③产物校验 → ④包校验` 可以是 CI/静态命令（不需要启动游戏）；`②导入` 需要 UE 编辑器/命令行（官方 commandlet 或 MCP），但属于「资产导入」而非「运行时验证」，仍需按任务卡批准的范围执行。**本轮三份设计文档不触发任何一项。**

---

## 3. 目录与命名

```
SourceArt/NewClient/
  Characters/  Environment/  Audio/  Anim/  UI/  Data/  Licenses/
Assets/NewClient/
  manifest.json
content 根：/Game/NewClient/
  Characters/  Environment/  Audio/  Anim/  UI/  Data/  Maps/
Source/LXJNewClient/                  # 新客户端 C++（NXJ*）
Tools/newclient/                      # 新管线脚本入口（后续实装）
Docs/                                 # 设计/规范
```

**命名**：

| 类别 | 模式 | 示例 |
| --- | --- | --- |
| 静态网格 | `SM_NXJ_<语义>_<变体>` | `SM_NXJ_Floor_A` |
| 骨架网格 | `SK_NXJ_<语义>` | `SK_NXJ_Player` |
| 骨架/物理资产 | `SKEL_NXJ_*` / `PHYS_NXJ_*` | `SKEL_NXJ_Player` |
| 动画序列 | `AS_NXJ_<角色>_<动作>` | `AS_NXJ_Player_Attack` |
| 贴图 | `T_NXJ_<用途>_BaseColor/Normal/Roughness…` | `T_NXJ_Player_BaseColor` |
| 材质 | `M_NXJ_<用途>` / `MI_NXJ_*` | `M_NXJ_Player` |
| 音频 | `SFX_NXJ_*` / `BGM_NXJ_*` | `SFX_NXJ_Hit` |
| 输入 | `IA_NXJ_*` / `IMC_NXJ_*` | `IA_NXJ_Attack` |
| 数据 | `DA_NXJ_*` | `DA_NXJ_Player` |
| UI | `WBP_NXJ_*` | `WBP_NXJ_HUD` |
| 地图 | `L_NXJ_*` | `L_NXJ_Arena` |

**禁止**：以原作名/原作 basename/原作 ID/旧 Replica 资产名命名；在同一管线里混用 `LXJ` 旧前缀；中文/空格/特殊字符进入资产 ID（仅 ASCII 字母数字下划线）。

---

## 4. 源格式与约束（M1 接收范围）

| 类别 | 源格式 | 约束 | 导入路径（官方） |
| --- | --- | --- | --- |
| 网格/骨架/动画 | **glTF 2.0**（`.gltf` + `.bin` 或 `.glb`） | 单位米、Y-up、≤ 2K 贴图、无外部绝对路径；glTF 只放原创/可商用资产 | Interchange（`AssetImportTask` 不钉 factory，见 `MOD-TO-UE-PIPELINE.md`） |
| 贴图 | **PNG** | ≤ 2048×2048（符合 `DefaultDeviceProfiles.ini` 的 2K 上限）；色彩空间按用途（BaseColor sRGB；Normal/Roughness 线性） | `UTextureFactory`（`AssetImportTask`） |
| 音频 | **WAV**（16-bit PCM） | 44.1/48 kHz；单文件≤ 约定上限（后继任务定） | `USoundFactory` / `USoundWave` |
| 数据 | **JSON/CSV** | UTF-8，无 BOM；字段与校验规则在导入前定义 | `UDataTable`（`FTableRowBase`）或 `UPrimaryDataAsset` |
| UI | 不使用外部 UI 图片作为唯一来源；以 UMG 资产为产物，源样式表/图标走 PNG | 字体/图标需商用许可 | UMG（后续任务） |
| 关卡 | 原创关卡资源；由 **Python 构建脚本**生成（可重复） | 仅在 `/Game/NewClient/Maps/` | 官方 Python 脚本化建关卡 |

**明确不接收**：`MOD`/`ANM`/`chx`/`man`/`BEFF`/`hfl` 等旧格式直接入新客户端运行时；从旧原型 `/Game/Replica/**` 拷贝的资产；来源不明/无许可的下载包。旧格式转换器如未来要做，走 `FORMAT-BEHAVIOR-REFERENCE.md` §5 的 fail-closed 与隔离规则，且**不是** M1 的前置。

**尺寸预算**：贴图上限 2K（`DefaultDeviceProfiles.ini` 的 World/NormalMap/Character=2048，Specular/Effects=1024）；总量在 M2 后按实际统计填表，不在设计期拍数字。

---

## 5. 资产清单（`Assets/NewClient/manifest.json`）schema 草案

每条资产一个对象；字段缺失即校验失败。

```json
{
  "schema_version": 1,
  "assets": [
    {
      "id": "SK_NXJ_Player",
      "kind": "skeletal_mesh",
      "source": "SourceArt/NewClient/Characters/Player/player.gltf",
      "source_sha256": "<hex>",
      "ue_path": "/Game/NewClient/Characters/SK_NXJ_Player",
      "importer": "interchange_gltf",
      "license": { "code": "CC0-1.0", "holder": "原创/占位", "source_url": "", "proof": "SourceArt/NewClient/Licenses/player.txt" },
      "origin": "original_placeholder",
      "replace_status": "placeholder",
      "notes": "M1 占位，M4 替换为原创美术"
    }
  ]
}
```

- `kind`：`static_mesh|skeletal_mesh|skeleton|anim_sequence|texture|material|sound|data_asset|data_table|input_action|input_mapping|umg_widget|map|other`。
- `license.code`：SPDX 或 `PROPRIETARY-PURCHASED`/`ORIGINAL-OWNED`/`CC0-1.0` 等；必须有 `holder` 与 `proof` 路径。
- `origin`：`original|purchased|cc0|original_placeholder`；**禁止 `ripped`/`extracted`**（校验器直接拒绝）。
- `replace_status`：`placeholder|replaced|final`。
- `importer`：必须是白名单里的官方导入器名；未知导入器 → 校验失败。
- 清单是**唯一真源**：导入器按清单逐条导入，导入后回写 `ue_path` 的实际结果；编辑器里手工新增但不在清单的资产在 M1–M2 审计中报错。

---

## 6. 导入流程（脚本入口；M1 已实装第 1 步，第 2–3 步后续任务卡实装）

建议命令入口（`Tools/newclient/validate_sources.py` 已在 LXJ-692 实装并验证；`import_assets.sh` / `audit_content.sh` **未实装、未验证**）：

```bash
# 1) 源校验（纯静态，可先做）
py Tools/newclient/validate_sources.py            # 期望：NEWCLIENT SOURCES: PASS (N assets)
# 2) 导入（需要编辑器/命令行；按批准范围）
bash Tools/newclient/import_assets.sh             # 期望：NEWCLIENT IMPORT: OK (N/N)
# 3) 产物导出与对账
bash Tools/newclient/audit_content.sh             # 期望：NEWCLIENT CONTENT: OK (manifest closed)
```

- 导入脚本只读 `Assets/NewClient/manifest.json`，逐条调用官方导入器；**不钉 factory**（Interchange 负责 glTF 的 mesh/skeleton/animation/贴图）；导入后把实际 `ue_path` 回写并对账。
- 导入失败立即停止并打印清单项 ID；不自动跳过、不自动降级。
- 每次导入写结构化日志（`Saved/NewClient/import-<utc>.log` 或 JSON），记录每条资产的结果与耗时；日志不进入仓库。
- 导入后的检查（**只盘点、不改世界**）：资产存在、类型正确、依赖引用只出现在 `/Game/NewClient/**`、贴图尺寸 ≤ 预算、无旧命名空间引用。

---

## 7. 校验与门禁（设计）

| 门 | 时机 | 检查内容 | 失败处置 |
| --- | --- | --- | --- |
| G1 源门 | 导入前 | 扩展名/格式白名单、PNG 尺寸、WAV 参数、glTF 无外部绝对路径、命名规范、`origin/license/proof` 齐备、无旧格式/旧 ID | 拒绝该资产，打印 ID |
| G2 清单门 | 导入前/后 | schema 字段齐、`id` 唯一、`ue_path` 在 `/Game/NewClient/` 下、`source` 文件存在且 SHA-256 匹配、`importer` 白名单 | 拒绝/报错 |
| G3 产物门 | 导入后 | 资产存在/类型；引用闭包只含 `/Game/NewClient/**` 与引擎基本类型；贴图 ≤ 2K；无 `Replica`/`Moxiang` 引用；避免 DataValidation 违规 | 阻断提交/发布 |
| G4 包门 | Shipping 前 | 打包产物文件清单中 `/Game/NewClient/**` 与清单一一对应；旧原型/原作路径 0 命中；无原作标识（文件名/文本/Logo）；许可登记覆盖全部 `kind` | 阻断发布 |
| G5 工作流门 | 每块 | 既有 `py Tools/preflight.py`、`bash Tools/log_scan.sh`、`bash Tools/audit_tooling.sh` | 按既有规则 |

- G3 的「旧内容 0 引用」目前只在新客户端内容上执行（不要求旧原型清零；旧原型的清理属于另一决定，本轮未获批准）。
- G4 的 Shipping 文件清单可由既有的包核对方式输出（具体命令在 M1 任务卡里写可复制命令 + 期望输出；**本轮未验证**）。
- **设计阶段不承诺这些命令已存在**；它们要在 M1/M2 任务卡里实装并实测。

---

## 8. 版权与来源

- 每资产在清单里有 `license` 与 `proof`（许可文本/采购记录/原创声明）；缺失即 G2 失败。
- 发布包不得含原作素材或未清除的原作标识（`AGENTS.md` 产品目标边界）。G4 在文件清单层面核对路径与命名，标量检查无法替代法律判断；**不向任何人承诺「法律零风险」**，最终版权判断需要法律意见。
- 占位资产（`origin: original_placeholder`）不得进入发布包：G4 要求 `replace_status` 全部为 `replaced` 或 `final`，`placeholder` 存在即失败。
- `SourceArt/NewClient/Licenses/` 保存许可/采购凭证文本；二进制凭证不入库时登记外链与哈希。

---

## 9. 与旧资产/旧格式的关系

| 旧对象 | 新管线关系 | 本轮动作 |
| --- | --- | --- |
| `/Game/Replica/**`、`/Game/Moxiang/**`、旧原型 `.uasset` | **不作为新管线输入** | 保留，不删除、不迁移 |
| `MOD`/`ANM`/`chx`/`man`/`BEFF`/`hfl` | 不属于新客户端运行时格式；只作参考记录 | 见格式规范；不做转换器 |
| 旧原型 Python 导入器（`Tools/*moxiang*` 等） | 不直接复用；只借鉴其官方导入路径经验 | 新脚本放 `Tools/newclient/` |
| 旧 103 场景/角色创建/UI 资产 | 需要时另立项重制为可替换原创资产 | 不在本轮范围 |

---

## 10. 里程碑（与最小原型对齐）

| 里程碑 | 管线交付 | 验收（静态，可本轮之外执行） |
| --- | --- | --- |
| P0 设计冻结 | 本文件 + 格式规范 + 最小原型设计 | 文档提交；`preflight` 通过；**不编译/不运行** |
| P1 源门 + 清单 | `Assets/NewClient/manifest.json` 初版、`validate_sources.py`、许可文本 | G1/G2 通过；负样本（缺许可/超 2K/旧格式）被拒绝 |
| P2 官方导入 | `Tools/newclient/import_assets.sh` + 导入日志 | 清单 N/N 导入；G3 通过；重复运行结果一致（幂等） |
| P3 场景与数据 | 关卡构建脚本、DataAsset、输入资产 | 关卡可重建；数据资产通过校验 |
| P4 包门（待放行） | G4 发布核对 | Shipping 文件清单核对；需要发布验证时按 owner 放行执行 |
| P5 运行时（待放行） | 最小闭环验证 | 见最小原型 M3；**本轮 not_started** |

---

## 11. 风险与未决

| 项 | 说明 | 处置 |
| --- | --- | --- |
| 原创源资产尚未生产 | 目前无已登记的原创角色/场景源；占位需合规 | P1 先用占位（原创/CC0/引擎基础），M4 替换 |
| UE 模块编译 | 本轮禁止编译；新模块能否在 5.8.4 下编过未知 | P2 前先做最小模块验证（获准后） |
| Interchange 行为 | glTF 骨架/动画经 Interchange 的表达式与命名映射需实测 | P2 用单一小样本先验后批量 |
| 2K/体积预算 | 现值来自 `Config/DefaultDeviceProfiles.ini`；新内容实际体积待测 | P2 后统计并写入报告 |
| 许可与法律 | 工具只能登记/门禁，不能替代法律意见 | 明确披露；发布前需人工/法律确认 |
| Shipping 核对命令 | 具体命令/脚本路径待实装 | P4 写可复制命令 + 期望输出 |

---

## 12. 验收记录（本轮）

- 本文件为设计交付；G1–G4 的脚本**本轮未实装、未运行**，已在文中逐项标 `未实装`/`未验证`。
- 当前可执行的工程门禁仍以既有为准：`py Tools/preflight.py`、`bash Tools/log_scan.sh`、`bash Tools/audit_tooling.sh`（收尾时由任务卡/handoff 记录结果）。
