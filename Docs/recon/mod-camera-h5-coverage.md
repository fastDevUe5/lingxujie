# .mod camera / camera_target 与 H5 长尾复核（LXJ-674，只读）

- 日期：2026-12-29
- 任务卡：`Docs/tasks/LXJ-674-mod-camera-and-h5.md`
- 范围：固定客户端 `C:\Users\tk\Desktop\moxiang-study\client` 的 17,752 条 PAK 索引中的 5,107 个 `.mod`；只读，不提取、不写盘解包、不运行游戏/编辑器、不进入 `.anm`。
- 设计：全量索引/对象存在性扫描 + 预注册冻结样本验证（H1–H3、H7、H8）+ 全量 H5 体量扫描（逐文件内存解析，只写汇总元数据）。

## 结论（先看）

1. **camera / camera_target 都存在**：全量 5,107 个 `.mod` 中，含 camera 的文件行 **8** 行 / **8** 个实例，camera_target 同样 **8** 行 / **8** 个实例。按预注册规则各冻结 3 个文件（两类恰好是同一组 3 个文件，均 version=2）：`Map.pak#1935:login_bgall.mod`、`Character.pak#6667:w_face08.mod`、`NPC.pak#295:n002.mod`。H1（头/材质块）、H2（对象帧到 EOF）、H3（每个 mesh 的尺寸公式）、H7（camera/camera_target 4B 尾块）在这 3 个文件上全部 **verified**；帧问题 0。
2. **H5 样本覆盖达到目标**：LXJ-673 的 29 个 physique mesh → 本次预注册新增 14 个文件 / 32 个 physique mesh；H5 累计 61 个（31 个文件，目标 ≥60、任务下限 ≥50）；联合 42 个样本文件共 **63 个 physique mesh**。这 63 个 mesh 上 H5 全部通过（`H8=verified`）。
3. **全量 H5 发现长尾例外**：对全部 5,107 个 `.mod` 做 H5 扫描（1,876 个文件含 physique、3,281 个 physique mesh、1,137,164 条非空 vertex strip、1,052,323 条骨记录），解析错误 0、绑定索引问题 0、权重范围问题 0、绑定引用失败 0；但 **`Character.pak#1074:costume_wing_15.mod` 有 2 条顶点 strips 的权重和为 0.0（bone_count=2，weights=[0.0, 0.0]）**，超出 ±0.001 容差。因此：
   - 样本级 H5（63 个 mesh）**verified**；
   - 全量“H5 权重和规则无长尾例外”只能判 **`hypothesis_only`**，不能写 verified；已登记 `Docs/blockers.md` 的 **BLK-002**（未改阈值、未改研究区）。
4. 全程只读：`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；研究区 `git status --short` 为空；未改 `Source/`、`Content/`、`Config/`、`Tools/`、`Assets/`；BLK-001 未修、仍 open。

## 方法与只读保证

| 脚本 | 作用 | 输出（元数据） |
| --- | --- | --- |
| `Saved/scratch/lxj674_scan_select.py` | 全量验证 PAK 记录头（偏移/大小/SHA-256）并独立走 `.mod` 对象结构；统计 camera/camera_target；按卡内预注册规则选样 | `Saved/scratch/lxj674_samples.json` |
| `Saved/scratch/lxj674_verify.py` | importlib 复用本工程冻结独立解析器 `Saved/scratch/lxj673_verify.py` 的 `parse_mod_full`（不 import 研究区解析器），验证联合 42 个样本的 H1–H7、H8 | `Saved/scratch/lxj674_verify_result.json` |
| `Saved/scratch/lxj674_h5_full.py` | 同一独立解析器 + 只读 payload reader，对全部 5,107 个 `.mod` 做 H5 扫描；只写汇总/失败元数据 | `Saved/scratch/lxj674_h5_full_result.json` |
| `Saved/scratch/lxj674_weight_diag.py` | 只读定位 `costume_wing_15.mod` 中权重和例外的具体顶点与权重 | `Saved/scratch/lxj674_weight_diag.json` |

选样规则（验证前冻结，见任务卡）：

- camera / camera_target 各自对含该类对象的文件按 `(payload_size, identity)` 排序，取分位 0% / 50% / 100% 的不同 identity，最多 3 个；两类各自独立选择，允许重叠。
- H5：从 LXJ-673 未使用的 `physique>0` 文件中，version=1、2 各自按 `(size, identity)` 取 0/25/50/75/100% 分位（每版最多 5 个），全体未用文件再取 5 个 size 分位；仍不足累计 ≥60 时按 identity 补足；验收下限 ≥50，预注册目标 ≥60。
- 样本验证用旧 25 个文件 + 本次新增去重合并；全量 H5 扫描为额外复核，结果如实计入结论。

## camera / camera_target 冻结样本

| 身份 | version | payload 字节 | 对象构成 | H1 | H2 | H3 | H7 | 说明 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `Map.pak#1935:login_bgall.mod` | 2 | 4,724 | 4 对象：camera 1、camera_target 1、mesh 2、bone 0、light 0 | verified | verified | verified | verified | 2 个 mesh 帧尺寸精确 |
| `Character.pak#6667:w_face08.mod` | 2 | 7,864 | 3 对象：camera 1、camera_target 1、mesh 1、bone 0、light 0 | verified | verified | verified | verified | 1 个 mesh 帧尺寸精确 |
| `NPC.pak#295:n002.mod` | 2 | 174,357 | 46 对象：camera 1、camera_target 1、mesh 2、bone 42、light 0 | verified | verified | verified | verified | 2 个 physique mesh；H5 verified |

