# 角色资产与数据（调研表）

> **规矩**：任何一块内容开工前，先把这一块的"资料表"补完（来源：研究区 `C:\Users\tk\Desktop\moxiang-study`），
> 再动手。表里每条都要有**出处**和**验证命令**；没验证的标 ⚠️。
>
> 研究区只读、单向（研究 → 工程），不要在工程里重新逆向格式。

## 1. 玩家角色的定义（客户端自己的说法）

来源：`resources/chx/man.chx`（30,823 字节），用 `Saved/scratch/survey_character_chx2.py` 读出：

| 字段 | 值 | 含义 |
| --- | --- | --- |
| `MOD_FILE_NUM` | **5** | 基础部件就 5 个文件 |
| `MOD_FILE_NAME` ×5 | `M_HAIR01` `M_face01` `M_Body01` `M_hand01` `M_shoes01` | 头发 / 脸 / 身体 / 手 / 鞋 |
| `MOTION_NUM` | **466**（每个部件各一份） | 动作表，名字是 `m001.anm` … `mNNN.anm`，**语义名在 .anm 内部** |

**结论**：`man.chx` 只定义**身体基础**，**不含衣服**。
复现：`py Saved/scratch/survey_character_chx2.py` → 期望 `MOD_FILE_NUM … text=MOD_FILE_NUM.5`。

## 2. 衣服从哪来（装备模型，不在 man.chx 里）

来源：研究区 `Docs/item-model-to-mod.md`（客户端源码 `AppearanceManager.cpp` + 实测双重证据）

```
装备外观模型 = ModList_<性别>.bin[ 物品表 col3 ]
   col3 = Part3DModelNum（模型清单下标）
   col30 = Part3DType（0=头 1=武器 2=衣服 3=鞋 6=披风 8=护腕 9=腰带 10=消耗品）
```

| 物品 id | 名字 | col3 | `ModList_M[col3]` | 结果 |
| --- | --- | --- | --- | --- |
| 24250 | 衩山兵雾衣 | 152 | `23250_lod2.mod` → **23250.mod** | 衣服，贴图 `sm_dress01.tga` |
| 28250 | 土布靴 | 210 | **27250.mod** | 鞋/靴，贴图 `m_kinrin_s.tif` |

**关键事实**：1,000 件衣服只落在 **30 个模型**上（`23000_lod2.mod` … `23290_lod2.mod`），
即"共享网格 + 各自贴图"；`23xxx / 27xxx` 从未解包到 `resources/mod`，需要从 `Character.pak` 取。

## 3. 数据规模（研究区能力报告，2026-11-26 复核）

| 项 | 数量 | 状态 |
| --- | --- | --- |
| `.mod` 模型 | 5,305（pak 条目 5,317，含重名） | 100% 解出 |
| `.anm` 动画 | 4,056（条目 4,078） | 100% |
| 贴图 | 6,762 | 100% |
| 骨骼表 | 2,094 份 / 157,997 根 | 100% |
| `.mtl` 材质 | 108 + 网格内嵌 | 100% |

## 4. 工程里现在是什么（2026-11-29 21:12 核实）

| 项 | 值 |
| --- | --- |
| 导出 | `Assets/Moxiang/ue_import/batch/m_character_stand.gltf`：**1 skin / 97 nodes / 4 animations** |
| 组成 | 5 个基础部件 + 2 件装备（23250 衣、27250 靴）→ **9 + 6 = 15 个材质槽** |
| 引擎资产 | `SK_Man` + `SK_Man_Skeleton` + 4 支片段（`SK_Manstand_default` 2.03s / `walk` 1.30s / `run` 1.17s / `m_gum_01` 2.03s） |
| 绑定 | 4 支片段全部 `skeleton=SK_Man_Skeleton`（distinct = 1） |
| 材质槽 | `CHAR: assigned 9 of 9` / 15 of 15（含装备） |
| 切换 | 纯函数 `LXJChooseAnimState` + 3 条自动化测试；PIE 实测 `Stand → Walk → Sword → Stand` |

复现命令：

```bash
bash Saved/scratch/export_character_clips.sh        # 导 5 部件 + 2 装备 + 4 支动作
bash Tools/uepy.sh Saved/scratch/import_sk_man.py   # 导入成 SK_Man 一族（自带骨架绑定）
bash Tools/uepy.sh Tools/build_character.py         # 挂材质槽 + 广场摆一个
bash Tools/run_tests.sh                             # 18 条测试
```

## 5. 缺口（按重要性）

| # | 缺口 | 怎么补 |
| --- | --- | --- |
| 1 | **初始装备**：现在穿的 24250/28250 是研究文档里的**示例**，不是"新角色出生装" | 查物品表/出生表（`tables/` 里的 start/character 表），确认出生装备的 item id 再映射到 mod |
| 2 | **视觉对照**：没有 2005 客户端角色截图，无法 A/B 判断"像不像" | 人给一张原作截图（同角度），我按同机位复刻 |
| 3 | ⚠️ 466 支动作只用了 4 支 | 按语义名从 `.anm` 内部名筛选：待机/走/跑/攻击各系列 |
| 4 | ⚠️ 贴图色彩空间未逐张核对 | `Tools/audit_textures.sh` 已覆盖桶贴图，角色贴图待纳入 |
