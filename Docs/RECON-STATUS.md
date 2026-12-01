# 兰州（17 号图）复刻完成度核对

> 最后更新：2026-11-29
> 判据：全部来自客户端数据文件与本工程资产，可复核。命令写在每节末尾。

## 一、数据 → 场景 对照

| 类别 | 数据来源 | 数据量 | 场景 | 状态 |
| --- | --- | --- | --- | --- |
| 建筑 | `17.stm` 的静态对象 | 1563 个对象 | 96 个桶 actor（`MX_LZ_*`），按贴图合桶 | ✅ 96/96 桶有网格与材质 |
| 摆件 | `maps/17.txt` 的 `GX_OBJECT` | 125 条 `.mod` | 121 个 `MX_OBJ_*` | ✅ 121/121 位置与表格一致 |
| 运行时散布 | 同上 | 4 条 `Map_17_*.MOD`，坐标全为 0 | 未放置 | ⚠️ 客户端按运行时规则散布，数据里没有坐标 |
| 特效位置 | 同上 | 12 条 `.chr`（10 火 + 2 烟） | 30 张火焰卡 + 11 张灯火卡 + 2 张烟卡 | ✅ 位置取自数据 |
| 数据灯光 | `GX_LIGHT` | 17 条 | 17 个 `MX_LIGHT_*` | ✅ 17/17 |
| 地面 | `.hfl` / `.vch` / `.am2` | 65,536 格 | `M_Moxiang_Ground` 烘焙（index/atlas/macro/shade） | ✅ 100% 覆盖，无格间混合（原作即如此） |
| 天空 / 太阳 / 雾 | 非数据 | — | 10 个基础设施 actor | ✅ 手工配置 |

## 二、贴图与 UV

| 项目 | 结果 |
| --- | --- |
| 贴图分类 | 85 张（图集类 18 / 平铺类 67），按 UV 覆盖率判定 |
| V 翻转豁免（受控白名单） | `jp_light00`、`n_grass_002`，均有 A/B 或裁图证据 |
| 豁免生效校验 | 源对象 UV 逐值命中桶内 vt（288/288），翻 V 命中 0 |
| 摆件材质 | 按 `_slot_lookup`（exporter sidecar 的 diffuse/opacity）逐槽绑定，**不按索引、不统一化** |

## 三、自检命令与期望输出

```powershell
python Tools\audit_data.py
# 期望：V-flip exemption: all keep the data V
#       ground bake: ... 100%
#       skill doc: matches NO_V_FLIP
```

编辑器内（MCP `run_python`）：

```python
# 期望：bad mesh 0, bad slots <= 1（MX_CHARACTER 的占位 Cube）
actors 288 | LZ 96 | OBJ 121 | LIGHT 17
FLAME 30 | LAMPFLAME 1 | SMOKE 2   # 10 个与火盆重叠的灯笼火卡已删（第 272 节）
```

## 四、已知偏差（有意为之，不是缺陷）

1. **叶卡 alpha 来自合成贴图** `<diffuse>__<opacity>.png`：异常时按“重新烘焙 → 导入 → 重建材质 → 重绑槽位”修复；单张 diffuse 不含这层 alpha，不能替代（NEXT-SESSION 257）。
2. **`jp_light00` / `n_grass_002` 的 V 例外**：见 `NO_V_FLIP_REASONS`。
3. **面片与 Niagara 是两种可见路径**：Niagara 在编辑器视口不显示不代表 PIE 不可用；当前管线同时记录面片与 Niagara，验收须说明编辑器还是 PIE（NEXT-SESSION 257、DATA-MAP 第 2 节）。
4. **`Map_17_*` 4 类散布植被未放置**：数据里坐标是 0，规则不在本图数据中。

## 五、重跑顺序（幂等）

```
1. python Tools\build_map_obj.py --map 17          # 98 个桶 OBJ
2. 编辑器内导入 98 桶 → 赋 M_Obj_<stem> → 挂 MX_LZ_* actor
3. 编辑器内 place_all()                            # 121 摆件（逐槽材质由管线负责）
4. basic_tree_0x 网格资产的默认材质槽设为树皮材质
5. reset_view.py                                   # 视口回默认机位
6. python Tools\audit_data.py + 场景自检
```