- 每个文件各含 1 个 camera 与 1 个 camera_target；合计 camera 3 个、camera_target 3 个对象；**H7 尾块长度 4 字节，帧边界问题 0**。
- camera / camera_target 三类（`camera`、`camera_target`）的类别汇总：H1–H3 / H5 / H6 / H7 为 verified（其中 H5 仅 `n002.mod` 的 2 个 physique mesh 有 exercise）；**H4 为 `not_exercised`**，因为冻结的 3 个 camera 样本全部是 version=2，没有 v1 骨处理路径。H4 的 v1/v2 结论沿用 LXJ-673/674 其他样本（v1 8 个含 physique 文件、4,531 条骨记录）。
- H6（非 mesh 对象尾长，camera 4B / camera_target 4B）在这些文件上 verified；H7 与 H6 一致、但不把 camera 当作普通非 mesh 停住，而是验证其整个对象帧精确闭合。

## H5 覆盖加厚与验证

### 预注册新增样本（14 个文件，32 个 physique mesh）

`Map.pak#1147:58event_flag00.mod`、`Character.pak#2303:27010.mod`、`monster.pak#3043:l002.mod`、`Character.pak#1445:13180_lod2.mod`、`monster.pak#1860:l097.mod`、`Map.pak#1834:jp03_dht00.mod`、`Character.pak#6080:w27220.mod`、`Titan.pak#123:t_bone_a_lod2.mod`、`Character.pak#6838:w_keltick_body_red.mod`、`Character.pak#1139:costume_wing_06.mod`、`Character.pak#6004:w27090_lod2.mod`、`Character.pak#5054:w13060_lod2.mod`、`Character.pak#1250:258cn01.mod`、`Character.pak#1006:ev_w_santa_yellow.mod`。

- `H5_TARGET: old_physique_meshes=29 new_files=14 new_physique_meshes=32 h5_cumulative_physique_meshes=61 target=60`。
- `UNION: files=42 UNION_PHYSIQUE_MESHES=63`；`CUMULATIVE_PHYSIQUE_MESHES: 63`。
- 独立验证：`H5` 在 63 个 physique mesh 上通过（`CATEGORY h5_coverage ... physique_meshes=63 ... H5=verified`）；`H8: prior=29 new_h5_files=14 new_h5_physique_meshes=32 cumulative_physique_meshes=63 minimum=50 target_met=True verdict=verified`。因此 **H5 冻结样本级 verified**，覆盖目标 ≥50 与预注册 ≥60 均达到。

### 全量 H5 扫描（5,107 个 `.mod`）

| 指标 | 观察值 |
| --- | --- |
| 扫描 `.mod` / 可读 | 5,107 / 5,107 |
| 解析错误 | 0 |
| 含 physique 的文件 | 1,876 |
| physique mesh | 3,281 |
| physique vertex strip / 非空 strip | 1,137,164 / 1,137,164 |
| 空 strip | 0 |
| physique bone 记录 | 1,052,323 |
| 绑定引用 / 绑定引用失败 | 1,052,323 / 0 |
| vertex strip 绑骨索引问题 | 0 |
| 权重范围问题（`[0,1]`，非有限值计问题） | 0 |
| 权重和超出 1±0.001 的 strip | **2** |
| failures 文件数 | **1** |
| 与研究区 4AD 总量预期逐项匹配 | True（1,876 / 3,281 / 1,137,164 / 1,052,323） |
| 全量 H5 判定 | **`hypothesis_only`** |

#### 唯一的失败文件与 2 条零权重 strips

`Character.pak#1074:costume_wing_15.mod`（version=2，28 个对象，2 个材质）：

