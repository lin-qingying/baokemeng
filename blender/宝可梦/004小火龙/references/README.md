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
