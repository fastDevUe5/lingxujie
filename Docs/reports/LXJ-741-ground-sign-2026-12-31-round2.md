# LXJ-741 追加（2026-12-31 第二轮）：地面差异重新测量 + 更正上一轮「Unlit 无效」结论

## 归属与前提

- 全部为**导入器推断 / 新客户端自定义层**的只读测量；原版资产（`103.hfl`、TIF/PNG、`103_arch.gltf`）**未改动**，未引入替身资产；未启动原客户端、未联网、未做 B01–B10。临时脚本全部在 `Saved/AgentScratch/`。
- 本轮唯一改动的共享资产是临时试验：`/Game/Moxiang/M_LZ_103_GroundTile` 的 shading model 临时改 `MSM_UNLIT` 并重设 Emissive，**随后已还原**：`lxj819_verify_mat.py` 读回 `shading_model=MSM_DEFAULT_LIT`、`saved=True`（`Saved/AgentScratch/lxj819_verify_mat.txt`）。

## 1. 上一轮「Unlit 试验无效」结论不成立（已更正）

- 上一轮判据是**整图 10px 步长抽样** mean abs diff 1.509 —— 地面带只占整图很小面积，被稀释了；且行采样取了 window y820-860（content 789-829）与正确内容坐标错位。
- 本轮按**正确内容坐标**重测（`lxj816_cmp.py`：ref 与 LIT 截图均裁成 1440×900 内容坐标；PIE 窗口 1442×932 从 y=31 起为内容）：
  - LIT vs UNLIT 在**地面带（content y788–823）MAD = 9.86**（整图 1.509 只是因为稀释）；
  - Unlit 后地面带行均值从 LIT 的 (87..112, 47..83, 11..51) 变到 (87..103, 48..80, 12..56) —— **仍然远暗于参考的 (171..197, 152..160, 134..156)**，且偏暖；
  - 单像素 (content 700,808)：LIT (212,150,108) → UNLIT (173,129,114)；参考同点 (184,157,150)。
- **结论**：Unlit 只是把暖偏减小一部分，不能解释主差异；把地面材质从 Lit 切到 Unlit 不是修复。已还原为 DEFAULT_LIT 并保存成功。

## 2. 地面材质源码核对（读 `Tools/replica_map_materials.py:1212-1441` `make_ground_material(plan)`）

- UV：`WorldPosition.xy * (1/51200, -1/51200)`（extent=51200）→ 与离线 sim 的 uv=(x/512, z/512) 一致。
- 索引/图集：`index_sample` 取 R=slot、G=direction；`slot*cell_count` 不进，直接 `slot` 当 0..N（cell_count=256 用于内部 UV 展开）；`inset = cell_uv*0.9765625 + 0.0078125`，`(inset + (col,row))/8`；方向 0..3 做 swap/flip（`Fmod(direction,2)`、`Floor(direction*0.5)`）。
- 混合：`detail` 用 `TMVM_DERIVATIVE`，`macro` 用 uv；`fade = clamp((depth-6000)*7.14e-05, 0, 1)`；`colour = lerp(detail, macro, fade) * shade`；`roughness=0.9`；无 emissive。
- 可见带 depth≈1500–3000 cm → fade=0 → detail only；shade 采样 (255,255,255)。→ **代码消费逻辑与离线 sim 一致，未发现采样/参数错误。**

## 3. 数据链复核（与上一轮一致）

- 机位前 (client z 38–46) 的 HFL 单元值：slot1 = `Tile_103_floor01`（粉色鹅卵石纹，平均 (179,155,147)）；macro 均值 (184,155,149) ≈ 参考地面带均值 (180,155,145) ≈ 整图 mean；shade 在可见带为白。**数据自洽，不是数据错误。**

## 4. 视觉对照（`lxj818_band_2x_ref_top_unlit_bottom.png`、`lxj794_low_sbs.png`、`lxj760_C.png`）

