extends RefCounted
## UI 美术资源加载（原创 SVG，由 tools/make_ui_assets.py 生成到 res://assets/ui/）。
## 统一走这里并缓存，避免界面脚本各自写路径；将来替换为正式美术资源时改文件即可。

const ROOT := "res://assets/ui/"

static var _cache: Dictionary = {}


## icon_rel 例："menu/menu_bestiary"、"items/item_heal"、"creatures/cr_miao"
static func icon(icon_rel: String) -> Texture2D:
	if icon_rel == "":
		return null
	return _load(ROOT + "icons/" + icon_rel + ".svg")


## 探索 HUD 使用独立的透明半身立绘，其他界面继续读取原头像。
static func hud_portrait() -> Texture2D:
	return _load(ROOT + "avatar/hud_explorer.png")


## 玩家头像（avatar_name 默认 "player"）
static func avatar(avatar_name := "player") -> Texture2D:
	return _load(ROOT + "avatar/" + avatar_name + ".svg")


## 小地图彩绘底图（由 tools/make_minimap_art.py 生成到 assets/ui/minimap/）
static func minimap(map_name := "route3_terrain") -> Texture2D:
	return _load(ROOT + "minimap/" + map_name + ".png")


static func _load(path: String) -> Texture2D:
	if _cache.has(path):
		return _cache[path]
	var res = load(path)
	var tex: Texture2D = res if res is Texture2D else null
	if tex == null:
		push_warning("UIAssets: missing texture " + path)
	_cache[path] = tex
	return tex
