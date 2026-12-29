# .mod camera / camera_target full-instance coverage（LXJ-676，只读）

- 日期：2026-12-29
- 范围：只读结构验证；全量 5,107 个 `.mod` 中出现的**全部** camera 与 camera_target 实例（不抽样）。
- 结论：`camera = verified`（8/8 实例）；`camera_target = verified`（8/8 实例）；H1–H3 在 8/8 文件 `verified`；H7 逐实例 `frame_issues=0`；`blocked=0`。**LXJ-674 仅覆盖 3 个文件的盲区已闭合**。
- 只读：`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；研究区 `git status --short` 为空（exit 0）；未写盘解包、未运行游戏/编辑器、未进入 `.anm`。

## 1. 冻结总体与命令

LXJ-674 全量扫描 5,107/5,107 个 `.mod`（`scan_errors=0`）给出的 category counts：

| 类别 | 行（文件） | 实例 |
| --- | ---: | ---: |
| camera | 8 | 8 |
| camera_target | 8 | 8 |

总体直接取自 `Saved/scratch/lxj674_samples.json` 顶层 `camera_files` / `camera_target_files`（全量元数据列表），**不是** `selected_camera` / `selected_camera_target`（那只是 3 文件分位样本）。两个列表是同一组 8 个文件，每个文件 1 个 camera + 1 个 camera_target，因此本次总体 = 8 文件 / 16 实例。

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj676_camera_full_coverage.py
```

实际输出（exit 0，完整 16 实例明细在脚本输出与 `Saved/scratch/lxj676_camera_coverage_result.json`）：

```text
CAMERA_ROWS: 8 CAMERA_INSTANCES: 8
CAMERA_TARGET_ROWS: 8 CAMERA_TARGET_INSTANCES: 8
FILES: union=8 blocked=0
H_RULES: H1=verified H2=verified H3=verified H4=not_exercised H5=verified H6=verified
H7: camera_objects=8 camera_target_objects=8 tail_bytes_expected=4 frame_issues=0
CAMERA_FULL_VERDICT: verified
CAMERA_TARGET_FULL_VERDICT: verified
READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
```

脚本 `Saved/scratch/lxj676_camera_full_coverage.py` 复用工程内独立解析器 `Saved/scratch/lxj673_verify.py`（不 import 研究区解析器）；对每个文件在内存中重新校验 PAK record / 名称 / 载荷 SHA-256（`record_checksum`）并与冻结元数据逐字段比对（version/object_num/material_num/object_types/vertices/faces/physique_vertices/physique_bones/physique_meshes/planes，0 处不符）。

## 2. 文件级结果（8/8）

| 文件（identity） | version | 对象（类型计数） | 材质 | H1 | H2 | H3 | H4 | H5 | H6 | camera / target |
| --- | ---: | --- | ---: | --- | --- | --- | --- | --- | --- | ---: |
| `Character.pak#6103:w285.mod` | 2 | 100（bone 96, camera 1, camera_target 1, mesh 2） | 2 | verified | verified | verified | not_exercised | verified | verified | 1 / 1 |
| `Character.pak#6663:w_face07.mod` | 2 | 3（camera 1, camera_target 1, mesh 1） | 1 | verified | verified | verified | not_exercised | not_exercised | verified | 1 / 1 |
| `Character.pak#6667:w_face08.mod` | 2 | 3（camera 1, camera_target 1, mesh 1） | 1 | verified | verified | verified | not_exercised | not_exercised | verified | 1 / 1 |
| `Character.pak#6916:w_mandoo.mod` | 2 | 3（camera 1, camera_target 1, mesh 1） | 1 | verified | verified | verified | not_exercised | not_exercised | verified | 1 / 1 |
| `Character.pak#7063:w_wb.mod` | 2 | 3（camera 1, camera_target 1, mesh 1） | 1 | verified | verified | verified | not_exercised | not_exercised | verified | 1 / 1 |
| `Map.pak#1935:login_bgall.mod` | 2 | 4（camera 1, camera_target 1, mesh 2） | 2 | verified | verified | verified | not_exercised | not_exercised | verified | 1 / 1 |
| `NPC.pak#295:n002.mod` | 2 | 46（bone 42, camera 1, camera_target 1, mesh 2） | 2 | verified | verified | verified | not_exercised | verified | verified | 1 / 1 |
| `monster.pak#668:l402.mod` | 2 | 80（bone 77, camera 1, camera_target 1, mesh 1） | 1 | verified | verified | verified | not_exercised | verified | verified | 1 / 1 |

