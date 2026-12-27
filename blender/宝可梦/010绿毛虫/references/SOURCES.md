# 绿毛虫 / #0010：来源与视角口径

- **图鉴**：[日本宝可梦官方图鉴 · キャタピー](https://zukan.pokemon.co.jp/detail/0010)、[The Pokémon Company 新加坡图鉴](https://sg.portal-pokemon.com/pokedex/0010/)。虫／いもむしポケモン，0.3 m，2.9 kg。交付模型只按标准非异色制作；体重不参与网格缩放。
- **立绘**：日本官方图鉴当前标签 `img alt="キャタピー"` 对应 [PNG](https://zukan.pokemon.co.jp/zukan-api/up/images/index/e97edb1243b8cb641186391489eaf2ee.png)。`japan.png` 只裁透明边。与[英文图鉴图](https://www.pokemon.com/static-assets/content-assets/cms2/img/pokedex/full/010.png)为同一幅立绘，不计为第二个角度。
- **HOME 斜前**：`home.png` 是 Pokémon HOME 普通色透明展示渲染，取自第三方 [PokéAPI/sprites 分发镜像](https://cdn.jsdelivr.net/gh/PokeAPI/sprites@master/sprites/pokemon/other/home/10.png)。镜像非官方发布方；不把 HOME 版本写成《Pokédex 3D Pro》或官方正交标定。
- **实机多视**：Gym Leader Draven 录制的 [Pokemon #010: Caterpie (Pokedex 3D Pro)](https://www.youtube.com/watch?v=lLvOoPgwScg)，任天堂 3DS《Pokédex 3D Pro》游戏画面；频道不是 The Pokémon Company 或任天堂的官方频道。只取公开**静态图片**，没有采集音视频或游戏模型、纹理、动画。
  - `frame1.png`、`frame2.png`、`frame3.png`：实际静态预览 [约 25%](https://i.ytimg.com/vi/lLvOoPgwScg/hq1.jpg)、[约 50%](https://i.ytimg.com/vi/lLvOoPgwScg/hq2.jpg)、[约 75%](https://i.ytimg.com/vi/lLvOoPgwScg/hq3.jpg)，分别为近侧、另一侧和近正面。保留完整原画面，PNG 为 JPEG 解码后的 RGB。
  - `rear9.jpg` 和 `quarter21.jpg`：由该视频公开的 storyboard 规格返回的 L2 M0 每秒分镜表，实际裁取第 9 秒近后和第 21 秒斜前，底图分辨率 **160×90**，不冒充高清。
  - `*-cut.png`：手工沿实拍角色外缘描出 alpha，保持原 RGB；脚本含坐标。弱光、阴影、JPEG、摄像机透视与待机动作都会引入误差，尤其背视。无来自相机标定或官方正交工程的四视，不对不可见结构作官方认证。
- **技术起点**：仓库 `blender/生物建模模板库/09_虫形` 的附肢 IK、形变骨与控制器组织，及 `05_蛇形` 的连续体分节 FK、邻骨过渡；仅参考技术习惯。所有网格、纹理、UV、姿态、控制与动作独立重建。模板造型、游戏 3D 网格、官方贴图从未被导入。
- 图片、名称、角色设计归相应权利人；原图仅供制作核对，不会嵌入运行时 GLB，交付不构成角色使用授权。
