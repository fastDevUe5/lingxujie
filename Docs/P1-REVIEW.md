# P1 验收包（兰州城收尾）

> 状态：**四步全部完成，待人点头。** 点头后才进 P2 角色。
> 日期：2026-11-27 ｜ 提交：见 `git log`（P1.1 `2e5166c`、清理+P1.2 `0843c30`、P1.3/1.4 见最新提交）

## 1. 六张固定机位图（`Tools\capture_cameras.ps1`）

机位表：`Assets/Map/cameras.json`。一条命令重出全部六张，位置固定，可前后对比。

| 机位 | 看什么 | 文件 |
| --- | --- | --- |
| 01_plaza | 广场、红牌坊 | `Saved/Screenshots/cam_01_plaza.png` |
| 02_gate | 城门近景 | `Saved/Screenshots/cam_02_gate.png` |
| 03_street | 牌坊 + 城墙 + 街边物件 | `Saved/Screenshots/cam_03_street.png` |
| 04_back | 广场回望，建筑与山体 | `Saved/Screenshots/cam_04_back.png` |
| 05_lights | 17 盏灯的区域（灯池） | `Saved/Screenshots/cam_05_lights.png` |
| 06_aerial | 俯视：城、城墙、地形 | `Saved/Screenshots/cam_06_aerial.png` |

## 2. 日志证据

```
lights: 17 of the map's own list
fog: 0.42 0.95 0.98 colour, density 0.00009 (map end 33000 cm)
music S_bg_login auto True
Done. 130 actors
```

## 3. 可走性（P1.3，PIE 传送 + 站立 2 s）

| 点 | 坐标 | 站立后 Z |
| --- | --- | --- |
| 广场 | 8950, -6200 | 3766.1 |
| 城门前 | 9300, -6200 | 3800.3 |
| 街道 | 10500, -6200 | 3803.1 |
| 广场西 | 8000, -6200 | 3821.6 |
| 灯区 | 12932, -12915 | 3576.3 |
| 城外 | 6000, -3000 | 3844.2 |

全部站在地面上，没有穿地（穿地会掉到 -40000 一类的值）。
⚠️ 这是“传送后站得住”，还没做“沿路走一圈”；真正走一圈放到 P2 角色能动之后。

## 4. 几何未变

`level_stats`：`actors=130 static_meshes=97 triangles_lod0=589028 materials=97 nanite=0 simple_collision=0`
（清理前 98 / 589,965，差的是删掉的雕像。）

## 5. 已知问题 / 未做

| 项 | 说明 |
| --- | --- |
| 相机图是编辑器视口 | 带编辑器网格/原点 gizmo；PIE 高清图等 P2 角色可用后再替换 |
| 雾是近似 | 客户端线性雾 → UE 指数雾，`fog_start` 表里是乱码没用 |
| 走一圈 | 未做，P2 之后补 |
| 灯光观感 | 灯池偏绿（数据灯色 `FF96FF96`），是否要调由人定 |
