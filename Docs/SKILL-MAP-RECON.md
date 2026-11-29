# SKILL：墨香地图复刻（兰州 17 号图）

> **什么时候用这份**：任何"改地图/改建筑/改摆件/改地面"的任务。
> 这份是**可执行流程**，不是背景资料；背景见 `Docs/PLAN.md`、`Docs/NEXT-SESSION.md`。

---

## 0. 三条铁律（违反过，代价很大）

1. **一次只改一样**，改完重建 → 审计 → 截图 → 人确认，再动下一处。
2. **不要用推断批量改配置**。凡是"看起来像"的结论，先做对照图让人判定。
3. **改之前先查 git**：`git log --grep=<关键词>` + `git show`，按记录复现，不要重新试错。

---

## 1. 分类：按"数据来源"分四类，各走各的管线

| 类 | 数据 | 管线 | 关键约定 |
| --- | --- | --- | --- |
| **A 建筑** | `17.stm`（1563 个对象） | `Tools/build_map_obj.py` → 按贴图合桶 → UE 导入 | 世界坐标；UV 翻转按"受控白名单" |
| **B 摆件** | `GX_OBJECT` 的 125 条 `.mod` | `Tools/export_mod_gltf.py` + `Tools/place_objects.py` | 表格坐标；`APPLY_HFIELD(0x4)` 决定是否用高度场覆盖 y |
| **C 地面** | `.hfl` / `.vch` / `.am2` | `Tools/bake_ground.py` | 逐格索引 → 图集；顶点色相乘；**原作无格间混合** |
| **D 特效** | `GX_OBJECT` 的 12 条 `.chr` | 待做 | 只有坐标（10 火 + 2 烟） |

---

## 2. 标准动作（复制即用）

**① 改建筑桶**

```powershell
python Tools/build_map_obj.py --map 17        # 重建全部桶（约 3 分钟）
```

然后在编辑器里（MCP `run_python`）：

```python
import sys
sys.path.insert(0, r"C:/Users/tk/Desktop/lingxujie/Tools")
src = open(r"C:/Users/tk/Desktop/lingxujie/Tools/reimport_bucket.py", encoding="utf-8").read()
ns = {"__name__": "reimport_bucket_tool"}
exec(compile(src, "reimport_bucket.py", "exec"), ns)
ns["run_inside_editor"]("jp_light00")     # 桶名即可
```

**② 改摆件**（先清空再重放，否则会翻倍成 242 个）

```python
# 编辑器内
import sys, importlib, unreal
sys.path.insert(0, r"C:/Users/tk/Desktop/lingxujie/Tools")
import place_objects as po; importlib.reload(po)
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in list(sub.get_all_level_actors()):
    if a.get_actor_label().startswith("MX_OBJ_"):
        sub.destroy_actor(a)
po.imports_left = 400
po.place_all()
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
```

期望：`objects: 121 of 137 placed`、544 个槽、坏槽 0。
摆件贴图/材质与建筑共用 `/Game/Moxiang/Props`，**不要整目录删**（94 个建筑槽指向它）。

改了 `combine_leaf_cards.py` 的输出后，贴图资产靠 mtime 签名自动重导（`Saved/object_import.json`
的 `texture:` 键）；若仍看到旧图，删掉对应贴图资产再跑一次。

**③ 改完必跑审计**

```powershell
python Tools/audit_data.py
```

期望输出（四项都正常）：

```
textures        : 85 total, 18 atlas-like, 67 tiling-like
NO_V_FLIP       : ['jp_light00', 'n_grass_002']
V-flip exemption: all keep the data V
ground bake     : index/atlas/macro/shade all present
props in data   : 125 .mod, 12 .chr (effects)
```

**④ 截图 + 还原视口**（每次都要，否则人会看到奇怪视角）

```powershell
powershell -ExecutionPolicy Bypass -File Tools\RebuildInEditor.ps1 `
    -Script Tools\reset_view.py -TimeoutSeconds 60 -WaitPattern 'VIEW: camera now'
# 期望：VIEW: camera now at 8950, -6200, 3900 yaw 0 pitch -2
```

---

## 3. UV 翻转：受控白名单（唯一允许的"例外"）

```python
# Tools/build_map_obj.py
NO_V_FLIP_REASONS = {
    "jp_light00":  "灯笼窗在翻 V 下变灰；A/B 渲染，commit fd5f964",
    "n_grass_002": "草簇在翻 V 下采到树皮；图集裁图验证，NEXT-SESSION 232",
}
```

- 默认**翻 V**（绝大多数贴图正确）；
- 新增条目必须：**人确认 + 写明理由 + 附证据**；
- **一次只加一张**，加完重导并截图。

**判断某张该不该豁免**（唯一可靠办法）：

```powershell
python Tools/check_atlas_v.py     # 产出 Saved/Screenshots/atlas_v_check.png
```

左列 = 默认翻 V 的样子，右列 = 豁免后的样子；**看哪列是"该有的东西"**（灯窗暖色 / 匾额字正 / 绿叶草）。

---

## 4. 定位"某处怪东西是谁"

不用让人找坐标，**直接读他的视口相机**，再按 ±500~700 cm 在源对象表里筛：

```python
loc, rot = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_level_viewport_camera_info()
```

然后在 `moxiang-study/stm_exact/17_*.obj` 里找该范围内的对象（名字就是 `# 17.stm object NNN <name>`）。

---

## 5. 已知结论（别再重新论证）

