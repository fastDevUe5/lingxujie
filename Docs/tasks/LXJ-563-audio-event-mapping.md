# 任务卡：LXJ-563（audio_event_mapping · SoundList SNDIDX→USoundWave 与 BEFF `#SOUNDNUM` → 官方 UDataTable）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`audio_event_mapping`；基线提交：`6528b85`（LXJ-562 交接指针，NEXT-SESSION §604）。
> **本卡是合同**：只写目标／边界／验收／盲区／止损；结果 ≤5 行 + NEXT-SESSION 新节号。先读 `Docs/AUDIO-EVENT-MAP.md`（资料表）。

## 唯一目标

把研究区 4AD 已解码的 **SoundList 1,675 行 SNDIDX→文件映射** 与 **3,229 份已知密钥 BEFF 的 5,763 条 `#SOUNDNUM` 引用**
落成 UE 官方 `UDataTable`（新 `FTableRowBase` 行结构 + `DataTableFactory` + `FillDataTableFromCSVFile`）：

- `/Game/Replica/AudioEvent/DT_SoundList`：**1,675 行**（行名 = sndidx 十进制串）—— `SndIdx, File, Loop, Streaming, MinDistance,
  MaxDistance, Volume, Resolution, SourceIdentity, AssetPath, AssetState`。Resolution 四态：resolved_path 488 / resolved_basename 2 /
  missing 267 / null_placeholder 918 全量保留；**488 条解析到已导入 `USoundWave` 的 object_path**；2 条 LXJ-455 排除源
  （sndidx **191** `monster/M170_Hit.wav`、**403** `effect/eff_max2.wav`）`AssetState=source_excluded` 且 `AssetPath` 空。
- `/Game/Replica/AudioEvent/DT_SoundEvents`：**5,763 行**（行名 `EV0000`..`EV5762`）—— `Seq, Beff, SndIdx`，按研究 ledger 原序
  （含 76 条重复引用；distinct `(beff,sndidx)` 5,687 对，**不去重**）。每行 `SndIdx` 必须能在 `DT_SoundList` 找到。
- 文本真源 `Assets/Audio/SoundList.csv`、`Assets/Audio/SoundEvents.csv`；新 `Source/LingXuJie/LXJSoundTable.h`
  （`FLXJSoundListRow`、`FLXJSoundEventRow`，`USTRUCT(BlueprintType) : public FTableRowBase`）；新 `Tools/build_audio_event_tables.py`
  （生成 CSV / `--check` / uepy 里建表回填）与 `Tools/audio_event_table_check.py`（UE 读回逐列验收）。
- **只做数据映射**：不实现播放、不解释 loop/volume/空间语义、不改任何 SoundWave、不改关卡。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §604、`Docs/AUDIO-EVENT-MAP.md`、本卡。
- 研究区（只读）`Reports/audio-event-map.json`、`audio-event-map-validation.json`、`audio-soundlist-records.jsonl`、
  `audio-soundnum-references.jsonl`；`Tools/audio_event_map.py`（parse 与 ledger 语义）。
- `Source/LingXuJie/LXJCharMakeTable.h` + `Tools/build_charmake_table.py`（既有 UDataTable 官方先例）。
- `Saved/ReplicaAudio/assets.jsonl`（467）+ `Saved/ReplicaAudioMp3/assets.jsonl`（12）的 `identity → object_path`。
- 引擎：`Engine/Classes/Engine/DataTable.h:33/:76`、`Editor/UnrealEd/Classes/Factories/DataTableFactory.h:13/:18`、
  `Engine/Classes/Kismet/DataTableFunctionLibrary.h:183`。

## 允许修改

- 新增 `Source/LingXuJie/LXJSoundTable.h`；新增 `Tools/build_audio_event_tables.py`、`Tools/audio_event_table_check.py`；
  新增 `Assets/Audio/SoundList.csv`、`Assets/Audio/SoundEvents.csv`。
