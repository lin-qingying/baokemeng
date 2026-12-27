extends RefCounted
## PPWorld 源数据 / 构建产物读取层
## - 线程安全：read_chunk_cpu() 只读文件、不修改共享状态，可在 WorkerThreadPool 调用
## - 主线程缓存：get_tile()/height_at_global()/sample_height_world()

const DEFAULT_ROOT := "res://data/ppworld/"
const REQUIRED_VERSION := 2
const Coords := preload("res://scripts/pp/pp_coords.gd")
const AssetCatalogScript := preload("res://scripts/pp/pp_asset_catalog.gd")

# Surface Type 枚举（PPST）
const SURF_NATURAL := 0
const SURF_DIRT := 1
const SURF_ROCK := 2
const SURF_SAND := 3
const SURF_STONE_PAVED := 4
const SURF_STONE_BRIDGE := 5
const SURF_WOOD_BRIDGE := 6
const SURF_MUD := 7
const SURF_TUNNEL := 8
const SURF_WATER := 9

# Geographic Mask 位（PPGM）
const MASK_LAND := 1
const MASK_WATER := 2
const MASK_WETLAND := 4

var root := DEFAULT_ROOT

var manifest: Dictionary = {}
var index: Dictionary = {}
var region: Dictionary = {}
var _zones_sorted: Array = []
var coords
var format_version := 0
var chunk_size := 64
var cells := 64
var grid := 65
var nch_x := 6
var nch_z := 6
var nch := 6
var world_min_x := -192.0
var world_max_x := 192.0
var world_min_z := -192.0
var world_max_z := 192.0
var world_min := -192.0
var world_max := 192.0
var height_offset := -8.0
var height_scale := 0.001099
var lods: Array = [1, 2, 4]
var sea_level := 0.0
var nav_mode := "corner"
var cell_layers := false

var chunks: Array = []
var _chunk_meta := {}
var _tiles := {}        # "cx,cz" -> cpu tile dict（主线程 LRU 缓存）
var _tile_order: Array = []
var _tile_limit := 48
var _height_tiles := {} # "cx,cz" -> 仅高度（用于跨块法线，LRU）
var _height_order: Array = []
var _height_limit := 64
var _missing := {}      # "cx,cz" -> true（模拟缺失，验证回退）
var _corrupt := {}      # "cx,cz" -> true（模拟文件损坏，验证回退）

var roads: Array = []
var rivers: Array = []
var buildings: Array = []
var asset_catalog = null            # pp_asset_catalog.gd：asset_id → LOD/COL/ATT（catalog.json）
var veg_assets: Array = []
var veg_by_id := {}
var lakes: Array = []
var ocean: Dictionary = {}
var landmarks: Array = []
var landmark_by_id := {}
var special_geometry: Array = []
var special_by_id := {}

var _coarse_loaded := false
var _coarse_heights := PackedFloat32Array()
var _coarse_grid := 97
var _coarse_grid_x := 97
var _coarse_grid_z := 97
var _coarse_stride := 4
var _coarse_offset := -8.0
var _coarse_scale := 0.001099


