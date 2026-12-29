# 任务卡：LXJ-693（new_client_minimal_playable）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`。
> scope：`new_client_playable`；基线提交：`808ec1f7`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。完整证据与偏差见 `Docs/reports/LXJ-693-new-client-playable.md` 与 `Docs/NEXT-SESSION.md` 第 737 节。

## 唯一目标

在独立模块 `LXJNewClient`、独立内容区 `/Game/NewClient/` 与原创造型源 `SourceArt/NewClient/` 内，交付一个可编译、可 headless 自动验证的最小可玩客户端闭环：移动/攻击/击败并重生目标/计数、保存与读取玩家状态与计数并重置，且 22 条资产可通过可重复执行的「源校验 → manifest → headless 导入 → 占位来源门」管线。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 第 736 节（上一卡）；本卡交接待写第 737 节
- `Docs/NEW-CLIENT-MINIMAL-PROTOTYPE.md`
- `Docs/NEW-ASSET-PIPELINE.md`
- `Docs/reports/LXJ-693-new-client-playable.md`

## 允许修改

- `Source/LXJNewClient/`、`Tools/newclient/`
- `SourceArt/NewClient/`、`Assets/NewClient/manifest.json`
- `Docs/NEW-CLIENT-MINIMAL-PROTOTYPE.md`、`Docs/NEW-ASSET-PIPELINE.md`、`Docs/reports/LXJ-693-new-client-playable.md`、`Docs/tasks/LXJ-693-new-client-playable.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`
- `LingXuJie.uproject` 的模块登记与 `.gitignore` 的 NewClient 大二进制忽略项

## 禁止

- 不联网、不登录原客户端、不调用原客户端服务器、不逐字节还原。
- 不使用任何原客户端素材、Logo、文本或名字；全部资产为原创程序占位并在清单登记来源/许可/替换状态，不得声称可发行美术或法律零风险。
- 不修改旧 `Source/LingXuJie/` 运行时代码、旧地图、旧存档与 `/Game/Replica/` 内容；本卡不重建旧关卡。
- 不在 GUI 编辑器做批量保存；超过 12 条走 headless `UnrealEditor-Cmd.exe -run=pythonscript`。
- 不擅自关闭用户可见编辑器；不扩大本卡范围到打包释放或正式美术替换。
- 不删测试、不改阈值来掩盖失败；同类问题两轮无新证据就停下报卡点。

## 执行步骤

1. 读懂旧工程可复用的插件/资产管线约定与 `LXJ-692` 留下的 M1 数据资产/校验脚本。
2. 写原创占位生成器、manifest、静态源校验（含正负自测）与占位来源门禁。
3. 用官方 Import 路径完成 pilot 12 条 + full 22 条 headless 导入与对账，修正单位/嵌套路径/清单类名/地图模式对账。
4. 实现独立 `LXJNewClient` 运行时：`ACharacter` 移动与攻击、生命/战斗组件、目标击败/重生、`UGameInstanceSubsystem` + `USaveGame`、Enhanced Input、UMG `UUserWidget` HUD、headless `-NXJSelfTest` 闭环。
5. 编译（`Tools/build_all.sh --skip-level`）、运行 `Tools/newclient/run_selftest.sh` 与 `Tools/newclient/run_asset_pipeline.sh` 到 PASS；写报告/任务卡/README/设计文档/交接并提交。

## 验收命令与期望

