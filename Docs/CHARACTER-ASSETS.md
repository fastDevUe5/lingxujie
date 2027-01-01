# 角色资产与数据（调研表）

> **规矩**：任何一块内容开工前，先把这一块的"资料表"补完（来源：研究区 `C:\Users\tk\Desktop\moxiang-study`），
> 再动手。表里每条都要有**出处**和**验证命令**；没验证的标 ⚠️。
>
> 研究区只读、单向（研究 → 工程），不要在工程里重新逆向格式。

## 0.1 当前国服参考包与 hair02 样本（2026-12-08）

> 当前桌面 `mx` 只有 `MXCN_241028.exe`；旧 `C:\Users\tk\Desktop\moxiang-study` 目录不存在。
> 该 exe 是可直接读取的 **NSIS-3** 包，未运行安装程序。提取副本与报告仅在
> `Saved/CharacterExtraction/20261208-162400/`，桌面原文件未改。

| 项 | 当前实测 |
| --- | --- |
| 安装包 | 675,306,374 bytes；SHA-256 `e4435753c20b1254298311b520b776c4a0448b19b808615a74240772e1ad335b` |
| hair02 选择 | 保留的 `HairList_M.bin.txt:3` = `M_Hair02.MOD`，UI 2「晴空长发」；⚠️ 当前 raw `HairList_M.bin` 尚未重新解码 |
| hair02 MOD | `Character.pak` #3740；唯一净载荷 76,632 bytes；96 骨 / 228 点 / 232 三角 / 1 组；tail=0 |
| 权重与法线 | 228 点均为单骨权重 1；raw normal zero=0、non-unit=0；不套 hair03 镜像例外 |
| 固定姿态 | 当前 V1 的 `stand_default` 来自 `Titan.pak` #196；52 tracks / 2.033333 s；不是六种武器姿态的全覆盖。**LXJ-515**：这是放大版泰坦模型的动作族，其布条辅助骨（`Bone01..Bone27`）键与 96 骨绑定差 mean 136–141°/max 180°，穿着 23000 长袍时会翻折成黑三角；角色自己的动作表在 `man.chx`/`woman.chx`（`Character.pak` `m###`/`w###.anm`：第 1 槽站姿、4..9 槽 `eMotion_Battle_Gum_Standard + 0..5`、10..15 walk、16..21 run），创建预览 base 已改用后者（`Tools/creation_motions_check.py` 门禁） |
| 材质 | `m_hair02.tga` 逻辑名；flags=`0x101`（双面），`fShineStrength=0` |
| 贴图 | TIF 与 DDS 均 256×256；TIF Alpha 8..255、非 255 像素 3,801；DDS Alpha 全 255，不能替代剪裁 Alpha |
| 蒙皮公式证据 | 当前包 `SS3DGFunc.dll` 与此前反汇编审计副本 SHA-256 完全相同：`2da3028a…540a` |

**修复后边界（第 440 节更新）**：场景根居中与 hair02 的 `BONE.v3Offset` 位置已修复；
standalone / merged 两条 glTF 路径均 8/8 PASS，frame0 最大误差分别为 0.000266121 / 0.000278430 mm，
hair03 同输入归一化 JSON 与 BIN 均一致。**仍未做 UE 重导入、正式资产替换或原客户端像素验收**；
没有改验收阈值，`batch_eligible=0`。见 [修复报告](../Saved/CharacterExtraction/20261208-162400/hair02_fix_report.md)
与 [修复后偏差账](../Saved/CharacterExtraction/20261208-162400/hair02_deviation_ledger_after_fix.json)。
修复前的 [初始报告](../Saved/CharacterExtraction/20261208-162400/report.md) 和偏差账保留作历史证据。