func load_all(data_root: String = DEFAULT_ROOT) -> bool:
	root = data_root if data_root.ends_with("/") else data_root + "/"
	var m_txt := FileAccess.get_file_as_string(root + "manifest.json")
	var i_txt := FileAccess.get_file_as_string(root + "build/index.json")
	if m_txt == "" or i_txt == "":
		push_error("PPWorldData: manifest/index missing at " + root)
		return false
	var md = JSON.parse_string(m_txt)
	var id = JSON.parse_string(i_txt)
	if typeof(md) != TYPE_DICTIONARY or typeof(id) != TYPE_DICTIONARY:
		push_error("PPWorldData: bad manifest/index json")
		return false
	manifest = md
	index = id
	format_version = int(md.get("format_version", 0))
	var rg = index.get("region", {})
	region = rg if typeof(rg) == TYPE_DICTIONARY else {}
	_zones_sorted = []
	for zone in region.get("zones", []):
		if typeof(zone) == TYPE_DICTIONARY:
			_zones_sorted.append(zone)
	_zones_sorted.sort_custom(func(a, b): return int(a.get("priority", 0)) > int(b.get("priority", 0)))
	coords = Coords.new(root + "coordinate_system.json")

	var w: Dictionary = index["world"]
	chunk_size = int(w["chunk_size"])
	cells = int(w["chunk_cells"])
	grid = int(w["grid"])
	nch_x = int(w["chunks_x"])
	nch_z = int(w.get("chunks_z", w["chunks_x"]))
	nch = nch_x
	world_min_x = float(w["world_min"][0])
	world_min_z = float(w["world_min"][1])
	world_max_x = float(w["world_max"][0])
	world_max_z = float(w["world_max"][1])
	world_min = world_min_x
	world_max = world_max_x
	sea_level = float(w.get("sea_level", 0.0))
	nav_mode = str(w.get("nav_mode", "corner"))
	cell_layers = bool(w.get("cell_layers", false))
	var he: Dictionary = w["height_encoding"]
	height_offset = float(he["offset"])
	height_scale = float(he["scale"])

	chunks = index["chunks"]
	for c in chunks:
		_chunk_meta["%d,%d" % [int(c["cx"]), int(c["cz"])]] = c

	var r_txt := FileAccess.get_file_as_string(root + "infrastructure/roads/roads.json")
	var v_txt := FileAccess.get_file_as_string(root + "geography/rivers/rivers.json")
	var b_txt := FileAccess.get_file_as_string(root + "settlements/buildings.json")
	var g_txt := FileAccess.get_file_as_string(root + "objects/vegetation/vegetation.json")
	var l_txt := FileAccess.get_file_as_string(root + "geography/lakes/lakes.json")
	var lm_txt := FileAccess.get_file_as_string(root + "objects/landmarks/landmarks.json")
	var sg_txt := FileAccess.get_file_as_string(root + "terrain/special_geometry/special_geometry.json")
	var rd = JSON.parse_string(r_txt)
	var rv = JSON.parse_string(v_txt)
	var bd = JSON.parse_string(b_txt)
	var vg = JSON.parse_string(g_txt)
	var lk = JSON.parse_string(l_txt)
	var lm = JSON.parse_string(lm_txt)
	var sg = JSON.parse_string(sg_txt)
	if typeof(rd) == TYPE_DICTIONARY:
		roads = rd.get("roads", [])
	if typeof(rv) == TYPE_DICTIONARY:
		rivers = rv.get("rivers", [])
	if typeof(bd) == TYPE_DICTIONARY:
		buildings = bd.get("buildings", [])
	if typeof(vg) == TYPE_DICTIONARY:
		veg_assets = vg.get("assets", [])
		for a in veg_assets:
			veg_by_id[int(a["id"])] = a
	if typeof(lk) == TYPE_DICTIONARY:
		lakes = lk.get("lakes", [])
		ocean = lk.get("ocean", {})
		for lake in lakes:
			var poly := PackedVector2Array()
			for p in lake.get("polygon_local", []):
				poly.append(Vector2(float(p[0]), float(p[1])))
			lake["poly"] = poly
	if typeof(lm) == TYPE_DICTIONARY:
		landmarks = lm.get("landmarks", [])
		for l in landmarks:
			landmark_by_id[str(l["id"])] = l
	if typeof(sg) == TYPE_DICTIONARY:
		special_geometry = sg.get("objects", [])
		for o in special_geometry:
			special_by_id[str(o["id"])] = o
	_resolve_building_assets()
	return true


## 资产目录绑定：buildings.json 的 asset_id → catalog → LOD0 GLB（model）/ 碰撞高度 / 整体高度。
## GLB 未同步（res://assets/library 缺失）或 catalog 缺失时保持原样，pp_building 自动回退程序化占位建筑。
func _resolve_building_assets() -> void:
	if asset_catalog == null:
		asset_catalog = AssetCatalogScript.new()
		asset_catalog.load_catalog("res://data/assets/catalog.json")
	if asset_catalog == null or asset_catalog.assets.is_empty():
		return
	for b in buildings:
		var aid := str(b.get("asset_id", ""))
		if aid == "":
			aid = asset_catalog.placeholder_to_asset("buildings", str(b.get("resource_id", "")))
		if aid == "":
			continue
		b["asset_id"] = aid
		if not asset_catalog.has_asset(aid):
			continue
		var entry: Dictionary = asset_catalog.get_asset(aid)
		var lod0: Dictionary = asset_catalog.lod_for_distance(aid, 0.0, 0)
		var rp := str(lod0.get("runtime_glb", ""))
		if rp != "" and ResourceLoader.exists(rp):
			b["model"] = rp
		var col: Dictionary = asset_catalog.collision(aid)
		var csize = col.get("size_m")
		if typeof(csize) == TYPE_ARRAY and csize.size() >= 3:
			b["collision_height"] = float(csize[2])
		var dims = entry.get("dimensions_m")
		if not b.has("height") and typeof(dims) == TYPE_ARRAY and dims.size() >= 3:
			b["height"] = float(dims[2])


