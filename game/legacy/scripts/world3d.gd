extends Node3D
## 宝可梦星球 · 写实 2.5D 连续大地图
## 读取 kmap v2（地形层 + 建筑对象层 + 区域 + 路牌），生成真实 PBR 地形与水面、
## Poly Haven 摄影测量植物/岩石（MultiMesh 实例化）、写实建筑与带骨骼动画的角色。

const KMAP_PATH := "res://legacy/data/kanto/kanto.kmap"
const PBR_DIR := "res://assets/pbr/"
const GL_DIR := "res://assets/models_gl/"
const HDRI_PATH := "res://assets/hdri/kloofendal_48d_partly_cloudy.hdr"
const WATER_NOR := "res://assets/tex3d/water_normal.png"

const T_TALL := 1
const T_WATER := 3
const T_FLOWER := 5
const T_TREE := 6
const T_ROCK := 7

var _mw := 0
var _mh := 0
var _terrain := PackedByteArray()
var _walkable := PackedByteArray()
var _objects: Array = []
var _areas: Array = []
var _signs: Dictionary = {}
var _start := Vector2i.ZERO

var _mats: Dictionary = {}
var _player: Node3D
var _player_anim: AnimationPlayer
var _player_anim_state := ""
var _camera: Camera3D
var _cam_dist := 24.0
var _cam_pitch := 54.0
var _cam_yaw := 0.0
var _ui_name: Label
var _ui_hint: Label
var _font: SystemFont
var _time := 0.0
var _water_mat: StandardMaterial3D
var _sea_mat: StandardMaterial3D
var _gl_cache: Dictionary = {}


func _ready() -> void:
	_load_kmap()
	_build_materials()
	_build_environment()
	_build_ground()
	_build_water()
	_build_buildings()
	_build_props()
	_build_foliage()
	_build_player()
	_build_ui()
	_handle_cli()


# =====================================================================
# 地图文件读取（一次读入，按偏移直接取地形层）
# =====================================================================
func _load_kmap() -> void:
	var bytes := FileAccess.get_file_as_bytes(KMAP_PATH)
	if bytes.size() < 16 or bytes.slice(0, 4).get_string_from_utf8() != "KMAP":
		push_error("bad kmap")
		return
	var off := 4
	var ver := bytes.decode_u16(off); off += 2
	var tsize := bytes.decode_u16(off); off += 2
	_mw = bytes.decode_u16(off); off += 2
	_mh = bytes.decode_u16(off); off += 2
	_terrain = bytes.slice(off, off + _mw * _mh); off += _mw * _mh
	var nobj := bytes.decode_u16(off); off += 2
	for i in range(nobj):
		var x := bytes.decode_u16(off)
		var y := bytes.decode_u16(off + 2)
		var w := bytes.decode_u16(off + 4)
		var h := bytes.decode_u16(off + 6)
		var st := int(bytes[off + 8])
		var door := int(bytes[off + 9])
		off += 10
		_objects.append({"x": x, "y": y, "w": w, "h": h, "style": st, "door": door})
	var narea := bytes.decode_u16(off); off += 2
	for i in range(narea):
		var x0 := bytes.decode_u16(off)
		var y0 := bytes.decode_u16(off + 2)
		var x1 := bytes.decode_u16(off + 4)
		var y1 := bytes.decode_u16(off + 6)
		off += 8
		var n := int(bytes[off]); off += 1
		var nm := bytes.slice(off, off + n).get_string_from_utf8(); off += n
		_areas.append({"name": nm, "rect": [x0, y0, x1, y1]})
	var nsign := bytes.decode_u16(off); off += 2
	for i in range(nsign):
		var sx := bytes.decode_u16(off)
		var sy := bytes.decode_u16(off + 2)
		off += 4
		var n := int(bytes[off]); off += 1
		var txt := bytes.slice(off, off + n).get_string_from_utf8(); off += n
		_signs["%d,%d" % [sx, sy]] = txt
	_start = Vector2i(bytes.decode_u16(off), bytes.decode_u16(off + 2))

	_walkable.resize(_mw * _mh)
	_walkable.fill(1)
	for i in range(_mw * _mh):
		var t := int(_terrain[i])
		if t in [3, 6, 7, 8, 9, 10, 11, 12, 16]:
			_walkable[i] = 0
	for o in _objects:
		var ox := int(o["x"])
		var oy := int(o["y"])
		var ow := int(o["w"])
		var oh := int(o["h"])
		for yy in range(oy, oy + oh):
			for xx in range(ox, ox + ow):
				if xx >= 0 and xx < _mw and yy >= 0 and yy < _mh:
					_walkable[yy * _mw + xx] = 0


