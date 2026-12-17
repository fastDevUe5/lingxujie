# 任务卡：LXJ-505（character · 103 场景细化 II：地面 tile 材质）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`7bd6a3f`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行，完整证据写 `Docs/NEXT-SESSION.md` 新节。

## 唯一目标

把 `L_CharMake` 的 103 平地形从单色材质换成固定客户端 `103.hfl` 瓦片地面：读 `103.hfl`（256×256 格、200 cm、4 贴图 `Tile_58_00`/`Tile_103_floor01/02/03`、direction 全 0）与 `103.vch` + 4 个 64×64 DXT1 tile DDS，烘 `ground_103_{index,atlas,macro,shade}.png` → 导入 4 个纹理资产 + 建 `M_LZ_103_GroundTile`（世界位置 UV 配方复用 `replica_map_materials.make_ground_material`）→ 挂到 `MX_LZ_103_TERRAIN`。验收：`GROUND_BAKE: PASS`、`GROUND_BUILD: PASS`、`charmake_scene_check.py` → `CHARMAKE_SCENE: PASS failures=0`（含地面材质检查）、PIE `CHARMAKE_PANEL: PASS failures=0`、创建视角地面显示 tile。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 545 节。
- `Tools/build_creation_scene.py` 的 `build_terrain()`（当前 `M_LZ_103_Ground` 单色）。
- `Tools/replica_map_convert.py` 的 `parse_hfl`；`Tools/replica_map_materials.py` 的 `GROUND_TEXTURE_OPTIONS`/`ensure_ground_texture`/`make_ground_material`（世界位置 UV 配方，`uv=(WorldPos.x, -WorldPos.y)/51200`、256 格、8×8 atlas、最高位 direction、macro 淡入、vch shade）。
- `Tools/dds_to_png.py`（DXT1 解码 + PNG 写入）；`Saved/scratch/lxj505_hfl_probe.py`（103.hfl 4 贴图/256 格/direction 全 0/103.vch 1,115,136 字节）。

## 允许修改

- 新增 `Tools/prepare_103_ground.py`（纯 Python；`--verify`）：读 `moxiang-study/extracted/Map/{103.hfl,103.vch,tile_58_00.dds,tile_103_floor01.dds,tile_103_floor02.dds,tile_103_floor03.dds}`（哈希冻结）→ `Assets/Moxiang/tiles103/ground_103_{index,atlas,macro,shade}.png`（不入库）+ `Saved/CharMakeGround/ledger.json`。
- 新增 `Tools/build_charmake_ground.py`（编辑器内运行）：导入 4 个 `/Game/Moxiang/T_LZ_103_Ground{Index,Atlas,Macro,Shade}`（复用 `replica_map_materials.ensure_ground_texture`，模组常量重指到 `/Game/Moxiang`）→ 建 `/Game/Moxiang/M_LZ_103_GroundTile`（复用 `make_ground_material`，确认不会被误重建其他材料；设 `used_with_nanite=True`）→ 把 `MX_LZ_103_TERRAIN` 的槽 0 设为该材质并保存；写 `Saved/CharMakeGround/build.json`。
- `Tools/build_creation_scene.py`：仅改 `build_terrain()`：若 `M_LZ_103_GroundTile` 存在则用它，否则退回 `M_LZ_103_Ground`（不改其他函数）。
- `Tools/charmake_scene_check.py`：新增地形材质检查（材质名 `M_LZ_103_GroundTile`、4 个纹理引用 = `T_LZ_103_Ground*`、纹理选项 sRGB/压缩/mip 与 `GROUND_TEXTURE_OPTIONS` 一致）。
- 文档：本卡、`Docs/CREATION-PLAN.md`、`Docs/CREATION-SCENE-RESEARCH.md`、`Docs/SCENE-ARCHITECTURE.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Saved/scratch/`、`Saved/Screenshots/LXJ505_*.png`。
- `Content/` 下新建的 `T_LZ_103_Ground*` 纹理与 `M_LZ_103_GroundTile`（不入库）；不删/不改 `M_LZ_103_Ground` 与其他资产。

## 禁止

- 不改 `Source/**`、UMG、面板、创建逻辑、角色/预览站位与相机；不改地图 17 的 `/Game/Replica/...` 资产与 `Saved/ReplicaMap*`；不改研究区；不跑 `RunGame.ps1`；不改窗口尺寸/位置；不按前缀清理资产。
- 不做登录条 UI（另卡）、不改道具动画/静态网格、不改 A/B 聚落与 36 道具位置。
- 不把未核实的 ground 方向/坐标写死：沿用 `make_ground_material` 的世界位置 UV 配方与 103.hfl 的 256 格/51200 范围。

## 执行步骤

