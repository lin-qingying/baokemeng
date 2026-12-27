# 004 小火龙 / ヒトカゲ / Charmander：建模依据
[日本官方图鉴](https://zukan.pokemon.co.jp/detail/0004)：标准形态，火，身高 0.6 m，体重 8.5 kg。没有耳廓、角、背鳍或翅膀。单一非异色标准体型。其余长度为目测设计估计，并非官方测量。

详见 urls.json。dex-art 为 Pokémon.com 官方图鉴立绘。home 为 Pokémon HOME 游戏形象，通过非官方 PokéAPI sprites 图像镜像取得，未导入提取网格、骨架或纹理。xy- 系列为游戏战斗视图的低清镜像，仅用于辅助识别，非标定正交视图。[Bandai 官方授权商品 360°](https://www.bandai.co.jp/candy/pokemonscaleworld/multiview/pokemon/?id=004) 的 scale-1（斜前）、scale-2（侧）、scale-3（背）、scale-4（另一侧）只补充体积和尾部走向，手臂姿势、火焰、表面反光均不同于游戏。图像版权属各权利人，作为比较参考，不随 GLB 导出。

| 起稿指标 | 估值（m，非官方值） |
|---|---|
| 身高 | 0.600，唯一来自官方的线性尺寸 |
| 整宽和长 | 中立姿势含手约 0.36–0.42、含尾约 0.55–0.68 |
| 头部 | 高约0.23–0.27、宽0.22–0.25、深0.19–0.23；圆顶、吻端微突 |
| 躯干 | 高约0.28–0.32、宽0.18–0.23、深0.17–0.21；腹部浅黄延至尾下 |
| 颈 | 可见长约0.02–0.04、宽约0.11–0.14；无耳廓 |
| 臂/腿 | 臂约0.14–0.18、宽约0.045–0.065；腿约0.15–0.20、含肌肉宽约0.07–0.10，双手各三短指、双足各三白爪 |
| 尾 | 弧长约0.38–0.47；根粗、末细，先平后扬；橙红火沿缘、黄芯 |
| 双眼与吻 | 眼高约0.065–0.085、眼中心间距约0.13–0.16，眼内大高光、蓝绿虹膜；成对小鼻孔，口角上扬 |

另行核对两项第一方公开实机依据：
- [《Pokémon Let's Go!》日文官方网站 · ヒトカゲ](https://www.pokemon.co.jp/ex/pika_vee/pokemon/180713_06.html)：lets-go-game.jpg = 官方全身场景，lets-go-face.jpg = 官网口部与双眼近景。横向光照、透视与场景相机不会被当作正交工程图。
- [《Pokémon X/Y》游戏官网 · 布拉塔诺博士的初代搭档](https://www.pokemon.co.jp/ex/xy/story/02.html)：xy-official.jpg 为官方公开的实际草地战斗截图（199×120）；xy-near-front-mask.png 从同一截图提取小火龙像素（保留原 RGB，按色差、连通域去掉天空/草地）。属于接近正面且略带偏角的低清游戏图，不是精确零度。
- 《Pokémon Mystery Dungeon》指南针朝南 / 朝北的 Walk 画面提供正、背方向校核，32×32 原始单格裁透明空边。PMDCollab 存档自身 credits 将 Walk 标为 CHUNSOFT；见随附 pmd-credit.txt 及 [原工作表](https://raw.githubusercontent.com/PMDCollab/SpriteCollab/master/sprite/0004/Walk-Anim.png)。它是二维游戏像素图，不代表 HOME 三维尺寸。没有将手办图或像素图宣称为第一方游戏模型转台。
文件已按用途裁去透明边与缩小；四张授权商品照采用索引色 PNG 减少仓库体积，未作形体扭曲。官方原始发布 URL 可用于取得未经索引色压缩的图像。网格材质只引用 `textures/` 下自行生成的色层。

## V2 返工新增的同源真实游戏参照（优先于授权实物）

- 直接核实了 [Gym Leader Draven: Pokémon #004: Charmander (Pokédex 3D Pro)](https://www.youtube.com/watch?v=1J6dfNaaLT8)，发布于 2020-05-21。其内容为 Nintendo 3DS 游戏《Pokédex 3D Pro》的第三方摄录，不是官方发布的校准模型工程或原始 3D 网格。
- `1J6dfNaaLT8-hq1.png`、`hq2.png`、`hq3.png` 与 `hqdefault.png` 是该同一视频的公开 480×360 YouTube 预览缩略图。hq1 为近斜前、hq2 为近右侧、hq3 为近正面；镜头估角分别约 38°/−90°/0°。公开预览不提供精确时间，**不为 hq1–3 虚标时间**。
- `pro-draven-front-35s.jpg`（正前）、`pro-draven-front-quarter-07s.jpg`（斜前）、`pro-draven-side-left-10s.jpg`/ `pro-draven-side-right-22s.jpg`（左右侧）、`pro-draven-rear-25s.jpg`（正背）、`pro-draven-rear-oblique-26s.jpg`（后斜）、`pro-draven-opposite-quarter-34s.jpg`（反向斜前）、`pro-draven-attack-03s.jpg`（张颌）均为同一视频公开 storyboard 中的相应时间帧，实际格为 160×90、1 秒间隔、41 格。未下载视频原始媒体、游戏模型或纹理。参考图片不得视作精确正交图。
- `pro-{front,quarter,side}-body-mask.png` 是 hq3/hq1/hq2 RGB 像素去背景形成的近似全身体掩膜；见 `pro-mask-method.json` 与 `../scripts/reference_masks_v2.py`。采用暖色阈值、内孔填充和最大连通域，正面眼睛的深色缺口在原像素范围内补入；尾部的白粉动态粒子和下方 HUD 排除，脚底少量被 HUD 遮挡。背部火焰遮挡严重，不制造背部掩膜。该组掩膜只用于比较量级与辨认差异，非官方精确尺寸。
- 同时检查 [PokémonDB 普通色各世代](https://pokemondb.net/sprites/charmander)：红蓝（第一代黑白）、金、红蓝宝石/火红、钻珍、黑白（另存背）、X/Y、Let's Go、剑盾、晶灿钻石明亮珍珠、朱紫、HOME/Bank、GO。文件 `db-*.png` 对应网站 **normal** 图像，`v2-fetch-urls.json` 记录成功来源。作为不同代造型演化和色彩交叉验证，非异色，不混入装饰变体。
- V2 仍核对第一方官方图鉴、立绘、HOME 游戏渲染和 Let's Go 官网实机图。Bandai 授权商品摄影仅作辅助；不同游戏光照与尾火粒子不要求模仿其渲染器。

## V3 二次返工

继续使用上述真实同源游戏影像与官方立绘、HOME、普通色各代图。C7 冻结，V3 因根审查发现形态问题重新构造肩肘掌指、腹与膝胯足、尖白爪、眉额眼鼻口和尾焰。3DS 手自然前下垂，HOME 与立绘为较张开的不同动作，V3 中立与此区分；不把 HOME 张臂用于替代中立形体。尾火为实体多分支配色近似，不把 3DS 粒子或光效误作静态模型轮廓。