## 版本检测：返回是否需要迁移/重建（供运行时与迁移工具使用）
static func check_manifest_version(md: Dictionary) -> Dictionary:
	var v := int(md.get("format_version", 0))
	var fmt := str(md.get("format", ""))
	return {
		"format": fmt,
		"version": v,
		"required_version": REQUIRED_VERSION,
		"needs_migration": fmt != "PPWorld" or v < REQUIRED_VERSION,
		"status": ("up_to_date" if (fmt == "PPWorld" and v >= REQUIRED_VERSION) else ("not_initialized" if v == 0 else "needs_migration")),
	}


func needs_migration() -> bool:
	return bool(check_manifest_version(manifest).get("needs_migration", false))


func chunk_meta(cx: int, cz: int) -> Dictionary:
	return _chunk_meta.get("%d,%d" % [cx, cz], {})


func set_simulate_missing(cx: int, cz: int) -> void:
	_missing["%d,%d" % [cx, cz]] = true


func clear_simulate_missing(cx: int, cz: int) -> void:
	_missing.erase("%d,%d" % [cx, cz])


func set_simulate_corrupt(cx: int, cz: int) -> void:
	_corrupt["%d,%d" % [cx, cz]] = true


func clear_simulate_corrupt(cx: int, cz: int) -> void:
	_corrupt.erase("%d,%d" % [cx, cz])


func cache_sizes() -> Dictionary:
	return {"tiles": _tiles.size(), "tile_limit": _tile_limit,
		"height_tiles": _height_tiles.size(), "height_limit": _height_limit}


# ---------------------------------------------------------------------------
# 二进制解析（纯函数，可在线程中调用）
# ---------------------------------------------------------------------------
func parse_height_bytes(b: PackedByteArray, cx: int, cz: int) -> Dictionary:
	if b.size() < 36 + grid * grid * 2:
		return {}
	if b.slice(0, 4).get_string_from_utf8() != "PPHT":
		return {}
	if b.decode_u16(4) != REQUIRED_VERSION:
		return {}
	if b.decode_u16(8) != cx or b.decode_u16(10) != cz:
		return {}
	if b.decode_u16(12) != cells or b.decode_u16(14) != grid:
		return {}
	var count := b.decode_u32(32)
	if count != grid * grid:
		return {}
	var offset := b.decode_float(24)
	var scale := b.decode_float(28)
	var heights := PackedFloat32Array()
	heights.resize(count)
	for i in range(count):
		heights[i] = offset + float(b.decode_u16(36 + i * 2)) * scale
	return {
		"heights": heights,
		"offset": offset,
		"scale": scale,
		"min_h": b.decode_float(16),
		"max_h": b.decode_float(20),
		"grid": grid,
	}


func parse_weight_bytes(b: PackedByteArray, cx: int, cz: int) -> PackedByteArray:
	if b.size() < 16 + grid * grid * 4:
		return PackedByteArray()
	if b.slice(0, 4).get_string_from_utf8() != "PPWT":
		return PackedByteArray()
	if b.decode_u16(4) != REQUIRED_VERSION or b.decode_u16(6) != cx or b.decode_u16(8) != cz or b.decode_u16(10) != grid:
		return PackedByteArray()
	if b.decode_u32(12) != grid * grid:
		return PackedByteArray()
	return b.slice(16, 16 + grid * grid * 4)


func parse_surface_bytes(b: PackedByteArray, cx: int, cz: int) -> PackedByteArray:
	if b.size() < 16 + grid * grid:
		return PackedByteArray()
	if b.slice(0, 4).get_string_from_utf8() != "PPST":
		return PackedByteArray()
	if b.decode_u16(4) != REQUIRED_VERSION or b.decode_u16(6) != cx or b.decode_u16(8) != cz or b.decode_u16(10) != grid:
		return PackedByteArray()
	if b.decode_u32(12) != grid * grid:
		return PackedByteArray()
	return b.slice(16, 16 + grid * grid)