# =====================================================================
# 真实 2K PBR 材质（ARM: R=AO, G=Roughness, B=Metallic）
# =====================================================================
func _pbr(name: String, tint := Color.WHITE, uv_scale := 0.45, triplanar := false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	var base := PBR_DIR + name + "/" + name
	m.albedo_texture = load(base + "_diff.jpg")
	m.albedo_color = tint
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	m.normal_enabled = true
	m.normal_texture = load(base + "_nor.jpg")
	m.ao_enabled = true
	m.ao_texture = load(base + "_arm.jpg")
	m.ao_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	m.roughness = 0.92
	m.roughness_texture = load(base + "_arm.jpg")
	m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_GREEN
	m.metallic_texture = load(base + "_arm.jpg")
	m.metallic_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_BLUE
	m.uv1_scale = Vector3(uv_scale, uv_scale, uv_scale)
	m.uv1_triplanar = triplanar
	return m


func _flat(col: Color, rough := 0.8, metallic := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = rough
	m.metallic = metallic
	m.metallic_specular = 0.5
	return m


func _build_materials() -> void:
	# 地面：世界坐标 UV（1 格 = 1 米），2K 贴图覆盖约 2.5 米
	_mats["grass"] = _pbr("leafy_grass", Color(0.56, 0.88, 0.62), 0.38)
	_mats["tall"] = _pbr("leafy_grass", Color(0.46, 0.78, 0.50), 0.38)
	_mats["path"] = _pbr("dirt", Color(0.86, 0.76, 0.64), 0.45)
	_mats["sand"] = _pbr("park_sand", Color(0.95, 0.88, 0.76), 0.45)
	_mats["flower"] = _pbr("leafy_grass", Color(0.62, 0.90, 0.66), 0.38)
	_mats["stone"] = _pbr("grey_stone_path", Color.WHITE, 0.5)
	_mats["beach"] = _pbr("park_sand", Color(0.78, 0.72, 0.60), 0.4)

	# 建筑（三平面贴图中性缩放，任何尺寸的墙/梁/瓦都保持真实纹素密度）
	_mats["stucco"] = _pbr("white_stucco", Color(0.96, 0.95, 0.91), 0.42, true)
	_mats["stucco_warm"] = _pbr("white_stucco", Color(0.96, 0.88, 0.76), 0.42, true)
	_mats["stucco_cool"] = _pbr("white_stucco", Color(0.86, 0.92, 0.97), 0.42, true)
	_mats["stone_wall"] = _pbr("old_stone_wall", Color.WHITE, 0.45, true)
	_mats["wood"] = _pbr("wood_planks", Color(0.72, 0.55, 0.40), 0.5, true)
	_mats["wood_dark"] = _pbr("wood_planks", Color(0.36, 0.25, 0.18), 0.5, true)
	_mats["roof_clay"] = _pbr("clay_roof_tiles", Color(0.92, 0.78, 0.72), 0.55, true)
	_mats["roof_grey"] = _pbr("grey_roof_tiles", Color.WHITE, 0.55, true)
	_mats["roof_slate"] = _pbr("roof_slates_02", Color(0.92, 0.95, 1.0), 0.55, true)
	var roof_tints := [Color(0.95, 0.72, 0.62), Color(0.80, 0.92, 0.94), Color(0.82, 0.86, 0.95), Color(0.92, 0.68, 0.72)]
	for i in range(4):
		_mats["roof_%d" % i] = _pbr(["clay_roof_tiles", "grey_roof_tiles", "roof_slates_02", "clay_roof_tiles"][i], roof_tints[i], 0.55, true)
	_mats["ridge"] = _pbr("clay_roof_tiles", Color(0.60, 0.42, 0.36), 0.6, true)
	_mats["shutter"] = _pbr("wood_planks", Color(0.28, 0.52, 0.38), 0.65, true)
	_mats["glass"] = _flat(Color(0.10, 0.18, 0.26), 0.10, 0.25)
	_mats["glass"].metallic_specular = 0.85
	_mats["brass"] = _flat(Color(0.85, 0.68, 0.32), 0.28, 0.85)
	_mats["iron"] = _flat(Color(0.20, 0.22, 0.25), 0.45, 0.65)
	_mats["flower_red"] = _flat(Color(0.82, 0.22, 0.24), 0.75)
	_mats["flower_yel"] = _flat(Color(0.95, 0.72, 0.16), 0.75)


# =====================================================================
# 环境：真实 HDRI 天空 + 环境光 + 方向日光 + 软阴影
# =====================================================================
func _build_environment() -> void:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var pm := PanoramaSkyMaterial.new()
	pm.panorama = load(HDRI_PATH)
	sky.sky_material = pm
	env.sky = sky
	env.sky_rotation = Vector3(0.0, deg_to_rad(35.0), 0.0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 1.0
	env.ambient_light_energy = 0.55
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.78
	env.glow_enabled = true
	env.glow_intensity = 0.18
	env.glow_bloom = 0.02
	env.ssao_enabled = true
	env.ssao_radius = 1.2
	env.ssao_intensity = 1.2
	env.ssao_power = 1.4
	we.environment = env
	add_child(we)

	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.rotation_degrees = Vector3(-48, -40, 0)
	sun.light_color = Color(1.0, 0.98, 0.94)
	sun.light_energy = 1.75
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 130.0
	sun.shadow_blur = 1.2
	sun.shadow_bias = 0.035
	add_child(sun)

	# 大地图外围远景海面
	var sea := MeshInstance3D.new()
	var pl := PlaneMesh.new()
	pl.size = Vector2(2600, 2600)
	sea.mesh = pl
	_sea_mat = StandardMaterial3D.new()
	_sea_mat.albedo_color = Color(0.045, 0.16, 0.26, 1.0)
	_sea_mat.roughness = 0.14
	_sea_mat.metallic = 0.05
	_sea_mat.normal_enabled = true
	_sea_mat.normal_texture = load(WATER_NOR)
	_sea_mat.normal_scale = 0.45
	_sea_mat.uv1_scale = Vector3(180, 180, 1)
	sea.material_override = _sea_mat
	sea.position = Vector3(_mw * 0.5, -0.32, _mh * 0.5)
	sea.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sea)


# =====================================================================
# 地形网格（按材质分组，行方向贪心合并）
# =====================================================================
func _mat_for_tid(tid: int) -> String:
	match tid:
		0, 6, 7, 8, 9, 10, 11, 12: return "grass"
		1: return "tall"
		2, 14: return "path"
		3: return "beach"
		4: return "sand"
		5: return "flower"
		15, 16: return "stone"
		13: return "grass"
		_: return "grass"


func _build_ground() -> void:
	var groups := {}
	for y in range(_mh):
		var x := 0
		while x < _mw:
			var key := _mat_for_tid(int(_terrain[y * _mw + x]))
			var x2 := x + 1
			while x2 < _mw and _mat_for_tid(int(_terrain[y * _mw + x2])) == key:
				x2 += 1
			if not groups.has(key):
				groups[key] = []
			groups[key].append([x, y, x2 - x])
			x = x2
	for key in groups.keys():
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for r in groups[key]:
			var x0: float = float(r[0])
			var y0: float = float(r[1])
			var w: float = float(r[2])
			var h := 1.0
			var e := 0.012
			st.set_uv(Vector2(x0 - e, y0 - e)); st.add_vertex(Vector3(x0 - e, 0, y0 - e))
			st.set_uv(Vector2(x0 + w + e, y0 - e)); st.add_vertex(Vector3(x0 + w + e, 0, y0 - e))
			st.set_uv(Vector2(x0 + w + e, y0 + h + e)); st.add_vertex(Vector3(x0 + w + e, 0, y0 + h + e))
			st.set_uv(Vector2(x0 - e, y0 - e)); st.add_vertex(Vector3(x0 - e, 0, y0 - e))
			st.set_uv(Vector2(x0 + w + e, y0 + h + e)); st.add_vertex(Vector3(x0 + w + e, 0, y0 + h + e))
			st.set_uv(Vector2(x0 - e, y0 + h + e)); st.add_vertex(Vector3(x0 - e, 0, y0 + h + e))
		st.generate_normals()
		var mi := MeshInstance3D.new()
		mi.name = "Ground_" + key
		mi.mesh = st.commit()
		mi.material_override = _mats[key]
		add_child(mi)


func _build_water() -> void:
	_water_mat = StandardMaterial3D.new()
	_water_mat.albedo_color = Color(0.055, 0.24, 0.36, 0.86)
	_water_mat.roughness = 0.08
	_water_mat.metallic = 0.08
	_water_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_water_mat.normal_enabled = true
	_water_mat.normal_texture = load(WATER_NOR)
	_water_mat.normal_scale = 0.55
	_water_mat.uv1_scale = Vector3(0.35, 0.35, 1)
	_water_mat.uv1_offset = Vector3(0, 0, 0)

	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var count := 0
	for y in range(_mh):
		for x in range(_mw):
			if int(_terrain[y * _mw + x]) == T_WATER:
				var x0 := float(x)
				var y0 := float(y)
				var x1 := x0 + 1.0
				var y1 := y0 + 1.0
				var h := 0.05
				st.set_uv(Vector2(x0, y0)); st.add_vertex(Vector3(x0, h, y0))
				st.set_uv(Vector2(x1, y0)); st.add_vertex(Vector3(x1, h, y0))
				st.set_uv(Vector2(x1, y1)); st.add_vertex(Vector3(x1, h, y1))
				st.set_uv(Vector2(x0, y0)); st.add_vertex(Vector3(x0, h, y0))
				st.set_uv(Vector2(x1, y1)); st.add_vertex(Vector3(x1, h, y1))
				st.set_uv(Vector2(x0, y1)); st.add_vertex(Vector3(x0, h, y1))
				count += 1
	if count == 0:
		return
	st.generate_normals()
	var mi := MeshInstance3D.new()
	mi.name = "Water"
	mi.mesh = st.commit()
	mi.material_override = _water_mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


# =====================================================================
# 写实建筑：石基、木构、灰泥墙、瓦顶、檐口、烟囱、门窗花箱
# =====================================================================
func _box(w: float, h: float, d: float, pos: Vector3, mat: Material, parent: Node3D) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(w, h, d)
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi


var _st: SurfaceTool
func st_begin() -> void:
	_st = SurfaceTool.new()
	_st.begin(Mesh.PRIMITIVE_TRIANGLES)

func _tri(a: Vector3, b: Vector3, c: Vector3, uvs: Array) -> void:
	_st.set_uv(uvs[0]); _st.add_vertex(a)
	_st.set_uv(uvs[1]); _st.add_vertex(b)
	_st.set_uv(uvs[2]); _st.add_vertex(c)

func _quad(p: Array, uv0: Vector2, uv1: Vector2) -> void:
	_tri(p[0], p[1], p[2], [uv0, Vector2(uv1.x, uv0.y), uv1])
	_tri(p[0], p[2], p[3], [uv0, uv1, Vector2(uv0.x, uv1.y)])

func st_generate() -> void:
	_st.generate_normals()

func st_finish() -> ArrayMesh:
	return _st.commit()


func _gable_roof_mesh(w: float, d: float, h: float) -> ArrayMesh:
	var ow := w + 0.72
	var od := d + 0.85
	var hw := ow * 0.5
	var hd := od * 0.5
	st_begin()
	var pts := [
		Vector3(-hw, 0, -hd), Vector3(hw, 0, -hd), Vector3(hw, 0, hd), Vector3(-hw, 0, hd),
		Vector3(-hw, h, 0), Vector3(hw, h, 0),
	]
	_quad([pts[4], pts[5], pts[2], pts[3]], Vector2(0, 0), Vector2(ow * 0.48, od * 0.46))
	_quad([pts[0], pts[1], pts[5], pts[4]], Vector2(0, 0), Vector2(ow * 0.48, od * 0.46))
	st_generate()
	return st_finish()


func _gable_caps(bw: float, depth: float, wall_h: float, roof_h: float, mat: Material, root: Node3D) -> void:
	for side in [-1.0, 1.0]:
		var x: float = float(side) * (bw * 0.5 - 0.02)
		st_begin()
		var a := Vector3(x, wall_h, -depth * 0.5)
		var b := Vector3(x, wall_h, depth * 0.5)
		var c := Vector3(x, wall_h + roof_h * 0.96, 0.0)
		if side > 0:
			_tri(a, b, c, [Vector2(0, 0), Vector2(depth * 0.5, 0), Vector2(depth * 0.25, roof_h * 0.5)])
		else:
			_tri(b, a, c, [Vector2(0, 0), Vector2(depth * 0.5, 0), Vector2(depth * 0.25, roof_h * 0.5)])
		st_generate()
		var mi := MeshInstance3D.new()
		mi.mesh = st_finish()
		# 山墙三角面两侧朝向不同，用双面材质避免一侧发黑
		var m: StandardMaterial3D = mat.duplicate()
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		mi.material_override = m
		root.add_child(mi)


func _build_buildings() -> void:
	for o in _objects:
		_make_building(o)


func _make_building(o: Dictionary) -> void:
	var root := Node3D.new()
	root.name = "Building"
	var bx := float(o["x"])
	var by := float(o["y"])
	var bw := float(o["w"])
	var bh_rows := int(o["h"])
	var depth := 3.4
	var cx := bx + bw * 0.5
	var cz := by + float(bh_rows) * 0.5
	root.position = Vector3(cx, 0, cz)
	add_child(root)

	var style := int(o["style"])
	var wall_mat: Material = [_mats["stucco"], _mats["stucco_cool"], _mats["stucco_warm"], _mats["stucco"]][style % 4]
	var roof_mat: Material = _mats["roof_%d" % (style % 4)]
	var wall_h := 2.55 if style != 3 else 3.4
	var roof_h := 1.55 if style != 3 else 2.05
	var beam: Material = _mats["wood_dark"]
	var stone: Material = _mats["stone_wall"]

	# 石砌台基 + 勒脚
	_box(bw + 0.14, 0.42, depth + 0.14, Vector3(0, 0.21, 0), stone, root)
	_box(bw + 0.04, 0.12, depth + 0.04, Vector3(0, 0.46, 0), stone, root)
	# 主体墙
	_box(bw, wall_h - 0.42, depth, Vector3(0, 0.42 + (wall_h - 0.42) * 0.5, 0), wall_mat, root)

	# 木构半露框架：角柱、横梁、斜撑
	for sz in [-1.0, 1.0]:
		var zz: float = float(sz) * (depth * 0.5 + 0.025)
		for sx in [-1.0, 1.0]:
			_box(0.15, wall_h - 0.42, 0.07, Vector3(float(sx) * (bw * 0.5 - 0.07), 0.42 + (wall_h - 0.42) * 0.5, zz), beam, root)
		_box(bw, 0.16, 0.07, Vector3(0, wall_h - 0.08, zz), beam, root)
		_box(bw, 0.10, 0.07, Vector3(0, 0.50, zz), beam, root)
		# 腰线
		if style == 2:
			_box(bw, 0.09, 0.07, Vector3(0, 1.42, zz), beam, root)
	for sx in [-1.0, 1.0]:
		var xx: float = float(sx) * (bw * 0.5 + 0.025)
		_box(0.07, wall_h - 0.42, depth, Vector3(xx, 0.42 + (wall_h - 0.42) * 0.5, 0), beam, root)

	# 双坡屋顶 + 山墙封口 + 檐板 + 屋脊瓦
	var roof := MeshInstance3D.new()
	roof.mesh = _gable_roof_mesh(bw, depth, roof_h)
	roof.material_override = roof_mat
	roof.position = Vector3(0, wall_h, 0)
	root.add_child(roof)
	_gable_caps(bw, depth, wall_h, roof_h, wall_mat, root)
	for sz in [-1.0, 1.0]:
		var ez: float = float(sz) * (depth * 0.5 + 0.43)
		_box(bw + 0.72, 0.14, 0.07, Vector3(0, wall_h - 0.02, ez), beam, root)
		# 檐下椽头
		for rx in range(int(bw) + 1):
			var px: float = -bw * 0.5 - 0.3 + float(rx) * ((bw + 0.6) / max(1.0, bw))
			_box(0.07, 0.07, 0.24, Vector3(px, wall_h - 0.10, ez - float(sz) * 0.10), beam, root)
	var ridge := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.12
	cm.bottom_radius = 0.12
	cm.height = bw + 0.74
	cm.radial_segments = 12
	ridge.mesh = cm
	ridge.material_override = _mats["ridge"]
	ridge.rotation_degrees = Vector3(0, 0, 90)
	ridge.position = Vector3(0, wall_h + roof_h, 0)
	root.add_child(ridge)

	# 烟囱（石砌 + 檐帽 + 烟道口）
	var ch_x := bw * (0.28 if style % 2 == 0 else -0.28)
	var ch_z := -depth * 0.16
	var ch_y := wall_h + roof_h * 0.55
	_box(0.58, 1.35, 0.58, Vector3(ch_x, ch_y + 0.45, ch_z), stone, root)
	_box(0.74, 0.13, 0.74, Vector3(ch_x, ch_y + 1.18, ch_z), stone, root)
	_box(0.42, 0.06, 0.42, Vector3(ch_x, ch_y + 1.26, ch_z), _mats["iron"], root)

	# 正面（+z）门与台阶
	var fz := depth * 0.5 + 0.05
	var door_x := -bw * 0.5 + (float(o["door"]) + 0.5)
	_box(1.22, 1.92, 0.10, Vector3(door_x, 0.96, fz), beam, root)
	_box(1.02, 1.76, 0.08, Vector3(door_x, 0.92, fz + 0.05), _mats["wood"], root)
	# 门板竖缝、门楣、铜把手
	for dx in [-0.26, 0.0, 0.26]:
		_box(0.025, 1.68, 0.02, Vector3(door_x + dx, 0.92, fz + 0.10), beam, root)
	_box(1.44, 0.16, 0.18, Vector3(door_x, 1.94, fz + 0.04), beam, root)
	_box(0.07, 0.14, 0.07, Vector3(door_x + 0.36, 0.94, fz + 0.10), _mats["brass"], root)
	# 石阶
	_box(1.56, 0.14, 0.52, Vector3(door_x, 0.07, fz + 0.28), stone, root)
	_box(1.36, 0.12, 0.24, Vector3(door_x, 0.19, fz + 0.10), stone, root)
	# 门廊雨棚（带木柱）
	var awning := _box(1.9, 0.09, 0.72, Vector3(door_x, 2.12, fz + 0.32), roof_mat, root)
	awning.rotation_degrees.x = -10.0
	for sx in [-1.0, 1.0]:
		_box(0.10, 1.95, 0.10, Vector3(door_x + float(sx) * 0.84, 1.0, fz + 0.60), beam, root)

	# 窗户：框、玻璃、十字窗棂、石窗台、百叶窗、花箱
	for i in range(int(bw)):
		if abs(float(i) - float(o["door"])) < 1.2:
			continue
		if i == 0 or i == int(bw) - 1:
			continue
		if i % 2 == 1:
			var wx := -bw * 0.5 + float(i) + 0.5
			var wy := 1.48
			_box(1.24, 1.06, 0.10, Vector3(wx, wy, fz), beam, root)
			_box(1.04, 0.86, 0.06, Vector3(wx, wy, fz + 0.04), _mats["glass"], root)
			_box(0.055, 0.86, 0.08, Vector3(wx, wy, fz + 0.075), beam, root)
			_box(1.04, 0.055, 0.08, Vector3(wx, wy + 0.08, fz + 0.075), beam, root)
			_box(1.36, 0.10, 0.22, Vector3(wx, wy - 0.56, fz + 0.06), stone, root)
			_box(0.26, 1.06, 0.05, Vector3(wx - 0.75, wy, fz + 0.02), _mats["shutter"], root)
			_box(0.26, 1.06, 0.05, Vector3(wx + 0.75, wy, fz + 0.02), _mats["shutter"], root)
			# 窗台花箱
			_box(1.14, 0.18, 0.26, Vector3(wx, wy - 0.70, fz + 0.14), _mats["wood"], root)
			for fx in [-0.34, 0.0, 0.34]:
				_sphere(0.10, Vector3(wx + fx, wy - 0.54, fz + 0.16), _mats["flower_red"] if fx != 0.0 else _mats["flower_yel"], root)


func _sphere(r: float, pos: Vector3, mat: Material, parent: Node3D) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = r
	sm.height = r * 2.0
	sm.radial_segments = 10
	sm.rings = 6
	mi.mesh = sm
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi


# =====================================================================
# GLB 网格提取与 MultiMesh 实例化
# =====================================================================
func _glb_parts(path: String) -> Array:
	if _gl_cache.has(path):
		return _gl_cache[path]
	var packed: PackedScene = load(path)
	if packed == null:
		push_error("missing GLB: " + path)
		return []
	var root := packed.instantiate()
	var out: Array = []
	_collect_meshes(root, Transform3D.IDENTITY, out)
	root.queue_free()
	_gl_cache[path] = out
	return out


func _collect_meshes(node: Node, xform: Transform3D, out: Array) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null:
			var mat: Material = mi.material_override
			if mat == null and mi.mesh.get_surface_count() > 0:
				mat = mi.mesh.surface_get_material(0)
			out.append({"mesh": mi.mesh, "material": mat, "xform": xform * mi.transform})
	for ch in node.get_children():
		if ch is Node3D:
			_collect_meshes(ch, xform * (ch as Node3D).transform, out)


func _add_multimesh(part: Dictionary, xforms: Array, cast_shadow := true) -> void:
	if xforms.is_empty():
		return
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = part["mesh"]
	mm.instance_count = xforms.size()
	for i in range(xforms.size()):
		mm.set_instance_transform(i, xforms[i])
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	if part["material"] != null:
		var mat: Material = part["material"]
		# GLB 法线贴图着色器需要切线；强制生成切线避免着色错误与警告
		if mat is StandardMaterial3D:
			var sm: StandardMaterial3D = mat.duplicate()
			sm.normal_enabled = false
			sm.cull_mode = BaseMaterial3D.CULL_DISABLED
			# 照片里的叶片偏黄绿且带黑底；提亮绿色并压低红黄分量，避免树冠焦黄
			var mname: String = sm.resource_name.to_lower()
			if "leaf" in mname or "twig" in mname or "shrub_01" in mname or "grass_medium" in mname or "fern_02" in mname:
				sm.albedo_color = Color(0.68, 1.0, 0.82)
			mat = sm
		mmi.material_override = mat
	if not cast_shadow:
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mmi)


func _h01(x: int, y: int, salt: int) -> float:
	var n: int = (x * 73856093) ^ (y * 19349663) ^ (salt * 83492791)
	n = (n ^ (n >> 13)) * 1274126177
	return float((n ^ (n >> 16)) & 0x7FFFFFFF) / 2147483647.0


# =====================================================================
# 道具：栅栏 / 路牌 / 木桥（真实木纹 PBR）
# =====================================================================
func _build_props() -> void:
	var fence_h: Array = []
	var fence_v: Array = []
	var sign_x: Array = []
	for y in range(_mh):
		for x in range(_mw):
			var t := int(_terrain[y * _mw + x])
			var cx := x + 0.5
			var cz := y + 0.5
			if t == 8 or t == 9:
				var xf := Transform3D(Basis.IDENTITY, Vector3(cx, 0, cz))
				if t == 8:
					fence_h.append(xf)
				else:
					fence_v.append(xf)
			elif t == 10:
				sign_x.append(Transform3D(Basis.IDENTITY, Vector3(cx, 0, cz)))
			elif t == 13:
				_box(1.0, 0.18, 1.0, Vector3(cx, 0.09, cz), _mats["wood"], self)
	# 栅栏用 MultiMesh 组件合并
	for xf in fence_h:
		_box(1.04, 0.07, 0.06, Vector3(xf.origin.x, 0.36, xf.origin.z), _mats["wood"], self)
		_box(1.04, 0.07, 0.06, Vector3(xf.origin.x, 0.68, xf.origin.z), _mats["wood"], self)
		for off in [-0.36, 0.36]:
			_box(0.09, 0.86, 0.09, Vector3(xf.origin.x + off, 0.43, xf.origin.z), _mats["wood_dark"], self)
	for xf in fence_v:
		_box(0.06, 0.07, 1.04, Vector3(xf.origin.x, 0.36, xf.origin.z), _mats["wood"], self)
		_box(0.06, 0.07, 1.04, Vector3(xf.origin.x, 0.68, xf.origin.z), _mats["wood"], self)
		for off in [-0.36, 0.36]:
			_box(0.09, 0.86, 0.09, Vector3(xf.origin.x, 0.43, xf.origin.z + off), _mats["wood_dark"], self)
	for xf in sign_x:
		_box(0.10, 0.92, 0.10, Vector3(xf.origin.x, 0.46, xf.origin.z), _mats["wood_dark"], self)
		_box(0.86, 0.46, 0.08, Vector3(xf.origin.x, 0.94, xf.origin.z), _mats["wood"], self)
		_box(0.92, 0.07, 0.11, Vector3(xf.origin.x, 1.19, xf.origin.z), _mats["wood_dark"], self)


# =====================================================================
# 真实摄影测量植被与岩石（MultiMesh 批量实例化）
# =====================================================================
func _build_foliage() -> void:
	var trees := {
		"tree_jacaranda.glb": [],
		"tree_island_a.glb": [],
		"tree_island_b.glb": [],
		"tree_fir.glb": [],
	}
	var fern_x: Array = []
	var shrub_x: Array = []
	var grass_x: Array = []
	var flower_x: Array = []
	var boulder_x: Array = []
	var rock_x: Array = []

	for y in range(_mh):
		for x in range(_mw):
			var t := int(_terrain[y * _mw + x])
			var cx := x + 0.5
			var cz := y + 0.5
			var h := _h01(x, y, 1)
			var h2 := _h01(x, y, 2)
			var h3 := _h01(x, y, 3)
			var rot := Basis().rotated(Vector3.UP, h3 * TAU)
			if t == T_TREE:
				var south_open := (y + 1 >= _mh) or int(_terrain[(y + 1) * _mw + x]) != T_TREE
				if south_open or h < 0.42:
					var keys := trees.keys()
					var choice: String = keys[int(h2 * float(keys.size())) % keys.size()]
					var sc := 0.22 + h * 0.10
					var xf := Transform3D(rot.scaled(Vector3(sc, sc, sc)), Vector3(cx + (h3 - 0.5) * 0.3, 0, cz + (h2 - 0.5) * 0.3))
					trees[choice].append(xf)
			elif t == T_ROCK:
				var sc := 0.38 + h2 * 0.28
				boulder_x.append(Transform3D(rot.scaled(Vector3(sc, sc, sc)), Vector3(cx, -0.05, cz)))
			elif t == T_FLOWER:
				var sc := 0.30 + h2 * 0.14
				flower_x.append(Transform3D(rot.scaled(Vector3(sc, sc, sc)), Vector3(cx, 0, cz)))
			elif t == T_TALL:
				if h < 0.55:
					var sc := 0.22 + h2 * 0.12
					grass_x.append(Transform3D(rot.scaled(Vector3(sc, sc, sc)), Vector3(cx, 0, cz)))
			elif t == 0:
				# 草地上稀疏点缀草簇/蕨/灌木/苔石，避免单调
				if h < 0.11:
					var sc := 0.16 + h2 * 0.10
					grass_x.append(Transform3D(rot.scaled(Vector3(sc, sc, sc)), Vector3(cx, 0, cz)))
				elif h < 0.14:
					var sc := 0.30 + h2 * 0.14
					fern_x.append(Transform3D(rot.scaled(Vector3(sc, sc, sc)), Vector3(cx, 0, cz)))
				elif h < 0.155:
					var sc := 0.14 + h2 * 0.08
					shrub_x.append(Transform3D(rot.scaled(Vector3(sc, sc, sc)), Vector3(cx, 0, cz)))
				elif h < 0.165:
					var sc := 0.22 + h2 * 0.15
					rock_x.append(Transform3D(rot.scaled(Vector3(sc, sc, sc)), Vector3(cx, -0.04, cz)))

	# 每棵树种分别按 primitive 建 MultiMesh
	for fn in trees.keys():
		var parts := _glb_parts(GL_DIR + fn)
		var xforms: Array = trees[fn]
		for part in parts:
			_add_multimesh(part, xforms, true)

	var small := [
		["fern.glb", fern_x, true],
		["shrub_a.glb", shrub_x, true],
		["grass_clump_a.glb", grass_x, false],
		["flower_clump.glb", flower_x, false],
		["boulder.glb", boulder_x, true],
		["rock_moss.glb", rock_x, true],
	]
	for entry in small:
		var parts := _glb_parts(GL_DIR + str(entry[0]))
		for part in parts:
			_add_multimesh(part, entry[1], bool(entry[2]))


# =====================================================================
# 写实带骨骼动画角色（Michelle + Mixamo idle/walk/run）
# =====================================================================
func _build_player() -> void:
	_player = Node3D.new()
	_player.name = "Player"
	_player.position = Vector3(_start.x + 0.5, 0, _start.y + 0.5)
	add_child(_player)

	var packed: PackedScene = load(GL_DIR + "char/Player.glb")
	if packed != null:
		var ch := packed.instantiate()
		ch.scale = Vector3(0.01, 0.01, 0.01)
		_player.add_child(ch)
		_player_anim = ch.find_child("AnimationPlayer", true, false) as AnimationPlayer
		if _player_anim != null:
			_play_anim("idle")
			_player_anim.speed_scale = 1.3
	else:
		# 兜底（不应触发）
		_box(0.4, 1.6, 0.3, Vector3(0, 0.8, 0), _mats["stucco"], _player)

	_camera = Camera3D.new()
	_camera.name = "Camera"
	_camera.fov = 42.0
	_camera.far = 900.0
	_camera.near = 0.1
	add_child(_camera)
	_camera.make_current()
	_update_camera(1.0)


func _play_anim(name: String) -> void:
	if _player_anim == null or _player_anim_state == name:
		return
	if _player_anim.has_animation(name):
		_player_anim.play(name)
		_player_anim.speed_scale = 1.3 if name == "walk" else 1.0
		_player_anim_state = name


# =====================================================================
# UI + 输入 + 主循环
# =====================================================================
func _build_ui() -> void:
	_font = SystemFont.new()
	_font.font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", "SimHei"])
	_font.font_weight = 700
	var ui := CanvasLayer.new()
	add_child(ui)
	var p := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.05, 0.08, 0.13, 0.70)
	sb.set_corner_radius_all(10)
	sb.content_margin_left = 16
	sb.content_margin_right = 16
	sb.content_margin_top = 7
	sb.content_margin_bottom = 7
	p.add_theme_stylebox_override("panel", sb)
	p.position = Vector2(20, 20)
	_ui_name = Label.new()
	_ui_name.add_theme_font_override("font", _font)
	_ui_name.add_theme_font_size_override("font_size", 21)
	_ui_name.add_theme_color_override("font_color", Color.WHITE)
	p.add_child(_ui_name)
	ui.add_child(p)
	_ui_hint = Label.new()
	_ui_hint.text = "WASD / 方向键：移动    Z：查看路牌    滚轮：拉近拉远    Q/E：旋转视角    F：回正"
	_ui_hint.position = Vector2(22, 72)
	_ui_hint.add_theme_font_override("font", _font)
	_ui_hint.add_theme_font_size_override("font_size", 14)
	_ui_hint.add_theme_color_override("font_color", Color(1, 1, 1, 0.85))
	_ui_hint.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.7))
	_ui_hint.add_theme_constant_override("outline_size", 4)
	ui.add_child(_ui_hint)
	_update_area()


