# LXJ-695 报告：原版资产消费端语义静态证据收口（C 类 4 条 + A 类 P0 12 条）

> 状态：本轮 C01–C04 与 A01–A12 已全部执行并落盘；不再停在清单阶段。  
> 口径：原版 `.mod/.anm/.tga/.chx/.bin` 是唯一资产真源；采用“确定性导入 → UE 原生资产 → 运行时消费”，不自产替换，不回到方块占位原型。  
> 约束：未联网、未运行原客户端/官方服、未绕反作弊、未修改研究区、未修改 UE 源码/内容资产/固定清单。B 类运行时观察未执行，标 `needs_owner`。

## 0. 结论先行

1. **C 类 4 条已完成，但顶层都是 `partial`**：结构/计数/引用/表格形状与文本闭包可复核，但缺引用、字段语义和运行时绑定仍不能写成“已验证”。其中 `boss01.chx`（16 个身份）与 `m_donew.chx`（5 个身份）引用闭包完整，可先做 clean 样张；`3.map`、`17.map` 闭包不完整，不能宣称整图资产可导入。
2. **A 类 12 条已全部执行**：A01–A08、A10、A12 顶层 `verified`（静态代码层）；A09、A11 顶层 `hypothesis_only`（均有已证子项，但整体渲染/布局语义未闭合）；没有把“未查明”写成“已证”。
3. **两个最关键的旧假设必须纠正**：
   - `p_tigerbaby_07.anm` 的 `first_frame=0xFFFFFFFF` **不是需要特殊处理的哨兵**。它是未被 Executive 下界逻辑读取的 `first` 字段；实际播放时上界钳到 `last_frame=74`，并把时间域存在 0..74；没有取模/循环。
   - 贴图解析是两层：**Renderer 先按同 stem 找 `.dds`，FileStorage 再按完整 basename 精确查找**。不能直接把“65 个缺失 TGA”当成运行时一定缺图，也不能把同 stem DDS 候选当作已经完成的身份闭环。
4. **可以进入 UE 导入管线的第一优先级**：`m_donew.chx` + `boss01.chx`（闭包完整）先做原版 → UE 官方资产样张；`3.map/17.map` 先冻结为 holdout 直到缺失引用和 HFL/Renderer 绑定有结论。具体实施另开卡；本卡只交付证据和导入约束。

## 1. 证据索引（均位于 `Docs/recon/`）

| 类 | 文件 | 顶层状态 | 说明 |
| --- | --- | --- | --- |
| C | `c-c01.json` | partial | 根节点递归身份闭包、哈希、缺失引用 |
| C | `c-c02.json` | partial | CHX/模型/动作清单、地图对象变换、UI/宠物盲区 |
| C | `c-c03.json` | partial | 110 张 BIN 表的形状、列数、行数；字段未命名 |
| C | `c-c04.json` | partial | 模型原始顶点 bbox 与相机候选；非世界 AABB |
| A | `a01.json` / `a07.json` / `a08.json` | verified | 材质槽、贴图状态/替换、材质名链 |
| A | `a02.json` / `a03.json` | verified | 零权重蒙皮行为、MOD plane 分支布局 |
| A | `a04.json` / `a05.json` | verified | ANM 采样、first/哨兵、时间上界 |
| A | `a06.json` / `a-storage.md` | verified（细分 hypothesis） | FileStorage 查找、同名 PAK、ANM 缺失 |
| A | `a09.json` | hypothesis_only（有已证子项） | HFL tile 桶/方向计数已证；地面混合未闭合 |
| A | `a10.json` / `a12.json` | verified | CHX 合并选槽、音频循环/距离开关 |
| A | `a11.json` | hypothesis_only（有已证子项） | InterfaceScript 数据与渲染入口；布局/事件未闭合 |
| A | `a-modskin.md` / `a-anim.md` / `a-material.md` / `a-chx-audio.md` / `a-ui-terrain.md` / `a-storage.md` | 说明 | 子任务可读报告；JSON 是主要证据 |

复现校验：