```powershell
py Tools/mod_inspect.py Saved/CharacterExtraction/20261208-162400/motion_sources/m_hair02.mod --json Saved/CharacterExtraction/20261208-162400/hair02_mod_report.json
# 已验证：228 verts / 232 tris / 96 bones / zero=0 / RESULT: OK

py Saved/scratch/validate_hair02_extraction.py Saved/CharacterExtraction/20261208-162400
# 已验证：11 个文件大小+哈希一致；10 条记录；6 条偏差；VALIDATION: PASS
# 注意：这是报告结构校验通过；报告自身状态仍是 EXTRACTION: CONFLICT，不是接入通过。

py Saved/scratch/audit_hair02_cn2025.py Saved/CharacterExtraction/20261208-162400
# 修复前历史证据：旧 glTF frame0 mean/max=15971.371994/32542.019223 mm；exit 1。

py Saved/scratch/check_hair02_fix_regression.py Saved/CharacterExtraction/20261208-162400
# 修复后实测：standalone/merged PASS；hair03 normalized JSON equal=True、binary identical=True；
# HAIR02_FIX_REGRESSION: PASS。未放宽 0.1 mm 阈值。
```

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
装备外观模型 = ModList_<性别>.bin[ 物品表 col32 ]  # 国服 2025
   col32 = 有效模型清单下标（全量门禁见 character_source_schema.py）
   col30 = Part3DType（0=头 1=武器 2=衣服 3=鞋 6=披风 8=护腕 9=腰带 10=消耗品）
   col3 = 旧记录/对账列，不作为回退
