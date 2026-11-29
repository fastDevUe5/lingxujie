# 创建角色界面（Creation UI）—— 规格与数据

> **⚠️ 2026-11-29 修订：本文件第 2 / 6 节"不做 3D 预览、角色先不进场景"是错的。**
> 原作创建角色是**独立场景**（登录图 103 + 固定机位 + 右下角 `$CHARMAKEDLG` 面板），人和选项都能预览。
> 源码证据、逐元素坐标、42 项中文选项表都在 **[CREATION-UI-ORIGINAL.md](CREATION-UI-ORIGINAL.md)**，
> 复刻按那一份做。
>
> 本文件余下内容保留为**过渡期的骨架规格**（CVar、纯函数 `LXJStepIndex`、3 条测试、卡片式布局）：
> 那套代码（`Source/LingXuJie/LXJCreation.*`、`LXJCreationData.h`、`Private/Tests/LXJCreationTests.cpp`）
> 已实现、测试全绿，但**形态会被原作面板替换**，只有纯函数与测试留用。

> 现状（2026-11-29）：**数据已生成**，**界面待实现**。
> 按人的要求：**角色暂时不进场景**，数据先用静态 JSON 过渡。

## 1. 数据（已生成，可校验）

`Assets/UI/character_creation.json`，由 `Tools/creation_data.py` 从研究区模型生成：

| 类别 | 数量 | 默认（= man.chx 声明） |
| --- | --- | --- |
| body | 6 | `m_body01` |
| hair | 11 | `m_hair01` |
| face | 8 | `m_face01` |
| hand | 3 | `m_hand01` |
| shoes | 2 | `m_shoes01` |

共 **5 类 / 30 个选项**。

```bash
py Tools/creation_data.py           # 重新生成
py Tools/creation_data.py --check   # 期望 "data matches the models"；模型变了会显示 OUT OF DATE
```

## 2. 界面形态（为什么不是 UMG 蓝图）

项目硬约束：**玩法逻辑不进蓝图**，C++ + Python。
所以界面用 **C++ Canvas HUD** 绘制（现有 `LXJHUD` 就是 Canvas HUD：血/灵/技能栏/等级），
不引入 Widget Blueprint，避免"逻辑藏在蓝图里"。

| 元素 | 内容 |
| --- | --- |
| 标题 | 创建角色 |
| 左列 | 5 行：类别名 + 当前选项名 + `‹ 序号/总数 ›` |
| 右列 | 说明面板（静态文案；**不显示 3D 角色**，符合"先不进场景"） |
| 底栏 | `↑↓` 选行 `←→` 换项 `Enter` 确认 `Esc` 取消 |

**输入**：键盘（`Up/Down/Left/Right/Enter/Escape`），在 HUD 里用 `APlayerController::IsInputKeyDown` 轮询，
与现有 `UpdateCombatInput` 同一套手法（项目里已在用，不引入新框架）。

## 3. 状态机（纯函数，可被测试）

```
ECreationState { Browsing, Confirmed, Cancelled }
```

- `Browsing`：可移动/换项；
- `Confirmed`：记录选择（5 个 index），打印 `[LingXuJie] CREATE: body=m_body03 hair=m_hair05 ...`，然后**暂时原地不动**（角色不进场景）；
- `Cancelled`：回到默认。

判定与索引推进写成**纯函数** `LXJStepIndex(current, delta, count)`，配 3 条自动化测试（首尾环绕、单选项不越界），
和 `LXJChooseAnimState` 一样可以机器验证。

## 4. 怎么打开（静态过渡期的开关）

用 CVar 控制，默认 **关**，不影响正常游戏：

```
LingXuJie.ShowCreation 1     # 勾选后 HUD 显示创建界面
```

验证：`bash Tools/uepy.sh Saved/scratch/pie_clip_log.sh`（PIE 内）观察日志出现
`[LingXuJie] CREATE:`；关闭 CVar 后不再出现。

## 5. 验收（做到才算完成）

1. `py Tools/creation_data.py --check` → `data matches the models`；
2. PIE 内按 `↑↓←→` 能改选择、`Enter` 打印一次完整的 5 项选择日志；
3. `bash Tools/run_tests.sh` → 全绿（含 3 条新增的索引推进测试）；
4. `bash Tools/log_scan.sh` → `RESULT: 0`；
5. 截图一张（界面在画面里可见）。

## 6. 明确不做（本期）

- 不做 3D 预览（人明确说角色先不进场景）；
- 不写存档（静态过渡，选择只进日志 + CVar 保留在内存）；
- 不做鼠标拖拽/滚动条；
- 不做多语言。

## 7. 待补的数据关联（与创建界面有关）

- 每个部件的**贴图名**已能从模型材质块取到（见 `Docs/CHARACTER-ASSETS.md` §8 的"贴图来自"列），
  但"选中该部件后实际会用哪张贴图"还要在生成角色时再走一遍映射；
- 装备（衣/鞋）不在本界面范围内：人说过"穿着可以是装备也可以是时装"，属于下一步。
