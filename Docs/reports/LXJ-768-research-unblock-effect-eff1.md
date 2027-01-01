# LXJ-768 报告：研究区 U-EFF-1 —— BEFF/BEFL 文本语法、指令字典与资源引用闭合普查（块 4AG）

日期：2027-01-01；任务卡：`Docs/tasks/LXJ-768.md`；原资产修改：`否`（只读研究区固定源 5,031 文件与 `client/` 解码载荷；
研究区只写 `Tools/`、`Reports/`、`Tests/`、`Docs/`；工程只写 `Docs/`）。
研究区提交：`338df7d`（`research: BEFF/BEFL text syntax, directive dictionary and reference closure census (block 4AG, U-EFF-1)`）。

## 1. 做了什么

在研究区（`C:\Users\tk\Desktop\moxiang-study`，研究区自己的 git）执行 `Docs/plans/research-unblock-plan.md` §2.1 的静态候选
**U-EFF-1**（只到语法/引用层；不写时间轴/粒子/网格/材质语义；不改研究区 `Docs/replica-manifest.json` / dispatch，
`effect_content` 等 4 个 scope 仍 blocked，不宣称解阻）：

- 新增 `Tools/effect_script_census.py`（`--check` 幂等）→ `Reports/effect-script-census.json`（165,066 B，sha
  `a1e74d8c4147296fdf8e248f2052a2c60a5f557d3cfc55b5a2c983718859d067`）：
  - `payloads.load_payloads()` + `mhfile_codec.decode_record()` 解码全部 BEFF 3,264 + BEFL 3（3264/3264、3/3 decoded，blocked 0）；
  - 逐行分类（blank / `;` 注释 / `[SECTION]` / `{` `}` / `#DIRECTIVE` / 未识别）并列出**全部未识别行**；
  - 段与块：`[EFFECTUNIT]` / `[TRIGGER]`、`#NEWEFFECTUNIT i KIND n` 块（按 KIND 的块内指令交叉表）、`#TRIGGER … {…}` 块；
  - 指令字典：每个 `#KEY` 的频次 / 脚本数 / 上下文 / 原始拼写 / 参数个数分布 / 逐参数 distinct、token 类型
    （int / float / compound_int / frame `f<N>` / quoted / path / token）、int 范围、top5；
  - 结构一致性 + 异常清单；引用闭包（`#OBJECTNAME` / `#OBJECTNAMECRITICAL` / `#NEXTEFFECT` 文件名、BEFL 索引列表、
    `#SOUNDNUM` → SoundList SNDIDX）；
  - `limits` 明写：无语义、无运行时证据、名称命中不是 loader 证明。
- 新增 `Tools/validate_effect_script_census.py`（`--check` 幂等）→ `Reports/effect-script-census-validation.json`
  （4,358 B，sha `fc9a77bb96f313772c25caa8e805d88cdfa5e0c7835fff0525dc44c2657f885a`）：简单 CMHFile 层在本工具重实现、
  AES-256-ECB 用 OpenSSL CLI 按版本基批量解密（OpenSSL 3.5.9）、独立紧凑解析器重新推导全部 checks / 字典 / 块 /
  闭包 / 异常清单逐项对比报告；**负例 7/7 全拒**（checks 计数、指令频次、未解析名、未识别行、块单位数、BEFL 行数、
  SOUNDNUM 未解析计数）。
- 新增 `Tests/test_effect_script_census.py`（19 条：token 类型、行分类、参数画像、清单解析 exact / case_variant /
  ambiguous / unresolved）。
- 研究区文档：`Docs/NEXT-SESSION.md` 第 35 节（块 4AG）、`Docs/capability-report.md` 块 4AG 节 + 特效行（已证明/未证明）。

## 2. 结果（固定 CN2025 解码文本；原版事实）

**工具 PASS 行**：

```
EFFECT_SCRIPT_CENSUS: beff=3264 decoded=3264 befl=3 decoded=3 directives=45 units=21228 unrecognized=87 unresolved_refs=1015
EFFECT_SCRIPT_CENSUS: PASS
EFFECT_SCRIPT_CENSUS: CHECK_PASS
EFFECT_SCRIPT_CENSUS_VALIDATION: beff=3264 befl=3 negative_cases=7
EFFECT_SCRIPT_CENSUS_VALIDATION: PASS
EFFECT_SCRIPT_CENSUS_VALIDATION: CHECK_PASS
```

