# LXJ-696 报告：boss01 原版角色样张导入（2026-12-30）

## 结论

第一条“原版角色文件 → UE 原生资产 → 专用本地样张关卡”的链路已经跑通，**不是方块占位**：

- `boss01.chx` 闭包中的 `boss_01.mod`、`boss01_stand.anm`、`boss_mob01.dds` 未改源，冻结哈希后转换。
- 通过 UE 官方 `AssetImportTask`（不钉 factory，走 Interchange）导入为原生 `SkeletalMesh` / `Skeleton` / `AnimSequence` / `PhysicsAsset`；创建原生 `Texture2D` 与 `Material`。
- 读回：**66 骨骼、41 个材质槽、全部 41 槽绑定 `M_Boss01`、1 条 2.000 s 的 `boss01_stand` 单节点动画、1 张 512² `Texture2D`**；专用样张关卡 `L_OriginalClientBoss01` 中只放原版角色、相机、起点和白昼环境，无占位几何。
- 本报告只把角色样张算作“原版资产可消费”的新起点；**不等于复刻完成，也不等于画面/手感已与原客户端一致**（未运行原客户端对照）。

样张截图（编辑器 `CaptureViewport`，相机 `-1300,0,500`，yaw 0，pitch 0）：

`Saved/LXJ696/boss01_sample.png`

## 范围校正：m_donew → boss01

owner 同意的初稿把 `m_donew.chx` 当角色，但实测 `m_donew.mod` 只有 2 根骨骼、7 个效果网格块，`m_donew.anm` 是特效动画。它不是人形角色。LXJ-695 只证明其引用闭包完整，并未证明它是角色。因此本卡实际使用同为 clean 闭包、确为 66 骨角色的 `boss01.chx`；`m_donew` 留作后续特效样张，不混入角色验收。该调整已在 `Docs/tasks/LXJ-696-original-client-boss01-sample.md` 记录。

## 1. 输入冻结（不修改研究区）

`Saved/LXJ696/conversion.json` 的 `source` 字段记录：

| 源（研究区 `extracted/monster/`） | 字节 | SHA-256 |
| --- | ---: | --- |
| `boss01.chx` | — | `b8372f025f7abaab8c0c734500d4e716e6b08baa6dba8487f5b965b53e47a424` |
| `boss_01.mod` | 199275 | `6de13b1571e9b8760ff7a99de40ba57f958c5ee41d0b4d6f87f01c42d5268ef2` |
| `boss01_stand.anm` | 92880 | `9a84ac3acc8937b99676f92be5dff79c0c46b9598c359be6a409943480088320` |
| `boss_mob01.dds` | 174888 | `30ad8640dd5d200a07a1d7c9225ecfe5f3e10e25a602aee7db5c8bcf1c2ac56b` |

`boss01.chx` 声明 1 个 `boss_01.MOD`、20 个动作引用（14 个不同 ANM，`boss01_stand` 出现 4 次），全部 ANM 存在。`boss_mob01.dds` 有同 stem 贴图；转成 `Assets/Moxiang/ue_import/LXJ696/boss_mob01.png`（512²，SHA-256 `9115aa33ef77d05a5adb183625ecd5c9022e06fc7075b663dd1620aeb2bdba1e`）。

## 2. 确定性转换

工具：`Tools/lxj696_convert.py`（复用既有 `Tools/export_mod_anim_gltf.py` 的解析知识，不另写格式）。

输出：

- `Assets/Moxiang/ue_import/LXJ696/boss01_stand.gltf`：105662 bytes，SHA-256 `1351095f1aec30448de1999ea7685c70acd684194ffa6b3737d8f551abb85f38`
- `Assets/Moxiang/ue_import/LXJ696/boss01_stand.bin`：165784 bytes，SHA-256 `918b52644e9b352bd94ffeff2c12c7e55be363f23139c2636ddbcd1a491236de`
- `Saved/LXJ696/conversion.json`：`nodes=67 meshes=1 mesh_blocks=16 primitives=41 verts=4205 tris=1710 joints=66 materials=41 animation=boss01_stand channels=52 targets=45 duration=2.0s key_count=60`
- 两次导出 `.gltf/.bin` 哈希一致：`deterministic=true`、`repeat_export_hashes_match=true`
- 边界如实登记：`boss01_stand` 47 条轨道中匹配到 45/66 根骨骼（其余轨道未强配）；动画通道为 7 translation + 45 rotation；**没有做任何权重补齐或零权重静默重置**。

已验证命令（从工程根运行）：

```bash
py Tools/lxj696_convert.py
# LXJ696_CONVERT: PASS bones=66 mesh_blocks=16 primitives=41 verts=4205 tris=1710 materials=41 animation=boss01_stand channels=52 targets=45 duration=2.000s deterministic=True png=512x512
```

## 3. UE 官方导入与材质绑定

工具：`Tools/lxj696_import.py`，必须用 **headless `UnrealEditor-Cmd -run=pythonscript`**，不是 `Tools/uepy.sh`（它要无人值守跑 commandlet，且样张关卡由该脚本首次创建/保存）。

