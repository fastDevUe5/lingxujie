# 全新资产管线设计（2026-12-30）

> **路线已作废（2026-12-30，D32/LXJ-694）**：本文件记录的“全新自产资产管线/先占位后替换”不再用于本轮复刻。当前路线是以原版 `.mod/.anm/.tga/.chx/.bin` 为唯一资产真源直接消费，不使用自产资产替换；本文仅作 LXJ-692/693 工程验证历史记录，不得作为复刻交付或验收依据。见 `Docs/reports/LXJ-694-original-client-replica-route.md`。

> 性质：**设计文档（含实施状态更新）**。LXJ-692/693 已在 owner 本次授权下实装并实测 G1/G2、headless 全量导入与占位来源门；G4 发布包门、M4 原创美术替换仍为未实装/未验证。
> 依据：owner 2026-12-30 原决定（先设计新客户端最小原型与全新资产管线）与本次总目标授权（补齐运行时、本地存档与可重复资产管线）。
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

## 6. 导入流程（脚本入口；LXJ-693 已实装并实测）

一键命令入口（2026-12-30 实测 22/22；`audit_content.sh` 的独立内容审计仍未实装，当前产物检查由 `import_assets.sh` 内部的 `verify_asset` 与 `check_import.py` 完成）：

```bash
# 可重复全链路（重新生成原创占位源 → G1/G2 → 校验器自测 → headless 全量导入/G3 → 占位来源门）
bash Tools/newclient/run_asset_pipeline.sh
# 期望：GEN: manifest entries = 22 / NEWCLIENT SOURCES: PASS (22 assets) /
#       NEWCLIENT SELF-TEST: PASS (positive 1 + negative 7/7) /
#       IMPORT GATE ... passed=22 failed=0 / RESULT: PASS /
#       PLACEHOLDER GATE: PASS (22 placeholder assets, 8 kinds; NOT release art) /
#       NEWCLIENT PIPELINE: PASS
# 只做占位来源/清单对账（不重导入，读上次 full 报告）
py Tools/newclient/check_placeholders.py          # 期望：PLACEHOLDER GATE: PASS（同上）
```

- 导入脚本只读 `Assets/NewClient/manifest.json`，逐条调用官方导入器；glTF 网格走 Interchange（不钉 factory，显式关闭 Interchange 的贴图管线，避免源 PNG 被重复导入），贴图/音频/数据资产/Enhanced Input 用对应官方 factory；导入后逐个核对实际对象类、路径与网格 bounds，写结构化报告。
- 导入失败立即停止并打印清单项 ID；不自动跳过、不自动降级。
- 每次导入写结构化 JSON 报告（`Saved/newclient/import_<mode>_report.json`）与 UE 日志（`Saved/newclient/import_<mode>_ue.log`）；日志不进入仓库。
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

- G3 当前实装口径：22/22 资产存在、类与 `ue_path` 对账、无导入/验证问题；独立 `audit_content.sh`（依赖闭包/贴图预算的全量审计）**仍未实装**，本轮不宣称已完成。
- G4 的 Shipping 文件清单核对**仍未实装/未验证**；本轮不打包 Shipping（不在最小原型验收范围）。
- 占位来源门由 `check_placeholders.py` 执行：要求本轮 22 条全部为 `original_placeholder` + `placeholder` + `ORIGINAL-PROJECT-PLACEHOLDER` 许可证明、8 类最低数量齐全、且 full 导入报告全部 `ok`。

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
| P0 设计冻结 | 本文件 + 格式规范 + 最小原型设计 | 文档提交；`preflight` 通过 |
| P1 源门 + 清单 | `Assets/NewClient/manifest.json`、`validate_sources.py`、许可文本 | **已完成（LXJ-693）**：PASS (22 assets)；自测 1 正 + 7/7 负样本 |
| P2 官方导入 | `Tools/newclient/run_asset_pipeline.sh`、`import_assets.sh`、导入报告 | **已完成（LXJ-693）**：full 22/22，连续两次运行结果一致；独立 G3 闭包审计未实装 |
| P3 场景与数据 | 关卡构建/保存、DataAsset、Enhanced Input、UMG HUD | **已完成（LXJ-693）**：地图 `/Game/NewClient/Maps/L_NewClient_Arena` 保存并设为 `ANXJGameMode`；运行时 selftest PASS |
| P4 包门（待放行） | G4 发布核对 | Shipping 文件清单核对；需要发布验证时按 owner 放行执行 |
| P5 运行时 | 最小闭环验证 | **headless 已验证（LXJ-693）**：移动/战斗/计数/反击/重生/存档读写/重置 PASS；窗口手动试玩与 Shipping 未验证 |

---

## 11. 风险与未决

| 项 | 说明 | 处置 |
| --- | --- | --- |
| 原创源资产尚未生产 | 当前 22 条全部是原创程序占位，不是发行美术 | 发布前按 M4 替换并重新走 G1–G4 |
| UE 模块编译 | **已验证**：`bash Tools/build_all.sh --skip-level` → Result: Succeeded，生成 UnrealEditor-LXJNewClient.dll | 类布局变化仍走 UBT，不依赖热重载 |
| Interchange 行为 | **已实测**：glTF 2.0 源以米为单位时正常导入；厘米数值会被放大 100 倍；未钉 factory 时产生嵌套目录 | 占位 gen 按米输出；Interchange 显式关闭 `import_materials`；导入器设置 `use_source_name_for_asset`、关闭子目录 |
| 2K/体积预算 | 现值来自 `Config/DefaultDeviceProfiles.ini`；新内容实际体积待测 | P2 后统计并写入报告 |
| 许可与法律 | 工具只能登记/门禁，不能替代法律意见 | 明确披露；发布前需人工/法律确认 |
| Shipping 核对命令 | 具体命令/脚本路径待实装 | P4 写可复制命令 + 期望输出 |

---

## 12. 验收记录（2026-12-30，LXJ-693）

- 已实测：`bash Tools/newclient/run_asset_pipeline.sh` → `NEWCLIENT PIPELINE: PASS`（22 资产，导入 22/22，占位门 22）。详细日志与命令见 `Docs/reports/LXJ-693-new-client-playable.md`。
- 未实装/未验证：独立 `audit_content.sh` 依赖闭包审计、G4 Shipping 包门、M4 原创美术替换、窗口手动试玩与像素级画面验收。