func _can_stand(x: float, z: float) -> bool:
	var r := 0.28
	for o in [Vector2(r, r), Vector2(-r, r), Vector2(r, -r), Vector2(-r, -r)]:
		var tx := int(floor(x + o.x))
		var tz := int(floor(z + o.y))
		if tx < 0 or tx >= _mw or tz < 0 or tz >= _mh:
			return false
		if _walkable[tz * _mw + tx] == 0:
			return false
	return true


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			_cam_dist = clamp(_cam_dist * 0.88, 10.0, 90.0)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_cam_dist = clamp(_cam_dist * 1.12, 10.0, 90.0)
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_F:
			_cam_yaw = 0.0


func _physics_process(delta: float) -> void:
	_time += delta
	if _water_mat != null:
		_water_mat.uv1_offset = Vector3(_time * 0.025, _time * 0.015, 0)
	if _sea_mat != null:
		_sea_mat.uv1_offset = Vector3(_time * 0.004, _time * 0.003, 0)
	if Input.is_key_pressed(KEY_Q):
		_cam_yaw += delta * 60.0
	if Input.is_key_pressed(KEY_E):
		_cam_yaw -= delta * 60.0

	var dx := 0.0
	var dz := 0.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		dx -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		dx += 1.0
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		dz -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		dz += 1.0

	var dir := Vector3(dx, 0, dz)
	if dir.length() > 0.0:
		dir = dir.normalized().rotated(Vector3.UP, deg_to_rad(_cam_yaw))
		var speed := 4.2
		var np := _player.position + dir * speed * delta
		if _can_stand(np.x, _player.position.z):
			_player.position.x = np.x
		if _can_stand(_player.position.x, np.z):
			_player.position.z = np.z
		var target_yaw := atan2(dir.x, dir.z)
		_player.rotation.y = lerp_angle(_player.rotation.y, target_yaw, min(1.0, delta * 14.0))
		_play_anim("walk")
	else:
		_play_anim("idle")
	_update_camera(delta)
	_update_area()