- **语料**：BEFF 3,264/3,264 decoded（blocked 0）、BEFL 3/3 decoded。
- **行分类**（BEFF）：229,814 行 = blank 48,508 + comment 21,142 + section 5,858 + brace 46,523 + directive 107,696 +
  **unrecognized 87**（48 个脚本；逐条 `{path, line, text}` 在 `anomalies.unrecognized_lines`：`TRIGGER …` 缺 `#` 78 行、
  段头残片 `EFFECTUNIT]` / `a[EFFECTUNIT]`、孤立 `NEXTEFFECT …` 2 行、孤立 `.chx` 名 2 行、`Effect` 1 行、cp949 乱码
  `颇鲍` 2 行等）。
- **段/块**：`[EFFECTUNIT]` 2,963（2,955 脚本）/ `[TRIGGER]` 2,895（2,895 脚本）；`#NEWEFFECTUNIT` 21,228 单位 =
  OBJECT 5,696 / SOUND 5,828 / ANIMATION 3,414 / MOVE 2,510 / DAMAGE 2,276 / LIGHT 1,504；`{…}` 块：NEWEFFECTUNIT 21,227
  （OBJECT 5,695 = 缺 1 个 `{`）+ TRIGGER 2,034；段外指令 153 行（`#NEWEFFECTUNIT` 137 / `#MAXEFFECTUNIT` 16，脚本缺段头）。
- **指令字典**（45 个 `#` 键）：例如 `#SOUNDNUM` 5,828（2,490 脚本，全在 SOUND 块）、`#OBJECTNAME` 5,696（2,609 脚本；
  5,695 在 OBJECT 块 + 1 行段外缺参）、`#TRIGGER` 20,200（arg2 模式 11 种：ON 16,865 / CAMERASHAKE 752 / LINK 701 /
  OFF 610 / SETBASEMOTION 606 / MOVE 380 / FADEOUT 104 / ANIMATE 64 / FADEIN 52 / GRAVITYMOVE 36 / ATTACH 30；
  arg0 为 `f<N>` 18,822 或 int 1,378；arg1 int −1..30）、`#POSITION` 11,293、`#COORDINATE` 7,978、`#DURATION` 5,353、
  `#MOTION` 3,478（38 行带 `;` 内联 token：`;78` 29、`;233` 9）、`#RANDOM` 1,699、`#DAMAGEKIND` 2,261（FRONT 1,438 /
  RIGHT 417 / LEFT 406）、`#SHAKE` 749（VIBRATION 617 / EARTHQUAKE 115…）等；源拼写变体原样入账：`SHAKeE`（=SHAKEE 12）、
  `DURATION\`、`APPLTHEIGHTFIELD`、`COLORINDE7`、`EFFECTENDTI`、`ANGEL`（不重命名、不解释）。
- **结构一致性**：`#MAXEFFECTUNIT` 与 `#NEWEFFECTUNIT` 数 0 不符；`NEWEFFECTUNIT` 索引 0..n-1 0 缺口；`#MAXTRIGGER`
  与 `#TRIGGER` 0 不符；花括号失衡 1 个脚本（`t_ba_031.beff` final_depth −1：`#NEWEFFECTUNIT 6 OBJECT 1` 缺 `{` 却有 `}`）；
  `#TRIGGER` 单位索引越界 6 行 / 5 个脚本（Boss001_turn `f25 3 ON`；Jin04_Start `f0 6 ON`、`f30 7 ON`；chunwoo_attack1
  `f28 5 ON`；m_mu08_006 `f36 8 ON`；w_mu08_006 `f36 8 ON`）；非整数单位 0。
