# LXJ-741 登录场景地面差异 · 第六轮（2026-12-31 凌晨）：103 地面材质改 UNLIT（新客户端侧局部映射）+ 真 Shipping 复验

> **更正（2026-12-31 01:00，DECISIONS D40）**：本文件“固定源没有石路缘几何”的结论有误——固定源 `103.stm` 的 `58_event_wall01`（Object4440/4441）即两条路缘石+石墩，已导入为 `MX_LZ_58_EVENT_WALL01` 显示在 `L_CharSelect`；见 `Docs/reports/LXJ-743-2026-supplement-policy.md` §7。

状态：**A 酒旗黑框已修并真 Shipping 复验（verified）；B 地面偏橙已修并真 Shipping 复验（verified，残差列在下）；前景浅灰石路缘仍 blocked（固定源无此几何 + live Map.pak 被占用）**。工作提交 `f552e467`。

## 归属（按 AGENTS 2026-12-31 原资产约束）

- **原版事实**：固定源 103 地面 4 张贴图（`103.hfl` 256×256 格 200cm、`Tile_58_00/103_floor01..03`、`ground_103_index/atlas/macro/shade`）已带烘焙光照（macro/shade）；103.stm 20 组 arch、103.map 36 对象、hfl 高度全 0 —— **没有石路缘几何**。live 客户端 `Map.pak` 被运行中的 `MHClient-Connect` 进程锁定（IOException / PermissionError），本轮未读、不绕过。
- **新客户端自定义（局部映射）**：`/Game/Moxiang/M_LZ_103_GroundTile` 由 DefaultLit 改为 **UNLIT**（颜色 → Emissive），只影响 103 地图本地地面材质；**不改**固定源资产、**不改** map 17 的共享 master `/Game/Replica/M_Map17_Ground`，不改灯光/后处理/全局配置。
- **导入器推断**：103 tile/macro/shade 已是烘焙光照结果，DefaultLit 再受本工程暖日光重照 → 暗橙棕。

## 改动（工作提交 f552e467）

| 文件 | 改动 |
| --- | --- |
| `Tools/replica_map_materials.py` | 新增 `ground_shading_ok(material, want_unlit)`；`make_ground_material` 读 `plan["ground"]["unlit"]`：为真时 `shading_model=MSM_UNLIT` 且 `colour → MP_EMISSIVE_COLOR`（不再接 BaseColor/Roughness）；幂等判定兼查着色模型 |
| `Tools/build_charmake_ground.py` | `build_plan()["ground"]["unlit"] = True`（103 本地地面材质） |
| `Tools/login_scene_check.py` / `Tools/charmake_scene_check.py` / `Tools/select_scene_check.py` | ground material 检查追加 `shading_model == MSM_UNLIT` |

## 验证（可复制命令 + 期望输出）

1. 材质读回（编辑器内 `bash Tools/uepy.sh Saved/AgentScratch/lxj801_mat_inspect.py`）：
   `shading_model <MaterialShadingModel.MSM_UNLIT: 0>`；`MP_BASE_COLOR -> None`；`MP_EMISSIVE_COLOR -> MaterialExpressionMultiply_* inputs=MaterialExpressionLinearInterpolate,MaterialExpressionTextureSample`。
2. 构建（`bash Tools/uepy.sh Saved/AgentScratch/lxj802_reload_ground.py`）：
   `GROUND_BUILD: PASS`（textures created=0 material created=0 tiles=4 cells=65536；terrain material set, level saved=True）。
3. 三场景检查（`bash -c "source Tools/env.sh >/dev/null 2>&1; source Tools/uepy.sh Tools/<check>.py"`）：
   `LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode arch=20/20 props=36/36 lights=4 camera=LoginSceneCamera(PLAYER0) actors=62`；
   `CHARMAKE_SCENE: PASS failures=0`；`SELECT_SCENE: PASS failures=0`。
