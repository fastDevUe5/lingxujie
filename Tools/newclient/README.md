# Tools/newclient — LXJNewClient 原型资产管线与运行时自测

本目录只服务新客户端（`/Game/NewClient/`、`SourceArt/NewClient/`、`Assets/NewClient/manifest.json`、`Source/LXJNewClient/`），不依赖旧 `LingXuJie` 玩法类或 `/Game/Replica/` 内容。
规则与 schema 见 [`Docs/NEW-ASSET-PIPELINE.md`](../../Docs/NEW-ASSET-PIPELINE.md)；完整验收证据见 [`Docs/reports/LXJ-693-new-client-playable.md`](../../Docs/reports/LXJ-693-new-client-playable.md)。

## 一键复现（2026-12-30 实测 PASS）

```bash
# 1) 可重复资产管线：生成占位源/清单 → 源/清单门 → 校验器自测 → headless 全量导入 → 占位来源门
bash Tools/newclient/run_asset_pipeline.sh
# 期望：GEN: manifest entries = 22 / NEWCLIENT SOURCES: PASS (22 assets) /
#       NEWCLIENT SELF-TEST: PASS (positive 1 + negative 7/7) /
#       IMPORT GATE ... passed=22 failed=0 / RESULT: PASS /
#       PLACEHOLDER GATE: PASS (22 placeholder assets, 8 kinds; NOT release art) /
#       NEWCLIENT PIPELINE: PASS

# 2) 先编过客户端模块（类布局没变时也可走 live_compile；本题首次/类变化时用 UBT）
bash Tools/build_all.sh --skip-level
# 期望：Result: Succeeded、build exit code: 0，关卡不动

# 3) headless 玩法闭环自测（移动→攻击→击败计数→反击→保存→改状态→读取→重置删档）
bash Tools/newclient/run_selftest.sh
# 期望：SELFTEST RESULT: PASS；另外直接看同一命令回显的
#       INPUT bound move=1 attack=1 save=1 load=1 reset=1
#       HUD created class=NXJHUDWidget
#       SELFTEST move dist=140.2 ...（阈值 ≥ 80）
#       COUNTER damage=8 player_hp=...
#       SELFTEST save-load ... dist=0.0 defeats=1
#       SELFTEST reset defeats=0 deaths=0 hp=120 dist=0.0 saveGone=1
```

> `run_asset_pipeline.sh` 会重新生成原创占位源并重写占位清单。以后替换成真实原创美术时，不要跑第 1 步的生成器；改为逐条执行 `validate_sources.py`、`import_assets.sh full`、`check_placeholders.py`（后者届时需按替换策略调整）。

## 分步命令

```bash
py Tools/newclient/gen_placeholders.py               # 重生成 22 条原创占位源 + manifest
py Tools/newclient/validate_sources.py               # G1/G2：字段/许可 proof/来源/SHA/尺寸/命名
py Tools/newclient/validate_sources.py --self-test   # 1 正 + 7 负样本
bash Tools/newclient/import_assets.sh pilot          # ≤12 条 pilot（可选）
bash Tools/newclient/import_assets.sh full           # headless 全量导入 + check_import.py 对账
py Tools/newclient/check_placeholders.py             # 占位来源门（要求 full 报告 22/22）
```

## 手动游玩（2026-12-30 实机验证基础闭环）

```bash
bash Tools/newclient/run_play.sh
# 窗口模式加载 /Game/NewClient/Maps/L_NewClient_Arena
```

操作（`IMC_NXJ_Default` 9 条映射）：`W/A/S/D` 移动，鼠标左键或空格攻击，`G` 保存，`L` 读取，`R` 重置并删除存档。

> 手动保存/读取用 `G`/`L`，不用 `F5`/`F9`：实机验证发现 Development `-game` 窗口下 `F5` 会同时触发 UE 的 ShaderComplexity 调试视图（见报告 §4 第 6 条）。

## 文件

| 文件 | 作用 |
| --- | --- |
| `gen_placeholders.py` | 原创程序占位源生成器（4 贴图/4 材质定义/4 glTF 网格/1 WAV/2 DataAsset/5 InputAction/1 IMC/1 地图配置，写入 manifest） |
| `validate_sources.py` | 纯静态 G1/G2 门禁 + `--self-test` |
| `import_assets.sh` | Git Bash 启动器：`full/pilot`，检查无 GUI 编辑器后调用 headless `UnrealEditor-Cmd -run=pythonscript` |
| `ue_import_assets.py` | 编辑器内导入与核对（官方 Interchange 网格 + 对应 factory，数据资产/Enhanced Input/UMAP 保存） |
| `check_import.py` | 解析导入报告并按清单核对 22/22、类名非空 |
| `check_placeholders.py` | 占位来源与许可证明门禁（非发行资产声明） |
| `run_asset_pipeline.sh` | 资产管线一键复现与门禁汇总 |
| `run_selftest.sh` | headless `-game` 启动 + 日志/报告判定 |
| `check_selftest.py` | 解析 `SELFTEST` 与 `NewClient` 日志，输出 JSON 报告与 `SELFTEST RESULT` |
| `run_play.sh` | 手动窗口启动脚本（2026-12-30 经 CUA 实机验证；用 G/L/R） |

## 产出报告（`Saved/` 不入库，可重跑生成）

- `Saved/newclient/import_full_report.json`、`Saved/newclient/import_full_ue.log`
- `Saved/newclient/import_pilot_report.json`、`Saved/newclient/import_pilot_ue.log`（跑 pilot 时）
- `Saved/newclient/runtime_selftest_report.json`、`Saved/newclient/runtime_selftest_ue.log`

## 当前限制（如实披露）

- 22 条资产全部是原创程序占位（`original_placeholder` / `placeholder` / `ORIGINAL-PROJECT-PLACEHOLDER`），**不是发行美术**，不含任何原作素材。
- 运行时 headless（`-nullrhi`）自动闭环与窗口实机基础闭环均已验证（2026-12-30：WASD、Space 攻击、击败/重生、G 保存、L 读取、R 重置；截图见 `Saved/AgentScratch/newclient_demo/`，本地不入库）；HUD 字体/版式仅做目视，手感/帧率/长时稳定性与 Shipping 打包启动仍未验证。
- 无联网、无账号、无服务器；存档仅覆盖本原型的玩家 HP/位置/朝向/计数，槽位 `NXJ_Prototype_Save`。