func parse_mask_bytes(b: PackedByteArray, cx: int, cz: int) -> PackedByteArray:
	if b.size() < 16 + grid * grid:
		return PackedByteArray()
	if b.slice(0, 4).get_string_from_utf8() != "PPGM":
		return PackedByteArray()
	if b.decode_u16(4) != REQUIRED_VERSION or b.decode_u16(6) != cx or b.decode_u16(8) != cz or b.decode_u16(10) != grid:
		return PackedByteArray()
	if b.decode_u32(12) != grid * grid:
		return PackedByteArray()
	return b.slice(16, 16 + grid * grid)


func parse_veg_bytes(b: PackedByteArray, cx: int, cz: int) -> Array:
	if b.size() < 16 or b.slice(0, 4).get_string_from_utf8() != "PPVG":
		return []
	if b.decode_u16(4) != REQUIRED_VERSION or b.decode_u16(6) != cx or b.decode_u16(8) != cz:
		return []
	var count := b.decode_u16(10)
	if b.size() < 16 + count * 24:
		return []
	var out: Array = []
	var off := 16
	for i in range(count):
		var rec := {
			"asset_id": b.decode_u16(off),
			"variant": b.decode_u16(off + 2),
			"pos": Vector3(b.decode_float(off + 4), b.decode_float(off + 8), b.decode_float(off + 12)),
			"yaw": b.decode_float(off + 16),
			"scale": b.decode_float(off + 20),
		}
		out.append(rec)
		off += 24
	return out


func parse_nav_bytes(b: PackedByteArray, cx: int, cz: int) -> Dictionary:
	if b.size() < 16 + grid * grid * 5:
		return {}
	if b.slice(0, 4).get_string_from_utf8() != "PPNV":
		return {}
	if b.decode_u16(4) != REQUIRED_VERSION or b.decode_u16(6) != cx or b.decode_u16(8) != cz or b.decode_u16(10) != grid:
		return {}
	if b.decode_u32(12) != grid * grid:
		return {}
	var count := grid * grid
	var walk := b.slice(16, 16 + count)
	var hbytes := b.slice(16 + count, 16 + count * 5)
	var heights := PackedFloat32Array()
	heights.resize(count)
	for i in range(count):
		heights[i] = hbytes.decode_float(i * 4)
	return {"walkable": walk, "heights": heights}


## 读取四邻 Chunk 边界高度（纯文件读取，可在工作线程调用）：用于跨块法线连续
## 返回 n/s/w/e 四个 PackedFloat32Array（长度 grid）；邻块不存在时为空数组，由调用方回退自身边界
func read_edge_heights(cx: int, cz: int) -> Dictionary:
	var out := {"n": PackedFloat32Array(), "s": PackedFloat32Array(), "w": PackedFloat32Array(), "e": PackedFloat32Array()}
	# 西邻 (cx-1, cz) 的东边一列 lx=cells-1；东邻 (cx+1, cz) 的西边一列 lx=0
	out["w"] = _read_edge_line(cx - 1, cz, false, cells - 1)
	out["e"] = _read_edge_line(cx + 1, cz, false, 0)
	# 北邻 (cx, cz-1) 的南边一行 lz=cells-1；南邻 (cx, cz+1) 的北边一行 lz=0
	out["n"] = _read_edge_line(cx, cz - 1, true, cells - 1)
	out["s"] = _read_edge_line(cx, cz + 1, true, 0)
	return out


func _read_edge_line(ncx: int, ncz: int, is_row: bool, line: int) -> PackedFloat32Array:
	if ncx < 0 or ncz < 0 or ncx >= nch_x or ncz >= nch_z:
		return PackedFloat32Array()
	var cid := "c_%d_%d" % [ncx, ncz]
	var b := FileAccess.get_file_as_bytes(root + "terrain/height/" + cid + ".hgt")
	if b.size() < 36 + grid * grid * 2:
		return PackedFloat32Array()
	if b.slice(0, 4).get_string_from_utf8() != "PPHT" or b.decode_u16(4) != REQUIRED_VERSION:
		return PackedFloat32Array()
	if b.decode_u16(8) != ncx or b.decode_u16(10) != ncz or b.decode_u16(12) != cells or b.decode_u16(14) != grid:
		return PackedFloat32Array()
	var offset := b.decode_float(24)
	var scale := b.decode_float(28)
	var out := PackedFloat32Array()
	out.resize(grid)
	for k in range(grid):
		var idx: int = (line * grid + k) if is_row else (k * grid + line)
		out[k] = offset + float(b.decode_u16(36 + idx * 2)) * scale
	return out


