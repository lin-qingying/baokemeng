# 图像与数据来源

- [日本官方图鉴 No.0011 トランセル](https://zukan.pokemon.co.jp/detail/0011)：实际页面写有「さなぎポケモン」「むし」「高さ：0.7m」「重さ：9.9kg」。标准非异色；硬壳保护内部的描述决定了动作不应做成软体伸缩或有足爬行。
- `art.png`：**官方图鉴插画**，[Pokémon 官方静态文件](https://www.pokemon.com/static-assets/content-assets/cms2/img/pokedex/full/011.png)。`home.png` 为 **Pokémon HOME 正常色渲染**，取自 [PokeAPI 图像档案](https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/home/11.png)，不是官方站点直出或线性照明下的材质测量。
- **实际 3DS 画面**：[Gym Leader Draven — Pokemon #011: Metapod (Pokedex 3D Pro)](https://www.youtube.com/watch?v=lRFysixD27k)。游戏是 Nintendo 3DS《Pokédex 3D Pro》；录像和片内观察相机由第三方录制者控制，不是官方标定正交表。已检查播放器返回的全组 31 个逐秒分镜与三张静态缩略图，没有获取音轨、视频文件、游戏网格或游戏纹理。
  - `pro-1-source.jpg`、`pro-2-source.jpg`、`pro-3-source.jpg`：视频的 [25%](https://i.ytimg.com/vi/lRFysixD27k/hq1.jpg)、[50%](https://i.ytimg.com/vi/lRFysixD27k/hq2.jpg)、[75%](https://i.ytimg.com/vi/lRFysixD27k/hq3.jpg) 预览。分别为近侧、前斜、前斜角。3DS 黄昏光会把绿色照成褐黄，所以只用来判断形体和折面，不从截图直接定肤色。
  - `pro-front-source.jpg`、`pro-back-source.jpg`：上述视频播放器标出的 160×90 分镜，按 1 秒间隔分别取第 6 秒和第 4 秒。使用者可比较前壳片、后方的小尾端和侧眼可见度。近正面的最下缘紧靠界面，不能精确复原被 UI 占据的像素。
  - `pro-front/side/back/quarter.png` 在上述四个实际画面上添加手绘边缘蒙版并裁掉空白。原始 RGB 不作描绘、色彩替换或对齐变形；蒙版脚本和原 JPG 均保留，低分辨率边沿有约 1–3 像素不确定性。
- `xyfront.png` 和 `xyrear.png` 是 [对战图档](https://play.pokemonshowdown.com/sprites/ani/metapod.gif)及[对应背面](https://play.pokemonshowdown.com/sprites/ani-back/metapod.gif)的首帧。仅补充判断朝向，不作为标定图。
- 查询万代 Scale World 的编号链接时实际返回皮卡丘目录；未将其图片或标题当成铁甲蛹。模型只根据可核对的版本制作。
- 所有参考只用于对照。源工程中另打包三张识别图以便离线查看；没有将参考用作运行时材质，也不在 GLB 中发布参考图。原始图及角色权利归相应权利人。

## Pokémon Database 补充核对

已打开 [Metapod sprites 历代图像目录](https://pokemondb.net/sprites/metapod)，并单独检视普通色 [黑／白正向](https://img.pokemondb.net/sprites/black-white/normal/metapod.png)、[黑／白背向](https://img.pokemondb.net/sprites/black-white/back-normal/metapod.png)、[X／Y](https://img.pokemondb.net/sprites/x-y/normal/metapod.png) 与[剑／盾](https://img.pokemondb.net/sprites/sword-shield/normal/metapod.png)。黑／白正向的前侧多边形盾片与背向更明显的腹末分节，和 3DS 的前后结构相符；剑盾小图标只用于核对普通绿色轮廓，不量取局部尺寸。该站是第三方游戏图像档案，不能替代官方图鉴或校准视图，没有混入 shiny 颜色或另一形态。本目录不重复分发这些小图。
