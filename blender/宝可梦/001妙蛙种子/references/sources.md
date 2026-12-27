# 观察资料 / provenance
- 日本官方图鉴 https://zukan.pokemon.co.jp/detail/0001 。实查 0.7 m、6.9 kg；唯一官方尺寸是全高。美国官方立绘 dex_art.png：https://www.pokemon.com/static-assets/content-assets/cms2/img/pokedex/full/001.png 。
- Pokémon HOME 普通色 3D 静态资源，由 PokéAPI sprites 镜像保存： https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/home/1.png 。不是官网提供的正交设计图。
- XY 战斗模型正后斜角游戏画面（社区存档）：https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/showdown/1.gif 与 https://play.pokemonshowdown.com/sprites/ani-back/bulbasaur.gif 。只用于斑块分布、背种与后腿核对，分辨率较低。
- Pokémon Mystery Dungeon 方向精灵 https://raw.githubusercontent.com/PMDCollab/SpriteCollab/master/sprite/0001/Walk-Anim.png ，同目录 credits.txt 的 Walk 动作署名 CHUNSOFT。不同作品的像素材质，不作为高精度轮廓或配色标准。
- Bandai 官方授权 Pokémon Scale World 妙蛙种子多角度展示 https://www.bandai.co.jp/candy/pokemonscaleworld/lineup/pokemon/?id=001 。**实物转台拍摄，不是游戏网格也不是正交图**。
参考仅用于对照，不含在游戏 GLB 材质中；角色与既有图像权利属于其权利人。本模型没有导入、重拓或提取官方游戏网格、UV 或纹理。
- **实机正面补充**：2016 年 Pokémon GO 遭遇场景，ABC News 转载实际游戏截图，来源 https://www.abc.net.au/news/2016-07-16/hundreds-of-pokemon-go-players-on-the-hunt-in-hobart/7635020 ；原图 https://live-production.wcms.abc-cdn.net.au/2d2bfd4d3f76bc97763f3829233111c0?cropH=575&cropW=864&height=575&impolicy=wcms_crop_resize&width=862&xPos=0&yPos=486 。go_front_crop.png 为原截图局部（无描画），go_front_mask.png 仅按绿背景颜色提取透明轮廓，脚尖与种顶保留。绝非正交图；相机为正面俯视。GO 闭嘴与本作采用的 HOME 开口中立表情不同。
- Nintendo 官方《Pokémon Snap》英文说明书，第13页（纸本22-23页）：https://www.nintendo.com/eu/media/downloads/games_8/emanuals/nintendo_8/Manual_Nintendo64_PokemonSnap_EN.pdf 。n64_manual_gallery.png 裁自说明书原图：旧版低模翻滚/嬉戏瞬间，仅为第一方正式 3D 游戏实机旁证，不与中立像素轮廓套准。
- Bandai 图像实际 URL 为 https://www.bandai.co.jp/candy/pokemonscaleworld/images/lineup/pokemon/001/mv/0_1.png 至 0_4.png。四帧分别是前斜、侧、后、另一侧，不是四帧正交游戏转台。

## V2 返工补充：同一 3DS 作品完整观察
- [Gym Leader Draven — Pokémon #001: Bulbasaur (Pokédex 3D Pro)](https://www.youtube.com/watch?v=TjQEUoc57jE)，游戏画面来自任天堂 3DS《Pokédex 3D Pro》，上传者不是官方频道。播放器网页实际返回 31 张逐秒静态分镜，分镜大小 160×90、间隔 1000 ms；另取视频公开预览 [25%](https://i.ytimg.com/vi/TjQEUoc57jE/hq1.jpg)、[50%](https://i.ytimg.com/vi/TjQEUoc57jE/hq2.jpg)、[75%](https://i.ytimg.com/vi/TjQEUoc57jE/hq3.jpg)。保存 pro1.png、pro2.png、pro3.png（原 JPG RGB 解码为无损 PNG）与 pro-front-source.jpg（5秒）、pro-side-source.jpg（8秒）、pro-rear-source.jpg（11秒）。后者为分镜图对应格裁切，保留真实画面；无授权原厂相机标定，背向仰拍且上下被游戏 UI 部分遮挡。脚底有遮挡时不宣称完整精确轮廓。scripts/reference_masks.py 只为实际静态像素增加手绘透明轮廓蒙版，无镜像、非等比缩放、重绘或色彩替换。
- 已打开 [用户指定 Pokémon Database 图鉴精灵图](https://pokemondb.net/sprites/bulbasaur)。实际保存普通色 [黑白前斜](https://img.pokemondb.net/sprites/black-white/normal/bulbasaur.png)、[黑白背斜](https://img.pokemondb.net/sprites/black-white/back-normal/bulbasaur.png)、[X/Y](https://img.pokemondb.net/sprites/x-y/normal/bulbasaur.png)、[晶灿钻石／明亮珍珠](https://img.pokemondb.net/sprites/brilliant-diamond-shining-pearl/normal/1x/bulbasaur.png)，用于核对种冠和后方斑点，不将低像素或眩光当作线性色材标定。
- revision_v1/*.webp 是旧提交001模型的冷打开工程在同一镜头、同照明、同姿态参数下实渲（WebP压缩用于紧凑文件体量），并非官方图。V2同镜位实渲和参考图在中文总览中分列标识。官方 HOME 开口与 3DS 闭口不同：对3DS只改变 Jaw 骨局部角度 −6°，不改变模型造型/比例。后方没有求解精确相机或辅以人工旋转伪造正式游戏参考。
- 只下载参考的静态图片与播放器分镜，没有获取游戏网格、骨骼、原厂游戏贴图、动画或音轨，模型工程及运行时贴图由作者独立构建。原厂角色及参考图权利归相应权利人。

## V2.1 二次返工
既有3DS逐秒真实游戏参考、HOME、官方插画、历代精灵图的来源与许可界限保持不变。revision_v2/*.webp 为V2已交付源工程在完全相同参数下真实冷开渲染，在新板中明确标为旧候选而非官方图。没有获取官方三维模型或新增外来贴图。V2.1单独重画眼部轮廓、真实笼面及权重，数据全部来自作者制作。

体积说明：授权实体摄影 band1–4 原图URL保留，目录图像等比缩至最大700px。模型渲染检查图采用无损WebP；中文对照板与回读验证原图PNG。V1旧比较证据已保存在V2历史包中，本次仅保留新精修所用V2同位实渲。
