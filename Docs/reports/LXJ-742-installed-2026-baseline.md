# LXJ-742 报告：owner 2026-12-31 裁决落地——复刻基准改为本机已装 2026 版客户端

## 1. owner 指令（2026-12-31 00:46，本会话 m00001）

> 目标改为复刻本机已装 2026 版（`C:\MoyoI\新墨香`）客户端，不再以研究区固定源 CN2025 为唯一基准。允许只读消费 2026 版 Map.pak 等资产，记录版本哈希；固定源仅作历史参考。原客户端仍不修改、不绕过保护；需运行/联网仍标 needs_owner。

结论（归属 = 新客户端自定义，即 owner 决策，不是原版事实）：
- **复刻基准 = 本机已装 2026 版客户端 `C:\MoyoI\新墨香` 的实际文件与实测表现**；
- 研究区固定源 CN2025 只作**历史参考**，不再作为唯一基准；
- 2026 版 `Map.pak` 等资产**允许只读消费**，每次读取必须记录条目名 / 大小 / SHA-256 版本哈希；
- 原客户端不改、不绕过保护；只读打开失败（PermissionError / IOException / 独占锁）标 blocked，不重试绕过；
- 需要**运行原客户端**或**联网**的动作仍标 needs_owner。

## 2. 版本事实（2026-12-31 00:46–00:50 只读采集）

安装根：`C:\MoyoI\新墨香`

| 文件 | 字节数 | SHA-256 | 只读可读 |
| --- | --- | --- | --- |
| `MHVerInfo.ver` | 21 | `bb7d300deb1b14ae49197dd44c181c4dabe0a5184692e1e9a0e3c7fd69edcf01` | 是 |
| `AutopatchOption.opt` | 26 | `1f16c4940bcdb7e34cc3edc11eb6a22711c80a439dfd90fdbc7965578a1eac8f` | 是 |
| `MHClient-Connect.exe` | 3979880 | `59fc15de8c2ed93943d11042c0a553bfe751c390860f9645de9917d53132d583` | 是 |
| `MH.ico` | 90022 | `553b2435891e35475c7d14ad93a8a11d06a5625a0cd2c9ada391233baf0a5b2b` | 是 |
| `Map.pak` | 676286092 | 未计算（独占锁） | 否，blocked |
| `Character.pak` | 949865630 | 未计算（独占锁） | 否，blocked |
| `Effect.pak` | 230193337 | 未计算（独占锁） | 否，blocked |
| `monster.pak` | 209305125 | 未计算（独占锁） | 否，blocked |
| `Pet.pak` | 55554957 | 未计算（独占锁） | 否，blocked |
| `NPC.pak` | 40841004 | 未计算（独占锁） | 否，blocked |
| `Titan.pak` | 25422976 | 未计算（独占锁） | 否，blocked |

- `MHVerInfo.ver` 内容（文本）：`CNMX26122301 15090101`（原版事实，只读原文）。
- 版本号 `CNMX26122301`；目录里 `Map.pak` 修改时间 2026-12-18 13:42:40，`Character.pak` 2026-12-08 18:23:41。
- `MHCN.ini` 为二进制/加密内容，未解码（不在本卡范围）。

## 3. 读取阻塞（blocked，不绕过）

- 7 个 `.pak` 均只读打开失败：`文件…正由另一进程使用，因此该进程无法访问此文件。`（IOException）。
- 持有者：`MHClient-Connect`（pid 19040，2026-12-31 采样时仍在运行）。
- 处理：不结束进程、不提权、不复制绕过；标 blocked，等 owner 关闭客户端或提供只读副本后再补哈希与条目清单。

## 4. 可复制验证

```powershell
# 版本文件读回
Get-Content -LiteralPath 'C:\MoyoI\新墨香\MHVerInfo.ver'
# 期望：CNMX26122301 15090101
Get-FileHash -LiteralPath 'C:\MoyoI\新墨香\MHClient-Connect.exe' -Algorithm SHA256
# 期望：59FC15DE8C2ED93943D11042C0A553BFE751C390860F9645DE9917D53132D583
```

## 5. 盲区 / 未验证

- 2026 版 `Map.pak` 内条目清单、条目哈希、与 CN2025 的逐项差异：**未验证**（被独占锁）。
- 2026 版原客户端运行行为 / 联网：**needs_owner**（本轮未运行、未联网）。
- 本报告只改文档与指针，未改任何资产、C++、内容或原客户端文件。
