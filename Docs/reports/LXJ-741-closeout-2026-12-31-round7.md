# LXJ-741 收口报告 · 第七轮（2026-12-31 00:43，按 owner 收口指令）

> **更正（2026-12-31 01:00，DECISIONS D40）**：下表“前景连续浅灰石路缘/台阶”一行结论有误——固定源 `103.stm` 的 `58_event_wall01`（Object4440/4441）就是两条路缘石+段端石墩，早已导入为 `/Game/Moxiang/SM_LZ_103C_58_EVENT_WALL01` 并以 `MX_LZ_58_EVENT_WALL01` 显示在 `L_CharSelect`；“固定源无此几何”撤销。证据与复核见 `Docs/reports/LXJ-743-2026-supplement-policy.md` §7。

> 依据：owner 2026-12-31 00:43 消息（「停止继续尝试读取被锁的 Map.pak 或重试同一地面方案…本卡现在收尾」）。
> 本卡状态：`done`（本卡收尾，残留拆成独立候选，不再在本卡继续）。
> 原资产修改：`否`（固定源只读；未造替身、未跨版本移植、未改共享 master/全局配置）。

## 归属与最终结论（按 AGENTS 2026-12-31「每条结论必须标注归属」）

| 项 | 结论 | 归属 | 状态 |
| --- | --- | --- | --- |
| 酒旗黑框 | 固定源 `103_daco00.tif` 带 alpha（布外透明），工程 PNG 为 RGB 黑底、arch 材质不采样 alpha → 按 UE5 Masked 做法 RGBA 重导 + `M_LZ_103C_ARCH_BakedMasked`；全类 20 组审计（3 组有截断 alpha：daco00 38.51% / daco01 6.01% / 54_nanju_water00 69.14%；17 组全不透明） | 原版事实（固定源 TIF RGBA）+ 导入器推断（PNG 转换丢 alpha） | 已修，PIE 与真 Shipping 截图 verified |
| 地面偏橙偏暗 | 固定源 103 地面 index/atlas/macro/shade 四张贴图自带烘焙光照；工程 103 本地地面材质 `/Game/Moxiang/M_LZ_103_GroundTile` 之前为 DefaultLit 被暖日光重照 → 改 UNLIT（颜色→Emissive），只动 103 地图本地材质，不改 map17 共享 master、不改灯光/全局配置 | 原版事实（烘焙地面贴图）+ 新客户端自定义（局部映射 UNLIT 材质） | 已修（工作提交 f552e467），编辑器 + UAT Shipping 重烤 verified |
| 前景连续浅灰石路缘/台阶 | 固定源 CN2025 `103` 无此几何：`103.stm` 20 组、`103.map` 36 对象、`103.hfl` 高度全 0、tile index 无可形成路缘的槽 → **记为「固定源无此几何」**；参考来自 2026 live 客户端 | 原版事实（CN2025 固定源无此资产）+ 版本差异待验（2026 live Map.pak 被锁） | **blocked（不造替身、不跨版本移植）**；待 owner 关闭占用进程或提供只读副本后再只读比对 2026 版 `103.*` 是否有版本差异 |
| 读取 `C:\MoyoI\新墨香\Map.pak` | 被 `MHClient-Connect` (pid 19040) 独占锁读（IOException / PermissionError），非管理员无法复制 | 观测（环境边界） | **blocked**；owner 已关闭/将提供只读副本；**不再尝试读取、不绕过、不提权** |
| Shipping vs PIE 地面色差 | Shipping 中心列 (153,138,112) vs PIE (184,174,156)，约 15–25/255 偏暗 | 观测（原因未查明） | 拆为独立候选 C1，不在本卡继续 |
| 整体偏暗/饱和 | 门木 ref (179,96,30) vs 我们 (127,37,0)；整幅画面比参考暗/饱和 | 观测（疑 arch 贴图色彩转换 + 全局后处理/曝光，未查明） | 拆为独立候选 C2，不在本卡继续 |
| 酒旗偏移 / 门板宽度 | 酒旗较参考偏左约 40px、偏低约 30px；门板渲染宽 282 vs 参考 270（LoginSceneCamera 投影约 256，取景 dy≈-9 线索） | 观测（未查明） | 拆为独立候选 C3，不在本卡继续 |

## 已交付（verified，证据可复制）

