# 普通喷火龙的视觉资料

本目录用于制作与复核：没有使用任何游戏网格、材质、骨架或动画文件。参考图片不进入 GLB。各图像权利归原权利人；这里不授予商业使用角色形象的授权。

| 文件 | 原始来源 | 性质及用途 |
|---|---|---|
| art.png | [Pokémon 官方图鉴](https://www.pokemon.com/us/pokedex/0006)，[官方图片](https://www.pokemon.com/static-assets/content-assets/cms2/img/pokedex/full/006.png) | 官方标准形态立绘。头部双短后角、上犬齿、乳黄腹斑、内青外橙翼、掌足三指爪与尾焰的主要基准。 |
| home.png | [PokéAPI sprites 对 Pokémon HOME 图片的非官方镜像](https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/home/6.png) | 游戏 3D 立像，非权利人站点。该构图朝前低仰拍，头向角色右转，不是严格正交。 |
| sv-published.jpg | [《朱／紫》官方赠送活动](https://www.pokemon.co.jp/sp/dark_lizardon/)，[原始实机画面](https://www.pokemon.co.jp/img/sp/dark_lizardon/pic05.png) | 官方发布的游戏场景，观察飞行时翼背、内膜、肩/颈与腹部，不从场景截取几何。 |
| xyfront.png / xyback.png | [正斜战斗帧](https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/showdown/6.gif)、[后斜战斗帧](https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/showdown/back/6.gif) | 第三方整理的游戏战斗图像镜像。取第一帧，只做战斗姿态辅助对照，非官方相机规范。 |
| pro/*.jpg | [Marriland：Nintendo 3DS《Pokédex 3D Pro》喷火龙实机录像](https://www.youtube.com/watch?v=F-T5bgM63vs) | 公开静态画面预览（320×180、约每秒一帧），来源是第三方录制官方游戏。front / side / back / three 分别约 46 / 17 / 27 / 11 秒。原始 RGB 帧保留 UI 和场景。 |
| pro/*.png | 同上原始 JPG 的测量副本 | 用 scripts/pro_refs.py 的色差阈值与局部区域排除背景。保留实机像素；火焰边缘有高光、压缩混色和半透明，轮廓指标并不是绝对误差。 |
| b1.png，scale-flight.jpg | [万代图鉴 360°](https://www.bandai.co.jp/candy/pokemonscaleworld/lineup/pokemon/?id=006)，[原始首帧](https://www.bandai.co.jp/candy/pokemonscaleworld/images/lineup/pokemon/006/mv/0_1.png)，[正式商品摄影](https://www.bandai.co.jp/candy/products/2019/4549660393771000.html) | 授权立体商品照片，飞行姿态；只补侧貌、翼膜弯折与体积，不等同游戏模型或立绘。 |

数据采用[日本官方图鉴](https://zukan.pokemon.co.jp/detail/0006)：全国 #0006、火／飞行、1.7 m、90.5 kg。未使用 Mega X、Mega Y 或超极巨化数据。