- **引用闭包**（大小写不敏感 basename 命中固定清单全部 22,783 payload；exact vs case_variant 分别计数；**只是名称命中，
  不是运行时 loader 证据**）：
  - `#OBJECTNAME` + `#OBJECTNAMECRITICAL`：5,743 次（另 1 行 `#OBJECTNAME` 无参）→ 536 个唯一名；解析 5,130 次 /
    495 名（exact 300 名、case_variant 195 名；目标 `.chx` 5,056 / `.mod` 66 / `.chr` 8）；**未解析 613 次 / 41 名**
    （多者：`eff_ex_critical1.chx` 326、`effc099.chx` 84、`OPERATOR` 64、`eff_ex_chain1.chx` 24、`Titan_portal_eff.chx` 8；
    全清单 `references.object_names.unresolved`）。
  - `#NEXTEFFECT`：255 次 / 230 值（219 个文件名 237 次 + 11 个纯数字值 18 次）→ 文件名解析 207 次 / 190 名
    （exact 173 / case_variant 17），**未解析 30 次 / 29 名**（`maintain_Sresist1_r.beff` 2 等）。
  - BEFL 3 个列表：声明数 == 行数 == 索引连续（ListMon 751 / List_M 5,202 / List_W 3,240，共 9,193 行）；`null.beff`
    行 331（ListMon）；解析 3,924 行 / **未解析 5,269 行 / 945 个唯一未解析名**（List_M 845、List_W 101；全清单
    `references.befl.lists[].unresolved`）。
  - `#SOUNDNUM`：5,828 次（int 5,804 / distinct 399；复合参数 `a;b` 24 次 / 12 值如 `46;390` 6 次；missing 0 / other 0）；
    对 `Reports/audio-soundlist-records.jsonl` 1,675 SNDIDX 查闭包 400 个 id → 未解析 0；另有 16 个 `#SOUNDNUM` 在
    `;` 注释行内。与 4AD `audio-event-map.json` 的 5,844 对账：5,804 + 24（复合首数字）+ 16（注释行）= 5,844。
- 研究区回归：`validate_replica_package.py --check` → `REPLICA_PACKAGE_VALIDATION: CHECK_PASS`；
  `build_replica_package.py --check` → `REPLICA_PACKAGE: CHECK_PASS`（manifest/dispatch 未动，仍 7 ready / 4 blocked）。
- 测试：研究区 runtime Python（3.12.14）`python -m unittest discover -s Tests` → `Ran 226 tests`，1 error =
  `test_scene_native_evidence` 缺 `capstone`（本环境既有项，与本块无关）；新 `Tests/test_effect_script_census.py`
  单独跑 `Ran 19 tests OK`；两个新工具在另一 Python 3.12.10 下 `--check` 均 PASS（输出逐字节一致）。

## 3. 覆盖矩阵与计划

- 工程 `Docs/plans/research-unblock-plan.md` §2.1：U-EFF-1 下加「执行记录（2027-01-01，LXJ-768；研究区提交 `338df7d`，块 4AG）」
  （只记事实，不改 `research-unblock-plan.json` 闭形，不写解阻）。
- 工程 `X.RESEARCH.SUPPLY`：evidence/notes 追加 LXJ-768（U-EFF-1 已执行、研究区报告路径/sha、数字、未解阻声明）；
  状态保持 `extracted`；`py Tools/replica_coverage.py --write && --check` →
  `REPLICA_COVERAGE: PASS units=40 m0=8 m1=10 m2=2 m3=7 x=13 unverified_claims=0`。
- `py Tools/audit_research_unblock_plan.py` → `RESEARCH_UNBLOCK_PLAN: PASS scopes=4 blockers=6 candidates=7 static=3
  owner=4 gated_units=5`；`--self-test` → `PASS 10/10`；研究区 `Docs/replica-manifest.json` sha 仍 `883c4cfb…`（at_write 一致）。