- 8 个文件全部是 **version=2**。因此 H4（v1 骨 stride=32 与 v2 44 的差异）在本类别 `not_exercised`；这不是失败，也不是“已验证”。
- H3 在 8/8 文件均被 mesh 对象触发并通过；H5 只在 w285 / n002 / l402 三个含 physique 的文件上被触发并通过，其余 5 个 `not_exercised`。本卡不重复判定 H5 全量普适性（仍由 BLK-002 约束）。
- LXJ-674 冻结的 3 个文件 `login_bgall` / `w_face08` / `n002` 仍在总体中；本次新增覆盖的 5 个文件是 `w285` / `w_face07` / `w_mandoo` / `w_wb` / `l402`。

## 3. 全部 16 个 camera / camera_target 实例（H7）

每一行都是脚本实际解析出的对象；`base` = `base_size - 4*child_count`（本卡所有实例 child_count=0）；`declared` 为对象声明 size；`frame_ok` 检查 `frame_end == frame_offset + 8 + declared` 且 `declared == observed_payload_size`；`tail4_ok` 检查 `tail_bytes==4`、`base+4==declared`、`nonmesh_end==frame_end`、`size_ok`。

| # | 文件 | 类型 | ordinal | index | child | base | tail | declared | tail_hex（LE 字节） | frame_ok / tail4_ok |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 1 | `Character.pak#6103:w285.mod` | camera_target | 0 | 99 | 0 | 324 | 4 | 328 | `00000000` | True / True |
| 2 | `Character.pak#6103:w285.mod` | camera | 1 | 98 | 0 | 324 | 4 | 328 | `63000000` | True / True |
| 3 | `Character.pak#6663:w_face07.mod` | camera_target | 1 | 1 | 0 | 324 | 4 | 328 | `00000000` | True / True |
| 4 | `Character.pak#6663:w_face07.mod` | camera | 2 | 0 | 0 | 324 | 4 | 328 | `01000000` | True / True |
| 5 | `Character.pak#6667:w_face08.mod` | camera_target | 1 | 1 | 0 | 324 | 4 | 328 | `00000000` | True / True |
| 6 | `Character.pak#6667:w_face08.mod` | camera | 2 | 0 | 0 | 324 | 4 | 328 | `01000000` | True / True |
| 7 | `Character.pak#6916:w_mandoo.mod` | camera_target | 1 | 1 | 0 | 324 | 4 | 328 | `00000000` | True / True |
| 8 | `Character.pak#6916:w_mandoo.mod` | camera | 2 | 0 | 0 | 324 | 4 | 328 | `01000000` | True / True |
| 9 | `Character.pak#7063:w_wb.mod` | camera_target | 1 | 1 | 0 | 324 | 4 | 328 | `00000000` | True / True |
| 10 | `Character.pak#7063:w_wb.mod` | camera | 2 | 0 | 0 | 324 | 4 | 328 | `01000000` | True / True |
| 11 | `Map.pak#1935:login_bgall.mod` | camera_target | 0 | 3 | 0 | 324 | 4 | 328 | `00000000` | True / True |
| 12 | `Map.pak#1935:login_bgall.mod` | camera | 1 | 2 | 0 | 324 | 4 | 328 | `03000000` | True / True |
| 13 | `NPC.pak#295:n002.mod` | camera_target | 42 | 3 | 0 | 324 | 4 | 328 | `00000000` | True / True |
| 14 | `NPC.pak#295:n002.mod` | camera | 43 | 2 | 0 | 324 | 4 | 328 | `03000000` | True / True |
| 15 | `monster.pak#668:l402.mod` | camera_target | 77 | 2 | 0 | 324 | 4 | 328 | `00000000` | True / True |
| 16 | `monster.pak#668:l402.mod` | camera | 78 | 1 | 0 | 324 | 4 | 328 | `02000000` | True / True |

