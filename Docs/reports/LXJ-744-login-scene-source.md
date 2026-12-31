# LXJ-744 · 登录场景数据源调查：固定源 `login.*` / `103.*` 与 2025/2026 pak 比对

> 原资产修改：`否`
> 日期：2026-12-31
> 范围：只读调查（2026 版 pak 只读、固定源 STM/HFL 解析、客户端只读配置/可执行文件字符串扫描）；不改任何资产、场景、材质或源码。
> 允许修改：本报告、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Saved/AgentScratch/`。

## 结论（先说结论）

1. **`原版事实`：固定源存在独立的 `login.map`，但其几何/地形里没有任何花瓣、花树对象。**
   `login.map` = `STATIC_MODEL login.stm` + `HEIGHT_FIELD login.hfl`，`GX_OBJECT 0 / GX_LIGHT 0 / GX_TRIGGER 0`。
   `login.stm` 84 个节点、11 个材质全是 `b_j_*` / `man_*` / `59_bosswall*` / `body*` / `stone*` / `천정*` 建筑与地面类；
   `login.hfl` 108 张地形瓦片全是 `t10/t30/t31_*`，无 `flower`/花瓣/`login_flower*` 贴图。
2. **`原版事实` + `导入器推断`：登录参考截图里的场景对应固定源 `103.map`，不是 `login.map`。**
   `103.map` 有 20 组共 36 个 `GX_OBJECT` 静态 `.chr` 道具：`login_flower00..03`、`login_tree00`、`login_light00`、
   `20_horse_01/02`（两匹马）等；`103.stm` 20 个材质（天安楼/瓦/柱/酒旗 `flag_03`/水车 `수레01/02`/酒桶 `술통*`/草 `풀*` 等）。
   owner 2026-12-26 的 8 张登录前截图（`Docs/reference/login_flow/01..08_*.png`）里 01/02/04 背景正是天安楼室外
   （樱花、酒旗、木车、两匹马、天安楼匾），LXJ-554 据此把 `L_Login` 按 103 重建，方向正确（本卡不改实现）。
3. **`原版事实`：2026 版没有新增登录几何/花瓣资源。**
   2025 vs 2026 `Map.pak` 里 `login*`/`94*` 31 条条目**逐条 SHA-256 完全一致**（含 `login.stm`、`login.hfl`、`login_flower00..03`、`94.*`）；
   全部 `Map.pak` 全量比对为 2026 仅多 117 条 `xmas*` 圣诞条目，共享 4381 条载荷哈希全部相同（见 §799 与 `LXJ-743` §9）；
   `Effect.pak` / `NPC.pak` / `Titan.pak` 两侧条目与载荷哈希 **0 差异**；
   `monster.pak` +23、`Character.pak` +386、`Pet.pak` +17 仅是 **2026 补充项**（`m000.chx`、`costume_wing_48.anm`、`p034.chx` 等），
   与登录场景/花瓣无关。`Effect.pak` 里名字含 flower/leaf 的条目（`flower.*`、`eff_snowflower.*`、`eff_jin06_leaf_01.*`）
   在 2025 与 2026 两侧都存在且哈希相同 —— **不是 2026 独有**。
4. **`未查明`：客户端登录地图由哪段代码决定。**
   2026 客户端 `Ini/`、`Data/`、`ServerSet/`、`Resource/` 与 3 个 exe 的 ASCII 字符串严格扫描（`\.map\b|\blogin\b|InitMap|MainTitle`）**0 命中**；
   2025 客户端 `Ini/` 只有二进制 `GameDesc.bin`(302 B)/`ServerList.bin`(174 B)，同样无明文地图名；
   `MHCN.ini` 为不透明加密字节流（研究区 `capability-report.md:359/445`），主客户端 `MHClient-Connect.exe` 受 Themida/WinLicense 保护
   （`capability-report.md:732-744/905/924`）。按规则不运行原客户端、不绕过保护 → **登录地图选择逻辑未查明，不写 verified**。
   台服源码里的 `MainTitle.cpp InitMap(94)` 已在 LXJ-540 降级为“非固定源事实”，不作依据。
5. **`新客户端自定义` + `未查明`：参考图“密集粉色飘落花瓣”从何而来。**
   固定源 `103.map` 有 32 个 flower 道具（25 static + 7 skeletal）与 4 种 `login_flower0*.mod` 动画；
   飘落效果是否由 `Effect.pak` 运行时粒子/原版 32 道具在大广角相机下的视角放大产生，**没有只读证据能直接证明**，记为未查明盲区。
   结论只到“2026 没有可补的登录/花瓣新条目”，**不补替身、不造粒子、不改资产**。

## 证据明细

### A. 固定源 STM/HFL 对象比对（复用研究区 `legacy_scene` 解析器，不重新逆向）

| 对象 | 字节 | 材质数 | 节点候选数(distinct) | 位置记录总数 | 关键材质/节点 | 花瓣/花树对象 |
| --- | --- | --- | --- | --- | --- | --- |
| `extracted/Map/login.stm` | 842142 | 11 | 84 (84) | 17530 | `b_j_dol01..04`、`b_j_julgi01`、`b_j_naju01`、`b_j_ppu01`、`b_j_tree01`、`body16..107`、`stone02..33`、`천정04`；材质 `b_j_dol01.tga`、`b_j_tree02.tga`、`man_01..03.tga`、`59_bosswall*.tga`、`b_j_dome01/02.tga` | **无** |
| `extracted/Map/login.hfl` | — | 108 张贴图 | — | — | 全为地形瓦片 `t10_h_f_01.tga`、`t30_wu_01..17`、`t30_wv_01..09`、`t30_ww_01..12`、`t31_xf_01..17`、`t31_xg_*` | **无** |
| `extracted/Map/103.stm` | 1963870 | 20 | 361 (353) | 47355 | `58_event_wall01.TGA`、`103_light00.TGA`、`103_house00.tga`、`103_floor00/01`、`bukkung_01`、`store_02`、`sky_creation00.TIF`、`wall_inn_04`；节点含 `Object4440/4441`(58_event_wall01)、`술통*`、`수레01/02`、`flag_03`、`간판`、`풀01..14`、`plane03/04` | **无 flower 节点，也不含 `flower00` 材质** |
| `extracted/Map/103.hfl` | — | 4 张贴图 | — | — | `Tile_58_00.TGA`、`Tile_103_floor01/02/03.TGA` | 无 |

- `103.map`（1057 B）：`STATIC_MODEL 103.stm`、`HEIGHT_FIELD 103.hfl`、`BOX_MAX 51200 4418.746094 51200`、`BOX_MIN 0 -199.541260 -137.164322`、**GX_OBJECT 20 组 / 36 个 `.chr`**（`login_flower00×2`、`login_flower01×4`、`login_flower02×1`、`login_flower03.MOD×25`、`20_horse_01/02`、`login_light00`、`login_tree00`）、`GX_LIGHT 0`、`GX_TRIGGER 0`。
- `login.map`（247 B）：`STATIC_MODEL login.stm`、`HEIGHT_FIELD login.hfl`、`GX_OBJECT 0`、`GX_LIGHT 0`、`GX_TRIGGER 0`。
- **`flower00` 材质在 `103.stm` 静态模型里不存在**：`103.map` 的 `login_flower00..03` 道具通过 `.mod`/`.chr` 引用 `flower00.TGA`（`M_LZ_103_PROP_FLOWER00`），这是 LXJ-797 花瓣材质报告的同一批对象。
- `94.map`（1045 B）：`STATIC_MODEL 94.stm`、`HEIGHT_FIELD NA`、**GX_OBJECT 6 = 6 个 `login_mang.chr`（披风动画）**、`GX_LIGHT 0`、`GX_TRIGGER 0`；`94.stm` 1872 B、`94.vcl` 32 B、`94.lm` 0 B。`Assets/Map/scene94/94_scene_layout.json` 记录其哈希与 `login_bg.dds`/`login_ch.tif` 两平面来源（LXJ-552，台服源码 `InitMap(94)` 方案）。

### B. 2025 vs 2026 pak 条目清单与载荷哈希（`Tools/read_2026_pak.py` 只读）

| pak | 2025 条目 | 2026 条目 | 仅 2025 | 仅 2026 | 共有但 SHA 不同 |
| --- | --- | --- | --- | --- | --- |
| `Map.pak`（login*/94* 筛选） | 31 | 31 | 0 | 0 | **0** |
| `Map.pak`（全量，§799） | 4381 | 4498 | 0 | 117（xmas* 等） | **0** |
| `Effect.pak` | 1729 | 1729 | 0 | 0 | **0** |
| `NPC.pak` | 422 | 422 | 0 | 0 | **0** |
| `Titan.pak` | 264 | 264 | 0 | 0 | **0** |
| `monster.pak` | 3235 | 3258 | 0 | 23（`m000.chx` 等） | 0 |
| `Character.pak` | 7102 | 7488 | 0 | 386（`costume_wing_48.anm` 等） | 0 |
| `Pet.pak` | 619 | 636 | 0 | 17（`p034.chx` 等） | 0 |

- `Map.pak` 31 条 `login*`/`94*` 条目两侧同哈希，含 `login.hfl 5ca405c3…`、`login.map 266a9e93…`、`login.stm d78dac82…`、`login.vch 96767e7b…`、`login.vcl 3f49ed45…`、`94.map 02b6e8e3…`、`94.stm 030f3c1f…`、`login_bg.dds 403101f8…`、`login_mang.* 14e8d290/63f330e2/48d7f586`、`login_flower00.anm 7ae0288f…`、`login_flower00.mod c4144fa1…`、`login_flower01.mod 68002fce…`、`login_flower02.mod 75bdb897…`、`login_flower03.mod a7619621…`。
- `Effect.pak` 名字含 `flower`/`leaf` 的条目（`flower.anm/chx/mod`、`flower00.dds`、`eff_snowflower.*`、`eff_jin06_leaf_01.*`、`leaf 01.tif`）在 2025 与 2026 名称列表**完全一致**（各 49,919 字节，`sha_diff 0`），不是 2026 独有。
- 2026 `Character.pak` 的 +386 里含 `costume_wing_48.anm` 等装扮/外观条目；未被任何登录场景引用 → **2026 补充项，与登录无关**。

### C. 客户端只读配置 / 可执行字符串扫描（不运行、不改）

| 位置 | 文件/数量 | 结果 |
| --- | --- | --- |
| 2026 `Ini/` | `MHCN.ini`(1431 B 二进制)、`AutopatchOption.opt`(26 B 明文 `15050301 1 1440 900 32 144`)、`Ini/GameDesc.bin`(302)、`Ini/ServerList.bin`(222)、`Ini/account.opt`(17)、`g53653.opt`(1180)、`h53653.opt`(932) | 无 `.map`/`login` 明文；`GameDesc.bin` 2025/2026 同哈希 |
| 2026 `Data/` | 4 个文件（`89024.GNV` 38 B 含 `v20191105120914`、`89024.UII/UIQ/UIS`） | 严格扫描 0 命中 |
| 2026 `ServerSet/` | 12 个 `.bin` | 严格扫描 0 命中 |
| 2026 `Resource/` | 3688 个文件 | 严格扫描 0 命中 |
| 2026 根目录 3 个 exe | `MHClient-Connect.exe` 3,979,880 B、`MHExecuter.exe` 128,712 B、`MHAutoPatch.exe` 570,472 B | ASCII 串无 `.map`/`login`/`InitMap`/`Title`；主客户端受 Themida 保护（未绕过） |
| 2025 `client/` | `Ini/GameDesc.bin`(302)、`Ini/ServerList.bin`(174)；无 `Data/ServerSet/Resource` 目录 | 无明文地图名 |

- 严格正则 `(?i)(\.map\b|\blogin\b|InitMap|MainTitle)`；宽匹配命中的 `1794`、`/l94`、`03/51034` 等是字节巧合，不是地图引用。

## 归属

- `原版事实`：A 节所有 STM/HFL 对象/材质计数、`login.map`/`103.map`/`94.map` 内容字段、B 节各 pak 条目与 SHA-256。
- `原版事实（只读 2026 补充项）`：2026 `Character.pak` +386 / `monster.pak` +23 / `Pet.pak` +17 的独有条目，`Map.pak` +117 `xmas*`（见 §799）；与登录场景无关。
- `导入器推断`：登录参考截图场景 ↔ `103.map` 的对应，依据 LXJ-554 与 `docs/reference/login_flow` 截图；`b_j_*` 命名与 103 天安楼对象的映射。
- `新客户端自定义`：当前 `L_Login` 按 103 重建的实现、花瓣 Unlit 母材质 `M_LZ_103_PROP_UNLIT`（LXJ-797）是消费端呈现选择。
- `未查明`：客户端登录地图选择逻辑（受保护 exe 内）；参考图中飘落花瓣粒子的确切来源。

## 复现命令与期望输出

```powershell
# 1) 固定源 STM/HFL 解析（读研究区 extracted/Map，只读）
py Saved\AgentScratch\lxj744_probe_stm.py
# 期望含：
#   == login.stm materials=11 nodes=84 pos_sum=17530
#   == login.hfl textures=108 ...
#   == 103.stm materials=20 nodes=361 pos_sum=47355
#   == 103.hfl textures=4:  'Tile_58_00.TGA', 'Tile_103_floor01.TGA', 'Tile_103_floor02.TGA', 'Tile_103_floor03.TGA'
#   WROTE ...\Saved\AgentScratch\lxj744_stm_hfl_compare.json