```bash
bash Tools/newclient/run_asset_pipeline.sh
# 期望尾行：NEWCLIENT PIPELINE: PASS；此前含
# GEN: manifest entries = 22
# NEWCLIENT SOURCES: PASS (22 assets)
# NEWCLIENT SELF-TEST: PASS (positive 1 + negative 7/7)
# IMPORT GATE mode=full expected=22 processed=22 passed=22 failed=0
# PLACEHOLDER GATE: PASS (22 placeholder assets, 8 kinds; NOT release art)

bash Tools/build_all.sh --skip-level
# 期望：Result: Succeeded；build exit code: 0

bash Tools/newclient/run_selftest.sh
# 期望：SELFTEST RESULT: PASS；回显含
# INPUT bound move=1 attack=1 save=1 load=1 reset=1
# HUD created class=NXJHUDWidget
# SELFTEST move dist=140.2 ...（≥80）
# COUNT defeats=1 deaths=0
# SELFTEST save-load dist=0.0 defeats=1
# SELFTEST reset defeats=0 deaths=0 hp=120 dist=0.0 saveGone=1
```

```bash
py Tools/preflight.py
# 期望：PREFLIGHT: ready（本卡 done、current.json 已完成交接后）
bash Tools/log_scan.sh
# 期望：RESULT: 0
bash Tools/audit_tooling.sh
# 期望：RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：`LXJNewClient` 模块真实编译；22 条原创占位资产源/清单/格式/sha 门、headless full 导入对账、占位来源门；Enhanced Input 5 个动作绑定、UMG HUD 控件创建、每帧输入驱动的移动（140.2cm）、攻击/伤害/击败计数与 2s 重生、反击伤害、保存/读取/重置后状态和计数（headless `-game -nullrhi -NoSound` 日志断言）；窗口 `-game` 实机演示（2026-12-30，CUA 后台键鼠）：W 前进、Space×3 击败/目标 2s 重生、G 保存、后退受伤后 L 读取恢复 HP 与位置、R 重置，HUD 全程可见；`F5` 与 UE 调试视图冲突已改 `G/L` 并复验。
- 盲区：① 所有资产为原创程序占位，非发行美术；② HUD 只验证控件创建与状态推送，窗口截图供目视/文案核对，未做像素/布局/字体断言；③ 窗口已做基础闭环，但未做手感/帧率/长时稳定性测试；④ 未打包 Shipping、未验证启动器；⑤ 未实现/未运行独立 `audit_content.sh` 内容闭包审计（当前用 manifest + 导入报告 + 占位来源门禁对账）；⑥ 旧 `LingXuJie` 玩法未回归（本卡不改它）。
- 证据等级：编译与门禁/自测日志为 `measured`（脚本 stdout、退出码、报告文件）；运行时为单次 headless 运行与多次修复后复测; “占位资产不含原作素材”由生成器/来源门/代码路径覆盖，不构成法律意见。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（官方路径出处／做了什么／证据／怀疑原因 A/B/C），不得用改阈值、删测试、调用原客户端或非官方绕路掩盖。需要 owner 决策的事项（正式美术来源授权、窗口人工试玩、Shipping 发布）记 `blockers.md` 标 `needs_owner`，先完成不依赖部分。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（第 737 节），再跑 `py Tools/handoff.py --spec Saved/scratch/handoff.json`；它会写 `NEXT-SESSION`、重写 `Docs/workflow/current.json` 并提交指针。工作提交须先完成，工作区必须干净。
- 收尾还要：`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）。
- 结果不超过 5 行，只写提交、修改文件、验收 PASS/FAIL、偏差与风险；完整证据见报告与第 737 节。

## 结果（≤5 行）

- 工作提交：`71fa579f`；演示修复提交与指针提交：见第 738 节。
- 验收：`NEWCLIENT PIPELINE: PASS`（22/22）、`Result: Succeeded`、`SELFTEST RESULT: PASS`、窗口实机 G/L/R + 击败/重生 PASS、`PREFLIGHT: ready`。
- 偏差与风险：全 22 条为原创占位资产（非发行美术）；窗口基础闭环已验，但无 HUD 像素/字体/手感帧率验收、未做 Shipping 打包；独立 `audit_content.sh` 仍未实装，由占位来源门禁对账替代。
- 完整证据：`Docs/NEXT-SESSION.md` 第 737/738 节 / `Docs/reports/LXJ-693-new-client-playable.md`。