4. PIE 截图 `Saved/AgentScratch/lxj781_pie_ground_unlit.png`（内容 1440×900）：地面中心列 (720,808/812/816) = (183,172,157)/(184,174,156)/(184,171,157)。
5. 真 Shipping 复验：UAT 重烤（`Tools/Package.ps1 -Config Shipping -NoEditorBuild`）→ `py Tools/check_package_freshness.py` 期望 `PACKAGE FRESH` → 启动器驱动 `Saved/AgentScratch/lxj800_launcher_drive_pw.py`（PrintWindow）截图 `Saved/Screenshots/LXJ741_packaged_connect_dialog.png`（1456×939，含标题栏 32px、左 8px）。画面：酒旗白布无黑框；地面中心列 (720,808/812/816)=(151,136,109)/(153,138,112)/(163,128,110)（旧 Lit 包 (191,148,100)，参考 (176,154,145)）。同图 arch 像素（门木 (127,37,0)、左柱 (58,44,24)、马 (123,94,45)、天空 (25,115,181)）与 PIE 几乎一致 → 相机/几何一致。
6. 对照图：`Saved/Screenshots/LXJ741_ground_band_ref_vs_shipping.png`（上=参考内容行 770–830；下=Shipping 内容行 770–830）；`Saved/Screenshots/LXJ741_sign_ref_vs_shipping.png`。
7. 最终重烤（00:34:36 paks，UAT `-NoEditorBuild`，exit 0）→ `PACKAGE FRESH`（newest in Content 00:32:54，by 1.7 min）+ `INTEGRITY ok`；复跑启动器驱动 `lxj800_launcher_drive_pw.py`：`PRINTWINDOW ok=1 rect=(552,215,1456,939)`，`LXJ741_packaged_connect_dialog.png` 00:35:06 1970777 B（这次点击命中了「连接」按钮，画面正是连接对话框），中心列地面 (720,808/812/816)=(151,136,109)/(153,138,112)/(163,128,110) 与旧包读数一致。

## 结论与残差（诚实边界）

- 地面**偏橙根因已证实并修复**：UNLIT 后地面从暗橙棕 (191,148,100) 变为浅灰粉石板 + 粉花瓣（PIE (184,174,156) ≈ 参考 (176,154,145)）。
- 残差 1：**Shipping 画面地面比 PIE 暗约 15–25/255**（(153,138,112) vs (184,174,156)）；未查明（疑烘焙/着色后端差异），不影响已是浅灰粉事实。
- 残差 2：**前景连续浅灰石路缘/台阶**参考有、我方无 —— 固定源 103.stm/map/hfl/index 都不含该几何，live `Map.pak` 被 `MHClient-Connect`（pid 19040）锁定不可读 → **blocked**（需 owner 关闭占用进程或提供只读副本；不得造替身、不得跨版本移植）。
- 残差 3：参考与整幅画面相比仍偏暗/饱和（门木 ref(179,96,30) vs 我方 (127,37,0)）—— 这是 arch UNLIT 贴图色彩 + 全局后处理/曝光层面，未改（共享/全局配置本轮不动）；酒旗相对参考偏左约 40px/偏低约 30px 与门板渲染宽 282 vs 参考 270 仍**未查明**（相机/取景 dy≈-9 线索见 round5）。
- 盲区：未对 103 其它场景做重拍视觉回归（仅三 check + L_Login PIE）；未验证 Shipping 与 PIE 色差来源。

## 下一步（优先级）

1. owner：关闭占用 `C:\MoyoI\新墨香\Map.pak` 的进程（或给只读副本）后，只读比对已装 103.* 与固定源版本差（石路缘、透视差异）。
2. 新客户端侧：查 L_Login 后处理/曝光/光照（仅 L_Login 独立配置，不改共享）解释 Shipping vs PIE 与整体偏暗。
3. 再评估酒旗/门板像素偏移（相机 dy、FOV）与 arch 色调。

## 收口（2026-12-31 00:43 owner 指令）

- 本卡收尾：固定源 CN2025 103 无连续灰石路缘几何 → **记为「固定源无此几何」**；不造替身、不跨版本移植。
- C:\\MoyoI\\新墨香\\Map.pak 被 MHClient-Connect (pid 19040) 独占锁 → **blocked**；owner 已关闭/将提供只读副本，解阻后再只读比对 2026 版 103.* 是否有版本差异；不再尝试读取、不绕过、不提权。
- Shipping/PIE 色差、整体偏暗饱和、酒旗偏移/门板宽 282 vs 270 拆成独立候选，不在本卡继续；证据与最小下一步见 Docs/reports/LXJ-741-closeout-2026-12-31-round7.md 与 NEXT-SESSION §792。