# 2) 2026/2025 pak 只读清单导出（已导出到 Saved/AgentScratch/lxj744_*.json）
py Tools\read_2026_pak.py --pak "C:\MoyoI\新墨香\Effect.pak" --out Saved\AgentScratch\lxj744_2026_effect.json
# 期望 exit 0，含 ... REPORT: Saved\AgentScratch\lxj744_2026_effect.json

# 3) 两侧清单比对
py Saved\AgentScratch\compare_pak.py Saved\AgentScratch\lxj744_2025_effect_all.json Saved\AgentScratch\lxj744_2026_effect_all.json
# 期望：entries 1729 / only_in_A: 0 / only_in_B: 0 / sha_diff: 0
py Saved\AgentScratch\compare_pak.py Saved\AgentScratch\lxj744_2025_map_login.json Saved\AgentScratch\lxj744_2026_map_login.json
# 期望：entries 31 / only_in_A: 0 / only_in_B: 0 / sha_diff: 0

# 4) 客户端只读目录严格扫描（Ini/Data/ServerSet/Resource）
py Saved\AgentScratch\lxj744_ini_strings.py
# 期望：ROOT C:\MoyoI\新墨香\Data ... strict_hits=0；ServerSet ... strict_hits=0；Resource ... strict_hits=0
```

## 覆盖范围与盲区

- **覆盖**：2025/2026 全部 pak（Map/Effect/NPC/Titan/monster/Character/Pet）的条目清单与载荷 SHA-256 对比；固定源 `login.*`/`103.*`/`94.*` 的 STM/HFL/MAP 解析；2026 与 2025 客户端只读配置、Resource 字符串扫描；三个 exe 的 ASCII 字符串扫描。
- **盲区**：
  - 不覆盖原客户端运行时的粒子/动态飘落语义（需运行原客户端，按硬规则须 owner 批准，本次未做）；
  - 受保护主客户端 `MHClient-Connect.exe`（Themida）与不透明 `MHCN.ini` 的登录地图选择逻辑不可静态读 → `未查明`；
  - “参考图里那片密集花瓣”无法只凭 pak 条目证明机制 → `未查明`；不做替身、不造粒子、不改资产；
  - 2026 `monster/Character/Pet` 增量未逐条鉴定用途，只确认与登录场景/花瓣无关。
- **下一步建议（A/B）**：
  - A：owner 若允许运行 2026 客户端并实拍登录过程（录屏/日志），可进一步对照 103 场景的相机与 effect；这是唯一能证明飘落粒子来源的路径；
  - B：若不允许，维持现状态：固定源 103 + LXJ-797 的 Unlit 花瓣材质为已验证基线，“大花瓣数量/飘落”记为已知差异（不补替身），等有 2026 实拍证据再归因。