**结构观察（只记录，不解释语义）**：16 个实例全部 child_count=0、base=324、tail=4、declared=328；8 个 camera_target 的 4 字节尾部均为 `00000000`；8 个 camera 的尾部 u32 恰好等于其 `index+1`（如 index 98→`63000000`=99、index 0→`01000000`=1、index 2→`03000000`=3、index 1→`02000000`=2）。本卡不对这 4 字节的含义（对象计数/序号/保留字段等）下结论。

## 4. 假设判定（仅 verified / hypothesis_only / blocked / not_exercised）

| 假设 | 内容 | 结果 | 依据 |
| --- | --- | --- | --- |
| H1 | 28B header + material_num×(8+1444) 后首对象 marker 合法 | **verified** | 8/8 文件通过（w285/n002/l402 有 physique 与 bone/light，其余有 mesh） |
| H2 | 帧连续覆盖 object_num 且解析终点 == payload 长度（exact EOF） | **verified** | 8/8 文件通过 |
| H3 | mesh 头/物理数据/face group/尾部总长与声明 size 一致 | **verified** | 8/8 文件通过（每文件至少 1 个 mesh） |
| H4 | v1 bone stride=32、v2=44 | **not_exercised** | 8 文件全部 v2；本类别无 v1 camera 样本 |
| H5 | physique strip 权重和/绑定/骨 stride 规则 | **verified**（仅触发的 3 文件） | w285/n002/l402 通过；其余 5 文件无 physique mesh |
| H6 | 非 mesh 对象固定尾部长度 | **verified** | 8/8 文件通过（camera/camera_target 本身即非 mesh） |
| H7 | camera/camera_target：base（无 children）+ 4B 尾部 == declared，尾部终点 == frame_end，frame_end == start+8+size | **verified** | 16/16 实例通过，`frame_issues=0` |

**类别判定**：

- camera：**verified**（8/8 实例；H1/H2/H3 文件级；H7 逐实例）。
- camera_target：**verified**（8/8 实例；H1/H2/H3 文件级；H7 逐实例）。
- `blocked=0`；`H4` 没有样本，如实 `not_exercised`，不写成 verified。

## 5. 覆盖范围与盲区

- 覆盖：LXJ-674 全量扫描确认存在的全部 8 个 camera 与 8 个 camera_target 实例，及其所在 8 个文件的 H1–H6 文件级规则；每个实例的对象头、base、4B 尾部、声明 size、frame 边界、exact EOF。相比 LXJ-674 只冻结 3 文件，本次消除了 5 个文件的覆盖盲区，并逐实例（而非按文件）复核 H7。
- 盲区：
  - 只验证结构/字节长度，不解释 4B 尾部值语义，不验证相机投影/渲染/运行时绑定行为。
  - 全部 camera 文件都是 v2：v1 的 camera/camera_target 是否存在未证明；H4 在本类别仍 `not_exercised`。若未来发现 v1 样本或需语义结论，另开任务（反汇编/运行时）。
  - H5 全量普适性仍受 BLK-002 约束；本次只读触发 3 个文件的 H5 通过，不改变任何已验证状态与容差。
  - 未进入 `.anm`、未提取、未运行游戏；BLK-001（manifest 期望值/EOL 口径）与 BLK-002（两条零权重 strip 的运行时语义）保持 open。

## 6. 只读与复现

- 脚本只写 `Saved/scratch/lxj676_camera_coverage_result.json`（42,443 字节有界元数据）并打印摘要；没有写任何载荷字节、没有解包/提取；每个载荷在内存中读入并校验 SHA-256。
- 研究区 `C:\Users\tk\Desktop\moxiang-study` 的 `git status --short` 为空（命令 exit 0）；未修改研究区、`Reports/`、期望哈希、容差，也未改 `Source/`、`Content/`、`Config/`、`Tools/`、`Assets/`。
- 复现：`py Saved\scratch\lxj676_camera_full_coverage.py`（期望 exit 0，输出第 1 节所列关键行；`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`）。