1. 写 `Tools/prepare_103_ground.py`：`parse_hfl(103.hfl)` 校验 `tile_num_x/z=256`、`tile_size=200`、`width/height=51200`、`texture_count=4`、prefix 0..3 名称 `Tile_58_00/Tile_103_floor01/02/03`；映射到 `tile_58_00.dds`、`tile_103_floor01.dds`、`tile_103_floor02.dds`、`tile_103_floor03.dds`；`dds_to_png.decode` 每个 64×64；按槽位 `slot_of`（used slots 排序 0..3 → atlas 槽 0..3）烘：index 256×256 (R=slot,G=direction,B=0,A=255)、atlas 512×512（8×8×64，V 不翻，与地图 17 一致）、macro 256×256（每格平均色）、shade 513×513（`103.vch` 按 obj_x=16,obj_z=16,faces_per_obj=32 展开，与 `replica_map_materials.build_shade` 同公式）；写 PNG + ledger（输入/输出 sha256、slots/cells/directions）。
2. `py Tools/prepare_103_ground.py`（期望 `GROUND_BAKE: PASS ...`）；`--verify` 重算一致。
3. 写 `Tools/build_charmake_ground.py`：patch `replica_map_materials` 的 `MATERIAL_ROOT="/Game/Moxiang"`、`GROUND_TEX_DIR="/Game/Moxiang"`、`MASTER_GROUND="/Game/Moxiang/M_LZ_103_GroundTile"`，构造 plan（textures=`/Game/Moxiang/T_LZ_103_Ground*`、files=`Assets/Moxiang/tiles103/ground_103_*.png`、options=`GROUND_TEXTURE_OPTIONS`、cell_width 256、extent 51200、atlas columns 8）→ `ensure_ground_texture` ×4 + `make_ground_material` → 设 `used_with_nanite=True` 保存 → 找 `MX_LZ_103_TERRAIN` 组件 `set_material(0, M_LZ_103_GroundTile)` → 保存关卡；读回打印 `GROUND_BUILD: PASS/FAIL`（4 纹理 + 材质引用 + 地形材质）。
4. 在编辑器（当前 L_CharMake）运行 `bash Tools/uepy.sh Tools/build_charmake_ground.py`（5 个新资产 ≤12，GUI 可直接建）；期望 `GROUND_BUILD: PASS`。
5. 跑 `bash Tools/uepy.sh Tools/build_creation_scene.py`（placement-only，确认 `build_terrain()` 用 GroundTile 且 PASS 62 actor）；`bash Tools/uepy.sh Tools/charmake_scene_check.py` → `CHARMAKE_SCENE: PASS failures=0`。
6. 浮窗 PIE：截图 `Saved/Screenshots/LXJ505_charmake_ground.png`（创建视角地面）；`charmake_panel_check.py` → `CHARMAKE_PANEL: PASS failures=0`；停 PIE。外景截图 `LXJ505_exterior.png`（CaptureViewport 同 LXJ-504 机位，看 B 区 courtyard floor tile）。
7. 文档 + 门禁（`log_scan`/`preflight`/`audit_tooling`/`audit_data`）+ 提交 + `handoff.py`。

## 验收命令与期望

```bash
py Tools/prepare_103_ground.py
# 期望：tiles 4 (Tile_58_00 64135 cells, Tile_103_floor01 1369, floor02 16, floor03 16), directions {0: 65536};
#       wrote ground_103_{index,atlas,macro,shade}.png；GROUND_BAKE: PASS
py Tools/prepare_103_ground.py --verify
# 期望：GROUND_BAKE: PASS（哈希一致）
bash Tools/uepy.sh Tools/build_charmake_ground.py
# 期望：GROUND_BUILD: PASS（4 textures + M_LZ_103_GroundTile + terrain material）
bash Tools/uepy.sh Tools/charmake_scene_check.py
# 期望：CHARMAKE_SCENE: PASS failures=0（含 ground material 检查）
bash Tools/uepy.sh Saved/scratch/charmake_panel_check.py   # 浮窗 PIE 中
# 期望：CHARMAKE_PANEL: PASS failures=0
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/audit_tooling.sh
# 期望：RESULT: clean
py Tools/audit_data.py
# 期望：skill doc : matches FIXED_PAYLOAD_17
```

## 覆盖范围与盲区

- 覆盖：103.hfl 瓦片表与 103.vch 的解码/烘焙（确定性哈希）；4 纹理资产官方导入选项；`M_LZ_103_GroundTile` 材质图（世界位置 UV）；地形 actor 材质切换；scene check 读回；PIE 创建视角 + 外景截图；日志/工作流/数据门禁。
- 盲区（不得声称）：只验证结构 + 画面观感（一个创建机位 + 一个外景机位）；未逐格对比客户端地面像素；direction 全 0 所以 4 方向旋转分支未在本图触发；外层远景 macro 淡入阈值沿用地图 17（25–125m）；`54_nanju_water00`/建筑不属本卡；登录条与道具动画未做。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删测试或非官方绕路掩盖；材质图建失败保留日志和已有资产，不删已有资产。

## 交接

- 结果写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）、`py Tools/audit_data.py`（确认 `matches FIXED_PAYLOAD_17`）。

## 结果（≤5 行）

- 提交：见 NEXT-SESSION 第 546 节；验收：PASS（`GROUND_BAKE: PASS tiles=4 cells=65536 extent=51200`、`GROUND_BUILD: PASS`、`CHARMAKE_SCENE: PASS failures=0`、PIE `CHARMAKE_PANEL: PASS failures=0`；截图 `Saved/Screenshots/LXJ505_charmake_ground.png`、`LXJ505_exterior*.png`）。
- 偏差与风险：dz/贴图选择按 `103.hfl`（slot0 64135 / slot1 1369 / slot2 16 / slot3 16，direction 全 0）；`replica_map_materials` 常量仅在本工具进程内重指 `/Game/Moxiang`，不碰地图 17 资产；连续 `load_level` 同关卡后 `CaptureViewport` 导致编辑器主线程死锁（HungAppWindow），已恢复并记 L081，`charmake_scene_check.py` 改为当前已是目标关卡不重载；GUI 重建后 B 外景门楼处于项目日光背光面偏暗（创建视角正常）。
- 完整证据：`Docs/NEXT-SESSION.md` 第 546 节 / `Docs/CREATION-SCENE-RESEARCH.md` 第 7 节 / `Saved/CharMakeGround/ledger.json`
