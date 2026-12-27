# 任务卡：LXJ-594（workflow · 原型导向开发与资产来源/替换原则写入项目真源）

> owner：`DeepSeek（记录 owner 决定）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`workflow`；基线提交：`fbe9857`（owner 2026-12-27 确认：「像不像原作其实并不重要……目的是低成本高效开发并且无版权风险」「可以」写进项目原则）。

## 唯一目标

把 owner 新定的产品原则写入项目真源 `Docs/DECISIONS.md`、`AGENTS.md`、`Docs/PLAN.md`：
复刻只作原型/验证手段，验收看功能、性能、成本、资产可替换性与来源风险，不再以“像不像原作”为标准；
原型素材隔离并登记来源/授权/替换状态，发行包不得含原作/未授权素材。

## 先读

- `Docs/DECISIONS.md`（D18/D20/D28/D29）
- `AGENTS.md`「产品目标与原型边界」
- `Docs/PLAN.md`（原型开发计划 v5）

## 允许修改

- `Docs/DECISIONS.md`、`AGENTS.md`、`Docs/PLAN.md`
- `Docs/tasks/LXJ-594-prototype-oriented-principles.md`、`Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`

## 禁止

- 不改代码/内容资产/构建工具；不把“版权可控”写成“法律零风险”保证。
- 不删除历史决策记录，只标明修订关系（D18/D20 由 D28/D29 修订）。

## 执行步骤

1. `DECISIONS.md`：修订 D18/D20，新增 D28（复刻=原型，不按像不像验收）与 D29（来源/授权/替换/发行门禁）。
2. `AGENTS.md`：新增「产品目标与原型边界」工作规则，明确停止像素级还原默认工作、优先可替换结构、来源披露。
3. `PLAN.md`：改为原型开发计划 v5，六段验收改为功能/性能/可替换/来源门禁，更新当前状态指针。
4. 提交工作并 handoff 写 NEXT-SESSION 第 636 节；不宣称法律意见或零风险保证。

## 验收命令与期望

```bash
& 'C:\Program Files\Git\bin\bash.exe' -lc "cd /c/Users/tk/Desktop/lingxujie && source Tools/env.sh && py Tools/preflight.py"
# 期望：PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' -lc "cd /c/Users/tk/Desktop/lingxujie && grep -n 'D28\\|D29' Docs/DECISIONS.md && grep -n '产品目标与原型边界' AGENTS.md && grep -n '原型开发计划 v5' Docs/PLAN.md"
# 期望：三份文件均命中新条款
git diff --check
# 期望：无输出、exit 0
```

## 覆盖范围与盲区

- 覆盖：三份文档的新原则条款与 diffs；preflight 通过。
- 盲区：尚未建立资产来源/授权登记表与发行门禁脚本；本次只写原则，不产生代码级新门禁，也不构成法律意见。

## 止损

同一问题两轮没有新证据就停止写卡点报告；不靠改阈值/删除检查掩盖。

## 交接

- 完成后把证据写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/AgentScratch/handoff_lxj594.json`；收尾检查 `py Tools/preflight.py` 与 `git status`。

## 结果（≤5 行）

- 提交：见本卡工作提交（LXJ-594）；验收：`PREFLIGHT: ready`；`git diff --check` 通过。
- 改动：`Docs/DECISIONS.md` 修订 D18/D20 + 新增 D28/D29；`AGENTS.md` 新增「产品目标与原型边界」；`Docs/PLAN.md` 升至原型开发计划 v5。
- 偏差与风险：只写原则，尚未建立机器化的素材来源/替换台账与发布门禁；版权零风险不可保证。
- 完整证据：`Docs/NEXT-SESSION.md` 第 636 节。
