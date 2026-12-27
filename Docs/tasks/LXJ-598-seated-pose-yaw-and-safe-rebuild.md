# 任务卡：LXJ-598（character）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`character`；基线提交：`b58477d`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 与报告路径。

## 唯一目标

修正 LXJ-597 就座角色的实际朝向：坐姿动画的 posed forward 不等于站姿 forward，按每段 clip 在活体骨架上实测的偏航修正补正 `SELECT_SEAT_SPECS`；同时把“含 static const 表/结构布局的 C++ 改动不能在 PIELive Coding 热补”固化为教训和操作规则，避免再次崩溃式重启。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节（LXJ-597）
- `Source/LingXuJie/LXJFrontEndModes.cpp`（`SELECT_SEAT_SPECS` / `FacingYawToward` / `SpawnSelectCharacters` / `RunSelectCharCheck`）
- `Docs/reference/login_flow/05_char_select.png`

## 允许修改

- `Source/LingXuJie/LXJFrontEndModes.cpp`（每席 clip、男/女 yaw offset、生成与检查）
- `Docs/SKILL-MAP-RECON.md`、`Docs/UE5-Gotchas.md`、`Docs/workflow/lessons.json`
- 任务卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`
- `Saved/AgentScratch/` 临时探针与测试截图（不入库）

## 禁止

- 不修改 103 场景静态资产/UV、创建场景相机、LXJ-595 基线。
- 不恢复硬编码环境客人；不修改 `Tools/select_char_check.py` 的判据来绕过错误。
- 不改研究区或人的文件；不留下测试存档；不宣称 Shipping 已目视验证。

## 执行步骤

1. 用 PIE 活体骨架读取 `Bip01-L-Clavicle`/`Bip01-R-Clavicle` 等骨骼世界坐标，实测 m290/w290（本地正面约 -X，+90）、m294/w294（约 -Y 但躯干前倾，+30）、m298（约 +Y，+180）的 posed forward；和 PIE 画面朝向互证。
2. 调整座位 clip：左桌/前桌/右桌用凳台位，中席用 `m294/w294` 面向相机，右桌男与右桌女分别用 `m298/w290`；`FSelectSeatSpec` 加 `MaleYawOffset`/`FemaleYawOffset`，spawn 与自检共用 `BaseYaw + offset`。
3. 不再 PIE 中 Live Coding：数据表布局改变时关编辑器走磁盘 `Tools/build_all.sh --skip-level`，只重启一次；之后只做一次 PIE 验收。
4. 用真实 `unreal.LXJFlowSubsystem.get(world).commit_character(def)` 种 4 个测试角色（云娘/甲士/青衫客/陈掌柜）验证 `SELECT_CHAR: PASS seats=4 roster=4 actors=12` 与画面截图；删除测试存档并复验空名册 PASS。
5. 恢复 `L_ReplicaMap17` 与默认视角；跑 log/preflight/audit/retro 等门禁；写文档与提交。

## 验收命令与期望

```bash
# PIE on L_CharSelect，真实 CommitCharacter 种入 4 个角色后
bash Tools/uepy.sh Tools/select_char_check.py
# SELECT_CHAR: PASS seats=4 roster=4 actors=12 names=云娘,甲士,青衫客,陈掌柜 materials=35/35

bash Tools/log_scan.sh
# RESULT: 0
py Tools/preflight.py
# PREFLIGHT: ready
py Tools/audit_data.py
# inputs 11/11 outputs 115/115 skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：4 名真实名册角色在 4 个台位的朝向/坐姿/数量/材质 runtime check；PIE 1440×900 截图（`Saved/Screenshots/LXJ598_pie_select_oriented.png`）人工核对左女朝右、前男朝左、中男正面、右男背对朝右；测试存档删除后空名册检查。
- 盲区：角色默认蓝袍/黄衣/金甲/橙裤等装备外观未复刻；`FLXJCharacterDef` 无等级字段，右面板仍不显示原作 `[Lv]`；坐姿是实测玩家动作在 5 个台位的转用，不是原版 NPC 独立动作的逐像素还原；未在 Shipping 登录窗口中目视（仅 PIE/uncooked）。
- 工具：实跑证据 `Saved/Logs/`/`Saved/Screenshots/LXJ598_pie_select_oriented.png`；Live Coding 崩溃由 PIE+static table layout 改动导致，已用磁盘重建复验。

## 止损

- 不再为了“更像”继续盲调相机/材质；每段 clip 只按实测骨骼朝向修正一次，验收只看 runtime check 与截图。

## 交接

- 写 `Docs/NEXT-SESSION.md` 新节、更新本卡与 `Docs/workflow/current.json`，工作提交后用 `py Tools/handoff.py --spec Saved/AgentScratch/handoff_lxj598.json` 做指针提交；未提交不算完成。

## 结果（≤5 行）

- 4 个就座台位的 clip 与男/女 yaw offset 已按活体肩线实测修正：m290/w290 +90°、m294/w294 +30°、m298 +180°、右桌女用 w290 +90°；中央蓝袍男改用 `m294` 面向相机。
- 磁盘重建（`build_all.sh --skip-level`）成功；PIE 真实名册 4 人 `SELECT_CHAR: PASS seats=4 roster=4 actors=12 materials=35/35`；截图 `Saved/Screenshots/LXJ598_pie_select_oriented.png`。
- Live Coding 在 PIE 中对含 static const/结构布局变更的模块热补导致崩溃；已固化教训与 gotcha，后续此类改动关编辑器磁盘重建一次。
- 测试存档已删除；编辑器已恢复 `L_ReplicaMap17` 默认视角；未重复打包（用户明确要求避免不必要重打包）。
