# 004 小火龙：本次重建实际使用的图像
所有图像仅供轮廓、面部和色彩观察；游戏内网格、骨架、UV、贴图均未被读取或复用。
- `dex-art.png`：[美国官方网站图鉴立绘](https://www.pokemon.com/static-assets/content-assets/cms2/img/pokedex/full/004.png)；身高 0.6 m 来自 [日本官方图鉴](https://zukan.pokemon.co.jp/detail/0004)。
- `home.png`：普通形态的 Pokémon HOME 游戏渲染，来自非官方 [PokéAPI 图像镜像](https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/home/4.png)。分辨率 372×392，保有原图比例。
- `lets-go-face.jpg`：来自[日本 Pokémon Let's Go 官方网站](https://www.pokemon.co.jp/ex/pika_vee/pokemon/180713_06.html)，[原截图](https://www.pokemon.co.jp/ex/pika_vee/pokemon/images/img_180713_06_02.jpg)。用于眼部色层、吻颊厚度和嘴角确认；非正交摄影机。
- `pro-draven-*.jpg`、`1J6dfNaaLT8-hq*.png` 来自[Gym Leader Draven 公开《Pokédex 3D Pro》实机录屏](https://www.youtube.com/watch?v=1J6dfNaaLT8)的静态画格／预览图。这是真实游戏形象、非官方发布和非标定转台。分别包含近正、斜前、两侧、正背和后斜；站姿为双臂自然下垂，和 HOME 伸臂形象有差异。静态摄录画格仅 160×90，背面被尾焰遮挡，不能当作高分辨率精确模型资料。`pro-*-body-mask.png` 为仓库参考图中已有的去背景估计，方法在 `pro-mask-method.json`。火焰粒子和部分遮挡的足部像素未计入。
- `db-home.png`、`db-blackwhite-back.png`：来自 [PokémonDB 小火龙普通色各代图](https://pokemondb.net/sprites/charmander)，只作第三方补充参照。附图和成品都不混入异色形态。`urls.json` 与 `v2-fetch-urls.json` 是原仓库参考来源索引，其中一些附加资料未随本次包收录。