<!-- CLASS-REGISTER:BEGIN -->
| 类 | 结论（自动汇总） | 来源 |
| --- | --- | --- |
| 图集类贴图（n_grass_002） | 判据见 241 节的对照表（左列=默认翻 V，右列=豁免翻 V，看哪列是"该有的东西"）。 | NEXT-SESSION.md 第 232 节 |
<!-- CLASS-REGISTER:END -->

> **这个表是自动生成的**：在 `Docs/NEXT-SESSION.md`（或 `Docs/sessions/*.md`）里，
> 给某一类对象的小节标题加上 `[CLASS:类名]`，然后跑
> `python Tools/harvest_skill.py` —— 该类的结论就会被收进上面这张表。
> 只写**经过多轮验证、人确认过**的类；未验证的别加标记。

| 结论 | 依据 |
| --- | --- |
| 摆件 x/y = `map_objects.csv` 坐标（模型原点，不做水平居中）；**z = 射线吸附到地形网格**，不是高度场采样 | 121/121 原点差 0.00 cm；草 gap 0.0 cm（第 259/263 节） |
| `APPLY_HFIELD` 位决定是否用高度场覆盖 y | `CoGXObject::SetPosition` 源码 |
| `baboo_04` 不乘 NODE_TM 缩放（否则 30 cm 竹竿变 97 cm 柱） | 第 147/259 节 A/B |
| 地面是"高度场 + 逐格索引图集 + 顶点色"，**无格间混合** | `.am2` 为 0；`bake_ground.py` |
| 材质层 WPO **不能**做局部贴合（会拉伸同桶其它构件） | NEXT-SESSION 228 |
| 悬空/接缝在**原作里同样存在** | 人核对原作确认 |
| Nanite 网格上 WPO 可能完全不生效 | Gotchas #135 |

---

## 6. 交付前自检清单

- [ ] `python Tools/audit_data.py` 四项正常
- [ ] 96 个建筑桶 + 121 个摆件：**WorldGrid / 空材质槽 = 0**（纯色兜底桶单独列出来问人）
- [ ] 素材里 `masked: true` 的桶，材质必须是 MASKED（否则图集背景会渲染成白/黑方块）
- [ ] 视口已还原默认机位
- [ ] 关卡已保存（`LevelEditorSubsystem.save_current_level()`）
- [ ] `Docs/NEXT-SESSION.md` 新增一节：做了什么 / 怎么验证 / 下一步
- [ ] `git commit`，提交信息写清"改了什么 + 怎么验的"

---

## 7. 类目自动沉淀（不用手写这张表）

**当一类对象经过多轮改进、人确认合格后**，这样把它记进本技能文档：

```powershell
# 1. 在 NEXT-SESSION 里给那一节加标记（标题里带 [CLASS:类名]）
## 245. [CLASS:门窗类] 门窗的 UV 与合桶规则（2026-12-01）
...
结论：门窗一律默认翻 V，只有匾额类例外（已进白名单）。
...
# 2. 自动收进上表
python Tools/harvest_skill.py
# 3. 校验是否最新（可放进收尾清单）
python Tools/harvest_skill.py --check   # 期望: class register is up to date
```

规则：

- **只标记已验证、人确认过的类**；未验证的别加 `[CLASS:...]`；
- 每个类那段**必须有一行以「结论」「判据」或「规则」开头**——自动汇总只抓这种行；
- `harvest_skill.py --check` 已适合放进每块收尾（审计之后跑一次）。

---

## 8. 设相机：只用关键字，不许用位置参数

```python
# 对
unreal.Rotator(pitch=-2.0, yaw=0.0, roll=0.0)
# 错（会朝天空）：unreal.Rotator(-2.0, 0.0, 0.0) 实际是 roll=-2, pitch=0, yaw=0
```

临时机位截完图，**必须**跑 `Tools/reset_view.py` 还原（见 AGENTS.md 3b）。
`reset_view.py` 用的是关键字，所以它是安全的样板。

---

## 9. 崩溃后的恢复顺序（2026-11-29 事故总结，务必按此顺序）

```
第 1 步：看 actor 的 mesh / material 是否为空
         for a in MX_LZ_* / MX_OBJ_*: 检查 StaticMesh 与 get_num_materials()
         · 网格为空 → build_map_obj.py 重导 + 赋回 actor
         · 材质槽是 WorldGridMaterial → 见第 2 步
第 2 步：摆件材质
         用 place_objects._material_table()（.mod → 贴图）
         → _ensure_texture_material(贴图) 生成材质
         → 然后【重跑 place_all()】让管线统一赋材质（比手工补槽位稳）
第 3 步：植被镂空不对
         先确认贴图资产里真的有点 alpha：源 TIF 的第 4 通道 → Saved/converted_textures/<stem>.png 是 RGBA
         → 删掉贴图资产 + 删掉材质 → _ensure_texture_asset + _ensure_texture_material 重建（MASKED，阈值 200/255）
         → 不要用亮度当遮罩（会过度抠图）；也不要沿用旧的 RGB 导入资产（alpha 丢了，叶卡变实心矩形）
第 4 步：只有在以上都排除后才考虑清 DerivedDataCache
```

## 10. 不要在编辑器里用 Python 打开重型资产编辑器

```python
# ❌ 会让编辑器崩溃（本次事故根源）
unreal.AssetEditorSubsystem().open_editor_for_assets([niagara_system])
unreal.AssetEditorSubsystem().open_editor_for_assets([blueprint])
```

需要打开 Niagara / 蓝图 / 材质实例编辑器时：**用 UI 双击，或让人来点**。
脚本只做资产读写（load/save/import/赋材质），不打开编辑器界面。