```bash
py Tools/audit_recon_evidence.py
# 16 个 JSON 均可解析；A01-A08/A10/A12=verified，A09/A11=hypothesis_only，C01-C04=partial；RESULT: OK
```

## 2. C 类：可直接落地的静态数据推断

### C01 资产身份闭包

- 固定源 payload 记录 **22,783**；引用出现 **36,053**，已解析 **27,715**，缺失 **8,337**，歧义 **0**。
- 选中样本：
  - `boss01.chx`：**verified**，可达身份 16，边 21/21 解析，闭包完整，所有抽取文件哈希通过。
  - `m_donew.chx`：**verified**，可达身份 5，边 4/4 解析，闭包完整，哈希通过。
  - `3.map`：partial，可达身份 49，边 180（解析 65、未解析/歧义 115）；根与抽取文件哈希均通过，但缺失引用导致不能闭环。
  - `17.map`：partial，可达身份 37，边 303（解析 157、未解析/歧义 146）；根与抽取文件哈希均通过，但同样不闭环。
- 直接贴图引用 111（解析 46、缺失 65）；`dds_fallback` 只有 65 条候选观察，`acceptance=candidate_only_not_identity_resolution`，不能当作身份已解析。
- 全量引用分类里 `hfl_texture` 6,657 全缺失（与 A09 的 HFL 绑定缺口一致）；`motions` 22,217 中缺 57；`null_named_motion_occurrences` 12,194 全部 resolved 到名字 `NULL.ANM`。
- **导入约束**：先只选闭包 complete 的根；缺失节点不得用占位/自产资产替代。整图导入前必须把 3/17 图的缺失引用列出并 holdout 或补齐证据。

### C02 CHX/动作清单、地图变换、UI/宠物边界

- `boss01.chx`：声明 1 模型，20 个 motion 引用全部解析；`m_donew.chx`：2 模型（`Ef_BroadSword001.MOD`、`m_donew.MOD`），各 1 个 motion。结构 verified，但 CHX 不绑定动作名到时间片，也不证明运行时回退。
- `3.map`：26 行对象、9 个不同源名；平移范围约 (3888,3486,4697)..(12251,4042,13638)；缩放 0.6797..1.616151。
- `17.map`：137 行对象、16 个不同源名；平移范围 (0,0,0)..(44949,4728,44627)；缩放 0.7..2.0。
- 盲区：UI rect/anchor/text-ID 仍未解；55 个 pet CHX 只有语料计数，组件/动作绑定 **blocked**；本次不声称宠物语义。
- **导入约束**：地图对象变换可以作为 staging JSON 输入，但坐标单位/朝向转换还需运行时时复核；UI 和宠物不得凭 C02 生成正式 DataAsset。

### C03 BIN 数据表

- 全量 **110** 张表均已解码（blocked=0，12,112,047 字节）；版本基 15042016=35、20040308=42、20150413=12、20230131=21。
- 共 1,073 列、137,413 行；uniform-width 86 张、varying 24 张；`profiled` 的表可用于列宽/行统计，未 profiled 的表只证明可解码。
- **没有一列被命名/解释**。`ue_import_spec` 明示：只有列名、类型、行键经消费端证明后，才进入 `UDataTable`/主数据资产；当前只能进 staging JSON，不能把这些形状当成玩法数值。
- 复现：`Tools/recon_c_pack.py` 重新生成；不接入 `Docs/recon` 之外的变更。

### C04 模型范围与相机

- `m_donew.mod`：7 个带位置 mesh 的原始顶点 bbox，extents≈(61.24, 128.38, 61.26)；`boss_01.mod`：16 个 mesh，extents≈(917.90, 1208.40, 440.08)。**这是 raw mesh-local，不含 NODE_TM、骨架、蒙皮变换**，不是运行时世界包围盒或身高。
- 全客户端有 8 个 camera 对象、8 个 camera target 对象（结构候选）；所选 `m_donew`/`boss_01` 中 camera 对象为 0；没有已证地图相机/FOV/投影/视点偏移，运行时相机激活仍是 **needs_owner**。
- **导入约束**：可把 raw bbox 只用于诊断比较；镜头、角色比例必须等运行时观察或消费者证据，不能把候选 camera MOD 直接当游戏相机。