实际执行命令（Git Bash 中，路径按本机；不要打开编辑器窗口）：

```bash
"/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" \
  'C:/Users/tk/Desktop/lingxujie/LingXuJie.uproject' \
  -run=pythonscript -script='C:/Users/tk/Desktop/lingxujie/Tools/lxj696_import.py' \
  -unattended -nop4 -nosplash -nullrhi -NoSound -stdout -FullStdOutLogOutput \
  > Saved/LXJ696/import-commandlet.log 2>&1
```

`AssetImportTask` 未指定 `factory`，由 UE 5.8 Interchange 自动导入。实际生成：

- `SkeletalMesh` `/Game/OriginalClient/Boss01/boss01_stand/SkeletalMeshes/Boss01`
- `Skeleton` `.../Boss01_Skeleton`（66 骨）
- `AnimSequence` `.../Boss01_Anim`（`boss01_stand`，2.000 s）
- `PhysicsAsset` `.../Boss01_PhysicsAsset`
- 41 个 Interchange 导入的 `MaterialInstanceConstant`（`.../Materials/boss_01_mat1..41`），以及 `Saved/LXJ696/import.json`
- 原版贴图导入为 `Texture2D` `/Game/OriginalClient/Boss01/Textures/T_Boss01_Body`；用官方 `MaterialEditingLibrary` 创建 `Material` `/Game/OriginalClient/Boss01/Materials/M_Boss01`，`TextureSample(T_Boss01_Body)` → Base Color、Constant 0.85 → Roughness，设置 `used_with_skeletal_mesh=true`；41 个槽全部绑定该材质；`override_materials` 为空（读回检查）。
- 关卡 `L_OriginalClientBoss01`：`OriginBoss01` + 相机 `OriginalClientCamera`（-1300,0,500）+ 起点 + SkyAtmosphere/SkyLight/Sun/HeightFog；组件 `AnimationMode=ANIMATION_SINGLE_NODE`、`AnimationData.anim_to_play=Boss01_Anim`（读回确认 `override_animation_data` 生效）。

材质是**样张级**：合成为“单贴图 + 常数粗糙度”，不是原版 BLK-002 材质参数的完整复刻；41 个材质槽在 UE 里全部复用同一张 `T_Boss01_Body`。这解释了画面里的大黑块（源贴图中存在黑色区域，但尚未逐槽解析混合/遮罩/UV、也未证明黑块一定是原版真实材质结果）。

日志实证：`Saved/LXJ696/import.json` 状态 pass；`import-commandlet.log` 含 `LXJ696_IMPORT: PASS skel=Boss01_Skeleton bones=66 anim=Boss01_Anim material=M_Boss01 level=/Game/Maps/L_OriginalClientBoss01`。

## 4. 朝向修正（样张读回发现）

首次截图显示角色横躺：glTF 中骨的 rest/animation 高度轴是 Z（rest Z span 9.742 m，anim frame0 Z span 11.621 m，Y span 2.803 m），Interchange 按 Y-up 导入后高度轴落到 UE 世界 Y。根节点 `Bip01` 的 −90° Z 旋转不是原因；没有改源/改 glTF 坐标系来掩盖。

按工程已有实测约定（`Tools/build_character.py` 中的 `STAND_UP = Rotator(pitch=0, yaw=180, roll=90)`），在 `Tools/lxj696_import.py` 与样张关卡 actor 上使用同一旋转，并据地面重新对齐（保存后 `actor_location=(0,0,817.1829)`，bounds origin `(124.626,120.349,728.166)`，extent `(609.900,598.289,728.166)`）。

第二次 `CaptureViewport`（角 `-1300,0,500`、FOV 90）确认角色已直立显示（截图仍能看到编辑器灯光/相机 billboard 图标；它们不是场景几何，属于视口显示层，未参与资产验收）。这是**视觉与轴向的样张修正**，不宣称已复现原客户端相机/朝向/比例语义。

## 5. 读回验收

工具：`Tools/lxj696_verify.py`（headless commandlet，只读，不改资产）。

它检查：资产注册表计数（SkeletalMesh=1、AnimSequence=1、Skeleton=1、PhysicsAsset=1、Texture2D=1、Material=1、MaterialInstanceConstant=41）；网格/骨架/动画/贴图/材质类型；66 根骨；41 槽全部绑定 `M_Boss01`；材质图有 2 个表达式、Base Colour 连到持有 `T_Boss01_Body` 的 `TextureSample`、Roughness 连到 Constant；动画长度 2.000 s；专用地图含 `OriginBoss01` 且组件是单节点动画、`AnimToPlay` 指向 `Boss01_Anim`；无 override materials。

实际执行（headless，同导入命令换脚本）：

