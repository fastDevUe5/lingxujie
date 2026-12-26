# 音频事件映射资料表（SoundList SNDIDX + BEFF #SOUNDNUM）

> 块：LXJ-563（scope `audio_event_mapping`，2026-12-26）。研究区只读；本表只复述并**复核**研究区块 4AD 的结论，
> 不改写研究区，也不新增逆向结论。所有计数都能用第 6 节的命令重算。

## 1. 固定输入（SHA-256 实测）

| 文件（研究区） | 字节 | SHA-256 |
| --- | ---: | --- |
| `client/Sound/SoundList.bin` | 63,870 | `57e4559534f95fef56a8ef76d67929c648cd33722b4cad6a6f8cd0afe85ce818` |
| `Reports/audio-soundlist-records.jsonl` | 344,541 | `b9c74b433e276e7e832631c336df39b94a5e317b76eb8bfcec8b015f0722d893` |
| `Reports/audio-soundnum-references.jsonl` | 981,652 | `d070ef064f40d40693a5903444f2923312f7483384295afe9bad232471c7fd1a` |
| `Reports/audio-event-map.json` | 3,440 | `07438a59e23f02526a6ff1b52687d066c9aab38d0595db2c75e0a653f5592655` |
| `Reports/audio-event-map-validation.json` | 2,348 | `a9254c17e866697bbe305d402bf9eb42b5ee5c296cfba0926f143e3eee9d77f6` |

本工程侧的资产账（只用来把 `resolved_identity` 对到已导入的 `USoundWave`）：
`Saved/ReplicaAudio/assets.jsonl`（LXJ-455，467 条）与 `Saved/ReplicaAudioMp3/assets.jsonl`（LXJ-462，12 条）
——两份都是 `identity → object_path`，共 479 个对象路径。

## 2. SoundList.bin → SNDIDX 行（1,675 行）

- CMHFile 头：`aes-256-ecb`、`type=357`、`version=20091327` / `base=20090506`、`payload_size=464`；
  解码后 SHA-256 `4c977eda76574cbbd388622de820f41bb3e3210ea429d27ae9026b9020d97439`。
- 首行声明 1,675 条；实际 1,675 条，`sndidx` 为 **0..1674 连续**（文件序）。
- 列（`audio_event_map.py.parse_soundlist`）：`sndidx, file, loop, streaming, min_distance, max_distance, volume`。
  **列名与含义来自辅助引擎源码（4Dyuchi/Luna），固定客户端未独立命名** —— 只存原值，不据此实现运行时规则。
- 原值分布（实测）：`loop` 0:1657 / 1:18；`streaming` 0:1658 / 1:17；`min_distance` 1500:1658 / 0:17；
  `max_distance` 7000:1650 / 8000:8 / 0:17；`volume` 0:937 / 1:738。

| resolution | 行数 | 说明 |
| --- | ---: | --- |
| `resolved_path` | 488 | 按 `Sound/` + file 路径命中固定 WAV/MP3 |
| `resolved_basename` | 2 | sndidx 720 `monster/mon_walk05.wav` → `loose:Sound/effect/mon_walk05.wav`；730 同名 `mon_walk07.wav` |
| `missing` | 267 | 固定清单里没有该命名文件（保留，不修） |
| `null_placeholder` | 918 | `file` 为空/stem 为 `null`（如 `null.wav`、`monster/null.wav`） |

- 490 条 `resolved*` 的扩展名：`.wav` 476、`.mp3` 14；distinct `resolved_identity` = 450（同一文件可被多个 SNDIDX 复用）。
- 对已导入 `USoundWave` 的覆盖：**488 条有资产**（474 wav + 14 mp3，distinct 448 个对象）；
  **2 条解析到源但 LXJ-455 明确排除**（奇数 data 无 pad）：
  sndidx **191** = `monster/M170_Hit.wav`、sndidx **403** = `effect/eff_max2.wav` → `AssetPath` 为空；
  `missing` 267 / `null_placeholder` 918 同样没有资产。合计 488 + 2 + 267 + 918 = 1,675。

## 3. BEFF `#SOUNDNUM` 引用（5,763 条）

- 来源：3,229 个已知密钥 BEFF 的文本载荷（另有 35 个未知密钥 BEFF blocked；145 个未知密钥 packed 文件在 codec 外）。
  正则在 `audio_event_map.py`：`#SOUNDNUM\s+([0-9]+)`，按 BEFF identity 排序、文件内顺序。
- 总数 **5,763** 条；unique sndidx **399**；引用到的 BEFF **2,471** 个；`exists_in_soundlist` 全 true（missing_sndidx 0）。
- 目标 resolution：`resolved_path` 5,566 / `resolved_basename` 12 / `missing` 79 / `null_placeholder` 106
  （按 distinct sndidx：368 / 1 / 10 / 20 = 399）。
- **重复是原文重复**：distinct `(beff, sndidx)` 5,687 对；68 对出现 2 次、4 对出现 3 次（共 76 条重复引用），
  因此必须按"每条引用一行"保存（用 `Seq` 保序），不能去重。
- 引用的目标里：5,578 条指向 `resolved*`；其中 **57 条**指向上面 2 个被排除的源（191 8 条、403 49 条）；
  79 条指向 missing；106 条指向 null placeholder。
  ⇒ 引用到**有已导入资产**的 sndidx 的引用 = 5,521 条（397 个 distinct sndidx）。

## 4. 官方 UE 机制（LXJ-563 落成方式）

