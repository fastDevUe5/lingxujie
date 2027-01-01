# LXJ-779 · 创建角色 / 多角色（选角）精度审计 + CHARMAKE_PANEL 检查对齐 LXJ-724 取消语义

> 原资产修改：`否`（只读参考 05/06/07/08（owner 2026-12-26 截的 2026 基准客户端画面，sha256 见 `Assets/UI/login_flow/screenshots.json`）、只读固定源数据对照（`CharMake_SelectOption.csv`、`Item.csv`、研究区 `23250*.mod`/`m_kinrin.tif` 清单）；只改 `Source/LingXuJie/LXJCreationWidget.cpp` 的 PIE 面板检查，无新资产、无重建）
> 日期：2027-01-01　触发：owner：「非常好。那创建角色，多个角色相磁的功能再认真复刻下看，希望能精准」
> 任务卡：`Docs/tasks/LXJ-779.md`；基线提交 `0eb92734`。

## 1. 结论

1. **发现一处门禁回归（已修）**：`LingXuJie.CharMakePanelCheck` 实测 **FAIL failures=13**——检查代码仍按 LXJ-724（owner 2026-12-30 裁决）**之前**的语义，在检查序列里 `Button_Cancel->OnClicked.Broadcast()` 并断言「取消后恢复默认（ResetSelection）」。LXJ-724 已把 `取消` 改成 `Flow->CancelCharMake()`（直接关闭对话框回选角，`CharacterCreation→CharacterSelect`），广播取消后世界开始 travel/状态不再重置 → 后续 13 项连带失败（hair/face/weapon/scale/stance 等）。修：三处广播改 `Panel->ResetSelection()`（原位重置语义仍在，只是不再挂在取消按钮上）；函数末尾新增「取消按钮 → 取消后 Flow 状态必须为 CharacterSelect」断言（放最后，因为 travel 会替换 PIE 世界）。重编（Live Coding succeeded）后复跑：**`CHARMAKE_PANEL: PASS failures=0`**，新增 `INFO cancel button: flow state 4 -> 5`（CharacterCreation(4) → CharacterSelect(5)）。
2. **PIE 真 UMG 截图（首次对照）**：`LXJ779_pie_select_ui.png`（选择角色面板：选择角色/创建角色/删除角色/4 行列表/连接/注销 + 顶底登录条）、`LXJ779_pie_charmake_ui.png`（创建角色面板：名称+检测/性别 侠士/发型 啡色短发1/脸型 鹰眼1/武器 剑/身高/体型/创建/取消 + 左下香香精灵 + 顶底登录条 + 右下前景木栏杆）。两张结构、面板内容与参考 05/07 一致；测试名册与 owner 真实角色装备不同属数据差异。
3. **对参考的量化差距（审计，本轮未修）**：

   | 项 | 参考 05/07（2026 基准） | 当前 | 说明 |
   | --- | --- | --- | --- |
   | 选角场景（去 UMG/角色区）灰度相关 | — | 0.15 | 整幅 0.14；按 ±20px 平移最好 0.20；不是简单平移可解 |
   | 创建场景（去 UMG/助手区）灰度相关 | — | 0.28（对 07）/0.29（对 08） | 平移扫描最好 0.35–0.37 @ (dy≈+14, dx≈+20) |
   | 场景亮度 p90（select，x300..1150/y90..780） | 83（均值 72.0,42.8,18.5） | 68（均值 62.3,37.9,21.5） | 我们选角场景高光/中间调偏暗、偏蓝 |
   | 场景亮度 p90（charmake） | 88（均值 84.1,48.9,22.4） | 69（均值 67.7,40.8,22.4） | 同上，偏暗 ~20% |
   | 创建预览角色外观 | **红金甲（KINRIN 云纹套装）+ 蓝白大剑**（参考 07/08 男/女同款） | 蓝袍 23000 轻罗衣 + 青蓝剑（大剑形制已接近） | 见 §1.4，证据指向原版隐藏衣/鞋行 `dwData=24250/28250` 的**物品数据路径** |
   | 角色在画面中的大小 | 男 07 头~行194/脚~行780（586px 高） | 头~行222/脚~行812（~590px） | 尺寸接近（±5%），脚位低 ~30px（与模型/取景有关） |
   | 选角 4 人站位/姿态 | 坐/站 + 选中站起（06） | LXJ-770 状态机已验 ✓（PIE 5 席 + Shipping） | 结构一致；服装取决名册数据（默认蓝袍） |

