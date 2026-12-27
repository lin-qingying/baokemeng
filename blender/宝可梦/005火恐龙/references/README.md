# 图源与取帧 / 火恐龙（标准形态）

所有参考均为只读二维观察。角色与原图属于 Pokémon / Nintendo / Creatures / GAME FREAK 等权利人。这里的 Blender 模型、编辑笼、骨骼、权重、材质和 UV 是独立制作；没有下载游戏模型或使用其网格、骨骼、贴图。参考图不进 GLB。

| 文件 | 来源与用途 |
|---|---|
| zukan.png | [日本官方宝可梦图鉴](https://zukan.pokemon.co.jp/detail/0005)，[页面所引用立绘](https://zukan.pokemon.co.jp/zukan-api/up/images/index/f11e83606acc0f5a7aa3b7235a373087.png)。官方全高 1.1 m、体重 19.0 kg；口鼻、后颅单角、体形与牙爪。 |
| home.png | [Pokémon HOME 渲染图；PokéAPI 社区镜像](https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/home/5.png)。现代游戏体态、配色及尾焰基准，不称为第一方发布页面或标定正交图。 |
| sv-blueberry.jpg | 《宝可梦 朱／紫》DLC《蓝之圆盘》**游戏内蓝莓图鉴**的真实图片，[Bulbagarden 社区存档页](https://archives.bulbagarden.net/wiki/File:Pok%C3%A9dex_Image_Charmeleon_SV_Blueberry.png)；保留两只火恐龙、场景与图鉴边框。眼裂、眉脊、鼻端、牙与下颌侧面核对。 |
| pro-*-source.jpg、pro-*.png | 下述同一 3DS 游戏、同一录制的前、侧、前斜、近背方向。source.jpg 是带背景原帧/缩略图；PNG 仅用其实际 RGB 与主体掩模。 |
| xy_front.png / xy_back.png | XY 时代战斗倾角形象，社区存档，[前](https://play.pokemonshowdown.com/sprites/ani/charmeleon.gif) / [背](https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/showdown/back/5.gif)。各取一帧；分辨率有限，用于后斜轮廓旁证。 |
| scale1.png | [Bandai 官方授权 Scale World 产品摄影](https://www.bandai.co.jp/candy/pokemonscaleworld/lineup/pokemon/?id=005)的[实际第一帧](https://www.bandai.co.jp/candy/pokemonscaleworld/images/lineup/pokemon/005/mv/0_1.png)。实物是固定姿势，非游戏网格；不将其余角度虚构为已获取。 |
| pmd_walk.png | [八方向步行精灵](https://raw.githubusercontent.com/PMDCollab/SpriteCollab/master/sprite/0005/Walk-Anim.png)，[该物种署名](https://raw.githubusercontent.com/PMDCollab/SpriteCollab/master/sprite/0005/credits.txt)将 Walk 标为 CHUNSOFT。只辅助认方向，像素变形与 3D 测量不可互换。 |

## 3DS 四方向取证

- 第一方正式游戏：Nintendo 3DS《Pokédex 3D Pro》。**游戏本身不是 Marriland 制作；本次录像也非任天堂发布。**
- [Marriland 实机演示：Pokemon #005: Charmeleon (Pokedex 3D Pro)](https://www.youtube.com/watch?v=fV56m4QdGNk)。从该公开视频的静态预览中取证，未转录或保留视频音轨。
- 近正：播放器公开的[第三张 HQ 缩略图](https://i.ytimg.com/vi/fV56m4QdGNk/hq3.jpg)，近侧：[第二张 HQ 缩略图](https://i.ytimg.com/vi/fV56m4QdGNk/hq2.jpg)；未据此声称确切时间戳。
- 近前斜：公开视频播放器提供的逐秒图片预览第 14 秒；近背：第 32 秒，头、背、左支撑脚可见，尾焰遮住臀部和部分右脚。两张原帧各 320×180；只裁出播放器预览格，不从别的图补出身体。
- alpha 提取：`scripts/extract_reference.py` 在截图中限制大致主体区域，再依真实红部／亮部像素做连通分量和孔洞处理；不描画角色颜色，不用模型轮廓反向填掩模。火焰透明边和地面紧邻脚爪处有像素级不确定性。对照保留带背景原帧，可独立查核。
- 这些是旋转、动作、FOV 与视点均由游戏决定的视角分类，不是精密正交 0/45/90/180°。模型自身的正/侧/背/45°均为 Blender 明确设置的正交摄影机，见四视图。
- 后续检索可按英文编号和名称搜 `Marriland "Pokemon #NNN: EnglishName (Pokedex 3D Pro)"`，逐只确认视频和主体，不推定所有物种都有合适的四向录像、也不猜资源 URL。