## 工作线程入口：读取单个 Chunk 的 CPU 数据（高度 + 权重 + 植被 + 导航源）
func read_chunk_cpu(cx: int, cz: int) -> Dictionary:
	var key := "%d,%d" % [cx, cz]
	if _missing.has(key):
		return {"ok": false, "missing": true, "cx": cx, "cz": cz}
	if _corrupt.has(key):
		return {"ok": false, "corrupt": true, "cx": cx, "cz": cz}
	var cid := "c_%d_%d" % [cx, cz]
	var hb := FileAccess.get_file_as_bytes(root + "terrain/height/" + cid + ".hgt")
	var tile := parse_height_bytes(hb, cx, cz)
	if tile.is_empty():
		return {"ok": false, "cx": cx, "cz": cz}
	var wb := FileAccess.get_file_as_bytes(root + "terrain/material_weights/" + cid + ".wgt")
	var weights := parse_weight_bytes(wb, cx, cz)
	if weights.is_empty():
		return {"ok": false, "cx": cx, "cz": cz}
	tile["weights"] = weights
	var vb := FileAccess.get_file_as_bytes(root + "objects/vegetation/" + cid + ".veg")
	tile["veg"] = parse_veg_bytes(vb, cx, cz)
	var nb := FileAccess.get_file_as_bytes(root + "build/navigation/" + cid + ".nav")
	tile["nav"] = parse_nav_bytes(nb, cx, cz)
	var sb := FileAccess.get_file_as_bytes(root + "terrain/surface_type/" + cid + ".srf")
	tile["surface"] = parse_surface_bytes(sb, cx, cz)
	var mb := FileAccess.get_file_as_bytes(root + "geography/surface_masks/" + cid + ".msk")
	tile["mask"] = parse_mask_bytes(mb, cx, cz)
	tile["ok"] = true
	tile["cx"] = cx
	tile["cz"] = cz
	return tile


# ---------------------------------------------------------------------------
# 主线程缓存与高度查询
# ---------------------------------------------------------------------------
func put_tile(cx: int, cz: int, tile: Dictionary) -> void:
	var key := "%d,%d" % [cx, cz]
	_tiles[key] = tile
	if key in _tile_order:
		_tile_order.erase(key)
	_tile_order.append(key)
	while _tiles.size() > _tile_limit and _tile_order.size() > 0:
		var old = _tile_order.pop_front()
		if old != key:
			_tiles.erase(old)
	_height_tiles[key] = {"heights": tile["heights"], "grid": tile["grid"]}
	if key in _height_order:
		_height_order.erase(key)
	_height_order.append(key)
	while _height_tiles.size() > _height_limit and _height_order.size() > 0:
		var old_h = _height_order.pop_front()
		if old_h != key:
			_height_tiles.erase(old_h)


func get_tile(cx: int, cz: int) -> Dictionary:
	var key := "%d,%d" % [cx, cz]
	if _tiles.has(key):
		return _tiles[key]
	var t := read_chunk_cpu(cx, cz)
	if t.get("ok", false):
		put_tile(cx, cz, t)
		return t
	return {}


func _get_height_tile(cx: int, cz: int) -> Dictionary:
	var key := "%d,%d" % [cx, cz]
	if _height_tiles.has(key):
		return _height_tiles[key]
	if _missing.has(key) or _corrupt.has(key):
		return {}
	var cid := "c_%d_%d" % [cx, cz]
	var hb := FileAccess.get_file_as_bytes(root + "terrain/height/" + cid + ".hgt")
	var tile := parse_height_bytes(hb, cx, cz)
	if tile.is_empty():
		return {}
	_height_tiles[key] = {"heights": tile["heights"], "grid": tile["grid"]}
	if key in _height_order:
		_height_order.erase(key)
	_height_order.append(key)
	while _height_tiles.size() > _height_limit and _height_order.size() > 0:
		var old_h = _height_order.pop_front()
		if old_h != key:
			_height_tiles.erase(old_h)
	return _height_tiles[key]


