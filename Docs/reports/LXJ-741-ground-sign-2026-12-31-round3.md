# LXJ-741 地面差异续查 · 第三轮（2026-12-31）

状态：**ground blocked（硬阻塞：读不到已装客户端的 103 地图数据）**；未重烤 Shipping（本轮无资产变更）。

## 归属

- 原版事实：已装客户端 `C:\MoyoI\新墨香\Map.pak` 大小 676,286,092 字节，mtime 2026-12-18 13:42:40（`Get-Item`）。
- 原版事实（研究区保存的固定源清单）：`C:\Users\tk\Desktop\moxiang-study\Docs\source-manifest.json` 中 `Map.pak` 大小 637,009,180 字节、sha256 `35ef6454d64eaa1c1edd3362e9571ca209327793d5e64c18a3d10ba4942d6899`、4381 条。
- 导入器事实：项目 `Assets/Moxiang/tiles103/` 与 `Assets/Moxiang/ue_import/103_*` 的数据源为研究区 `extracted/Map/103.hfl`（1,184,392 B，sha256 前缀 `60333632DC332672`）、`103.stm`（1,963,870 B，`44206AA07B188705`）、`103.vch`（1,115,136 B，`95A7A6D549D5CD07`）、`103.map`（5,577 B），即来自 637,009,180 字节那份固定源 Map.pak 的提取物。
- 推断（未验）：已装客户端 Map.pak 与固定源提取用的 Map.pak **不是同一份文件**（大小差 39,276,912 B），已装客户端的 103 地图载荷（103.hfl/103.stm/103.vch 等）可能不同，这能同时解释参考地面外观（浅灰石板 + 花瓣状斑块 + 连续石路缘）与我方（floor01 粉色 cobble、无路缘、整体约 9px 纵向偏移）的差异；但**因读不到已装 Map.pak，未验证**。

## 阻塞证据（只读，未绕过、未提权、未改原包）

- Python（研究区只读工具 `Tools/pak.py` `scan_pak` 打开 `C:\MoyoI\新墨香\Map.pak`）：`PermissionError: [Errno 13] Permission denied: 'C:\\MoyoI\\新墨香\\Map.pak'`。
- .NET `File.Open(..., FileMode.Open, FileAccess.Read, FileShare.Read)`：`IOException: 文件"C:\MoyoI\新墨香\Map.pak"正由另一进程使用，因此该进程无法访问此文件。` → 文件被另一进程锁定（很可能是正在运行的原客户端/启动器），不是 ACL。
- 已装客户端根目录、`MHCN.ini`/`MHVerInfo.ver`、`Resource/Map`（103.ttb 等）可读；`Resource/Map/103.ttb` 解析为 1024×1024 uint16 全 0（distinct=1，全 0），不是地面 tile 图；`Map103.bmhm` 为压缩容器，语义在固定源研究中仍为 open，未解码。
- 按 AGENTS 2026-12-31 规则 4：`PermissionError`/保护边界标 `blocked`，不绕过、不提权、不修改原包。**需要 owner**：关闭正在占用 Map.pak 的进程（或提供一份只读副本），以便只读提取/核对已装客户端的 103.* 载荷。

## 本轮排除的假设（均为离线预测，不改资产）

- `Saved/AgentScratch/lxj821_predict.py`：按当前相机模型（eye (19621.267,-896.823,419.001) UE cm、yaw -98.946、pitch 5.916、水平 FOV 50.648、1440×900）对参考带 content y784..827 做 CPU 射线预测，detail/macro/fade 三种模式 mean ≈ (179,155,147)/(184,155,149)/(179,155,147)，与参考带均值 (~186–190,155–158,151–153) 接近，但 NCC ≈ 0（-0.0022 / 0.0 / -0.0022）。
- `lxj823_scale.py`：对 detail tile 尺度 1/2/3/4/6/8 重复搜索 NCC 均 ≈ 0（0.0041 / 0.0078 / -0.0345 / -0.0059 / -0.0101），全视场 index 采样到唯一 slot=1（63360 px）、方向正常。
- `lxj822_flipcheck.py`：`ground_103_index.png` 正常方向 (z=18..24, cols 88..102) 全 1；v-flip/transpose 全 0；macro 色 normal (184,155,149) vs vflip/transpose (134,131,116) → 方向正确。
- 结论（hypothesis）：若已装客户端与提取源同版本，floor01 tile 在可见带任何尺度/方向都不可能呈现参考的「大块浅灰紫石板 + 稀疏粉色花瓣状斑块」；更支持版本差异假设（待 Map.pak 可读后验证）。

## 工作区清理

- 上轮 Unlit 实验遗留的 5 个未提交源码修改（`Tools/build_charmake_ground.py`、`Tools/charmake_scene_check.py`、`Tools/login_scene_check.py`、`Tools/select_scene_check.py`、`Tools/replica_map_materials.py`，其中地面资产已还原为 `MSM_DEFAULT_LIT`，见 `Saved/AgentScratch/lxj819_verify_mat.txt`）本轮已 `git checkout --` 还原，工作区恢复干净、与资产状态一致。未新增资产或代码改动。
