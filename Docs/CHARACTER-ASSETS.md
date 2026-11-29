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

## 6. 造型变体：每个部件可选什么（自动生成，勿手改）

来源：`resources/mod`，用 `Tools/character_inventory.py --write-docs` 生成。

| 部件 | 文件 | 网格块名 | 材质块声明的贴图 | 大小 |
|---|---|---|---|---|
| **body** | m_body00 | M_bd01 | M_bd01 | 73 KB |
| **body** | m_body01 | m_nude | m_nude | 89 KB |
| **body** | m_body02 | M_bd02 | M_bd02 | 75 KB |
| **body** | m_body03 | M_bd03 | M_bd03 | 71 KB |
| **body** | m_body04 | M_bd04 | M_bd04 | 82 KB |
| **body** | m_body05 | M_bd05 | M_bd05 | 87 KB |
| **face** | m_face01 | m_face01 | m_face01 | 6 KB |
| **face** | m_face02 | m_face02 | m_face02 | 6 KB |
| **face** | m_face03 | m_face03 | m_face03 | 6 KB |
| **face** | m_face04 | m_face04 | m_face04 | 6 KB |
| **face** | m_face05 | m_face05 | m_face05 | 6 KB |
| **face** | m_face06 | face_a | face_a | 6 KB |
| **face** | m_face07 | face_b | face_b | 7 KB |
| **face** | m_face08 | face_b_1 | face_b_1 | 7 KB |
| **hair** | m_hair01 | m_hair01 | m_hair01 | 73 KB |
| **hair** | m_hair02 | m_hair02 | m_hair02 | 74 KB |
| **hair** | m_hair03 | m_hair03 | m_hair03 | 74 KB |
| **hair** | m_hair04 | m_hair04 | m_hair04 | 72 KB |
| **hair** | m_hair05 | m_hair05 | m_hair05 | 71 KB |
| **hair** | m_hair06 | M_hair06 | M_hair06 | 68 KB |
| **hair** | m_hair07 | M_hair07 | M_hair07 | 68 KB |
| **hair** | m_hair08 | M_hair08 | M_hair08 | 68 KB |
| **hair** | m_hair_11 | Object02 | Object02 | 79 KB |
| **hair** | m_hair_12 | Object01 | Object01 | 71 KB |
| **hair** | m_hair_13 | Object03 | Object03 | 78 KB |
| **hand** | m_hand01 | m_hands | m_hands | 64 KB |
| **hand** | m_hand02 | Hand02 | Hand02 | 56 KB |
| **hand** | m_hands | m_hands | m_hands | 64 KB |
| **shoes** | m_shoes01 | m_foots | m_foots | 62 KB |
| **shoes** | m_shoes02 | shoes02 | shoes02 | 55 KB |

## 7. 角色定义（.chx）：每个角色声明哪些部件、多少动作

| chx | MOD_FILE_NUM | 出现的 M_ 名 | 示例 | MOTION_NUM |
|---|---|---|---|---|
| 5_gate01.chx | 9 | 0 |  | 221251849 |
| 5_siege_gate01.chx | 9 | 0 |  | 221251849 |
| become_h.chx | 9 | 0 |  | 221317385 |
| become_k.chx | 9 | 0 |  | 221317385 |
| bom.chx | 9 | 0 |  | 221317385 |
| boss001.chx | 9 | 0 |  | 875628809 |
| boss001_bomul.chx | 9 | 0 |  | 221448457 |
| boss01.chx | 9 | 0 |  | 808585481 |
| boss_cowf_01.chx | 9 | 0 |  | 221317385 |
| boss_cowf_02.chx | 9 | 0 |  | 221317385 |
| boss_cowf_03.chx | 9 | 0 |  | 221317385 |
| boss_cowf_04.chx | 9 | 0 |  | 221317385 |
| boss_cowf_05.chx | 9 | 0 |  | 221317385 |
| boss_cowf_06.chx | 9 | 0 |  | 221317385 |
| boss_cowi_01.chx | 9 | 0 |  | 221317385 |
| boss_cowi_02.chx | 9 | 0 |  | 221317385 |
| boss_cowi_03.chx | 9 | 0 |  | 221317385 |
| boss_cowi_04.chx | 9 | 0 |  | 221317385 |
| boss_cowi_05.chx | 9 | 0 |  | 221317385 |
| boss_cowi_06.chx | 9 | 0 |  | 221317385 |
| boss_cowking_01.chx | 9 | 0 |  | 221317385 |
| boss_cowking_02.chx | 9 | 0 |  | 221317385 |
| boss_cowking_03.chx | 9 | 0 |  | 221317385 |
| boss_cowking_04.chx | 9 | 0 |  | 221317385 |
| boss_cowking_05.chx | 9 | 0 |  | 221317385 |
| boss_cowking_06.chx | 9 | 0 |  | 221317385 |
| boss_cowking_07.chx | 9 | 0 |  | 221317385 |
| boss_cowking_08.chx | 9 | 0 |  | 221317385 |
| boss_cowking_09.chx | 9 | 0 |  | 221317385 |
| boss_cowking_10.chx | 9 | 0 |  | 221317385 |
| boss_cowking_11.chx | 9 | 0 |  | 221317385 |
| boss_cowking_12.chx | 9 | 0 |  | 221317385 |
| capple_wing.chx | 9 | 0 |  | 151662857 |
| chang.chx | 9 | 0 |  | 221317385 |
| chris_boom.chx | 9 | 0 |  | 221317385 |
| chunwoo.chx | 9 | 0 |  | 842074377 |
| costume_wing02.chx | 9 | 0 |  | 168636681 |
| costume_wing03.chx | 9 | 0 |  | 168636681 |
| costume_wing_01.chx | 9 | 0 |  | 151662857 |
| costume_wing_04.chx | 9 | 0 |  | 168636681 |