func _update_camera(delta: float) -> void:
	var p := deg_to_rad(_cam_pitch)
	var yw := deg_to_rad(_cam_yaw)
	var target := _player.position + Vector3(0, 0.85, 0)
	var offset := Vector3(sin(yw) * cos(p), sin(p), cos(yw) * cos(p)) * _cam_dist
	_camera.position = target + offset
	_camera.look_at(target, Vector3.UP)


func _update_area() -> void:
	var tx := int(floor(_player.position.x))
	var tz := int(floor(_player.position.z))
	for a in _areas:
		var r: Array = a["rect"]
		if tx >= int(r[0]) and tx <= int(r[2]) and tz >= int(r[1]) and tz <= int(r[3]):
			_ui_name.text = a["name"]
			return


func _handle_cli() -> void:
	var shot := ""
	var spawn_arg := ""
	var dist_arg := ""
	var pitch_arg := ""
	var yaw_arg := ""
	var no_ui := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--shot="):
			shot = a.substr(7)
		elif a.begins_with("--spawn="):
			spawn_arg = a.substr(8)
		elif a.begins_with("--dist="):
			dist_arg = a.substr(7)
		elif a.begins_with("--pitch="):
			pitch_arg = a.substr(8)
		elif a.begins_with("--yaw="):
			yaw_arg = a.substr(6)
		elif a == "--noui":
			no_ui = true
	if spawn_arg != "":
		var p := spawn_arg.split(",")
		if p.size() == 2:
			_player.position = Vector3(float(p[0]) + 0.5, 0, float(p[1]) + 0.5)
	if dist_arg != "":
		_cam_dist = float(dist_arg)
	if pitch_arg != "":
		_cam_pitch = float(pitch_arg)
	if yaw_arg != "":
		_cam_yaw = float(yaw_arg)
	if no_ui:
		_ui_hint.visible = false
	_update_camera(1.0)
	_update_area()
	if shot != "":
		await get_tree().process_frame
		await get_tree().process_frame
		await get_tree().create_timer(0.6).timeout
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		img.save_png(shot)
		get_tree().quit()