func load_coarse() -> void:
	if _coarse_loaded:
		return
	_coarse_loaded = true
	var b := FileAccess.get_file_as_bytes(root + "build/terrain/fallback_coarse.hgt")
	if b.size() < 28 or b.slice(0, 4).get_string_from_utf8() != "PPHF":
		push_error("PPWorldData: fallback coarse missing")
		return
	_coarse_grid_x = int(round((world_max_x - world_min_x) / float(_coarse_stride))) + 1
	_coarse_grid_z = int(round((world_max_z - world_min_z) / float(_coarse_stride))) + 1
	_coarse_grid = _coarse_grid_x
	_coarse_offset = b.decode_float(16)
	_coarse_scale = b.decode_float(20)
	var count := b.decode_u32(24)
	if count != _coarse_grid_x * _coarse_grid_z:
		_coarse_heights = PackedFloat32Array()
		return
	_coarse_heights.resize(count)
	for i in range(count):
		_coarse_heights[i] = _coarse_offset + float(b.decode_u16(28 + i * 2)) * _coarse_scale


## 低精度回退：按全局采样索引双线性采样 4m 粗网格
func coarse_height_global(ix: float, iz: float) -> float:
	load_coarse()
	if _coarse_heights.is_empty():
		return 0.0
	var fx := clampf(ix / float(_coarse_stride), 0.0, float(_coarse_grid_x) - 1.001)
	var fz := clampf(iz / float(_coarse_stride), 0.0, float(_coarse_grid_z) - 1.001)
	var x0 := int(floor(fx))
	var z0 := int(floor(fz))
	var tx := fx - x0
	var tz := fz - z0
	var h00 := _coarse_heights[z0 * _coarse_grid_x + x0]
	var h10 := _coarse_heights[z0 * _coarse_grid_x + x0 + 1]
	var h01 := _coarse_heights[(z0 + 1) * _coarse_grid_x + x0]
	var h11 := _coarse_heights[(z0 + 1) * _coarse_grid_x + x0 + 1]
	return (h00 * (1.0 - tx) + h10 * tx) * (1.0 - tz) + (h01 * (1.0 - tx) + h11 * tx) * tz


func coarse_height_world(x: float, z: float) -> float:
	var ix := (x - world_min_x) / 1.0
	var iz := (z - world_min_z) / 1.0
	return coarse_height_global(ix, iz)


## 全局采样索引高度：跨块边界用相邻块 tile 采样，保证法线连续
func height_at_global(ix: int, iz: int) -> float:
	var max_x := nch_x * cells
	var max_z := nch_z * cells
	var cx_i := clampi(ix, 0, max_x)
	var cz_i := clampi(iz, 0, max_z)
	var cx := mini(cx_i / cells, nch_x - 1)
	var cz := mini(cz_i / cells, nch_z - 1)
	var lx := cx_i - cx * cells
	var lz := cz_i - cz * cells
	var tile := _get_height_tile(cx, cz)
	if tile.is_empty():
		return coarse_height_global(float(cx_i), float(cz_i))
	return tile["heights"][lz * grid + lx]


## 世界坐标 (米) 双线性采样地表高度
func sample_height_world(x: float, z: float) -> float:
	var max_x := nch_x * cells
	var max_z := nch_z * cells
	var fx := clampf((x - world_min_x) / 1.0, 0.0, float(max_x) - 0.001)
	var fz := clampf((z - world_min_z) / 1.0, 0.0, float(max_z) - 0.001)
	var ix := int(floor(fx))
	var iz := int(floor(fz))
	var tx := fx - ix
	var tz := fz - iz
	var h00 := height_at_global(ix, iz)
	var h10 := height_at_global(ix + 1, iz)
	var h01 := height_at_global(ix, iz + 1)
	var h11 := height_at_global(ix + 1, iz + 1)
	return (h00 * (1.0 - tx) + h10 * tx) * (1.0 - tz) + (h01 * (1.0 - tx) + h11 * tx) * tz


func world_to_chunk(x: float, z: float) -> Vector2i:
	return Vector2i(int(floor((x - world_min_x) / float(chunk_size))), int(floor((z - world_min_z) / float(chunk_size))))


func chunk_origin(cx: int, cz: int) -> Vector2:
	return Vector2(world_min_x + cx * chunk_size, world_min_z + cz * chunk_size)