## 3. A 类：12 条静态反汇编结果

| 项 | 状态 | 已证要点（静态代码层） | 仍为 hypothesis_only / blocked / 下一步 |
| --- | --- | --- | --- |
| A01 材质槽/混合 | **verified** | MOD 材质块 marker `0x00F00000`、size 0x5a4；Geometry 只保留 slot1/9/8（对象 +0x24/+0xa4/+0x124）和材质名；Renderer 材质池 key+0x1c/+0x9c/+0x11c；flag 0x100=双面、0x10000000=ALPHABLEND 配置、0x1000000/0x2000000/0x8000000 控制 alpha blend/test 组合；stage0=纹理×漫反射，stage1=加色。 | slot1=stage0 的描述符角色未追实参；D3D8 vtable 名称按参数形状推断；S 部分 SetMaterial 命中分支未追清。 |
| A07 贴图状态/alpha | **verified** | Renderer 先按同 stem 尝试 `.dds`（只接受 DXT1–DXT5），失败再按扩展名大小写不敏感走 TGA/TIF；未知扩展名追加 `.tga`。TGA 只支持 24-bit 无压缩真彩，无 32-bit/RLE/调色板/alpha；TIF 支持 32-bit RGBA（要求 ExtraSamples），其记录带 0x10000000 alpha 路径；3D 状态表设置过滤/寻址/alpha test。 | 运行时最终绑定、TGA 上传格式 manager+0x20、TIF param_2 来源、DDS mip/cube、.bmp/.jpg 未分析；`.tga` 缺失时同 stem `.dds` 是否真被消费属于运行时结论。 |
| A02 BLK-002 零权重 | **verified** | 权重为原始 float；loader/绑定/变换链**不归一化、不 clamp、不求和校验、不除零、不跳过零权重**。`costume_wing_15.mod` 顶点 1313/2582（2 strips、weights=[0,0]）输出恒 (0,0,0)（模型空间），即静默塌缩到原点；0.001 容差未改。关键 `SS3DGFunc.dll` `_PhysiqueTransformPosAndWriteUV_24` @0x680044b0、`_PhysiqueTransform_20` @0x68004420。 | 运行时选 GFunc/SSE 哪一只、最终模型矩阵是否把原点放到物体 pivot 未消费验证；不得把“静默塌缩”改成自动归一化。 |
| A03 plane 分支 | **verified**（有字段语义盲区） | `FUN_63003470` 判 `(mesh_flag & 0xf)==3` → 分配 0x18 → 保存到 this+0x1bc → `FUN_63004060`；盘上布局=12B 头+count×0x64 记录，无 magic/版本/上限校验；访问器 `FUN_63004110`。其它 nibble 路径已定位。 | 语料 **0/5,107** 样本，字段物理含义和 `rec+0x5c` 填充者未定；Renderer 无 0x1bc 引用；不伪造样本，不纳入当前切片。 |
| A04 ANM 采样 | **verified** | 三类 key 数组：rotation +0x98/stride 0x18、position +0x9c/stride 0x14、scale +0xa0/stride 0x24；BST 精确/区间查找，区间内线性插值；负时间加 2^32 后做无符号首末 key 钳制；`key_step` 访问器 `FUN_63013730→FUN_63007150`，按索引读取。样本：`p_tigerbaby_07` first=0xFFFFFFFF、last=74、keys 0..74；`108_birda` key_step=2；`20_horse_01` step=3；`p001_a_06` step=5。 | FPS/ticks→frame 换算、header first/ticks/speed 消费者未定位；key_step 2/3/5 数值语义未证；不声称所有通道/混合层已覆盖。 |
| A05 时间上与哨兵 | **verified** | `FUN_63016480` 读取输入时间后只与 `slotDesc+4` cap、`animObj.last_frame` 比较并无符号上钳；**不读 animObj+8(first)**、无下界、无取模/循环、无哨兵特判。`p_tigerbaby_07` 的 0xFFFFFFFF 是惰性 first 字段，不是特殊分支；播放 0..74，越界 hold 端点。 | 真实 FPS/ticks 消费者 blocked；slotDesc+4 cap 来源未追；Renderer 是否有额外哨兵未扩展。 |
| A06 FileStorage/同名/缺失 | **verified**（细分 hypothesis） | FileStorage 查找键=去路径+ASCII 小写 basename（含扩展名）；`OpenFile` 无扩展名替换/大小写重试；miss 且模式 !=1 时释放并报 File Not Found 返回 0。同名 VBH 后写覆盖先写：`FUN_670014a0` 先删旧再插新。ANM 缺失时 `FUN_63009080` 返 0，`FUN_63015b70` 返 0xFFFFFFFF，Executive 忽略返回值继续解析；无候选名/扩展名回退。 | 7 个 PAK 的 AddPak 顺序、this+0x2c 模式来源、621 组跨 PAK 重名胜出者未证；不得把“后写覆盖”写成跨 PAK 的实际胜出结论。 |
| A08 贴图名字链/HFL 边界 | **verified**（HFL/MTL 细分 hypothesis） | Renderer 缓存键=去路径+小写 basename；`FUN_64013670` 先同 stem DDS，再 TGA/TIF；FileStorage 不做扩展名替换。材质名链 `*MATERIAL_NUM→Geometry+0x38→FUN_630091e0` 已证到对象层。 | HFL 的 6,657 缺失 TGA 到 Renderer 的调用点未找到；65 MTL/1,519 STM 字段到 Renderer 调用点 blocked（**这是 C01 与 A08 的交汇缺口**）；缺失后的终局未证。 |
| A09 HFL tile/材质绑定 | **hypothesis_only**（有已证子项） | tile word 取 `*(ushort*)(tilemap + (y*W+x)*2)`；slot=`(word>>14)+(word&0x3fff)*4`；4 方向 base/base|0x4000/base|0x8000/base|0xc000；record 步长 0x60B，bucket 12B 复制；HFL 纹理表步长 0x82 并调 GPU 槽函数；Renderer palette 槽对象写入槽数组。 | HFL→Renderer 地面绘制/UV/混合/层数/材质阶段 VA 未闭合；`(bVar2&0xF)==3` 等是其它分支证据不能替代；不能把候选材质参数当已证地面材质。 |
| A10 CHX 槽装配/合并 | **verified**（函数体细节有盲区） | `FUN_6500f390` last-write-wins 槽装配；`FUN_6500ec30` 每帧按槽升序合并矩阵/包围；模型与槽虚函数调用面已有定位。 | 槽虚函数具体 add/merge 语义与动态槽选择未全部反编译；运行时最终矩阵未观察。 |
| A11 UI 数据/渲染入口 | **hypothesis_only**（数据/入口子项 verified） | 220/220 InterfaceScript payload 全量解密通过 CRC，明文 1,365,117B；解码层全量可（修正旧 C02 的“解码层 blocked”）；`ui_tree.py` 记录 310 顶层、196 label、9,405 实例、227 类型、225 属性名、185 函数名、文本 ID 出现 1,459；Renderer `64010a40` 字体对象创建、640259a5 布局/绘制入口已定位。 | 窗口层级/Z序/裁剪/点击事件、锚点/9-slice/像素格式语义、文本表到 ID 的映射未闭合；只能做 staging UI 树，不得宣称 UMG 还原完成。 |
| A12 音频循环/空间 | **verified**（事件映射 blocked） | 3D 循环 `FUN_100039e0`：loopFlag 非 0→`AIL_set_3D_sample_loop_count(handle,0)`，否则 1；BGM 流循环恒定 `AIL_set_stream_loop_count(stream,0)`；BGM/3D 音量、min/max distance 处理函数已证。 | 事件 ID→`CoAudio::Play` 受 MSVC SEH 帧影响 blocked；SoundList 到 SoundLib 字段映射 hypothesis_only；本卡不声称音频事件表已可导入。 |