- mesh 对象：object ordinal 27，object index 0，name `Costume_Wing_15`；mesh vertex_count=2,965、faces=2,676、mesh_flag=16；physique_vertex=2,965、physique_bones=4,127。
- 第 1 条：`vertex_index=1313`，`bone_count=2`，`first_bone=1942`，`p_bone=[22, 15]`，`weights=[0.0, 0.0]`，`weight_sum=0.0`，`delta_from_1=-1.0`。
- 第 2 条：`vertex_index=2582`，`bone_count=2`，`first_bone=3639`，`p_bone=[22, 15]`，`weights=[0.0, 0.0]`，`weight_sum=0.0`，`delta_from_1=-1.0`。
- 该文件 2,965 条非空 strip 的权重和范围为 `[0.0, 1.00000006]`；除上述 2 条外其余均在 1±0.001 内。全部 4,127 条骨记录的绑定引用仍有效（该文件 `binding_failures=0`）。
- 这 2 条不是 float32 舍入误差，也不是越界索引；`bone_count=2`、两个权重均为精确 `0.0`。它可能表示“未绑定/未使用顶点”，但**本卡没有运行时或加载器证据，不能据此认定合法**；同样不能把全量规则写成 verified。

## 假设—预测—观察—判定

| 假设 / 检查 | 可证伪预测 | 观察 | 判定 |
| --- | --- | --- | --- |
| H1（对象前头部） | 每个 camera/camera_target 样本文件 28B 头 + `material_num × (marker=0x00F00000, size=1444)` 后即首对象；首个对象 marker 为已知类型 | 3/3 冻结 camera 文件通过（含 n002 的 42 个 bone 之前对象） | **verified** |
| H2（对象帧闭合） | 依次读 `object_num` 个对象（marker+size），帧精确到达文件 EOF，无尾随/越界 | 3/3 camera 文件通过；每个对象帧到声明 size；全量 5,107 也可读到 EOF | **verified** |
| H3（mesh 尺寸公式） | 对 camera 文件内的 mesh：header 48B，9×u32 后跟 `12*V + 8*T + 4*E` 顶点数据、28B 面组头 + `6*faces + 8*uv1 + 8*uv2`，随后 physique 12B + `5*physique_vertices + stride*physique_bones`，最后按 `flag&0xF/0xF0` 尾块到达帧尾 | camera 文件共 5 个 mesh，全部按此精确到帧尾；H3 3/3 文件 verified | **verified** |
| H7（camera / camera_target 尾块） | camera / camera_target 对象 base（索引 4 + 184 + 子骨/父 8 + 128 名 + 4×child_count）之后固定 4B 尾块，之后即对象帧尾 | 3 个 camera + 3 个 camera_target 对象全部 4B 尾块后精确闭合；`tail_bytes_expected=4`、`frame_issues=0` | **verified** |
| H5（样本级 physique 权重/绑定） | 每个 physique mesh 的每条 strip `bone_count>0`、`first_bone+bone_count≤physique_bones`；每条骨记录 pBone 指向 bone 对象；weight 为有限值且在 `[0,1]`；`abs(sum(weights)-1) ≤ 1e-3` | 冻结样本联合 42 个文件中含 physique 的 31 个文件 / 63 个 physique mesh 全部通过；H5 分类 verified | **verified（仅冻结样本级 63 mesh）** |
| H5（全量 5,107 `.mod` 无长尾例外） | 同上，对全部 3,281 个 physique mesh / 1,137,164 条 strip 均成立 | 1 个文件 `costume_wing_15.mod` 的 2 条 strip 权重和为 0.0；其余检查全部 0 问题；研究区总量逐项匹配 | **`hypothesis_only`**（发现例外，不能宣称普适） |
| H8（覆盖目标） | 累计 physique mesh ≥50（预注册 ≥60），且这些 mesh 的 H5 全部通过 | 累计 63 个 physique mesh（31 个文件）；63 个全部通过 H5；`target_met=True` | **verified** |

边界：H1–H3 与 H7 的 camera/camera_target 结论只覆盖 3 个冻结文件（全量 5,107 的**存在性**计数是穷尽的，但对象头/帧的 H1–H3/H7 结构检查只在这 3 个样本上做了；未对全部 8 个 camera 实例逐对象复核）。H4 在 camera 类别 `not_exercised`（全部 v2）。H5 的“全量无长尾例外”**不成立**；不能把样本级 verified 推广到全量。

## 只读证据与盲区