- 新增 `Docs/AUDIO-EVENT-MAP.md`、本卡；改 `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/REPLICA-ASSETS.md`（只加一段）、
  `Docs/LEARNING-INDEX.md`（只加一行指针）、`Docs/CREATION-PLAN.md`（只加 LXJ-563 一条）。
- `Saved/scratch/lxj563_*`、`Saved/AudioEvent/`、`Saved/editor_restarts.json`（ledger 自动记）。
- 一次合法 UBT 重启：`editor_restart.py --action close` → `bash Tools/build_all.sh --skip-level` → `EditorGuard.ps1 -Action restart`
  → `SetupLayout.ps1`。

## 禁止

- 不改 SoundWave / 关卡 / 既有 C++ 文件 / CharMake 表；不新建 SoundCue、不碰 SoundClass/Attenuation/SoundMix；不播放、不宣称运行时行为。
- 不把 267 missing / 918 null / 2 excluded 修掉或补名字；不按相似名绑定；不因排除行把 `DT_SoundList` 行数做少。
- 不跳过/放宽任何计数或逐列比较；`missing_sndidx` 必须 0。失败就停，不 `taskkill`/`Stop-Process`，不 `RunGame.ps1`，不写研究区。
- 不把 DataTable 放进 `/Game/Replica/Audio`（那是 LXJ-455/462 的 SoundWave 根，按根/计数审计）。
- 同一问题两轮没有新证据就停；不擅自关闭编辑器（只走 `editor_restart.py`）。

## 执行步骤

1. `py Tools/preflight.py` ready → 写资料表/本卡 → `current.json` 改 `in_progress` + `next_task` → commit。
2. 新增 `LXJSoundTable.h`（`FLXJSoundListRow`：SndIdx/File/Loop/Streaming/MinDistance/MaxDistance/Volume/Resolution/
   SourceIdentity/AssetPath/AssetState；`FLXJSoundEventRow`：Seq/Beff/SndIdx；无 UFUNCTION/无逻辑）。
3. 写 `Tools/build_audio_event_tables.py`：复核研究 ledger 的 sha256（`b9c74b43…` / `d070ef06…`）与报告 sha（`07438a59…` / `a9254c17…`）；
   从 ledger 生成两份 CSV（`Assets/Audio/`）；`--check` 逐字段比 CSV 与 ledger + 打印计数；`uepy.sh` 调用时：
   `unreal.DataTableFactory().set_editor_property("struct", unreal.LXJSoundListRow.static_struct())` → `AssetTools.create_asset(...)`
   （已存在则 load）→ `DataTableFunctionLibrary.fill_data_table_from_csv_file(...)` → `save_loaded_asset(table)`。
   同样建 `DT_SoundEvents`。`AssetPath` 来自两份 `assets.jsonl` 的 `object_path`（缺失→空，`AssetState` 四态）。
4. 合法重启（`USTRUCT` 布局变）：`py Tools/editor_restart.py --status`（当前 1/60min）→ `--action close --reason
   "LXJ-563 class layout change: new FLXJSoundListRow/FLXJSoundEventRow USTRUCTs for the SoundList event DataTables"`
   → `bash Tools/build_all.sh --skip-level`（`Result: Succeeded`）→ `EditorGuard.ps1 -Action restart` → `SetupLayout.ps1` → Status pid。
5. `bash Tools/uepy.sh Tools/build_audio_event_tables.py` 导入（记录 `AUDIO_EVENT_TABLE_IMPORT: PASS ...`）；再跑一次同命令验证幂等
   （表仍 1,675 / 5,763 行，无额外资产）。
6. 写 `Tools/audio_event_table_check.py`（UE 内）：`unreal.load_asset` 两张表 → row struct 名 → `get_data_table_row_names` 数 →
   `get_data_table_column_as_string` 逐列与 CSV/ledger 逐值比较（int 列按 int、string 列原样）→
   `unreal.load_asset(AssetPath)` 488 条全是 `unreal.SoundWave` 且 `get_path_name() == AssetPath`；AssetState 分布 488/2/267/918；
   `DT_SoundEvents.SndIdx` 全在 `DT_SoundList` → 输出 `AUDIO_EVENT_TABLES: PASS ...`。
