# 协作工作流核心（由 Tools/retro.py report 生成）

> 每会话开工先读这一页。它是 `Docs/workflow/lessons.json` 的蒸馏版；
> 改规则请 `py Tools/retro.py add ...` 后重跑 `report`，不要只改这里。

> **证据标准**：只有 `measured`（直接测量）或 `reproduced`（独立复现）
> 才能成为 `enforced` 规则；`observed` 只能写 `documented`，
> `hypothesis` 只能进 `debt`，永远不会出现在下面的规则表里。

## 最高优先规则

### character

| ID | 证据 | 教训 | 规则 | 检查 / 独立验证 | 状态 |
| --- | --- | --- | --- | --- | --- |
| L001 | measured | FSkeletalMaterial 数组改了再写回是静默无效 | 必须新建 unreal.SkeletalMaterial 结构体再整体赋值，并读回验证 | bash Tools/uepy.sh Tools/character_check.py -> TOTAL: OK（不得出现 MaterialInstanceConstant） + Saved/Logs 中无 MaterialInstanceConstant 警告；mesh.materials 读回为 Material | enforced |
| L002 | measured | 身体黑块是 .mod 零/朝内法线，不是材质 | 导出时调用 recompute_normals()，检查 zero=0、inward<=20% | py Tools/mod_inspect.py <mod> -> normals: zero=0 + glTF NORMAL accessor 统计 zero=0/355（第二数据路径） | enforced |
| L007 | measured | m_shoes01 的影响记录是 32 字节，不是 44 | 解析器自动在 44/32/16/8 里选合法对最多的步长，并按 start+count 读满记录 | py Tools/mod_inspect.py .../m_shoes01.mod -> stride=32 valid=50 + scan_shoe_stride.py: stride=32 valid=50（直接字节扫描） | enforced |
| L009 | measured | glTF POSITION accessor 必须保留 min/max | 改写顶点后重新计算并写回 min/max | Tools/character_check.py 能加载网格 + LogInterchangeEngine: Interchange import completed（导入成功日志） | enforced |
| L013 | measured | 新建材质没有 MATUSAGE_SKELETAL_MESH 会被换成默认灰材质 | 所有给 SkeletalMesh 用的材质，无论新建还是复用，都要先 has_material_usage/set_material_usage 再保存 | bash Tools/uepy.sh Tools/character_check.py -> TOTAL: OK（缺 usage 会报 BAD） + Saved/Logs 不再出现 'missing usage flag SkeletalMesh'；画面靴子由灰变红金 | enforced |
| L015 | measured | glTF 四元数未归一化：导入器 ensure + Object 无效 | 导出 glTF 时必须对节点与动画轨道的四元数归一化（glTF 规范要求单位四元数） | py Saved/scratch/scan_gltf_rot.py -> 无 'rot not unit' 行 + 导入后按 UTF-8 读 Saved/Logs/LingXuJie.log，07:54:55 之后无 Node.Transform.IsValid 与 invalid object | enforced |
| L017 | measured | 白手不是 UV：先证明不是曝光再查贴图 | 判断材质/UV 前先做一次曝光对照（关键光减半），能排除一整类误判 | bash Tools/uepy.sh Tools/character_check.py -> TOTAL: OK，且截图肤色正常 + 导出 gltf 手部 TEXCOORD_0 与 m_character_stand.gltf 逐值比较，u/v 范围一致 | enforced |
| L018 | measured | UV 镜像要逐岛翻，不能全局 1-u | 角色 UV 修正只按岛做（umin+umax-u）；全局翻 U/V 会换岛，禁止 | 导出的 gltf 用 --u-islands；截图 glyph_fixed.png 中虎字为正 + character_check TOTAL: OK，且 fixed_shot_glyph_ok.png 与修改前构图/颜色一致 | enforced |
| L019 | measured | 部件塌到原点先查权重/变换，不要先删部件 | 部件异常先做权重/变换测量，确认根因再决定删除 | character_check 显示 9 槽全 Material；鞋顶点 0 个零权重 + feet_with_shoes.png 中两脚穿鞋、无原点白团 | enforced |
| L020 | reproduced | 姿态/换装判据必须在 PIE 里，编辑器视口可能不评估姿势 | 绑定、姿态、换装类判断先 StartPIE 截图；编辑器视口只用于静态摆位 | StartPIE 后截图，角色应为站立姿态 + 同一网格在 PIE 的建角场景中站立（NEXT-SESSION 333-337 的 PIE 截图） | enforced |
| L022 | reproduced | 国服物品模型列与ModList计数不能沿用旧文档 | 国服2025装备模型只用col32到ModList，col3禁止回退；ModList按声明数读取并由角色验收门禁检查 | py Tools/character_source_schema.py --check -> CHARACTER_SOURCE_SCHEMA: PASS + py Tools/character_inventory.py -> ModList entries: 954 | enforced |
| L003 | measured | 用颜色判断衣服，导致反复换贴图 | 先剪影、再块染色、最后 UV；颜色只做最终确认 | Tools/render_silhouettes.py 输出对照表 | documented |
| L004 | measured | 旧 ModList 行号-3 口径已由 L022 取代 | 禁止行号减 3 或 col3 回退；国服 2025 按 L022 的 col32 → ModList 读取 | py Tools/character_source_schema.py --check -> CHARACTER_SOURCE_SCHEMA: PASS | documented |
| L005 | measured | 物品名必须按 GBK 解码二进制表 | 从 ItemList.bin.txt 按 GBK 解码，并与 col32/ModList 交叉核对；col3 只作旧口径对账 | Docs/CHARACTER-PIPELINE.md 物品表 | documented |
| L006 | observed | 改已被网格引用的材质会触发 !IsRooted() 崩溃 | 只新建材质资产再赋槽，不 delete_all_material_expressions 在用材质 | Tools/character_check.py 读回材质类 | documented |
| L008 | observed | 鞋间隙原假设作废：由 L012 的 body01 隐藏解释 | 叠穿保留 body01 内层；不要用 bind 假设解释视觉间隙 | 待补：鞋 bind 检查 | documented |
| L012 | observed | 把 body01 隐藏后，袍摆和鞋之间出现断脚 | 叠穿模型保留 body01 作为内层皮肤/腿，不要整段隐藏；只隐藏会穿模的躯干块 | Saved/Screenshots/body_under_robe.png 与 character_check.py 槽位报告 | documented |
| L014 | observed | mirror audit before swapping assets | check axes, winding, L/R weights, UV before changing assets | — | documented |
| L024 | reproduced | glTF 居中必须同时覆盖网格、IBM 和场景根动画 | 整体平移偏差先比较共享中心；根静态与动画位移必须和网格、IBM 同步。普通 position 与 BONE.v3Offset 冲突时以当前客户端 DLL 的后者为准，不用镜像或阈值掩盖 | py Saved/scratch/check_hair02_fix_regression.py Saved/CharacterExtraction/20261208-162400 -> HAIR02_FIX_REGRESSION: PASS + py Saved/scratch/audit_hair02_cn2025.py Saved/CharacterExtraction/20261208-162400 Saved/CharacterExtraction/20261208-162400/hair02_merged_candidate.gltf -> 8/8 PASS；hair03 同输入 BIN identical | documented |
| L025 | reproduced | 复用已存在材质前必须核对它采样的贴图 | 复用材质前先核对 TextureSample 是不是本次要的贴图；不一致就新建资产，不要原地改已被网格引用的材质。 | 读回材质 TextureSample 名 -> T_m_hair02_rgba + 固定机位截图出现红棕发色，而不是默认灰材质 | documented |
| L026 | reproduced | UV 镜像例外必须逐部件由人同机位确认 | 发型的 U/V 镜像不能按其他发型推广；每个新部件都要单独导出两版、同机位截图、由人指认后再定。 | 导出日志 u-islands: mirrored 35（hair02 镜像）或 19（作者 U） + Saved/Screenshots/hair02_reverted_front.png 与 hair02_ab_hair02.png 逐像素对比 | documented |