- **参考**（已装原客户端，`lxj742_ref_content_1440x900.png`）：地面是浅灰淡紫（≈180,155,148）大面积平整石板，横向细缝，表面散落大量亮粉色（≈(250,185,192)）**花瓣状**形状；地面前缘有一条连续的浅灰**石路缘/台沿**（含几块凸起的石墩）；草丛、车轮、酒坛等物件与地面交界清楚。
- **我方**（PIE，LIT 与 UNLIT 同样）：地面是**粉色 Cobble 砖缝的 `Tile_103_floor01`**纹理（粉色块状花纹很显眼）；地面带可视线窄（content y≈798–823，约 25px；参考 ≈36px）；地面带的大部分像素被草、推车、石块、门板等遮盖；**没有**地面/空中的粉色花瓣粒子层；**没有**连续石路缘条带。
- 逐点采样（`lxj815_rows.py`，content 坐标）：ref(700,808)=(184,157,150) vs LIT(700,808)=(212,150,108)；ref 地面点 (120,805)=(249,187,196)、(300,811)=(237,185,191) 等为亮粉花瓣，我方同位置为 cobble 或草/暗影。

## 5. 离线 sim 与观测相关性（`lxj817_simcmp.py`）

- 按当前相机模型（EYE client (196.21267, 8.96823, 4.19001)，yaw -98.946，HFOV 50.648，focal 1522px，horizon content y=608）预测的 detail 颜色：在 band 内 slot1 且 shade≥250 的 1372 个采样点，**sim detail R 与截图观测 R 相关系数 UNLIT 0.031 / LIT 0.021**（几乎不相关）；
- sim 预测地面（detail）R 均值 178.6，观测 UNLIT R 均值 100.2、LIT 105.2；观测 band 均值 RGB：UNLIT (100.2,71.5,43.0)、LIT (105.2,71.1,36.7)。
- 解读：我方（按该相机模型）地面带里大多数采样像素并不是「地面」而是草/车/石/暗部等遮挡物（或者渲染取样位置与 sim 不同），所以 band 整体统计无法直接证成/证伪 pattern 对齐；但**均值上仍显著偏暗偏暖**这一事实不变。要收口需「掩膜出地面像素再比」或读回渲染像素级采样。

## 6. 结论与去向

- **已排除**：①共享材质 Unlit/DefaultLit 之争（不是根因）；②相机 pitch（上一轮已排除，5.576 更差）；③数据链（index/shade/macro 均正确）；④「整图 1.509 无变化」的判据（本轮更正为地面带 MAD 9.86，但仍不足以解释参考亮度）。
- **主差异指向**（hypothesis，未验证）：参考地面纹理外观更像 slot0 `Tile_58_00` 类灰色条石（而非 HFL slot1 floor01），外加地面/空中的粉色**花瓣粒子层**；我方缺这两者且地面带被遮挡更多。需只读核对已装原客户端 103 地图所用 HFL/纹理映射版本或覆盖层（不得改原资产），以及检查是否存在花瓣粒子资源/定义。
- **未修**：`ground` 仍 blocked（根因未查明）；`verify`（重烤 Shipping + 启动器）未做（本轮无最终资产变更）。
- 证据文件清单：`lxj815_rows.py/.txt`、`lxj816_cmp.py/.txt`、`lxj816_pie_unlit.png`、`lxj817_simcmp.py/.txt`、`lxj818_bandview.py/.txt`、`lxj818_band_2x_ref_top_unlit_bottom.png`、`lxj819_verify_mat.py/.txt`、`lxj799_revert_unlit.py/.txt`、`lxj794_low_sbs.png`、`lxj742_ref_content_1440x900.png`、`lxj751_pie_login.png`（均在 `Saved/AgentScratch/`）。

## 7. 覆盖范围与盲区

- 覆盖：PIE 内容坐标对齐后的地面带逐行/逐点颜色测量（ref vs LIT vs UNLIT）；地面材质图源码核对；HFL/shade/macro 复核；离线相机投影 sim 相关性。
- 盲区：①未在运行时读回材质实际采样 UV/texel（`lxj813` 连接 dump 不输出连接）；②未做地面像素掩膜；③未读已装原客户端 103.hfl 原始版本（只读了工程内导出的 103.hfl）；④未查粒子/花瓣覆盖层定义；⑤未在 Shipping 客户端重测（本轮无最终资产变更，未重烤）。
