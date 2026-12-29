# 任务卡：LXJ-677（.anm 结构只读采样）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`
> scope：`research_recon`；基线提交：`28e8eb1e`。
> **本卡是合同**：只做 `.anm` 只读结构采样；不提取、不写盘解包、不运行游戏；**不碰 BLK-001/002**（不改结论、不写 `blockers.md`）。

## 唯一目标

从全量索引筛出 **5 个大小 / `.chx` 引用关系不同的 `.anm` 样本**，为每个样本记录首 128 字节 hexdump 与 u32 观察，并用独立只读解析器验证 3 条预注册可证伪假设（H1–H3）；判定只用 `verified` / `hypothesis_only` / `blocked`；产出 `Docs/recon/anm-structure-sampling.md` 并完成第 721 节交接后停止。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 最新节（第 720 节）
- `Docs/recon/payload-format-sampling.md` §4.2（`.anm` 128B 头观察 H-ANM-1..4）
- 研究区 `Tools/model_animation_semantics.py`（仅作字段命名参考；本卡必须用自己的只读解析器独立验证）

## 允许修改

- `Docs/tasks/LXJ-677-anm-structure-sampling.md`
- `Docs/recon/anm-structure-sampling.md`
- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md`（仅通过 handoff 追加第 721 节）
- `Saved/scratch/lxj677_*.py` / `*.json` / `*.md` / `*.txt`（仅脚本与有界元数据；不入库）

## 禁止

- 不提取/不写盘解包任何 payload；不把 `.anm` 载荷另存为文件；不运行原作 exe/dll/游戏；不启动编辑器。
- 不修改研究区 `C:\Users\tk\Desktop\moxiang-study` 任何文件。
- 不修改 `Docs/blockers.md`，不改 BLK-001/BLK-002 的状态、结论、期望哈希或容差。
- 不扩大到 `.mod`/`.chx` 提取或 `.anm` 运行时/渲染/播放结论；本卡只做静态结构层验证。
- 完成后停止，不自动进入提取或下一张卡。

## 样本选择（预注册）

- 全量索引：研究区 `Reports/pak-entries.jsonl`（17,752 条，LXJ-669 已独立校验）。其中 `.anm` **4,053 条**、payload 共 **448,418,500 B**；最小 320 B、最大 8,799,776 B；basename 重复 21 组。引用关系：全量 1,207 个 `.chx` 的 `.anm` 名字表（basename、大小写不敏感）；`.anm` 被引用 3,693 条、未被引用 360 条（初步正则扫描）。
- 样本按 `payload_size` 分位点选，兼顾引用/未引用：

| 样本 | 位置 | 大小 | 引用关系（预注册） |
|---|---|---:|---|
| `fog_test2.anm` | Effect.pak #473（q0 最小） | 320 B | referenced |
| `l807_07.anm` | monster.pak #247（q25 附近，未引用） | 25,120 B | unreferenced |
| `l424_02.anm` | monster.pak #444（q50 附近） | 48,416 B | referenced |
| `n042_01.anm` | NPC.pak #155（q75 附近） | 99,488 B | referenced |
| `nature_light_01.anm` | Character.pak #4067（q100 最大） | 8,799,776 B | unreferenced |

- 每样本记录：PAK、index、name、payload_size、record/payload offset、payload_sha256；首 128 字节 hexdump + 32 个 u32 + 可打印 ASCII runs。参考关系在最终验证时穷尽列出（若有缺失/重复则如实记录）。

## 预注册假设（判定只用 verified / hypothesis_only / blocked）

- **H1（160B 头 + 0xF000 块链）**：每个样本外头固定 160 字节，offset 0..31 是 8 个 u32；起点 offset 160 后恰好 `u32@20` 个对象块，每块以 `marker=0x0000F000` + `u32 size` 开头；块内依次为 5 个 u32（index、rot_num、pos_num、scale_num、animated_num）+ 128B 名称 + 4B motion_flag + `pos_num×20 + rot_num×24 + scale_num×36` 字节关键帧 + `animated_num` 个动画网格项（每项 24B 头 + `vertex_num×12 + tex_num×8`）；走完所有块恰好到文件末尾（EOF，无尾随字节）。**可证伪预测**：5/5 解析无错、marker 全为 0xF000、块数 == `u32@20`、无尾随字节。预期：`verified`。
- **H2（帧时间字段与关键帧范围）**：`u32@8` 是 first_frame、`@12` 是 last_frame、`@16` 是 frame_speed、`@24` 是 key_frame_step；所有 position/rotation/scale/animated 关键帧记录中，`+4` 的 int32 是帧索引（`+0` 是 ticks）；**可证伪预测**：5/5 中 `version(@0)==1`、`ticks(@4)==160`、`first(@8)==0`、`speed(@16)==30`、`key_step(@24)==1`，全部关键帧帧索引落在 `[first, last]` 内；由头派生的 `frame_count = last-first+1`、`duration_s = (last-first)/speed`。若全部成立 → `verified`（仅静态结构一致，不是运行时播放证明）；任一不成立则按实际差异判 `hypothesis_only`。预期：`verified`。
- **H3（`.chx` 引用表与样本引用关系）**：`chx` 的 `.anm` 引用按 basename（大小写不敏感）映射索引；全量 1,207 个 `.chx` 的引用表**非 100% 闭合**，存在无法解析的 `.anm` token；5 个样本的 referenced/unreferenced 状态与该映射一致。**可证伪预测**：全量扫描输出 distinct tokens、resolved、missing（预期 missing>0），且 5/5 样本引用状态与 CHX 表一致。若 missing>0 且样本状态一致 → `verified`；若 missing==0 → 记录假设不成立并判 `hypothesis_only`。预期：`verified`。
- 说明：本卡不把 `object_num` 直接当“骨骼数”，也不做 `.mod` 骨骼表配对；“骨骼数”语义不在本卡结论内（盲区）。

## 执行步骤

1. `py Saved\scratch\lxj677_discovery.py`：全量索引统计、全量 `.chx` `.anm` 引用扫描、分位点/引用关系候选（只读；输出元数据 JSON）。
2. 冻结上表 5 个样本；`py Saved\scratch\lxj677_verify.py`：独立读取并校验每个样本的 PAK record/name/payload offset/sha256，读入内存做首 128B hexdump + u32 观察，按 H1/H2 布局独立解析全文件（不改写、不落盘载荷），用全量 CHX 引用表核对样本引用状态与 H3。
3. 产出 `Docs/recon/anm-structure-sampling.md`（含 hexdump、u32、H1–H3 预测/观察/判定、覆盖与盲区、只读证据、复现命令）；**不改 `Docs/blockers.md`**。
4. 卡改 `done`，写工作提交 + 卡提交；用 `py Tools/handoff.py --spec Saved/scratch/handoff.json` 追加第 721 节并提交指针；跑门禁；停止。

## 验收命令与期望

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\lxj677_discovery.py
# 期望关键行：
# INDEX: entries=17752 anm_files=4053 payload_bytes=448418500
# ANM_REF: referenced_files=3693 unreferenced_files=360
py Saved\scratch\lxj677_verify.py
# 期望关键行（exit 0）：
# SAMPLES: 5
# H1_VERDICT: verified
# H2_VERDICT: verified
# H3_VERDICT: verified
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
# 若实际判定不是 verified，保留真实 verdict 与差异，不算失败；不得改假设迁就结果。
```