```

| 物品 id | 名字 | col32 | `ModList_M[col32]` | 结果 |
| --- | --- | --- | --- | --- |
| 23000 | 轻罗衣（旧创建默认，LXJ-511；**LXJ-780 已撤**） | 127 | `23000_lod2.mod`（= 23000.mod） | 衣服，贴图 **`M_MooMyung`**（`m_moomyung.dds`）：蓝色长袖及膝长袍 + 青绿腰带 + 白色侧摆 + 蓝裤 + 深色滚边。LXJ-511 曾按显示标签把它当创建默认装（依据是 `Docs/reference/charmake_front.png` 的一张**游戏内角色截图**，不是创建界面）；LXJ-780 对照 2026 基准参考 07/08 已改回创建表 dwData 的 24250/28250，23000/27000 仅保留为物品模型 |
| 27000 | 土布鞋（旧创建默认；**LXJ-780 已撤**） | 185 | **27000.mod** | 鞋，贴图 **`M_MooMyung_s`**（`m_moomyung_s.dds`）：浅色布鞋 + 深色滚边 |
| 24250 | **衡山云雾衣（创建默认衣，LXJ-780）** | 152 | `23250_lod2.mod`（**不剥 `_lod2`**：ModList 条目逐字使用） | **创建预览红金甲**：`23250_lod2.mod` 含两个网格对象——文件序 `m_kirin2`（70v/68t 代理）+ **`M_Kinrin`**（1100v/1012t，2 材质组，贴图 **`M_kinrin.tif`**，红金云纹甲：护肩/胸甲/裙甲/护臂/护腿），与 2026 基准参考 07 一致；`23250.mod`（无后缀，325v/482t，`sm_dress01`）是另一件旧袍，**不是** 24250 的显示模型。固定源 `CharMake_SelectOption` 衣行 dwData=24250 即客户端所穿物品（标签「轻罗衣」只是显示文本）；女 `w23250_lod2.mod`（`w_kirin.tif`，1015v/1024t） |
| 28250 | **衡山云雾靴（创建默认鞋，LXJ-780）** | 210 | **27250.mod** | 红金护胫靴 **`M_kirin_s`**（328v/252t），贴图 `M_kinrin_s.TIF`，与参考 07/08 的靴子一致；女 `w27250.mod`（`w_kirin_s.tif`，414v/296t） |

**关键事实**（LXJ-780 修订）：1,000 件衣服只落在 **30 个模型**上（`23000_lod2.mod` … `23290_lod2.mod`），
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
| 引擎资产 | `SK_Man` + `SK_Man_Skeleton` + 4 支片段（**LXJ-516 后**：`SK_Manstand_default` 2.000s / `walk` 0.800s / `run` 0.767s / `m_gum_01` 2.033s；源 = man.chx 第 1/2/3/282 槽 `m001/m002/m003/m_gum_01`，旧的 2.03/1.30/1.17 为 Titan 家族） |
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

## 8. 装备表（Part3DType = 2 衣 / 3 鞋 → ModList_M[col32] → 模型、贴图）

物品表：`tables\Resource_ItemList.bin.csv`；ModList_M 按客户端声明读取，共 954 项（其中 `.mod` 883 项）。旧工具报告的 478 是大小写敏感正则计数，已修正。

| 物品 id | 名字 | type | col32 | 模型 | 贴图 |
|---|---|---|---|---|---|
| 23000 | 轻罗衣 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23001 | 轻罗衣+1 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23002 | 轻罗衣+2 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23003 | 轻罗衣+3 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23004 | 轻罗衣+4 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23005 | 轻罗衣+5 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23006 | 轻罗衣+6 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23007 | 轻罗衣+7 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23008 | 轻罗衣+8 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23009 | 轻罗衣+9 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23010 | 魂|轻罗衣 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23011 | 魂|轻罗衣+1 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23012 | 魂|轻罗衣+2 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23013 | 魂|轻罗衣+3 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23014 | 魂|轻罗衣+4 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23015 | 魂|轻罗衣+5 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23016 | 魂|轻罗衣+6 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23017 | 魂|轻罗衣+7 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23018 | 魂|轻罗衣+8 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23019 | 魂|轻罗衣+9 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23020 | 强|轻罗衣 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23021 | 强|轻罗衣+1 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23022 | 强|轻罗衣+2 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23023 | 强|轻罗衣+3 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23024 | 强|轻罗衣+4 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23025 | 强|轻罗衣+5 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23026 | 强|轻罗衣+6 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23027 | 强|轻罗衣+7 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23028 | 强|轻罗衣+8 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23029 | 强|轻罗衣+9 | 2 | 127 | 23000_lod2.mod | M_MooMyung | 23000_lod2.mod |
| 23050 | 桐罗衣 | 2 | 128 | 23010_lod2.mod | M_PyungSang | 23010_lod2.mod |
| 23051 | 桐罗衣+1 | 2 | 128 | 23010_lod2.mod | M_PyungSang | 23010_lod2.mod |
| 23052 | 桐罗衣+2 | 2 | 128 | 23010_lod2.mod | M_PyungSang | 23010_lod2.mod |
| 23053 | 桐罗衣+3 | 2 | 128 | 23010_lod2.mod | M_PyungSang | 23010_lod2.mod |
| 23054 | 桐罗衣+4 | 2 | 128 | 23010_lod2.mod | M_PyungSang | 23010_lod2.mod |
| 23055 | 桐罗衣+5 | 2 | 128 | 23010_lod2.mod | M_PyungSang | 23010_lod2.mod |
| 23056 | 桐罗衣+6 | 2 | 128 | 23010_lod2.mod | M_PyungSang | 23010_lod2.mod |
| 23057 | 桐罗衣+7 | 2 | 128 | 23010_lod2.mod | M_PyungSang | 23010_lod2.mod |
| 23058 | 桐罗衣+8 | 2 | 128 | 23010_lod2.mod | M_PyungSang | 23010_lod2.mod |
| 23059 | 桐罗衣+9 | 2 | 128 | 23010_lod2.mod | M_PyungSang | 23010_lod2.mod |

## 9a. Animation families by SUFFIX (the motion kind - the useful cut)

| suffix (motion kind) | count | examples |
|---|---|---|
| (none) | 2668 | 11160, 11180, 11210 |
| a | 170 | eff_bmu_a, p001_a_01, p001_a_02 |
| c | 94 | effc016_c, p001_c_01, p001_c_02 |
| b | 90 | eff_bmu_b, eff_ex_chain3_b, eff_ex_critical3_b |
| r | 40 | effc016_r, eff_main_damage1_r, ef_amgigold_r |
| l | 33 | ef_amgigold_l, ef_kwongold_l, m_amki_v1_bless_l |
| wing | 32 | capple_wing, costume_wing_01, costume_wing_04 |
| bless | 24 | m_chang_v1_bless, m_chang_v2_bless, m_chang_v3_bless |
| general | 16 | m_chang_v1_general, m_chang_v2_general, m_do_v1_general |
| eff | 14 | 104_elf_eff, m_weapon_01_chang_eff, m_weapon_01_do_eff |
| chang | 13 | m_chang_01, m_chang_02, m_chang_03 |
| cowking | 12 | boss_cowking_01, boss_cowking_02, boss_cowking_03 |
| halloween | 12 | hobak_halloween_01, hobak_halloween_02, hobak_halloween_03 |
| amki | 12 | m_amki_01, m_amki_02, m_amki_03 |
| do | 12 | m_do_01, m_do_02, m_do_03 |
| gum | 12 | m_gum_01, m_gum_02, m_gum_03 |
| gung | 12 | m_gung_01, m_gung_02, m_gung_03 |
| kwon | 12 | m_kwon_01, m_kwon_02, m_kwon_03 |
| idle | 11 | 209_campa_idle, 209_gate_idle, 210_bosscamp00_idle |
| light | 10 | 102_light, 198_light, 59_light |
| tigerbaby | 10 | p_tigerbaby_01, p_tigerbaby_02, p_tigerbaby_03 |
| tiger | 10 | p_tiger_01, p_tiger_02, p_tiger_03 |
| tree | 8 | 198_tree, basic_tree_01, basic_tree_02 |
| stand | 8 | boss01_stand, eff_boss01_stand, eff_boss01_stand_ |
| nl | 8 | cave01_nl, cave02_nl, cave03_nl |
| s | 8 | eff_ex_eleb2_s, eff_ex_jwind_s, eff_main_damage1_s |
| attack2 | 8 | m006_attack2, m010_attack2, m012_attack2 |
| lo | 8 | m_lo_01, m_lo_02, m_lo_03 |
| critical1 | 7 | eff_ex_critical1_1, eff_ex_critical1_2, eff_ex_critical1_3 |
| slashf | 7 | eff_ex_slashf_01, eff_ex_slashf_02, eff_ex_slashf_03 |

## 9b. Animation families by leading token (character code - reference only)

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

### 9c. ????????????????

?? **120 ?** `.anm`????seed 7????????"????"????????

```
sampled 120, readable internal name 120 (100%)
  l045_04.anm        -> l045_04.anm
  w233.anm           -> w233.anm
  eff_sangsungmu_a_h01.anm -> eff_sangsungmu_a_h01.anm
