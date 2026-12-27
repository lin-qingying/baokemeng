# 08_街道设施

标准化街道设施资产库：路牌 / 街灯 / 木围栏 / 木箱 / 花坛 / 长椅；每套含 `.blend`、LOD0-2 GLB、预览、`meta.json`、`README.md`。

皮肤：`bright_natural_stylized_v1`（V1.0 明亮自然风格化 3D：干净明亮贴图 + 柔和手绘感渐变 + 明快自然棚拍）。

asset slug 与地图运行时 `landmarks.json` 的 `type` 同名（`lamp` / `signpost` / `fence` / `crate` / `flower_bed` / `bench`），
由 `game/data/assets/catalog.json` 的 `placeholders.landmarks[type] → asset_id` 直接映射；运行时 `pp_landmarks.gd` 加载 LOD0 GLB。
交互节点约定：街灯 `Lantern`（亮/灭）、路牌 `Board`（已读/未读）、木箱 `LidPivot → Lid`（开盖 -72°）。

![总览](00_总览.png)

| 目录 | 设施 | 尺寸 X×Y×Z (m) | 碰撞盒 | LOD0/1/2 三角面 | 挂点 |
|---|---|---|---|---|---|
| [`01_街灯_lamp`](01_街灯_lamp/README.md) | 街灯 Street Lamp | 0.75 × 0.36 × 2.72 | `COL_Lamp` 0.24×2.80×0.24 | 368 / 304 / 176 | 2 |
| [`02_路牌_signpost`](02_路牌_signpost/README.md) | 路牌 Signpost | 1.29 × 0.36 × 2.08 | `COL_Signpost` 0.32×2.20×0.28 | 184 / 148 / 60 | 1 |
| [`03_木围栏_fence`](03_木围栏_fence/README.md) | 木围栏 Wooden Fence | 2.06 × 0.22 × 1.00 | `COL_Fence` 2.20×1.00×0.14 | 156 / 96 / 72 | 0 |
| [`04_木箱_crate`](04_木箱_crate/README.md) | 木箱 Wooden Crate | 0.86 × 0.87 × 0.88 | `COL_Crate` 0.80×0.80×0.80 | 132 / 108 / 36 | 2 |
| [`05_花坛_flower_bed`](05_花坛_flower_bed/README.md) | 花坛 Flower Bed | 1.84 × 1.24 × 0.70 | `COL_FlowerBed` 1.80×0.45×1.10 | 682 / 582 / 242 | 0 |
| [`06_长椅_bench`](06_长椅_bench/README.md) | 木长椅 Park Bench | 1.72 × 0.55 × 1.00 | `COL_Bench` 1.90×0.95×0.62 | 240 / 156 / 48 | 1 |

待建设：垃圾桶、邮筒，以及运行时其余地标类型（`well` 石砌水井、`market_stall` 集市木摊、`barrel` 木桶、`hay_bale` 干草垛、`boat` 小木船）。

## 重建 / 校验 / 预览

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python "blender\场景素材\_共享\scripts\build_street.py" -- --all
& "C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe" -I "blender\场景素材\_共享\scripts\finalize_street.py"
& "C:\Users\lin17\AppData\Local\Programs\OfficeAce\tools\python\python.exe" -I "blender\场景素材\_共享\scripts\verify_street.py"
```
