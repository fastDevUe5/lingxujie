# 协作工作流核心（由 Tools/retro.py report 生成）

> 每会话开工先读这一页。它是 `Docs/workflow/lessons.json` 的蒸馏版；
> 改规则请 `py Tools/retro.py add ...` 后重跑 `report`，不要只改这里。

> **证据标准**：只有 `measured`（直接测量）或 `reproduced`（独立复现）
> 才能成为 `enforced` 规则；`observed` 只能写 `documented`，
> `hypothesis` 只能进 `debt`，永远不会出现在下面的规则表里。

## 最高优先规则

### character

| ID | 证据 | 教训 | 规则 | 检查 / 独立验证 | 状态 |
| --- | --- | --- | --- | --- | --- |
| L001 | measured | FSkeletalMaterial 数组改了再写回是静默无效 | 必须新建 unreal.SkeletalMaterial 结构体再整体赋值，并读回验证 | bash Tools/uepy.sh Tools/character_check.py -> TOTAL: OK（不得出现 MaterialInstanceConstant） + Saved/Logs 中无 MaterialInstanceConstant 警告；mesh.materials 读回为 Material | enforced |
| L002 | measured | 身体黑块是 .mod 零/朝内法线，不是材质 | 导出时调用 recompute_normals()，检查 zero=0、inward<=20% | py Tools/mod_inspect.py <mod> -> normals: zero=0 + glTF NORMAL accessor 统计 zero=0/355（第二数据路径） | enforced |
| L007 | measured | m_shoes01 的影响记录是 32 字节，不是 44 | 解析器自动在 44/32/16/8 里选合法对最多的步长，并按 start+count 读满记录 | py Tools/mod_inspect.py .../m_shoes01.mod -> stride=32 valid=50 + scan_shoe_stride.py: stride=32 valid=50（直接字节扫描） | enforced |
| L009 | measured | glTF POSITION accessor 必须保留 min/max | 改写顶点后重新计算并写回 min/max | Tools/character_check.py 能加载网格 + LogInterchangeEngine: Interchange import completed（导入成功日志） | enforced |
| L013 | measured | 新建材质没有 MATUSAGE_SKELETAL_MESH 会被换成默认灰材质 | 所有给 SkeletalMesh 用的材质，无论新建还是复用，都要先 has_material_usage/set_material_usage 再保存 | bash Tools/uepy.sh Tools/character_check.py -> TOTAL: OK（缺 usage 会报 BAD） + Saved/Logs 不再出现 'missing usage flag SkeletalMesh'；画面靴子由灰变红金 | enforced |
| L003 | measured | 用颜色判断衣服，导致反复换贴图 | 先剪影、再块染色、最后 UV；颜色只做最终确认 | Tools/render_silhouettes.py 输出对照表 | documented |
| L004 | measured | ModList 下标是行号-3，不能心算 | 必须用 models.index(name) 或脚本打印 index 核对 | Docs/CHARACTER-PIPELINE.md 事实表 + mod_inspect | documented |
| L005 | measured | 物品名必须按 GBK 解码二进制表 | 从 ItemList.bin.txt 按 GBK 解码，并与 col3/模型表交叉核对 | Docs/CHARACTER-PIPELINE.md 物品表 | documented |
| L006 | observed | 改已被网格引用的材质会触发 !IsRooted() 崩溃 | 只新建材质资产再赋槽，不 delete_all_material_expressions 在用材质 | Tools/character_check.py 读回材质类 | documented |
| L008 | observed | 鞋间隙原假设作废：由 L012 的 body01 隐藏解释 | 叠穿保留 body01 内层；不要用 bind 假设解释视觉间隙 | 待补：鞋 bind 检查 | documented |
| L012 | observed | 把 body01 隐藏后，袍摆和鞋之间出现断脚 | 叠穿模型保留 body01 作为内层皮肤/腿，不要整段隐藏；只隐藏会穿模的躯干块 | Saved/Screenshots/body_under_robe.png 与 character_check.py 槽位报告 | documented |
| L014 | observed | mirror audit before swapping assets | check axes, winding, L/R weights, UV before changing assets | — | documented |

### workflow

| ID | 证据 | 教训 | 规则 | 检查 / 独立验证 | 状态 |
| --- | --- | --- | --- | --- | --- |
| L010 | observed | 为清日志反复重启编辑器 | 日志用 log_scan 白名单或自然新会话处理；重启只允许类布局/LiveCoding 失败/打包 | preflight.py workflow gate + py Tools/editor_restart.py --status | documented |
| L011 | observed | 同一问题连续试错，不写测量报告 | 同一层两次没结论就停下，写“卡在哪层/证据/下一步 A/B” | Docs/CHARACTER-PIPELINE.md 五层验收 | documented |

## 重复错误升级

同一 area 出现两条以上 `enforced` 教训时，`stats` 会提示；
第三条同类错误必须升级为硬规则或新增机器检查，不能只写文档。