7. 收尾：`log_scan` 0、`preflight` ready、`audit_tooling` clean、`audit_data` matches、`harvest_skill --check` up to date；
   文档（资料表终稿、REPLICA-ASSETS、NEXT-SESSION 新节、卡 done）→ commit → `handoff.py` 指针 commit。

## 验收命令与期望

```powershell
py Tools/preflight.py
# 期望：PREFLIGHT: ready
py Tools/build_audio_event_tables.py --check
# 期望：AUDIO_EVENT_TABLE_SOURCE: PASS soundlist=1675 refs=5763 unique_sndidx=399
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/build_audio_event_tables.py
# 期望：AUDIO_EVENT_TABLE_IMPORT: PASS soundlist=1675 events=5763 tables=2
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/audio_event_table_check.py
# 期望：AUDIO_EVENT_TABLES: PASS soundlist=1675 events=5763 refs=5763 unique_sndidx=399 assets=488 excluded=2 missing=267 null=918
powershell -Command "py Tools/editor_restart.py --status"
# 改后：restarts in the last 60 minutes: 2 (limit 3)
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：SoundList 1,675 行全量（resolution 四态与原值列）；488 条有导入资产、2 条 excluded 空路径；5,763 条 BEFF 引用原序含重复
  （unique 399 / 2,471 BEFF）；`SndIdx` 引用闭合；UE `UDataTable` 读回逐列与 CSV/ledger 相等；幂等重跑；log_scan 0。
- 盲区：列名与语义来自辅助引擎源码（非固定客户端独立命名）→ **不声明 loop/volume/spatial/streaming 运行时行为**；未播放、未验证
  事件触发时机/效果时间轴；267 missing / 2 excluded 保持缺失；35 个未知密钥 BEFF 与 145 个 unknown-key packed 文件仍在 codec 外；
  basename 解析 720/730 按研究区 unique-basename 规则（未证明客户端这样回退）。

## 止损

同一问题两轮没有新证据就停下写卡点报告（做了什么／证据／怀疑原因 A/B/C）；UBT 失败就读 `Saved/Logs/build.log` 修到 `Result: Succeeded`
再启动编辑器；重启后状态不对先 EditorGuard check / Status / SetupLayout；不得把失败写成通过、不得删检查或放宽阈值。

## 交接

- 完成后：写 `Saved/scratch/lxj563_section.md` → `py Tools/handoff.py --spec Saved/scratch/handoff_lxj563.json`（带 `session`）。
- 收尾：`bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、
  `py Tools/harvest_skill.py --check`。

## 结果（≤5 行）

- 完成：新增 `LXJSoundTable.h`（`FLXJSoundListRow`/`FLXJSoundEventRow`）、`build_audio_event_tables.py`、`audio_event_table_check.py`、两份 CSV 与 `/Game/Replica/AudioEvent/DT_SoundList`（1,675）/ `DT_SoundEvents`（5,763，原序含 76 重复）。488 条 AssetPath 连已导入 `USoundWave`；191/403 excluded 空路径；267 missing/918 null 原样。
- 验收：`AUDIO_EVENT_TABLES: PASS soundlist=1675 events=5763 refs=5763 unique_sndidx=399 assets=488 excluded=2 missing=267 null=918`（读回逐列；两次幂等）；合法 UBT 重启 14:08:07（ledger 2/60min）→ 新 pid 9696；恢复 L_CharSelect 62 actors camera 2624,-1853,156；log_scan 0。
- 盲区：列名来自辅助引擎源码，不声明 loop/volume/spatial/事件时机/播放；35 未知密钥 BEFF 与 145 unknown-key packed 文件仍在 codec 外；720/730 basename 解析未证明客户端同法。
- 完整证据：`Docs/NEXT-SESSION.md` §605 / `Docs/AUDIO-EVENT-MAP.md`。
