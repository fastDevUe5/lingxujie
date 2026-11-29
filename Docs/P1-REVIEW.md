# P1 验收包（兰州城收尾）

> **状态：2026-11-29 重出，待人点头。** 点头后才进 P2 角色。
> 上一版（2026-11-27，130 actors）已作废：那一轮之后摆件原点、矮竹几何、桶材质、火焰/烟都改过。
> 重出原因与改动见 `Docs/NEXT-SESSION.md` 第 273 节。

## 1. 九个固定机位（一条命令重出）

```powershell
powershell -ExecutionPolicy Bypass -File Tools\capture_cameras.ps1
# 期望最后一行：cameras: 9 ok, 0 failed
```

机位表：`Assets/Map/cameras.json`（位置写死，前后两版可逐像素对比）。
**截图只取 `captureTransform`，不动编辑器里人自己的相机。**

| 机位 | 看什么 | 文件 |
| --- | --- | --- |
| 01_plaza | 广场、红牌坊（默认观察位） | `Saved/Screenshots/cam_01_plaza.png` |
| 02_gate | 城门近景 | `cam_02_gate.png` |
| 03_street | 牌坊 + 城墙 + 街边物件 | `cam_03_street.png` |
| 04_back | 广场回望：民居、柴垛、山体 | `cam_04_back.png` |
| 05_lights | 17 盏数据灯的区域（灯池） | `cam_05_lights.png` |
| 06_aerial | 俯视：城、城墙、城外山道 | `cam_06_aerial.png` |
| 07_road | 街口斜看：牌坊、民居、竹林 | `cam_07_road.png` |
| 08_fire | **火盆近景**（火苗形状、盆口对位） | `cam_08_fire.png` |
| 09_smoke | **烟柱**（佛慈堂前院的香炉） | `cam_09_smoke.png` |

## 2. 这一版场景里有什么（可复制的核对）

```
audit_scene.py → RESULT: PASS
actors 288 | MX_LZ_ 96 | MX_OBJ_ 121 | 点光 17
空槽 0 | 隐藏 0 | 被埋 0 | WorldGrid 0 | masked 该抠没抠 0

audit_fx.py → RESULT: PASS
火盆 10 点 | 火焰卡 30 | 独立灯焰 1 | 烟 2
火焰 60x120 cm（帧 1:2）| 烟 210x593 cm（titan_smoke.mod 包围盒）
```

`audit_data.py`：贴图 85 张、V 翻转豁免只 `jp_light00` / `n_grass_002`、地面烘焙四张齐、白名单与数据一致。

## 3. 和上一版（2026-11-27）的差别

| 项 | 上一版 | 现在 |
| --- | --- | --- |
| actor 数 | 130 | **288**（96 桶 + 121 摆件 + 17 灯 + 火/烟 + 地形/天空/玩家/音乐） |
| 摆件 | 未放 | 121 个，原点=表格坐标，高度场贴地 |
| 火焰 | 无 / 白绿光团 | 橙黄火苗，30 张卡（贴图 `skull_flame01`） |
| 烟 | 无 | 2 张 210×593 cm 烟柱（贴图 `smoke`） |
| 04_back | 站在角色占位物里 | 抬高到 4200、东移 300 cm，占位物退到画面底边 |
| 编辑器图标 | 灯泡/灰球/绿箭头挡画面 | 已隐藏（`Tools/hide_editor_icons.py`，37 个组件） |

## 4. 已知问题 / 未做

| 项 | 说明 |
| --- | --- |
| 角色是占位物 | `MX_CHARACTER` 仍是蓝色方块（04_back 底边能看到），P2 处理 |
| 烟偏淡 | 现为"灰白细柱"（opacity 6.0 / 亮度 0.50）；卡片按 `.mod` 比例放大到 1.3× 才在远景看得见（第 274 节） |
| 灯光偏色 | 17 盏数据灯是 `FF96FF96`（偏青绿），是否调色由人定 |
| 相机图是编辑器视口 | 干净无 UI，但**编辑器视口不渲染 Niagara**（PIE 内正常），所以火看的是面片；PIE 高清图等 P2 |
| 走一圈 | 未做，"传送后站得住"已验证（上一版第 3 节），沿路走一圈放到 P2 之后 |
| 雾 | 近似：客户端线性雾 → UE 指数雾 |