## 8. 装备表（Part3DType = 2 衣 / 3 鞋 → ModList_M[col3] → 模型、贴图）

物品表：`tables\Resource_ItemList.bin.csv`；ModList_M 条目 478 个。

| 物品 id | 名字 | type | col3 | 模型 | 贴图 |
|---|---|---|---|---|---|
| 23000 | 轻罗衣 | 2 | 127 | 23000_lod2.mod | - |
| 23001 | 轻罗衣+1 | 2 | 127 | 23000_lod2.mod | - |
| 23002 | 轻罗衣+2 | 2 | 127 | 23000_lod2.mod | - |
| 23003 | 轻罗衣+3 | 2 | 127 | 23000_lod2.mod | - |
| 23004 | 轻罗衣+4 | 2 | 127 | 23000_lod2.mod | - |
| 23005 | 轻罗衣+5 | 2 | 127 | 23000_lod2.mod | - |
| 23006 | 轻罗衣+6 | 2 | 127 | 23000_lod2.mod | - |
| 23007 | 轻罗衣+7 | 2 | 127 | 23000_lod2.mod | - |
| 23008 | 轻罗衣+8 | 2 | 127 | 23000_lod2.mod | - |
| 23009 | 轻罗衣+9 | 2 | 127 | 23000_lod2.mod | - |
| 23010 | 魂|轻罗衣 | 2 | 127 | 23000_lod2.mod | - |
| 23011 | 魂|轻罗衣+1 | 2 | 127 | 23000_lod2.mod | - |
| 23012 | 魂|轻罗衣+2 | 2 | 127 | 23000_lod2.mod | - |
| 23013 | 魂|轻罗衣+3 | 2 | 127 | 23000_lod2.mod | - |
| 23014 | 魂|轻罗衣+4 | 2 | 127 | 23000_lod2.mod | - |
| 23015 | 魂|轻罗衣+5 | 2 | 127 | 23000_lod2.mod | - |
| 23016 | 魂|轻罗衣+6 | 2 | 127 | 23000_lod2.mod | - |
| 23017 | 魂|轻罗衣+7 | 2 | 127 | 23000_lod2.mod | - |
| 23018 | 魂|轻罗衣+8 | 2 | 127 | 23000_lod2.mod | - |
| 23019 | 魂|轻罗衣+9 | 2 | 127 | 23000_lod2.mod | - |
| 23020 | 强|轻罗衣 | 2 | 127 | 23000_lod2.mod | - |
| 23021 | 强|轻罗衣+1 | 2 | 127 | 23000_lod2.mod | - |
| 23022 | 强|轻罗衣+2 | 2 | 127 | 23000_lod2.mod | - |
| 23023 | 强|轻罗衣+3 | 2 | 127 | 23000_lod2.mod | - |
| 23024 | 强|轻罗衣+4 | 2 | 127 | 23000_lod2.mod | - |
| 23025 | 强|轻罗衣+5 | 2 | 127 | 23000_lod2.mod | - |
| 23026 | 强|轻罗衣+6 | 2 | 127 | 23000_lod2.mod | - |
| 23027 | 强|轻罗衣+7 | 2 | 127 | 23000_lod2.mod | - |
| 23028 | 强|轻罗衣+8 | 2 | 127 | 23000_lod2.mod | - |
| 23029 | 强|轻罗衣+9 | 2 | 127 | 23000_lod2.mod | - |
| 23050 | 桐罗衣 | 2 | 128 | 23010_lod2.mod | - |
| 23051 | 桐罗衣+1 | 2 | 128 | 23010_lod2.mod | - |
| 23052 | 桐罗衣+2 | 2 | 128 | 23010_lod2.mod | - |
| 23053 | 桐罗衣+3 | 2 | 128 | 23010_lod2.mod | - |
| 23054 | 桐罗衣+4 | 2 | 128 | 23010_lod2.mod | - |
| 23055 | 桐罗衣+5 | 2 | 128 | 23010_lod2.mod | - |
| 23056 | 桐罗衣+6 | 2 | 128 | 23010_lod2.mod | - |
| 23057 | 桐罗衣+7 | 2 | 128 | 23010_lod2.mod | - |
| 23058 | 桐罗衣+8 | 2 | 128 | 23010_lod2.mod | - |
| 23059 | 桐罗衣+9 | 2 | 128 | 23010_lod2.mod | - |