## 4. 对旧假设的修正与导入规则

1. **去掉“ANM 0xFFFFFFFF 哨兵”工程特判**。导入器对 `p_tigerbaby_07` 应按真实 key 数组（0..74）和 `last_frame` 处理；`first` 字段保留原值供诊断，但不要用 `first=0xFFFFFFFF` 触发循环/跳过/错误分支。实现采样时按 A04/A05：负时间加 2^32、无符号首末 key 钳制、不循环。
2. **不要把 `tigerbaby` 的 END 哨兵或“缺失 ANM 自动回退”写进导入器**。缺失 ANM 是加载返回失败，Executive 继续解析但不换候选；fail-closed。
3. **贴图是两阶段查找**：先由 Renderer 按 stem 选择 DDS 或原扩展名，再由 FileStorage 按完整小写 basename 精确查表/盘。导入器应保留“DDS 同 stem 候选”的独立状态，不要把它混同为原引用身份；没有 C01 闭环前，65 条只是候选。
4. **材质必须保留原 MOD 的 flag/index 与 slot1/9/8 引用**。不要用自造 PBR 参数替换；双面、alpha blend/test、加色第二纹理等都是消费端语义。当前 65 MTL/1,519 STM 到 Renderer 的调用点 blocked，不能给它们生成“已验证 UM 材质”。
5. **蒙皮不归一化零权重点**。UE 导入若使用 `FSkinWeight`，应在导入报告里单列 BLK-002 两个顶点；不能悄悄回退权重（那会改变原作行为）。若 UE 管线会剔除零权重影响，需把该资产标 holdout 或先建立“保留原始顶点位置/显式原点”的映射，再谈样张验收。
6. **地图/UI 不能先于引用与语义闭环导入**。`3.map/17.map` 的 115/146 条未解析边、HFL 6,657 缺失贴图名、UI 布局/事件缺口，都必须留在 staging/holdout；占位只可作为自动化测试夹具，不得进入对外验收画面。