4. **创建预览默认外观的线索（下一块主项）**：
   - 参考 07/08（男/女）预览角色穿**红金云纹甲**（贴图 = 固定源 `m_kinrin.tif`，已比对：红金甲片/护肩/裙甲图案一致）＋蓝白大剑；
   - 固定源 `CharMake_SelectOption.bin` 的服装行写的是 `轻罗衣, dwData=24250`、鞋行 `土布鞋, dwData=28250`；`Item.csv`：24250 = 衡山云雾衣（`ModelIndex 152`）、28250 = 衡山云雾靴（`ModelIndex 210`）；研究区 `23250.mod` 的紧邻 lod 文件 **`23250_lod0/1/2.mod` 的材质块写 `M_KINRIN.TIF`**（红金甲），而 `23250.mod` 本体写 `sm_dress01.tga`（蓝袍）；Item 23250「劲装」ModelIndex 132、23000「轻罗衣」ModelIndex 127。
   - LXJ-511（2026-12-17）按**显示标签**「轻罗衣/土布鞋」选了同名物品 23000/27000（蓝袍+土布鞋），当时对照的是旧参考 `Docs/reference/charmake_front.png`（蓝袍）；而 2026 基准参考 07/08 显示红金甲 → 标签与 dwData 不一致时，原版显示的显然是 **dwData 路径（24250→23250 系→KINRIN 红金）**。下一块应：核实 ModList/模型 152 的确切 mod 文件与男女版（`w23250*` / `w_kinrin*`），按官方导入路径换预览 base 衣/鞋并复验 07/08。
   - 另：参考 07 面板「脸型」读作「鹰眼1」（`DT_CharMakeSelectOption` 男脸型第 1 项即鹰眼1，一致）；助手气泡文字仍空（`Helper_Msg.bin` 历史 blocked，LXJ-514 已注记）。

## 2. 改动

- `Source/LingXuJie/LXJCreationWidget.cpp`（`CreationRunCharMakePanelCheck`）：
  - 第 1 处（性别切换后「sex cancel」段）：`Button_Cancel->OnClicked.Broadcast()` → `Panel->ResetSelection()`；
  - 第 2 处（`Cancel` 重置段）：同上；
  - 第 3 处（`Cancel2` 段）：同上；
  - 末尾（`Report` 写入前、`Panel` 分支内）新增：`ULXJFlowSubsystem::Get(World)`：记录 `BeforeCancel`，广播 `Button_Cancel->OnClicked`，`Report` 打 `INFO cancel button: flow state %d -> %d`，断言 `BeforeCancel == CharacterCreation` 且广播后 `== CharacterSelect`。
- 无资产/场景/C++ 其它改动（Live Coding 编译，编辑器 PID 不变）。

## 3. 实测

```bash
py Saved/scratch/lxj779_ui_shot_mk.py
# CHARMAKE check: CHARMAKE_PANEL: PASS failures=0
#   INFO dialog 251x389 anchor (1,0) pos (-15,90); INFO weapons: static=12/12 followers=2/2 rows 0-5 both sexes
#   INFO rotation: target yaw 173.7, sex-0 parts 18, parts off yaw 0, reset character 203.65 base -156.3
#   INFO weapon: male socket Bone_R parent SkeletalMeshComponent0 mesh SM_CreationWeaponSwordM, cancel male=1 female=0
#   INFO helper: sprite=1 initial_hidden=1 weapon1_page=4 sticky_page=4 closed=1 after_close_page=6 reset=1 pages=5/5
#   INFO cancel button: flow state 4 -> 5
bash Tools/run_tests.sh      # completed=185 failed=0 / ALL TESTS PASSED
bash Tools/log_scan.sh       # RESULT: 0 problem(s) worth reading
py Tools/preflight.py        # PREFLIGHT: ready
py Tools/replica_coverage.py --check   # REPLICA_COVERAGE: PASS units=40
```

参考对齐（`Saved/scratch/owner0101/align_0508.py`，客户区盒：05 (3,27,1437,921) / 06 (2,27,1436,921) / 07 (2,26,1436,918) / 08 (7,29,1441,923) → 1440×900；05↔06 静态区均值差 0.00–1.23，仅选中角色站起区 7.26）；审计脚本 `Saved/scratch/owner0101/cmp_sel_mk.py`、`cmp_sel_mk2.py`、`sbs_0507.py`、`patch_align_07.py`、`feat_align_0507.py`。

## 4. 归属与盲区

- **原版事实**：参考 05/06/07/08 对齐与像素差；固定源 `CharMake_SelectOption.csv`（衣 24250/鞋 28250）、`Item.csv`（24250/28250/23000/23250 名称与 ModelIndex）、`23250_lod0/1/2.mod` 材质名 `M_KINRIN.TIF`、`m_kinrin.tif` 红金甲贴图。
- **测量/推断**：参考 07/08 预览红金甲=KINRIN 贴图套装（像素/贴图对照）；默认外观应走 dwData=24250 物品路径（推断，待下一块用模型 152→mod 文件实证）。
- **新客户端自定义**：`CreationRunCharMakePanelCheck` 的改法与新增取消断言；审计脚本。
- **盲区**：未真启动 Shipping 进出选角/创建画面目视（PIE SlateInspector 截图代替，窗口含标题栏）；参考 05/07 含 owner 真实角色装备/名册，选角场景整幅像素相关只能作方向性指标；场景亮度/相机差未归因（未查光照/后处理/取景）；默认外观换 KINRIN 未做。

## 5. 下一步候选（按优先级）

1. `charmake_default_outfit_kinrin`：创建预览默认外观按参考 07/08 换 KINRIN 红金甲 + 靴（先核定模型 152 → mod 文件与男女贴图路径；官方导入 → 替换预览 base 衣/鞋槽 → PIE/Shipping 复验 07/08）。
2. `charmake_select_scene_light`：选角/创建场景偏暗（p90 68/69 vs 83/88）+ 取景残差（平移后相关仍 0.2–0.37）归因到光照/后处理/相机并修。
3. `select_roster_outfit_preview`：选角场景角色服装（现在全是默认蓝袍）与参考 05 差异属名册数据；可选：需要的话按名册装备换装（数据驱动）。
4. `runtime_observation_owner_review`（需 owner）。
