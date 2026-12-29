# Tools/newclient — 新客户端资产管线脚本

本目录只放新客户端（`/Game/NewClient/`、`SourceArt/NewClient/`、`Assets/NewClient/manifest.json`）
的管线脚本，不依赖旧 `LingXuJie` / `/Game/Replica/` 内容，也不调用旧复刻期导入器。

规则与 schema 见 [`Docs/NEW-ASSET-PIPELINE.md`](../../Docs/NEW-ASSET-PIPELINE.md)。

## 已实装（M1 / LXJ-692）

```bash
py Tools/newclient/validate_sources.py
# 期望：NEWCLIENT SOURCES: PASS (0 assets)   —— 空清单位通过；有资产时逐条按 §4/§5 校验

py Tools/newclient/validate_sources.py --self-test
# 期望：NEWCLIENT SELF-TEST: PASS (positive 1 + negative 7/7)
```

`validate_sources.py` 是纯静态校验（无编辑器、无引擎、无网络），检查：

- 必填字段：`id` / `kind` / `source` / `source_sha256` / `ue_path` / `importer` / `license` / `origin` / `replace_status`；
- 许可：`license.code` / `holder` / `proof` 非空且 proof 文件存在；`purchased` / `cc0` 必须有 http(s) `source_url`；
- 来源：`origin` 仅接受 `original|purchased|cc0|original_placeholder`（`ripped` / `extracted` 直接拒绝）；
  `original_placeholder` 必须是 `replace_status: placeholder`；
- 源文件：项目内相对路径、扩展名按 `kind` 白名单（网格/动画 `.gltf`/`.glb`、贴图 `.png`、音频 `.wav`、数据 `.json`/`.csv`）；
- 内容：sha256 与文件一致；PNG ≤ 2048×2048；WAV 16-bit PCM @ 44.1/48 kHz；glTF 2.x 且 buffer URI 只能是相对路径且文件存在；JSON/CSV 为无 BOM 的 UTF-8；
- 命名：ID 仅 ASCII 字母数字下划线、唯一、禁止 `LXJ`/`Replica` 前缀；`ue_path` 必须在 `/Game/NewClient/` 下且叶名等于 ID；
- `importer` 白名单：`interchange_gltf|texture_factory|sound_factory|data_asset|data_table|manual_ue_editor|python_build_script`。

## 尚未实装（后续任务卡）

- `import_assets.sh`（G3 官方导入）、`audit_content.sh`（G3/G4 产物与包门）；
- `Assets/NewClient/manifest.json` 目前是初始空清单；实际资产录入前先准备 `SourceArt/NewClient/` 源文件与 `Licenses/` 证明。