## 5. 下一步建议（新卡，不在本卡执行）

1. **LXJ-696（建议）原版 clean 样张导入**：选 `m_donew.chx` 与 `boss01.chx`（C01 闭包 complete），把 MOD/ANM/CHX 经确定性导入器落成 UE 官方 SkeletalMesh/AnimSequence/Texture2D/UDataAsset staging；先不碰 3/17 整图。验收要给出源哈希→UE 资产→运行时加载三段的可复核证据。
2. **LXJ-697（建议）HFL/Renderer 与 MTL/STM 调用点补证**：解决 A08/A09 的 blocked 交接点：6,657 HFL 贴图名→Renderer 的名字选择、65 MTL/1,519 STM→材质消费；这决定地面和物件材质能否从 staging 转正式资产。
3. **LXJ-698（建议）B 类运行时观察申请**：只申请原客户端离线行为对照（不联网、不官方服），优先 UI 布局/事件、相机单位/视点、地图变换单位；未获批前不启动客户端。

## 6. 验证与盲区

- 12 A + 4 C JSON 全部可解析（`py Tools/audit_recon_evidence.py` → `RESULT: OK`）；A 状态、C 状态及 evidence 数量见 §1 与校验脚本输出。
- 本轮未运行原客户端、未联网/官方服、未绕过反作弊、未启动可见 GUI、未修改 UE 源码/Content/资产/固定清单；所有反汇编经无窗口 Ghidra headless 读取，临时文件只在 `Saved/AgentScratch/` 或 `Saved/scratch/`。
- **证据边界**：A 类只覆盖未加壳 `SS3D*ForMuk` 模块级代码路径；不能替代主程序/服务器逻辑，也不等于运行时验证。`verified` 是静态代码证据级别；`hypothesis_only`/`blocked` 不得用于对外承诺。
- **版权/服务器边界不变**：原版资产可用于本轮内部原型对照，不等于可公开发行；最终发行仍需授权/清理/法律评审。主程序受 Themida/WinLicense 保护，未反汇编/未解包、未绕过反作弊。