1. **是什么**：`UDataTable` + `FTableRowBase`（`Engine/Source/Runtime/Engine/Classes/Engine/DataTable.h:33` 行
   `FTableRowBase`、`:76` `UDataTable`）；工厂 `UDataTableFactory`（`Editor/UnrealEd/Classes/Factories/DataTableFactory.h:13`，
   `Struct` 属性 `:18`）；导入 `UDataTableFunctionLibrary::FillDataTableFromCSVFile`
   （`Runtime/Engine/Classes/Kismet/DataTableFunctionLibrary.h:183`，带 `ImportRowStruct` 时 automated）。
   与既有 `/Game/UI/DT_CharMakeOptions`（`Tools/build_charmake_table.py`）同一条官方路径。
2. **叫什么**：
   - 行结构：`Source/LingXuJie/LXJSoundTable.h` → `FLXJSoundListRow`、`FLXJSoundEventRow`（`USTRUCT(BlueprintType)`，`: FTableRowBase`）。
   - 资产：`/Game/Replica/AudioEvent/DT_SoundList`（1,675 行，行名 = `sndidx` 十进制串）、
     `/Game/Replica/AudioEvent/DT_SoundEvents`（5,763 行，行名 = `EV0000`..`EV5762`，`Seq` = 0..5762）。
     （放在 `/Game/Replica/AudioEvent`，**不**放进 `/Game/Replica/Audio`：那里是 LXJ-455/462 的 SoundWave 资产根，
      既有按根/计数对账的审计；DataTable 不混进音频资产树。）
   - CSV 真源：`Assets/Audio/SoundList.csv`、`Assets/Audio/SoundEvents.csv`（文本，入库）。
   - 工具：`Tools/build_audio_event_tables.py`（CLI 生成/`--check`；`uepy.sh` 里生成后创建/回填/保存 DataTable）、
     `Tools/audio_event_table_check.py`（UE 内读回逐列验收）。
3. **差在哪**：此前工程只有 479 个 `USoundWave` 资产，**没有** SoundList 表、也没有 BEFF→sndidx 关系表；
   本卡把两份研究 ledger 变成 UE 官方 `UDataTable`，把其中 488 条 `resolved*` 对到已导入的 `USoundWave` 对象路径。
   不新建 C++ 数组头；`USTRUCT` 反射布局变化 → 一次合法 UBT 重启（`editor_restart.py`）。

### 表结构

`FLXJSoundListRow`（`DT_SoundList`，列按 CSV 表头）：

| 列 | 类型 | 含义 |
| --- | --- | --- |
| `Name`（行名） | FName | `sndidx` 的十进制串（`0`..`1674`） |
| `SndIdx` | int32 | SNDIDX |
| `File` | FString | SoundList 的 `file` 原值（`/` 分隔） |
| `Loop` / `Streaming` / `MinDistance` / `MaxDistance` / `Volume` | int32 | 原值，语义未固定，只存不解释 |
| `Resolution` | FString | `resolved_path` / `resolved_basename` / `missing` / `null_placeholder` |
| `SourceIdentity` | FString | `resolved_identity`（`loose:Sound/...`），无则空 |
| `AssetPath` | FString | 已导入 `USoundWave` 的 `/Game/Replica/Audio/...` 对象路径；没有则空 |
| `AssetState` | FString | `asset` 488 / `source_excluded` 2 / `missing_source` 267 / `null_placeholder` 918 |

`FLXJSoundEventRow`（`DT_SoundEvents`）：

| 列 | 类型 | 含义 |
| --- | --- | --- |
| `Name`（行名） | FName | `EV0000`..`EV5762`（与 `Seq` 一一对应） |
| `Seq` | int32 | 0..5762，研究 ledger 的行序（文件内顺序；重复引用各占一行） |
| `Beff` | FString | `beff_logical_path`，如 `Resource/EffectScript/Boss001_Cry.beff` |
| `SndIdx` | int32 | `#SOUNDNUM` 的数字（全部存在于 `DT_SoundList`） |

## 5. 覆盖范围与盲区

- 覆盖：SoundList 1,675 行全量（含 null/missing）；`resolution`/原值列；与 479 个已导入 SoundWave 的 `object_path` 对账
  （488 条有资产、2 条 excluded、空路径 1,187 条）；5,763 条 BEFF 引用全量保序（含 76 条重复）；
  引用→SoundList 闭合（missing_sndidx 0）；两张表在 UE 内读回逐列与 CSV/ledger 相等。
- 盲区：**列名/语义来自辅助引擎源码**（`column_semantics_status = auxiliary_engine_reference_not_independently_named`），
  不声明 `loop/streaming/volume/min_distance/max_distance` 的运行时行为；未实现/未验证播放、事件触发时机、
  效果时间轴、3D/2D、SoundClass、多语言；267 条 missing 与 2 条 excluded 的源不存在/未导入（保留不修）；
  35 个未知密钥 BEFF 与 145 个未知密钥 packed 文件仍在 codec 外；`File` 的 basename 解析（720/730）按研究区
  unique-basename 规则，未证明客户端真的这样回退。

## 6. 复现命令（可复制）

```powershell
py Tools/build_audio_event_tables.py --check
# 期望：AUDIO_EVENT_TABLE_SOURCE: PASS soundlist=1675 refs=5763 unique_sndidx=399
#        (并打印 SOUNDLIST / ASSETS / SOUND_EVENTS / CSV 行；逐字段比对 research ledger 与 Assets/Audio/*.csv)

& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/audio_event_table_check.py
# 期望：AUDIO_EVENT_TABLES: PASS soundlist=1675 events=5763 refs=5763 unique_sndidx=399 assets=488 excluded=2 missing=267 null=918
```

研究侧独立证据（只读，2026-12-15 块 4AD）：

```powershell
cd C:\Users\tk\Desktop\moxiang-study
& 'C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe' Tools\validate_audio_event_map.py
# 见 Reports/audio-event-map-validation.json: status=pass, negative_cases 3/3 rejected
```
