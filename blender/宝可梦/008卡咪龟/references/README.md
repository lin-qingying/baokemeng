# 观察来源（仅供比对，不是游戏运行时纹理）
- Pokémon 官方图鉴：<https://www.pokemon.com/uk/pokedex/wartortle>、<https://zukan.pokemon.co.jp/detail/0008>。标准种 1.0 m、22.5 kg；图鉴记载绒耳与长绒尾，游泳时用耳朵辅助平衡。官方未发布用于本项目的局部数值／正交蓝图。
- `art.png`：官方图鉴插画。[官方静态图](https://www.pokemon.com/static-assets/content-assets/cms2/img/pokedex/full/008.png)。仅四周裁透明区。
- `home.png`：Pokémon HOME 标准色渲染，[PokeAPI 公共图像档案](https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/home/8.png)，不是直接访问游戏。
- `pro-*-source.jpg`：Nintendo 3DS《Pokédex 3D Pro》实机显示；[Gym Leader Draven：Pokemon #008: Wartortle (Pokedex 3D Pro)](https://www.youtube.com/watch?v=X95fDZMtj4c)。作者以当次播放器视频详情署名为准，非任天堂官方录制。没有下载音轨、游戏资源或模型。近正面来自 [hq2](https://i.ytimg.com/vi/X95fDZMtj4c/hq2.jpg)，前斜来自 [hq3](https://i.ytimg.com/vi/X95fDZMtj4c/hq3.jpg)，近侧／近背取播放器 1s 间隔 160×90 分镜的 35 / 12 秒。彩色实际画面原样保留；配对 `pro-*.png` 只加入沿图像主体手描的透明蒙版。低分辨率边沿存在不确定，近背尾下缘紧邻界面下栏。
- `scale1/2/4.png`：[万代 Scale World 官方目录和授权实物摄影](https://www.bandai.co.jp/candy/pokemonscaleworld/lineup/pokemon/?id=008)。可核对展开双耳、上卷羽形、中部最低点的白壳缘及同一条云尾上的两道卷纹。官方轮播 1、2、4 帧；是实体衍生品，不冒充官方游戏的正交图。参考原材为 [轮播资源](https://www.bandai.co.jp/candy/pokemonscaleworld/lineup/view/?id=008)。
- `xyfront.png / xyrear.png`：[对战图档正向](https://play.pokemonshowdown.com/sprites/ani/wartortle.gif) 与 [背向](https://play.pokemonshowdown.com/sprites/ani-back/wartortle.gif)。第三方档案，取首帧，仅用于低分辨率的额外交叉检查，不反推精确代际几何。


## 本次从零重建
- [PokémonDB 历代卡咪龟图档](https://pokemondb.net/sprites/wartortle)：db/ 中为多代普通色、前后图，逐图地址在 db/sources.json。第三方资料不冒充官方。
- 原始参考图可检查，与模型贴图隔离。全部网格（包括壳、耳、尾、眼片、低蹼三趾和指爪）与材质图均独立制作。三张自绘纹理是眼部色面、腹甲及背甲分区。实时版另把本次云尾雕塑自产顶点底色烘焙成第四张纹理；卷沟与耳折的凹陷、形状和厚度均为可旋转的曲面，替换为全灰材质后仍可检查。