- 只读证据：
  - `READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`（4 个脚本输出均如此）；载荷只在内存中读取/解析，未写任何载荷字节、未解包到工作区。
  - 脚本只写 `Saved/scratch/lxj674_*.json` 元数据；`Saved/` 不入库。
  - 研究区 `git -C C:\Users\tk\Desktop\moxiang-study status --short` 输出为空；未改研究区 `client/`、`Reports/`、`Tools/` 或本工程 `Tools/`/`Source/`/`Content/`/`Config/`/`Assets/`。
  - 未运行游戏 exe/dll、未启动编辑器；未进入 `.anm`。
- 盲区：
  - 只验证静止文件结构/边界与 H5 数值不变量；未验证运行时加载、蒙皮、渲染、骨变换语义。
  - `weights=[0.0,0.0]` 的两条是否合法的“未绑定顶点”未知；需要外部输入（反汇编加载/蒙皮代码或运行时观察，见 BLK-002）。
  - camera/camera_target 的 H1–H3/H7 只做 3 个 v2 样本的结构验证；不对全部 8 个实例逐一做结构验证（存在性计数为全量）。
  - 不验证材质语义、贴图、纹理/UV 内容、动画（`.anm` 未开始）。
  - 全量 H5 扫描是额外复核，只产出汇总与失败元数据；没有保存逐 strip 台账（5,107 个文件的载荷未落盘）。

## 可复现命令与期望输出

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj674_scan_select.py
py Saved\scratch\lxj674_verify.py
py Saved\scratch\lxj674_h5_full.py
py Saved\scratch\lxj674_weight_diag.py
git -C C:\Users\tk\Desktop\moxiang-study status --short
```

关键期望输出（摘录）：

```text
FULL_SCAN: entries=17752 mods=5107 payload_bytes=274669124 readable=5107/5107 errors=0
CAMERA_ROWS: 8 CAMERA_INSTANCES: 8
CAMERA_TARGET_ROWS: 8 CAMERA_TARGET_INSTANCES: 8
H5_TARGET: old_physique_meshes=29 new_files=14 new_physique_meshes=32 h5_cumulative_physique_meshes=61 target=60
UNION: files=42 UNION_PHYSIQUE_MESHES=63
READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
SAMPLES: union=42 blocked=0
CATEGORY camera: H1=verified H2=verified H3=verified H4=not_exercised H5=verified H6=verified H7=verified samples=3 physique_meshes=2 meshes=5 camera=3 camera_target=3 blocked=0
CATEGORY camera_target: H1=verified H2=verified H3=verified H4=not_exercised H5=verified H6=verified H7=verified samples=3 physique_meshes=2 meshes=5 camera=3 camera_target=3 blocked=0
H7: camera_objects=3 camera_target_objects=3 tail_bytes_expected=4 frame_issues=0
H8: prior=29 new_h5_files=14 new_h5_physique_meshes=32 cumulative_physique_meshes=63 minimum=50 target_met=True verdict=verified
GLOBAL: H1=verified H2=verified H3=verified H4=verified H5=verified H6=verified H7=verified samples=42 blocked=0
H5_FULL: mods=5107 readable=5107 parse_errors=0 files_with_physique=1876 physique_meshes=3281 physique_vertices=1137164 physique_bones=1052323
H5_FULL_CHECKS: strips_nonempty=1137164 strips_empty=0 vertex_bind_issues=0 weight_range_issues=0 weight_sum_issues=2 binding_refs=1052323 binding_failures=0 failures_total=1
EXPECTED_MATCH: True
VERDICT: hypothesis_only
WEIGHT_SUM_FAILURES: 2
EXCEPTION: {"bone_count": 2, "delta_from_1": -1.0, "first_bone": 1942, ..., "object_name": "Costume_Wing_15", ..., "p_bone_values": [22, 15], ..., "vertex_index": 1313, "weight_sum": 0.0, "weights": [0.0, 0.0]}
EXCEPTION: {... "first_bone": 3639, ..., "vertex_index": 2582, "weight_sum": 0.0, "weights": [0.0, 0.0]}
```

（完整逐行输出见上述脚本；`lxj674_verify.py` 的 `CATEGORY h5_coverage` / `baseline_lxj673` 及 `H5_FULL_JSON` 等行省略在上面的摘录中。）

## 下一步（不在本卡执行）

1. owner 决定 BLK-002：2 条 `weights=[0.0,0.0]` 的 strip 是合法的未绑定顶点，还是需要作为数据异常处理；如果要判定，需要反汇编 `SS3D+ForMuk.dll` 的加载/蒙皮路径或运行时观察，不靠改容差猜测。保持 BLK-001 与 BLK-002 为 open，不改研究区。
2. 不自动进入 `.anm` 或任何提取阶段；按 owner 下一张卡决定是否继续只读研究。