## 4. 怎么验证的

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
# 研究区（cd C:\Users\tk\Desktop\moxiang-study；$python = 研究区 runtime Python；$env:PYTHONPATH='Tools'）
& $python Tools\effect_script_census.py
# EFFECT_SCRIPT_CENSUS: beff=3264 decoded=3264 befl=3 decoded=3 directives=45 units=21228 unrecognized=87 unresolved_refs=1015
# EFFECT_SCRIPT_CENSUS: PASS
& $python Tools\effect_script_census.py --check
# EFFECT_SCRIPT_CENSUS: CHECK_PASS
& $python Tools\validate_effect_script_census.py
# EFFECT_SCRIPT_CENSUS_VALIDATION: beff=3264 befl=3 negative_cases=7
# EFFECT_SCRIPT_CENSUS_VALIDATION: PASS
& $python Tools\validate_effect_script_census.py --check
# EFFECT_SCRIPT_CENSUS_VALIDATION: CHECK_PASS
& $python Tests\test_effect_script_census.py
# Ran 19 tests ... OK
& $python Tools\validate_replica_package.py --check
# REPLICA_PACKAGE_VALIDATION: CHECK_PASS
& $python Tools\build_replica_package.py --check
# REPLICA_PACKAGE: CHECK_PASS
# 工程：
py Tools\audit_research_unblock_plan.py
# RESEARCH_UNBLOCK_PLAN: PASS scopes=4 blockers=6 candidates=7 static=3 owner=4 gated_units=5
py Tools\audit_research_unblock_plan.py --self-test
# RESEARCH_UNBLOCK_PLAN_SELF_TEST: PASS 10/10
py Tools\replica_coverage.py --check
# REPLICA_COVERAGE: PASS units=40 m0=8 m1=10 m2=2 m3=7 x=13 unverified_claims=0
py Tools\audit_data.py
# 末行：skill doc : matches FIXED_PAYLOAD_17（inputs 10/11 = 既有 BLK-001）
bash Tools\audit_tooling.sh
# RESULT: clean
bash Tools\log_scan.sh
# RESULT: 0 problem(s) worth reading
py Tools\preflight.py
# PREFLIGHT: ready
```

- 研究区 git：`git -C C:\Users\tk\Desktop\moxiang-study log -1 --oneline` → `338df7d research: BEFF/BEFL text syntax,
  directive dictionary and reference closure census (block 4AG, U-EFF-1)`。
- 报告/校验器哈希：`Reports/effect-script-census.json` `a1e74d8c…`（165,066 B）、
  `Reports/effect-script-census-validation.json` `fc9a77bb…`（4,358 B，输入报告 sha `a1e74d8c…`）。

## 5. 覆盖范围与盲区

- 覆盖：固定 CN2025 全部 3,264 BEFF + 3 BEFL 文本的行分类 / 段 / 45 键指令字典 / 6 种 EFFECTUNIT 块结构 / 结构一致性 /
  未识别行清单 / 引用闭包（OBJECTNAME、OBJECTNAMECRITICAL、NEXTEFFECT、BEFL 列表、SOUNDNUM→SoundList）及独立校验
  （OpenSSL 独立 AES 重算 + 负例 7/7）与 19 条 unittest。
- 盲区：**只有语法与引用统计**——不解释任何指令语义、不写时间轴/粒子/网格/材质/播放语义、不写运行时加载/执行规则
  （BEFF 无静态 reader 证据，见 `module-surface.json`）；引用闭合只是固定清单的名称命中（大小写不敏感 basename），
  不是运行时 loader 证据；未解析名字（41 + 29 + 945）如实列清单、未造替身；研究区 dispatch 未改，`effect_content`
  等 4 scope 仍 blocked；未重跑 `build_replica_package.py`（`--check` 仍 PASS）；未运行原客户端、未联网、未碰 UE/编辑器；
  工程未重烤 Shipping（`PACKAGE STALE` 预期）；U-UI-1 / U-TAB-1 与 4 个 owner_* 候选未执行。

## 6. 下一步（候选）

1. **research_unblock_static（余项）**：研究区 `U-UI-1`（220 个 InterfaceScript 窗口/控件树/属性/文本与图像引用机器账本，
   对 D23 253 窗口表）与 `U-TAB-1`（110 表列候选语义/跨表引用，hypothesis 级）——静态只读，不需 owner。
2. **runtime_observation_owner_review**（需 owner）：`Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图。
3. **map17_prototype_upgrade**（依赖 B02/B03/B04/B05 与 U-* 候选）；**gameplay_dt_2026_retake**（需 owner 对
   B02/B03/B04/B05 决策）。