### map

| ID | 证据 | 教训 | 规则 | 检查 / 独立验证 | 状态 |
| --- | --- | --- | --- | --- | --- |
| L038 | measured | 导出 glTF 前必须把 D3D 顺时针前面反写为 CCW；绕序与顶点法线相反会让外表面被当背面 | 任何 D3D 源三角导出到 glTF/OBJ 前逐三角反序 a,b,c->c,b,a；数据侧 --verify 必须通过法线·绕序一致性门禁；几何变更后走 reimport 重导 + 材质回绑 + 读回 | py Tools/replica_map_convert.py --verify -> STM_WINDING_NORMAL_AGREE: 194062/194229 (99.91%) / MAP_CONVERT_VERIFY: PASS + UE 读回 replica_map_verify.py -> WINDING_MISMATCH: 0 / MAP_IMPORT_VERIFY: PASS；默认机位截图 Saved/Screenshots/ReplicaMap17_materials_plaza.png(旧) vs ReplicaMap17_winding_fix_plaza.png(新) | enforced |
| L043 | measured | MOD 材质颜色只取 diffuse；客户端不引用 opacity 槽 6（bamboo 三色叶卡亦同） | MOD 材质颜色一律取 diffuse（客户端只采样 diffuse；opacity 槽 6 未被引用）；opacity 字段只决定 masked；diffuse 自带与 opacity 相同的 alpha；不要用 opacity 作 BaseTex，也不要设 bamboo 例外 | py Tools\replica_map_objects.py --verify -> MIC_ASSETS: 21/21 / OBJECTS_VERIFY: PASS；py Tools\replica_map_scatter.py --verify -> MICS: 9/9 / SCATTER_VERIFY: PASS + 独立数据路径：客户端源码 grep（OPACITY 槽引用 0 处）+ PNG 像素统计（alpha/RGB 均值）+ Saved/Screenshots/ReplicaMap17_scatter_{gate,plaza}_before.png vs 修复后截图；objects_plan.json 的 color_source=diffuse | enforced |
| L036 | measured | commandlet 里 get_material_used_textures 返回空，材质贴图读回改用 get_material_expressions | 批量材质脚本在 commandlet 模式下用 get_material_expressions 遍历 TextureSample.texture 做读回；get_material_used_textures 只在编辑器内作辅证 | py Tools\replica_map_materials.py --verify -> MATERIAL_PLAN_VERIFY: PASS + bash Tools/uepy.sh Tools/replica_map_materials.py（编辑器内 pilot/verify）-> MATERIAL_BIND: PASS、GROUND_PROBLEMS: 0 | documented |
| L037 | measured | 同进程删除仍加载的资产会触发 ForceDeleteObjects ensure；先 GC 再删，commandlet 里不删 | 临时验证资产用独立名字；编辑器内先 collect_garbage 再删；commandlet 里不在同进程删刚建/加载的资产，等进程退出后清理 | bash Tools/uepy.sh Tools/replica_map_materials.py -> MATERIAL_BIND: PASS、ASSETS: expected=104 registry=104 extra=0 + commandlet smoke 日志 commandlet_smoke.log -> delete dir -> False 后直接删除残留 _Probe/M_Probe.uasset（进程外文件系统） | documented |
| L039 | measured | UE 方向光 yaw 读回会归一化（215→-145），角度比较必须按 mod 360 | 读回/比较 UE Rotator（yaw/pitch/roll）时用 (a-b) mod 360 取最小差，不直接与原值比较；写 215 读回 -145 是等价的 | bash Tools/uepy.sh Tools/replica_map_lighting.py (mode verify) -> ATMOSPHERE_MISMATCH: 0 / LIGHTING_VERIFY: PASS + UE actor.get_actor_rotation() readback shows yaw -145 for the planned 215 (mod 360 difference 0) | documented |
| L040 | measured | glTF 多 primitive 共享 POSITION accessor 时 UE 顶点数按 primitive 复制（192→576） | 读回/预期 UE 顶点数用 per-primitive POSITION accessor 求和（共享 accessor 会按 section 复制），不要用唯一 accessor 求和 | bash Tools/uepy.sh Tools/replica_map_objects.py (mode verify) -> MESH_ASSETS: 10/10 / OBJECTS_VERIFY: PASS + UE StaticMeshDescription.get_vertex_count 576 = 3 primitives x 192 (pilot readback) | documented |
| L041 | measured | 卡片 glTF 的 UV 底边应是 V=0（旧 OBJ 卡片经 OBJ 导入翻过 V，glTF 导入不翻） | 重做卡片 UV 时按 UE 采样方向显式写：底边 V=0、顶边 V=1；底边淡出用 saturate(V/fade)；不要照抄旧 OBJ 卡片（OBJ 导入会翻 V） | bash Tools/uepy.sh Tools/replica_map_fx.py (mode verify) -> ASSETS: 7/7 / FX_ACTORS: 32 / FX_VERIFY: PASS + Saved/Screenshots/ReplicaMap17_fx_fire.png and _smoke.png after the UV fix (visual) | documented |
| L044 | measured | 摆件 z 用旧验收接地规则 HFL−CONTACT_OFFSET−竹15/草20（全部 121 行）；flags 0x4 只作研究/投影 | 摆件 z = HFL(x, client_z) − CONTACT_OFFSET_CM[stem] − (竹 15 / 草 20)；全部 121 行；不要用 flags & 0x4 或表格 y 决定 z（会把 line 23/125 竹埋掉）；模型原点是最低叶尖；flags 仍记录，0x2 用于 cast_shadow；如需严格按客户端可切回 flags z，但会重新埋掉两丛竹 | py Tools\replica_map_objects.py --verify-inputs -> Z_RULE: HFL - CONTACT_OFFSET - SINK / FLAGS_Z_OVERRIDDEN_ROWS: 9 / CONTACT_OFFSET_ROWS: 94 / BAMBOO_SINK_ROWS: 68 / GRASS_SINK_ROWS: 27 / TRUNK_CONTACT_CHECK: PASS / INPUTS: PASS；--verify -> RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS + 独立来源：Tools/place_objects.py:85-96 CONTACT_OFFSET_CM、:1015 竹/草下沉、:1021 减 offset（最后提交 616dfa8，第 270 节 HFL）+ Saved/Screenshots/bamboo_buried_after.png vs bamboo_buried_before.png（line 125 竹重新出现） | documented |
| L045 | measured | GX_OBJECT 的 EFFECT(0x2) 可见后果是关投影；self-illum 在主渲染路径没有可验证效果 | 客户端 flags & 0x2 (EFFECT) → actor/component CastShadow=false，保留 receive shadow；flags=0 的行保留投影；不要把它当成 self-illum 已实现（Emissive 主路径未上传，pick/zorder 未做）；2 个 smoke CHR 同样带 0x2 但未改 | py Tools\replica_map_objects.py --verify -> SHADOW_MISMATCH: 0 / OBJECTS_VERIFY: PASS；py Tools\replica_map_scatter.py --verify -> SCATTER_SHADOW_OFF: 4 / SHADOW_MISMATCH: 0 / SCATTER_VERIFY: PASS + 客户端两处独立源码：executive.cpp LoadMapScript %x flags + GXObject.cpp:340-348 EnableAsEffect/DisableSendShadow、:342 EFFECT 位判断；以及 Saved/ReplicaMapObjects/17/objects_plan.json 的 flags/cast_shadow 字段与 build/verify 读回 | documented |
| L046 | measured | 模型原点是最低叶尖：竹竿/树干在 15–85 cm 之上，必须减 CONTACT_OFFSET_CM | 摆件 actor 放到 HFL/表格 y 时必须再减 CONTACT_OFFSET_CM[stem]（竹 15/35/50/20、灌木 85、树 70/80），并减竹 15 / 草 20 下沉；模型原点=最低叶尖，不减 offset 会悬空；旧验收常量不是按当前 glTF 重算的 | py Tools\replica_map_objects.py --verify-inputs -> CONTACT_OFFSET_ROWS: 94 / BAMBOO_SINK_ROWS: 68 / GRASS_SINK_ROWS: 27 / TRUNK_CONTACT_CHECK: PASS + 旧 place_objects.py CONTACT_OFFSET_CM + 第 195/265 节人工确认 + bamboo_buried_before/after 截图；以及 121 行 plan 的 contact_offset_cm/category_sink_cm/z_rule 字段 | documented |
| L047 | measured | 旧验收摆件朝向是四元数 yaw 180（(0,1,0,0)）；研究区 axis+angle 0° 与 owner 观感冲突 | 摆件朝向按旧验收四元数：rotation_4 归一化 → Qx*q*Qx⁻¹ → UE yaw；(0,1,0,0)→180°；研究区 axis+angle 值只留 research_yaw_deg；owner 说“反的”先查 yaw 180 与 X 镜像（旧验收 MIRROR_VEGETATION_X=False） | py Tools\replica_map_objects.py --verify-inputs -> ROTATION_RULE: quaternion old accepted / YAW_180_ROWS: 119 / RESEARCH_YAW_DIFF_ROWS: 121 / INPUTS: PASS；--verify -> RERUN_CHANGED: 0 / OBJECTS_PLAN_VERIFY: PASS + 旧 place_objects._object_rotation 代码 + NEXT-SESSION 259 的 yaw 180 表 + 同机位 line 125 截图；以及 121 行 plan 的 rotation/rotation_rule/research_yaw_deg 字段 | documented |