## 9. 动作分组（按 .anm 内部名族统计）

| 族 | 数量 | 示例 |
|---|---|---|
| eff | 333 | eff_allfill, eff_bmu_a, eff_bmu_b |
| m | 126 | m_amginew, m_amki+10, m_amki+13 |
| w | 101 | w_amki+10, w_amki+13, w_amki+16 |
| titan | 40 | titan_ban_effect, titan_ban_three_effect, titan_cancellation |
| costume | 33 | costume_wing02, costume_wing03, costume_wing_01 |
| p001 | 33 | p001_a_01, p001_a_02, p001_a_03 |
| p002 | 30 | p002_a_01, p002_a_02, p002_a_03 |
| p003 | 30 | p003_a_01, p003_a_02, p003_a_03 |
| p004 | 30 | p004_a_01, p004_a_02, p004_a_03 |
| p005 | 30 | p005_a_01, p005_a_02, p005_a_03 |
| p006 | 30 | p006_a_01, p006_a_02, p006_a_03 |
| p007 | 30 | p007_a_01, p007_a_02, p007_a_03 |
| p010 | 30 | p010_a_01, p010_a_02, p010_a_03 |
| boss | 24 | boss_cowf_01, boss_cowf_02, boss_cowf_03 |
| l | 24 | l_413_01, l_413_02, l_413_03 |
| boss001 | 22 | boss001_01, boss001_02, boss001_03 |
| jc | 21 | jc_blade01, jc_bow01, jc_fire |
| p | 20 | p_tigerbaby_01, p_tigerbaby_02, p_tigerbaby_03 |
| l184 | 15 | l184_01, l184_02, l184_03 |
| boss01 | 14 | boss01_attack01, boss01_attack02, boss01_attack03 |
| l155 | 14 | l155_01, l155_02, l155_03 |
| l014 | 13 | l014_01, l014_02, l014_03 |
| l097 | 13 | l097_01, l097_02, l097_03 |
| l099 | 13 | l099_01, l099_02, l099_03 |

## 10. 部件贴图：尺寸与是否需要 masked

`alpha` 一列是从源文件量的；**带孔的贴图必须用 masked 材质**（否则衣服会填成实布，2026-11-29 踩过）。

| 贴图 | 扩展名 | 大小 |
|---|---|---|
| M_hair06 | .tif | 149 KB |
| M_hair07 | .tif | 149 KB |
| M_hair08 | .tif | 258 KB |
| face_a | .tif | 429 KB |
| face_b | .tif | 422 KB |
| face_b_1 | .tif | 422 KB |
| m_face01 | .dds | 42 KB |
| m_face02 | .dds | 42 KB |
| m_face03 | .dds | 42 KB |
| m_face04 | .dds | 21 KB |
| m_face05 | .dds | 21 KB |
| m_foots | .dds | 2 KB |
| m_hair01 | .dds | 42 KB |
| m_hair02 | .dds | 42 KB |
| m_hair03 | .tif | 290 KB |
| m_hair04 | .dds | 42 KB |
| m_hair05 | .dds | 42 KB |
| m_hands | .dds | 2 KB |
| m_nude | .dds | 85 KB |