# ---------------------------------------------------------------------------
# Surface Type / Geographic Mask / 导航查询（世界坐标）
# ---------------------------------------------------------------------------
func _cell_tile(x: float, z: float) -> Dictionary:
	var c := world_to_chunk(x, z)
	if c.x < 0 or c.y < 0 or c.x >= nch_x or c.y >= nch_z:
		return {}
	return get_tile(c.x, c.y)


func _cell_index(x: float, z: float) -> Vector2i:
	var ix := clampi(int(round(x - world_min_x)), 0, nch_x * cells)
	var iz := clampi(int(round(z - world_min_z)), 0, nch_z * cells)
	return Vector2i(ix, iz)


func _cell_layer_value(arr: PackedByteArray, x: float, z: float) -> int:
	if arr.is_empty():
		return -1
	var c := world_to_chunk(x, z)
	if c.x < 0 or c.y < 0 or c.x >= nch_x or c.y >= nch_z:
		return -1
	var ox := world_min_x + c.x * chunk_size
	var oz := world_min_z + c.y * chunk_size
	var i := clampi(int(floor(x - ox)), 0, cells - 1)
	var j := clampi(int(floor(z - oz)), 0, cells - 1)
	return int(arr[j * grid + i])


func surface_type_world(x: float, z: float) -> int:
	var t := _cell_tile(x, z)
	if t.is_empty() or not t.has("surface"):
		return SURF_NATURAL
	var s: PackedByteArray = t["surface"]
	if s.is_empty():
		return SURF_NATURAL
	if cell_layers:
		var cv := _cell_layer_value(s, x, z)
		return cv if cv >= 0 else SURF_NATURAL
	var g := _cell_index(x, z)
	var cx := mini(g.x / cells, nch_x - 1)
	var cz := mini(g.y / cells, nch_z - 1)
	var lx := g.x - cx * cells
	var lz := g.y - cz * cells
	return int(s[lz * grid + lx])


func mask_at_world(x: float, z: float) -> int:
	var t := _cell_tile(x, z)
	if t.is_empty() or not t.has("mask"):
		return 0
	var m: PackedByteArray = t["mask"]
	if m.is_empty():
		return 0
	if cell_layers:
		var cv := _cell_layer_value(m, x, z)
		return cv if cv >= 0 else 0
	var g := _cell_index(x, z)
	var cx := mini(g.x / cells, nch_x - 1)
	var cz := mini(g.y / cells, nch_z - 1)
	var lx := g.x - cx * cells
	var lz := g.y - cz * cells
	return int(m[lz * grid + lx])


func nav_walkable_world(x: float, z: float) -> bool:
	# 与导航网格单元一致：点所在 1m 单元的 4 个角点全部可行走才算可走（含障碍避让）
	var cx := clampi(int(floor((x - world_min_x) / float(chunk_size))), 0, nch_x - 1)
	var cz := clampi(int(floor((z - world_min_z) / float(chunk_size))), 0, nch_z - 1)
	var t := get_tile(cx, cz)
	if t.is_empty():
		return true
	var nav: Dictionary = t.get("nav", {})
	if nav.is_empty():
		return true
	var walk: PackedByteArray = nav["walkable"]
	if walk.is_empty():
		return true
	var ox := world_min_x + cx * chunk_size
	var oz := world_min_z + cz * chunk_size
	var fx := clampf(x - ox, 0.0, float(cells) - 0.0001)
	var fz := clampf(z - oz, 0.0, float(cells) - 0.0001)
	var i := int(floor(fx))
	var j := int(floor(fz))
	if nav_mode == "cell":
		return walk[j * grid + i] != 0
	var i00 := j * grid + i
	var i10 := j * grid + i + 1
	var i01 := (j + 1) * grid + i
	var i11 := (j + 1) * grid + i + 1
	return walk[i00] != 0 and walk[i10] != 0 and walk[i01] != 0 and walk[i11] != 0


func nav_height_world(x: float, z: float) -> float:
	var t := _cell_tile(x, z)
	if t.is_empty():
		return sample_height_world(x, z)
	var nav: Dictionary = t.get("nav", {})
	if nav.is_empty():
		return sample_height_world(x, z)
	var hs: PackedFloat32Array = nav["heights"]
	var g := _cell_index(x, z)
	var cx := mini(g.x / cells, nch_x - 1)
	var cz := mini(g.y / cells, nch_z - 1)
	var lx := g.x - cx * cells
	var lz := g.y - cz * cells
	return float(hs[lz * grid + lx])


