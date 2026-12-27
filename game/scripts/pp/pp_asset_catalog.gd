extends RefCounted
## PPWorld 资产目录读取器（res://data/assets/catalog.json）。
##
## catalog 是“建模/美术资产库（blender/场景素材）”与“地图数据/运行时”的绑定层：
## 地图层（settlements/buildings.json、objects/*、landmarks 等）只记录 asset_id，
## 运行时用本脚本解析 LOD0-2 GLB、碰撞（COL）、交互挂点（ATT）、门扇节点与皮肤状态。
##
## 用法：
##   var cat := load("res://scripts/pp/pp_asset_catalog.gd").new()
##   if cat.load_catalog():
##       var a := cat.get_asset("pokemon_center")
##       var lod := cat.lod_for_distance("pokemon_center", distance_m)
##       var col := cat.collision("pokemon_center")
##       var col_node := cat.collision_node_name("pokemon_center")   # "COL_PokemonCenter"
##       var door_att := cat.find_attachment("pokemon_center", "ATT_Door_Slide_L")

const DEFAULT_PATH := "res://data/assets/catalog.json"

var path := DEFAULT_PATH
var catalog: Dictionary = {}
var assets: Dictionary = {}
var placeholders: Dictionary = {}
var map_layers: Dictionary = {}
var modules: Array = []


func load_catalog(p: String = DEFAULT_PATH) -> bool:
	path = p
	if not FileAccess.file_exists(path):
		push_warning("PPAssetCatalog: missing %s" % path)
		return false
	var parsed = JSON.parse_string(FileAccess.get_file_as_string(path))
	if typeof(parsed) != TYPE_DICTIONARY:
		push_warning("PPAssetCatalog: invalid json %s" % path)
		return false
	catalog = parsed
	var a = catalog.get("assets", {})
	assets = a if typeof(a) == TYPE_DICTIONARY else {}
	var ph = catalog.get("placeholders", {})
	placeholders = ph if typeof(ph) == TYPE_DICTIONARY else {}
	var ml = catalog.get("map_layers", {})
	map_layers = ml if typeof(ml) == TYPE_DICTIONARY else {}
	var md = catalog.get("modules", [])
	modules = md if typeof(md) == TYPE_ARRAY else []
	return true


func has_asset(asset_id: String) -> bool:
	return assets.has(asset_id)


func get_asset(asset_id: String) -> Dictionary:
	var a = assets.get(asset_id, {})
	return a if typeof(a) == TYPE_DICTIONARY else {}


func ids() -> Array:
	var out: Array = assets.keys()
	out.sort()
	return out


func ids_by_category(category: String) -> Array:
	var out: Array = []
	for id in assets.keys():
		if str(assets[id].get("category", "")) == category:
			out.append(id)
	out.sort()
	return out


func ids_for_layer(map_layer: String) -> Array:
	var out: Array = []
	for id in assets.keys():
		if str(assets[id].get("map_layer", "")) == map_layer:
			out.append(id)
	out.sort()
	return out


func lods(asset_id: String) -> Array:
	var a := get_asset(asset_id)
	var ls = a.get("lods", [])
	if typeof(ls) != TYPE_ARRAY:
		return []
	var out: Array = ls.duplicate()
	out.sort_custom(func(x, y): return int(x.get("level", 0)) < int(y.get("level", 0)))
	return out


## 按距离选 LOD：force_level >= 0 时强制指定档位，否则取 switch_m <= distance 的最高档。
func lod_for_distance(asset_id: String, distance_m: float, force_level: int = -1) -> Dictionary:
	var ls := lods(asset_id)
	if ls.is_empty():
		return {}
	if force_level >= 0:
		for l in ls:
			if int(l.get("level", 0)) == force_level:
				return l
		return {}
	var pick: Dictionary = ls[0]
	for l in ls:
		var sw := float(l.get("switch_m", 0.0))
		if distance_m >= sw:
			pick = l
	return pick


func runtime_glb_path(asset_id: String, level: int = 0) -> String:
	var l := lod_for_distance(asset_id, 0.0, level)
	return str(l.get("runtime_glb", ""))


func source_glb_path(asset_id: String, level: int = 0) -> String:
	var l := lod_for_distance(asset_id, 0.0, level)
	return str(l.get("source_glb", ""))


func collision(asset_id: String) -> Dictionary:
	var c = get_asset(asset_id).get("collision", {})
	return c if typeof(c) == TYPE_DICTIONARY else {}


func collision_node_name(asset_id: String) -> String:
	return str(collision(asset_id).get("node", "")) if collision(asset_id).get("node") != null else ""


## 返回挂点（可按 role 过滤，如 "door_hinge" / "sign" / "window_interact" / "entry" / "gym_emblem"）。
func attachments(asset_id: String, role: String = "") -> Array:
	var a := get_asset(asset_id)
	var src = a.get("attachments", [])
	var out: Array = []
	if typeof(src) != TYPE_ARRAY:
		return out
	for item in src:
		if typeof(item) != TYPE_DICTIONARY:
			continue
		if role == "" or str(item.get("role", "")) == role:
			out.append(item)
	return out


func find_attachment(asset_id: String, anchor_name: String) -> Dictionary:
	for item in attachments(asset_id):
		if str(item.get("name", "")) == anchor_name:
			return item
	return {}


func doors(asset_id: String) -> Dictionary:
	var d = get_asset(asset_id).get("doors", {})
	return d if typeof(d) == TYPE_DICTIONARY else {}


## 运行时占位资源名（旧 GLB / building_style_N / 地标 type）→ asset_id；找不到或暂无对应资产返回 ""。
func placeholder_to_asset(group: String, name: String) -> String:
	var g = placeholders.get(group, {})
	if typeof(g) != TYPE_DICTIONARY:
		return ""
	var m = g.get("map", {})
	if typeof(m) != TYPE_DICTIONARY:
		return ""
	var v = m.get(name)
	return "" if v == null else str(v)


func skin_status(asset_id: String) -> String:
	return str(get_asset(asset_id).get("skin_status", ""))


## 自检：所有资产都有 LOD 记录且来源 GLB 路径已登记（不访问磁盘，只校验目录结构）。
func validate() -> Dictionary:
	var errors: Array = []
	if assets.is_empty():
		errors.append("assets 为空（catalog 未加载或为空）")
	for id in assets.keys():
		var a: Dictionary = assets[id]
		var ls: Array = a.get("lods", [])
		if ls.is_empty():
			errors.append("%s: 无 LOD 记录" % id)
		for l in ls:
			if str(l.get("runtime_glb", "")) == "":
				errors.append("%s: LOD%d 缺少 runtime_glb" % [id, int(l.get("level", 0))])
		var kind := str(a.get("kind", ""))
		var cn = collision(str(id)).get("node")
		if kind != "plant" and kind != "small" and (cn == null or str(cn) == ""):
			errors.append("%s: 缺少 collision.node" % id)
	return {"ok": errors.is_empty(), "errors": errors, "assets": assets.size(), "modules": modules.size()}