### workflow

| ID | 证据 | 教训 | 规则 | 检查 / 独立验证 | 状态 |
| --- | --- | --- | --- | --- | --- |
| L016 | measured | PIE 开着跑关卡脚本：导入器拒绝运行并留下大量错误日志 | 任何 uepy/level_ops 脚本前先 StopPIE；构建脚本自己也要在开头检查 PIE 并拒绝执行 | bash Tools/log_scan.sh -> RESULT: 0 + StopPIE 后同一命令输出 imported mesh=SK_Character_Replica，character_check TOTAL: OK | enforced |
| L021 | measured | Live Coding success does not refresh the on-disk module that a restart loads | Any change read in a constructor or class default object (asset paths, meshes, clips, class layout) must go through a UBT build before it can be judged after a restart; run build_all.sh --skip-level while the editor is closed | bash Tools/build_all.sh --skip-level -> 'Result: Succeeded'; then restart and run Saved/scratch/probe_scene.py -> actor mesh name matches the source path + Tools/character_check.py reports the mesh at the same path with its slot count | enforced |
| L030 | measured | 官方 USoundExporterWAV 会重写 PCM：导出字节 ≠ 资产存储字节 | 音频核验不要假设官方 exporter 返回存储字节；按实测投影 R 逐字节校验，并写明 R 的碰撞盲区（/x/ in {16384,16385}） | bash Tools/uepy.sh Tools/replica_wav_verify.py -> PCM_MISMATCH: 0 / WAV_IMPORT: PASS + py Saved/scratch/check_projection.py -> projection == probe export: True（离线模型 vs 编辑器导出，不同数据路径） | enforced |
| L031 | measured | PIE 冒烟销毁 AudioComponent：K2 包装要传 object 实参，且绝不能销毁 owner（WorldSettings） | 冒烟测试用 component.destroy_component(component) 清理，不要 get_owner().destroy_actor()；判可播要同时看 stop 前后 is_playing/get_play_state，不能只看某一次为真 | bash Tools/uepy.sh Tools/replica_play_smoke.py -> PLAY: PASS / AFTER_STOP_STOPPED: 467 + Saved/scratch/probe_play_control.py 单条探针 -> is_playing True/PLAYING -> stop 后 False/STOPPED，owner 未被销毁 | enforced |
| L010 | observed | 为清日志反复重启编辑器 | 日志用 log_scan 白名单或自然新会话处理；重启只允许类布局/LiveCoding 失败/打包 | preflight.py workflow gate + py Tools/editor_restart.py --status | documented |
| L011 | observed | 同一问题连续试错，不写测量报告 | 同一层两次没结论就停下，写“卡在哪层/证据/下一步 A/B” | Docs/CHARACTER-PIPELINE.md 五层验收 | documented |
| L023 | measured | 解包清单不能把压缩大小写成文件大小 | 解包报告的大小与 SHA-256 必须逐个从解包后文件重算；结构 VALIDATION PASS 不得掩盖业务 EXTRACTION CONFLICT | py Saved/scratch/validate_hair02_extraction.py Saved/CharacterExtraction/20261208-162400 -> 11 文件哈希一致且 VALIDATION: PASS，同时保留 CONFLICT | documented |
| L027 | measured | 导入器按扩展名选：无后缀 PNG 会被 TextureFactory 静默拒绝 | 批量导入前断言源文件扩展名与工厂支持格式一致；pilot 全失败先查扩展名/工厂，不要先怀疑资产或路径 | Get-ChildItem Saved/ReplicaTexture/png -Recurse -File / Where-Object { .Extension -ne '.png' } / Measure-Object / Select-Object -ExpandProperty Count  # 期望 0 + pilot 12/12 PASS 与官方导出 source mip0 哈希一致 | documented |
| L028 | observed | 导出循环里不要显式 collect_garbage：两次编辑器崩溃 | 长导出/加载循环不要主动 collect_garbage；内存足够就让它增长，崩溃后再按证据定位 | — | documented |
| L029 | measured | UExporter 在 replace_identical=false 时会先读目标文件 | 批量导出把 replace_identical 设 true（或预先说明该警告来源），否则每次首次导出都会留一条 LogStreaming 警告并卡住日志门禁 | bash Tools/log_scan.sh  # 期望 RESULT: 0 | documented |
| L032 | measured | 打包版截图要等 shader 预热：12 s 会拍到白屏+HUD，30 s 才是真实场景 | 判定打包版渲染是否正常，至少给 30 s 预热（或先看是否仍在编译 PSO/shader）；不要把第一次截图的白屏当成渲染失败，也不要用它当通过证据。 | powershell -File Tools\VerifyPackage.ps1 -Config Shipping -StartDelaySeconds 30 -> Pkg_Run.png 有场景与 HUD + 两次运行看的是同一个 exe（pid 不同），唯一变量是 StartDelaySeconds；12 s 与 30 s 截图并存于 Saved/Screenshots/Pkg_Run_first.png 与 Pkg_Run.png | documented |
| L033 | measured | 编译失败先读第一条 error：末尾的 Printf C7595 只是级联，不是根因 | 编译失败先 `Select-String 'error C'` 列全部错误并从第一条读；尾部的模板/格式串报错默认当级联，除非第一条就指向它。 | Select-String -Path Saved\Logs\package_build_game.log -Pattern 'error C' -> 第一条是根因类型 + Editor target 的 Live Coding 两次都成功（WITH_EDITOR=1），说明被 guard 的代码本身没坏 | documented |
| L034 | measured | pre-commit 钩子与 AGENTS 不一致：实际只跑 audit_workflow，不跑 preflight | 改门禁或钩子时以 Tools/install_hooks.sh 为准；改完必须重跑 bash Tools/install_hooks.sh 并读回 .git/hooks/pre-commit，不要假设旧钩子已更新 | grep -c preflight .git/hooks/pre-commit -> 1 | documented |
| L035 | measured | 编辑器内批量导入/保存会生成缩略图，量大时 GPU 崩溃；全量走官方 commandlet | 批量导入/保存先在编辑器内跑 ≤12 条 pilot；超过 pilot 规模的全量导入/保存用官方 commandlet（UnrealEditor-Cmd -run=pythonscript），不在 GUI 编辑器中批量保存。 | bash Tools/uepy.sh Tools/replica_model_verify.py -> MODEL_IMPORT: PASS（MISSING 0 / RERUN_CHANGED 0） + Saved/Crashes/UECC-Windows-17D7C9D946DDD1E5DC2229BCD87494ED_0000 的 CrashContext.runtime-xml 记 CrashType=GPUCrash；与 commandlet 输出（不同工具/数据路径）对照 | documented |
| L042 | measured | 编辑器内 run_python 以 __name__=__mcp__ 执行：脚本入口必须同时接受 __mcp__ | 通过 Tools/uepy.sh（run_python）执行的脚本，入口用 if __name__ in ('__main__', '__mcp__')，__mcp__ 时不 raise SystemExit，否则 exec 不进入 main | Select-String -Path Tools\replica_map_scatter.py -Pattern 'if __name__ in' -> 有匹配；bash Tools/uepy.sh Tools/replica_map_scatter.py -> SCATTER_VERIFY: PASS + Content/Python/lingxujie_tools/level_ops.py run_python 设 namespace={'__name__':'__mcp__'} 并捕获 SystemExit 返回 EXIT（不打印 buffer） | documented |

## 重复错误升级

同一 area 出现两条以上 `enforced` 教训时，`stats` 会提示；
第三条同类错误必须升级为硬规则或新增机器检查，不能只写文档。
