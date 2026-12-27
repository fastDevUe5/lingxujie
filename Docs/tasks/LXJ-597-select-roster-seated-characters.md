# 任务卡：LXJ-597（character）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`character`；基线提交：`4668d89`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 与报告路径。

## 唯一目标

修正 LXJ-596 的选角就座实现：让 `L_CharSelect` 的角色完全由真实 5 槽名册（`ULXJFlowSubsystem`）驱动，空名册为空场、N 个角色生成 N 组就座角色；修正中央蓝袍男（过道地席）的位置/朝向与凳面坐高；删除硬编码 4 名环境客人及旧单人站立占位逻辑，并用真实 `CommitCharacter` 存档做 PIE 验收。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节（LXJ-596）
- `Source/LingXuJie/LXJFrontEndModes.cpp`（选角角色/检查）
- `Source/LingXuJie/LXJFlowSubsystem.*`（名册 CRUD、SaveRoster）
- `Source/LingXuJie/LXJSelectWidget.cpp`（5 槽显示与选择）
- `Docs/reference/login_flow/05_char_select.png`

## 允许修改

- `Source/LingXuJie/LXJFrontEndModes.cpp`（选角就座生成/检查）
- `Tools/select_char_check.py` 的说明文字、`Docs/SKILL-MAP-RECON.md`、`Docs/UE5-Gotchas.md`、`Docs/workflow/lessons.json`
- 任务卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`
- `Saved/AgentScratch/` 临时探针与测试截图（不入库）；`Content/` 仅允许已导入的 AnimCN 资产

## 禁止

- 不恢复硬编码环境客人，不再让空名册显示任何人。
- 不修改 103 场景静态资产/UV、创建场景相机、LXJ-595 基线。
- 不把默认蓝袍冒充原作黄衣/金甲/橘裤；不添加无数据来源的等级/装备逻辑。
- 不保留测试存档 `Saved/SaveGames/LXJCharacters.sav`；不改研究区或人的文件；遵守编辑器布局与默认视角规则。

## 执行步骤

1. 审计 LXJ-596：确认 `SpawnSelectGuests` 硬编码 4 个 `SelectGuest` 与名册无关；`SpawnSelectCharacter` 只生成 1 个站立 `SelectChar`；右侧 UMG 槽位实际读取 `ULXJFlowSubsystem::GetCharacterAt/GetCharacterCount`。
2. 查询 `103.stm` 蓝布凳 Box66676/77/80/85：座面 z=50.85；蓝袍男参考地席投影中心约 (2200,-1930)，`m290` 在 ActorZ=73.2 时头的投影 (640,396) 与参考 05 蓝袍男一致。座位表覆盖 5 个名册槽：左桌凳→桌心、前桌凳→左桌心、中央地席→面向相机、右桌凳→右桌心、右后凳→右桌心。
3. 重写选角演员生成：`SELECT_SEAT_SPECS[5]`、`SelectSeatActorZ()`、`SelectSeatTag()`；按 `Flow->GetCharacterCount()` 遍历 `GetCharacterAt(i)` 生成 base+hair+face，分别绑定 AnimCN 的 `SeatedMale/Female + m290/m294/m298/w290`，按 `FLXJCharacterDef` 的 Sex/Hair/Face/Height/Build 与座位表设置位置/朝向/缩放；空名册无演员。
4. 重写 `RunSelectCharCheck`/`LingXuJie.SelectCharCheck`：验证无 legacy SelectChar、每个名册角色恰好 base+hair+face、位置/朝向/坐姿 clip/LeaderPose/材质槽/缩放/可见性，并报告 `PASS seats=N roster=N actors=N names=... materials=...`。
5. 用真实 `unreal.LXJFlowSubsystem.get(world).commit_character(...)` 种 4 个测试角色验证 PIE 画面与运行时检查，记录 `empty roster: PASS seats=0 roster=0 actors=0` 与 `4 roster: PASS seats=4 roster=4 actors=12`；删除测试存档后复验空名册 PASS。
6. 恢复 `L_ReplicaMap17` 与默认视角；跑 log/preflight/audit/retro 等门禁；写文档与提交。

## 验收命令与期望

```bash
# PIE on L_CharSelect，空名册（测试存档已删除）
bash Tools/uepy.sh Tools/select_char_check.py
# SELECT_CHAR: PASS seats=0 roster=0 actors=0 names= materials=0/0

# PIE on L_CharSelect，真实 CommitCharacter 种入 4 个角色后
bash Tools/uepy.sh Tools/select_char_check.py
# SELECT_CHAR: PASS seats=4 roster=4 actors=12 names=... materials=35/35

bash Tools/log_scan.sh
# RESULT: 0
py Tools/preflight.py
# PREFLIGHT: ready
py Tools/audit_data.py
# inputs 11/11 outputs 115/115 skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：真实名册 0/1/4 槽（1 槽在 CommitCharacter 首次保存后日志可见）生成数量与座位；hair/face/base 组合；每名角色 3 actor；中央蓝袍男位置；空名册不留人；无测试存档残留。
- 盲区：角色外观仍只有默认蓝袍+发型/脸型；原作黄衣/金甲/橘裤需要额外装备 MOD 外观，不在本轮。`FLXJCharacterDef` 无等级字段，右面板仍只显示名字、不显示原作 `[Lv]` 数值。`m290` 为贴近原型的实测玩家坐姿，中央与凳上并非逐像素动作还原；不伪称完整复刻原作。
- 自动检查在 PIE 的 `L_CharSelect` 实跑；未在 Shipping 登录窗口手动点击进入选角（当前输入通道限制），不宣称 Shipping 内目视。

## 止损

- 不再用人眼盲调相机/材质；本轮以真实存档 API 日志与 C++ 运行时检查为验收，发现检查与生成不一致时先修代码再做一次干净 PIE 复验。

## 交接

- 写 `Docs/NEXT-SESSION.md` 新节、更新本卡与 `Docs/workflow/current.json`，工作提交后用 `py Tools/handoff.py --spec Saved/AgentScratch/handoff_lxj597.json` 做指针提交；未提交不算完成。

## 结果（≤5 行）

- 选角已改为真实 5 槽名册驱动：删除硬编码 4 名环境客人与旧单人站立占位；空名册 `SELECT_CHAR: PASS seats=0 roster=0 actors=0`，真实 `CommitCharacter` 种入 4 人后 `PASS seats=4 roster=4 actors=12 materials=35/35`。
- 蓝袍男移到中央过道 (2200,-1930, actorZ 73.2, yaw -163)；3 名蓝布凳角色 ActorZ≈93.05，按男女分别播放 `SeatedAnimCN` 的 m290/m294/m298/w290；每名角色生成 base+hair+face 并按 Def 缩放。
- 验收：Live Coding 成功，`Tools/select_char_check.py` 空/4 人两态 PASS，PIE 截图 `Saved/Screenshots/LXJ597_pie_select_roster4.png`；测试存档已删除，编辑器已恢复 `L_ReplicaMap17` 默认视角。
- 旧毛病：LXJ-596 环境客人独立于名册导致空名册仍出人/人满仍 4 人，且中央蓝袍男错放右后凳；本轮已修。仍存差距：全为默认蓝袍、无原作等级/服装；详见 `Docs/NEXT-SESSION.md` 最新节。