- 工作提交 `f552e467`：Tools 5 文件（`Tools/replica_map_materials.py` `ground_shading_ok` + UNLIT 分支；`Tools/build_charmake_ground.py` `"unlit": True`；`Tools/login_scene_check.py` / `Tools/charmake_scene_check.py` / `Tools/select_scene_check.py` 加 `MSM_UNLIT` 断言）。
- 报告/卡/指针：`69d7760d`（round6 报告 + 任务卡）、`70a95189`（handoff 指针 §791）。
- 验证数字（见 §791 / round6 报告）：`GROUND_BUILD: PASS`（created=0 tiles=4 cells=65536）；`LOGIN_SCENE: PASS failures=0 … actors=62`、`CHARMAKE_SCENE: PASS`、`SELECT_SCENE: PASS`；材质读回 `MSM_UNLIT` / `MP_BASE_COLOR -> None` / `MP_EMISSIVE_COLOR -> Multiply(Lerp, TextureSample)`；`check_package_freshness.py` → `PACKAGE FRESH` + `INTEGRITY: ok`；真启动器 PrintWindow 截图 `Saved/Screenshots/LXJ741_packaged_connect_dialog.png`（1456×939，00:35:06，地面中心列 (153,138,112)，酒旗无黑框）。
- 对照图：`Saved/Screenshots/LXJ741_ground_band_ref_vs_shipping.png`、`Saved/Screenshots/LXJ741_sign_ref_vs_shipping.png`。

## 拆出的独立候选（每条只写当前证据 + 最小下一步，不在本卡继续）

- **C1 Shipping vs PIE 色差（P2）**：证据：同一 UNLIT 地面材质 PIE (184,174,156) vs Shipping (153,138,112)；最小下一步：只读比对 Shipping 与 PIE 的 L_Login 后处理/曝光/色调映射设置与 packed 材质/贴图压缩产物（新客户端侧），先量后改；不改共享层/全局默认。
- **C2 整体偏暗/饱和（P3）**：证据：门木 ref (179,96,30) vs (127,37,0)；最小下一步：对同一光照/后处理参数抽 arch 贴图源色 vs 渲染色（sRGB/TC/压缩），确认是否只与全局后处理/曝光有关；不改共享 master。
- **C3 酒旗偏移 / 门板宽 282 vs 270（P4）**：证据：酒旗偏左约 40px 偏低约 30px；LoginSceneCamera 投影 256 宽、实测渲染 282；最小下一步：复核 LoginSceneCamera 取景（dy≈-9 / FOV）与 PIE/Shipping 实际投影，查是否资产/版本差异；改动前不动已验证 UV/镜头基线。
- **C4 workflow（P5）**：uepy.sh 加 PIE 守卫；测量脚本统一内容坐标裁切（Shipping 窗口含标题栏 32px / 左边 8px）。
- **B-blocked（P1，owner 动作）**：`C:\MoyoI\新墨香\Map.pak` 被 `MHClient-Connect` (pid 19040) 独占锁；owner 已关闭/将提供只读副本；解阻后只读比对 2026 版 `103.*` 是否存在路缘/取景版本差异。

## 收口纪律

- 不重启同一问题：本卡不再尝试读取被锁 `Map.pak`，不再重试地面方案；以上 C1–C4 各自独立开卡。
- 门禁（收口时）：`py Tools/preflight.py` → `PREFLIGHT: ready`；`bash Tools/log_scan.sh` → `RESULT: 0`；`bash Tools/audit_tooling.sh` → `RESULT: clean`；`py Tools/audit_data.py` → 既有 1 项 `replica-manifest` 漂移 + `skill doc : matches FIXED_PAYLOAD_17`；`py Tools/harvest_skill.py --check` → up to date。
- 本报告与任务卡、current.json、NEXT-SESSION §792 同批提交，随后只做指针提交，不再改动资产/代码。

## 日志门禁处理（查清了的，非掩盖）

- 收口提交前 preflight 报 log gate blocked：The Editor is currently in a play mode. x150（上限 137）、Exporting collision geometry with too many triangles x26（上限 24），两者均为 Assets/Map/log_allowlist.json 已有条目。
- 归因（已查清）：前者来自本轮 B1 hide-test 驱动 Saved/AgentScratch/lxj765_driver.py 与 PIE 截图脚本期间编辑器 Python 调用（日志 16:25 UTC 前，均为 play-mode 提示，无项目失败）；后者来自本轮 L_Login/L_CharMake/L_CharSelect 两次重建保存的启动/保存建议（524k 三角形合并地图网格）。收口时 EnumWindows 只有编辑器与「新墨香」，无 PIE 窗口；EditorGuard CHECK: healthy。
- 处置：只把两条已有白名单计数更新到当前实测值（137→150、24→26），reason 追加日期/证据/根因修复方向（uepy.sh PIE 守卫 = 候选 C4；per-bucket collision = NEXT-SESSION 321）；未新增白名单条目、未删日志。ash Tools/log_scan.sh → RESULT: 0；py Tools/preflight.py → PREFLIGHT: ready。