```bash
"/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" \
  'C:/Users/tk/Desktop/lingxujie/LingXuJie.uproject' \
  -run=pythonscript -script='C:/Users/tk/Desktop/lingxujie/Tools/lxj696_verify.py' \
  -unattended -nop4 -nosplash -nullrhi -NoSound -stdout -FullStdOutLogOutput \
  > Saved/LXJ696/verify-commandlet.log 2>&1
# 期望退出码 0，关键日志：
# LXJ696_VERIFY: PASS bones=66 slots=41 anims=1 textures=1 materials=1 actor=OriginBoss01
```

已跑结果：退出码 0；`Saved/LXJ696/verify.json` 为最新朝向修正后的读回（`actor_location=(0,0,817.1829)`，`camera_location=(-1300,0,500)`）。注意：headless `-nullrhi` 下 `MaterialEditingLibrary.get_used_textures()` 返回空，所以改为读已保存材质图的输入节点（不是放宽验收；节点/贴图路径仍强制校验）。

## 6. 验收命令汇总

| 命令 | 期望 |
| --- | --- |
| `py Tools/lxj696_convert.py` | `LXJ696_CONVERT: PASS bones=66 mesh_blocks=16 primitives=41 verts=4205 tris=1710 materials=41 animation=boss01_stand channels=52 targets=45 duration=2.000s deterministic=True png=512x512` |
| 上面 headless import 命令 | `LXJ696_IMPORT: PASS skel=Boss01_Skeleton bones=66 anim=Boss01_Anim material=M_Boss01 level=/Game/Maps/L_OriginalClientBoss01` |
| 上面 headless verify 命令 | `LXJ696_VERIFY: PASS bones=66 slots=41 anims=1 textures=1 materials=1 actor=OriginBoss01`，`Saved/LXJ696/verify.json` 的 `status=pass` |
| `bash Tools/log_scan.sh` | `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`（本次收尾实测） |
| `py Tools/preflight.py` | `PREFLIGHT: ready`（本次收尾实测） |
| `bash Tools/audit_tooling.sh` | `RESULT: clean`（本次收尾实测） |

## 7. 资产与证据落点

- 工具：`Tools/lxj696_convert.py`、`Tools/lxj696_import.py`、`Tools/lxj696_verify.py`
- 文本中间件（入库）：`Assets/Moxiang/ue_import/LXJ696/boss01_stand.gltf`、`Assets/Moxiang/ue_import/LXJ696/boss01_stand.bin`（二进制按 `.gitignore` 不入库，可重建）、`Saved/LXJ696/*.json`（Saved 不入库，但证据在本机）
- UE 资产（不入库、可重建）：`Content/OriginalClient/Boss01/...`、`Content/Maps/L_OriginalClientBoss01.umap`
- 截图：`Saved/LXJ696/boss01_sample.png`、`Saved/LXJ696/boss01_capture_raw.json`
- 录入日志：`Saved/LXJ696/import-commandlet.log`、`Saved/LXJ696/verify-commandlet.log`

收尾时编辑器已切回 `/Game/Maps/L_Character` 并把视口恢复到兰州广场默认位 `8950,-6200,3900 yaw 0 pitch -2`（`Tools/Status.ps1`：`default view: yes`）。

## 8. 盲区与后续（如实披露）

1. **未与原客户端同屏/同动作对照**（按约束不运行原客户端；如需行为对照先单独向 owner 申请）。因此不能声称镜头、比例、动作节奏、脚步/攻击手感一致。
2. **仅 1 个动作的第一条样张**（`boss01_stand`）；20 个声明动作的其余动作、`m_donew` 特效、其他角色都未导入；同一动作也未在 PIE 中做逐帧播放验证，单节点绑定读回通过只证明资产接线正确。
3. **材质/贴图仍是单贴图样张**：41 槽全部复用 `M_Boss01`，没有还原 BLK-002 的混合模式/多贴图/顶点色/透明度与材质顺序；黑块根因未定为“原版正常”或“样张材质不完整”。后续必须先补材质消费语义（A/C 类证据），再谈画面保真。
4. **朝向是已验证的工程约定修正**（roll 90/yaw 180/lift 817.18），不是从客户端坐标系推导出的通用导入规则；其他角色可能不同，需逐角色读回。
5. **版权**：本样张只存在于隔离原型区 `OriginalClient`/本地专用地图，含原版模型/贴图/动作；不得进入发行包或对外验收。按 AGENTS/D32/D33 如实披露，不承诺法律零风险。
6. `L_OriginalClientBoss01` 是样张关卡；未改 `L_NewClient_*` 方块占位或 C++ 运行时；占位只允许自动化测试夹具，不再作为目标交付画面。

## 9. 任务边界

- 没有联网、运行官方服、运行原客户端、绕反作弊；没有改固定源数据、研究区、既有 C++ 玩法、方块关卡或既有资产。
- 没有批量保存（本次新增 45 个原版导入资产 + 1 贴图 + 1 材质 + 1 关卡，均在受控 commandlet 中；未触发 GUI 缩略图崩溃路径）。
- 下一步不应把这张样张称为“复刻完成”；按 `Docs/NEXT-SESSION.md` 最新节与 `Docs/workflow/current.json` 的 `next_candidates` 继续。