func lake_at_world(x: float, z: float) -> Dictionary:
	for lake in lakes:
		var poly: PackedVector2Array = lake.get("poly", PackedVector2Array())
		if poly.size() >= 3 and Geometry2D.is_point_in_polygon(Vector2(x, z), poly):
			return lake
	return {}


func lake_distance_to_center(lake: Dictionary, x: float, z: float) -> float:
	var c: Array = lake.get("center", [0.0, 0.0])
	return Vector2(x - float(c[0]), z - float(c[1])).length()


# ---------------------------------------------------------------------------
# 区域元数据（区域名 / 出生点 / 分区 / 表现层风格 / 自检配置）
# 旧原型数据无 region 块时返回兼容默认值，不改变原型行为。
# ---------------------------------------------------------------------------
func has_region() -> bool:
	return not region.is_empty()


func region_id() -> String:
	return str(region.get("id", ""))


func region_name() -> String:
	return str(region.get("name", ""))


func region_title() -> String:
	return str(region.get("title", region.get("name", "")))


func region_default_zone() -> String:
	return str(region.get("default_zone", region.get("name", "")))


func spawn_point() -> Vector2:
	var sp = region.get("spawn", null)
	if typeof(sp) == TYPE_DICTIONARY:
		return Vector2(float(sp.get("x", 0.0)), float(sp.get("z", 0.0)))
	if typeof(sp) == TYPE_ARRAY and (sp as Array).size() >= 2:
		return Vector2(float(sp[0]), float(sp[1]))
	return Vector2(-104.0, -56.0)


func style_config() -> Dictionary:
	## 风格层与地图数据分离：region.style 只引用 preset 名；参数从 res://data/styles/<preset>.json 读取。
	## 区域 style 里的其它键可覆盖预设参数（preset/note 除外），缺预设文件时回退到内联 style。
	var st = region.get("style", {})
	if typeof(st) != TYPE_DICTIONARY:
		return {}
	var out: Dictionary = st.duplicate(true)
	var preset_name := str(st.get("preset", ""))
	if preset_name != "":
		var ppath := "res://data/styles/%s.json" % preset_name
		if FileAccess.file_exists(ppath):
			var pj = JSON.parse_string(FileAccess.get_file_as_string(ppath))
			if typeof(pj) == TYPE_DICTIONARY:
				var ps = pj.get("style", pj)
				if typeof(ps) == TYPE_DICTIONARY:
					var merged: Dictionary = ps.duplicate(true)
					for k in st.keys():
						if k == "preset" or k == "note":
							continue
						merged[k] = st[k]
					merged["preset"] = preset_name
					if st.has("note"):
						merged["note"] = st["note"]
					out = merged
	return out


func selftest_config() -> Dictionary:
	var st = region.get("selftest", {})
	return st if typeof(st) == TYPE_DICTIONARY else {}


func _zone_matches(zone: Dictionary, x: float, z: float) -> bool:
	var t := str(zone.get("type", "all"))
	if t == "circle":
		var c: Array = zone.get("center", [0.0, 0.0])
		var r := float(zone.get("radius", 0.0))
		if Vector2(x - float(c[0]), z - float(c[1])).length() > r:
			return false
	elif t == "rect":
		var b: Array = zone.get("bounds", [0.0, 0.0, 0.0, 0.0])
		if x < float(b[0]) or x > float(b[2]) or z < float(b[1]) or z > float(b[3]):
			return false
	var req = zone.get("require", {})
	if typeof(req) == TYPE_DICTIONARY:
		var rq: Dictionary = req
		if rq.has("water"):
			var is_water := (mask_at_world(x, z) & MASK_WATER) != 0
			if is_water != bool(rq["water"]):
				return false
		if rq.has("surface"):
			if surface_type_world(x, z) != int(rq["surface"]):
				return false
		if rq.has("mask_bit"):
			if (mask_at_world(x, z) & int(rq["mask_bit"])) == 0:
				return false
		if rq.has("height_min") or rq.has("height_max"):
			var h := sample_height_world(x, z)
			if rq.has("height_min") and h < float(rq["height_min"]):
				return false
			if rq.has("height_max") and h > float(rq["height_max"]):
				return false
	return true


func zone_name_at(x: float, z: float) -> String:
	for zone in _zones_sorted:
		if _zone_matches(zone, x, z):
			return str(zone.get("name", ""))
	return region_default_zone()