```

**??????????????????**????

- `.anm` ????**??/????**?`11160`?`m001`?`l045_04`??**??**??????"??/?/?/??"?
- 4,056 ????????**??????**?
- ??????????????**???**??? id ? ??/??????????????????

???`py Saved/scratch/probe_anm_names.py`??? `readable internal name 120 (100%)` ???==?????

## 11. 创建界面的男女部件表（固定客户端读回，2026-12-16）

来源：固定客户端 `client/Resource/Client/{HairList_M,HairList_W,FaceList_M,FaceList_W,ModList_M,ModList_W}.bin`、
`client/Resource/ItemList.bin`、`extracted/Character/{man,woman}.chx`。`HairList/FaceList` 用 simple 记录
（三 u32 头 + crc + 逐字节/逐记录滚动减法），`ItemList/ModList` 用 AES-256-ECB 零 key 记录；全部 CRC
校验通过才读。解码算法来自研究区 `.scratch/decode_known.py`；工程里固化在
`Tools/creation_part_lists.py`，并写出 `Assets/UI/character_creation_parts.json`（含输入 SHA-256，勿手改）。

| 性别 | base（按顺序合并，共享一个中心） | rig | 共享中心 centre_part | 8 发型（选项 0→7） | 8 脸型（选项 0→7） |
| --- | --- | --- | --- | --- | --- |
| 男 | `23250_lod2`, `m_hand01`, `27250`（LXJ-780） | `m_body01` | `m_body01` | `m_hair01..05`, `m_hair_11`, `m_hair_12`, `m_hair_13` | `m_face01..08` |
| 女 | `w23250_lod2`, `w_hand01`, `w27250`（LXJ-780） | `w_hair01` | `w_body01` | `w_hair01..05`, `w_hair_11`, `w_hair_12`, `w_hair_13` | `w_face01..08` |

- `woman.chx` 声明 `W_HAIR01, W_face01, W_BODY01, W_hand01, W_shoes01`（初始 5 件）；`man.chx` 同构 5 件。
- **LXJ-780 修订（取代下行 LXJ-511 的标签解析）**：创建表隐藏衣/鞋行的 **dwData（option value）就是客户端所穿物品 id**：24250 衡山云雾衣 → `ItemList.col32=152` → `ModList_M[152]=23250_lod2.mod`（`M_Kinrin`/`M_kinrin.tif` 红金甲），28250 衡山云雾靴 → col32=210 → `ModList_M[210]=27250.mod`（`M_kirin_s`/`M_kinrin_s.tif`）；2026 基准参考 07（男）/08（女，点真 UMG「性别」右箭头后 侠女/双办甜甜1/可爱1/剑）正是这套红金甲+红金靴。`23250_lod2.mod` 有**两个**网格对象（代理 `m_kirin2` 68t + 主甲 `M_Kinrin` 1012t），`Tools/mod_inspect.py` 只看 meshes[0] 所以过去误以为 23250 系只是「裤子/短上衣」；且 `_lodN` 后缀不能剥（裸 `23250.mod` 是 `sm_dress01` 旧袍）。女鞋 `w23250*.mod`/`w27250.mod` 及 `w_kirin*.tif` 由 `Tools/extract_character_sources.py`（PACK_PATTERNS 加 `w23250*.mod`/`w27250*.mod`）提取进 `Assets/Moxiang/client_sources`，`.tif` 走 LXJ-518 翻行规则。`build_character.TEXTURE_OVERRIDES` 清空（旧的 sm_dress02/m_foots 覆盖来自游戏内截图误判）。
- **LXJ-511 纠正（历史，已被 LXJ-780 修订）**：创建表的衣/鞋选项按**显示标签**（轻罗衣/土布鞋）在 `ItemList`（GBK 名称）里精确同名解析 → `23000`（col32=127→`23000_lod2.mod`→`23000` + `M_MooMyung`）与 `27000`（col32=185→`27000.mod` + `M_MooMyung_s`）；隐藏行的 `dwData=24250/28250`（衡山云雾衣/靴）是过期值，只作一致性核对。客户端 `SetCharacterWearedAppearance` 用 `ChangePart(PartType>2?PartType:PartType-1,…)` 把**衣/鞋替换 Body/Foot 部件**，所以 `base_parts=[衣, 手, 鞋]` 不含 `m_body01`/`m_shoes01`（叠在衣服下会露肩/穿模）；`centre_part`（body）给出与既有发型/脸型部件共用的中心。模型名去 `_lodN` 后缀取 base。
- 女性 `w_body01` 的 mod 声明两份 96 骨（共 192 条，唯一 96），蒙皮权重只引用第二链（20 个索引全 >96）；导出 base 用 `--rig w_hair01.mod` 按骨名重索引到 96 骨女性 rig（实测 395 条权重、0 条回退），脸用 `--bones w_hair01.mod`。
- 导出/导入：`py Tools/export_creation_parts.py`（两性 34 部件；LXJ-512 起每件 `--mirror-x --no-part-mirror`、作者原始 UV，不传 `--u-islands`：`.mod` 左手源经 glTF→UE 转换后 UE 显示为源数据镜像，`mirror_gltf_x` 对 POSITION/NORMAL/绕序/节点 TRS/动画/IBM 做 S=diag(-1,1,1) 反射以抵消）；官方 commandlet 入口 `Tools/import_creation_libraries.sh`（`import_creation_female.py` + `import_creation_male.py`，两性全库各一次，>12 资产必须关 GUI）；`build_creation_parts.py` 导入后清除 Interchange 生成的 PhysicsAsset 引用（实测女性 base 的自动 PhysicsAsset 使组件 bounds 149→253 cm，导致 PIE 相机退到墙后黑屏）。目标库 `/Game/Moxiang/Skeletal/CreationPartsW` 与 `/Game/Moxiang/Skeletal/CreationParts`。
- **材质 usage（LXJ-491 补）**：通过 pythonscript commandlet 新建的 `M_Char_*` 材质不会自动带 `used_with_skeletal_mesh`（编辑器 GUI 会）；缺失时 PIE 报 `missing usage flag SkeletalMesh! Default Material will be used in game`，女性部件整片显示默认灰材质。`Tools/build_character.py::ensure_material` 已对新建/已存在但缺 flag 的材质显式置位；现有 28 个 `M_Char_*` 材质（含日志点名的 18 个）已只置位保存，重跑 `Saved/scratch/repair_creation_material_usage.py` → `changed=0`，`probe_material_usage.py` → `used_with_skeletal_mesh=True`。**LXJ-524**：103 动画道具 7 个 `M_LZ_103_PROP_*` 是 `MaterialInstanceConstant`，usage flag 存在 `BasePropertyOverrides`，须用 `UMaterialEditingLibrary::SetMaterialUsageOverride(MIC, MATUSAGE_SKELETAL_MESH, true, true)` + 保存（MIC 无 `used_with_skeletal_mesh` 属性，直接 set_editor_property 会抛异常）；`Tools/build_creation_scene.py::ensure_skeletal_usage` 在 `prop_material_for` 已存在/新建分支置位，修复工具 `Tools/fix_creation_prop_material_usage.py/.sh`。
- 复现：`py Tools/creation_part_lists.py --check` → `CREATION_PART_LISTS: PASS (42 .mod source(s), both libraries)`；`py Tools/export_creation_parts.py --library all --check` → `34 part glTF(s) present`；编辑器内 `bash Tools/uepy.sh Saved/scratch/check_creation_parts_libraries.py` → `CREATION_PARTS_LIBRARIES: PASS female_parts=17 female_base_anims=7 hair=8 face=8 male_hair=3 slots_ok=22 failures=0`（LXJ-511 后 base 男性 8 槽 / 女性 3 槽）。
- 运行时：LXJ-491 已让 `L_CharMake` 同时预置两套部件、按 `CreationPreviewSexM/W` 显示当前性别，男性 hair 5–7 指向 `m_hair_11/12/13`；PIE `CHARMAKE_PANEL: PASS failures=0`，真实 Slate 截图 `Saved/Screenshots/LXJ491_female_default.png`、`LXJ491_female_changed.png`。
- ⚠️ 未验证：女性外观/站姿与客户端的逐项观感对照、`w_face07/08` 等共用贴图是否角色正确、两性站姿动作时长/循环。旧 `CreationParts` 的 `m_hair06..08` 资产保留未删，但运行时数组已由 LXJ-491 改指 `m_hair_11/12/13`。

## 贴图变体规则（LXJ-518，2026-12-17 实测）

同一 stem 的 `.tif` 与 `.dds` 是两张不同的图，**mod 材质块里写的扩展名才是权威**（客户端原样引用 `.tif`/`.tga`）：
- `.tif` → 用 `.tif` 图，按 mod 的 UV 需**垂直翻转**（`Tools/tif_to_png.py --flip`）：脸 `m_face01..05 / w_face01..05 / face_a /
  face_b / face_b_1 / new_face_W`，发 `m_hair03 / w_hair01 / w_hair03 / w_hair_12(→ w_hair_13.tif)`。`.tif` 的 RGBA alpha 保留
  （LXJ-410：`m_face01.tif` 的 alpha non255=2428 / zero=276）。
- `.tga`（包内落地为 `.dds`）→ 用 `.dds` 图，不翻转：发 `m_hair01/02/04/05/_11..13`（`m_hair_11` 的材质块名 `m_hair_12.tga`、
  `m_hair_12` 名 `m_hair_11.tga`，交叉照数据原样）、`w_hair02/04/05/_11..13`、`m_hands`、`w_handfoot`。
- 旧管线不看扩展名（`lxj_sources.sources.texture` 优先 tif）且命中旧缓存 → `T_m_hair01` 用了平涂 tif、`T_m_face01` 用了无眼 dds
  （“头发没对 / 眼睛没有”）。现由 `build_character.texture_variant(stem, ext)` 选变体（缓存 `<stem>__<variant>[_flip].png` +
  导入戳 `Saved/converted_textures/imported_textures.json`，源变即 `replace_existing` 重导），`Tools/creation_textures_check.py` 门禁；
  `w_face07` 的 `w_face_new_01.tif` 早年未提取（既有缺口，skip）。

## 世界玩家导出（LXJ-519，2026-12-18 实测）

- `Assets/Moxiang/ue_import/character_current/m_character_stand.gltf`（7 部件 `m_body01/m_hair01/m_face01/m_hand01/m_shoes01/23250/27250`
  + 4 clip `m001/m002/m003/m_gum_01`）自 LXJ-519 起按创建部件同规则导出：去 `--u-islands`、加 `--mirror-x --no-part-mirror`（X 镜像 + 作者
  原始 UV）；`py Tools/export_player_character.py --check` 对未镜像 raw 构建断言 POSITION/NORMAL/绕序/节点/动画/IBM = S·raw 且
  `TEXCOORD_0` 不变。镜像后骨架 `Bone_R` x `+0.257`（旧 `-0.257`；创建 `creation_base` `+0.266`）。
- `SM_PlayerSword`（`Tools/build_player_weapon.py`）改为 Interchange 导入同源骨局部镜像 `batch/creation_weapons/11210.gltf`，
  bounds origin `(-10.12,-40.14,3.66)` extent `(13.45,78.97,4.21)` cm；详细验证见 [CHARACTER-WEAPON.md](CHARACTER-WEAPON.md) §10。
