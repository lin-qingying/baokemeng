extends RefCounted
## 图鉴、背包专用图集。以数据 ID 定位，切换筛选或排序后不依赖格子序号。
const SHEET := preload("res://assets/ui/field_guide.png")
const HABITATS := preload("res://assets/ui/habitats.png")
const LANDSCAPE := preload("res://shaders/collection_landscape.gdshader")
const TINT := preload("res://shaders/collection_tint.gdshader")
const PAPER := preload("res://shaders/collection_paper.gdshader")
const IDS := [
	"cr_miao", "cr_yan", "cr_shui", "cr_feng",
	"cr_dian", "cr_yanzai", "cr_lian", "cr_xing",
	"heal", "heal_hi", "berry", "energy",
	"smoke", "eq_branch", "eq_cloak", "mat_fang",
	"mat_leaf", "key_stone", "coin", "book"
]
const SCENES := {
	"HAB_ROUTE3_GRASS": Vector2.ZERO, "HAB_ROUTE1": Vector2.ZERO,
	"HAB_PEWTER": Vector2.RIGHT, "HAB_CERULEAN_BAY": Vector2.DOWN,
	"HAB_ROUTE3_FOREST": Vector2.ONE
}
static var _cache := {}


static func sprite(id: String, px: int) -> TextureRect:
	if not _cache.has(id):
		var index := IDS.find(id)
		assert(index >= 0, "图集缺少条目 " + id)
		var xs := [0, 280, 557, 835, 1122]
		var ys := [0, 280, 568, 834, 1118, 1402]
		var col := index % 4
		var row := floori(index / 4.0)
		var texture := AtlasTexture.new()
		texture.atlas = SHEET
		texture.region = Rect2(xs[col], ys[row], xs[col + 1] - xs[col], ys[row + 1] - ys[row])
		texture.filter_clip = true
		_cache[id] = texture
	var icon := TextureRect.new()
	icon.texture = _cache[id]
	icon.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	icon.custom_minimum_size = Vector2.ONE * px
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	icon.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return icon


static func landscape(key: String, mode: String) -> TextureRect:
	var art := TextureRect.new()
	art.texture = HABITATS
	art.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var mat := ShaderMaterial.new()
	mat.shader = LANDSCAPE
	mat.set_shader_parameter("quadrant", SCENES[key])
	mat.set_shader_parameter("vignette", mode == "vignette")
	art.material = mat
	return art


static func tint(icon: TextureRect, col: Color) -> void:
	var mat := ShaderMaterial.new()
	mat.shader = TINT
	mat.set_shader_parameter("tint", col)
	icon.material = mat


static func paper(node: Control) -> void:
	var mat := ShaderMaterial.new()
	mat.shader = PAPER
	node.material = mat