## 覆盖范围与盲区

- 覆盖：仅 5 个冻结 `.anm` 样本的静态结构层（外头字段、0xF000 块链、关键帧数量与帧索引范围、首 128B 观察）；H3 额外覆盖全量 1,207 个 `.chx` 的 `.anm` 引用表（仅名字映射，不解析 `.mod`/不运行）。
- 盲区：不做运行时播放、渲染、骨骼绑定或内存加载语义验证；不解释 `u32@28` pointer 与 `@4=160` 的语义；不把 `object_num` 当骨骼数；未配对 `.mod` 骨骼表；样本不代表全部 4,053 个 `.anm` 的逐文件遍历；`.anm` 之外的格式不进入本卡。
- ⚠️ 若某假设未在 5/5 样本成立，按实际判 `hypothesis_only` 并写差异，不强行写成 verified。

## 止损

同一问题两轮没有新证据就停止并写卡点报告（做了什么/证据/怀疑原因 A/B/C）；不得改阈值、删测试、改假设或非官方绕路掩盖；不进入提取。

## 交接

- 完成后：卡改 `done`，先工作提交、再卡提交；`Saved/scratch/handoff.json` 指向 `LXJ-677`，`py Tools/handoff.py --spec Saved/scratch/handoff.json` 写第 721 节并提交指针（`Docs/workflow/current.json` status=done, next_task=null）。
- 收尾：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）；`audit_data` 既知 BLK-001 不属本卡，不修。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交 `e8a3cbf6`（报告）；验收：`py Saved\scratch\lxj677_verify.py` exit 0，`H1/H2/H3_VERDICT: verified`、`SAMPLES: 5`、`READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`。
- H1：5/5 文件、576 块、marker_bad=0、size_mismatch=0、trailing=0；H2：5/5 头部常量、318,255 帧记录、out_of_range=0（fog_test2 0 条）；H3：1,207 CHX、22,020 token、3,722 distinct、3,674 resolved、48 missing，样本引用状态 5/5。
- 偏差与风险：仅静态结构层，未证明运行时播放/时长/骨骼语义；未碰 BLK-001/002，未写盘解包，未进入提取。
- 完整证据：`Docs/NEXT-SESSION.md` 第 721 节 / `Docs/recon/anm-structure-sampling.md`。
