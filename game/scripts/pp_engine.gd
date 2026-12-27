extends Node3D
## 宝可梦星球 · PPWorld 第一阶段技术原型主场景
## 统一世界坐标 + Heightfield/ArrayMesh + 规则 Chunk + 预生成 LOD + 连续矢量道路/河流
## + PackedScene/程序化建筑 + MultiMesh 植被 + 第三人称跟随摄像机与遮挡淡化 + 异步加载/缓存回退

const DataScript := preload("res://scripts/pp/pp_world_data.gd")
const ManagerScript := preload("res://scripts/pp/pp_chunk_manager.gd")
const BuildingScript := preload("res://scripts/pp/pp_building.gd")
const TerrainChunk := preload("res://scripts/pp/pp_terrain_chunk.gd")
const RoadRiver := preload("res://scripts/pp/pp_road_river.gd")

const PBR_DIR := "res://assets/pbr/"
const GL_DIR := "res://assets/models_gl/"
const HDRI_PATH := "res://assets/hdri/kloofendal_48d_partly_cloudy.hdr"
const WATER_NOR := "res://assets/tex3d/water_normal.png"
const TERRAIN_SHADER := "res://shaders/pp_terrain_blend.gdshader"
const FOLIAGE_SHADER := "res://shaders/pp_canopy.gdshader"

# 角色相机参数
const CAM_MOUSE_SENS := 0.22
const CAM_KEY_YAW_SPEED := 110.0
const CAM_FOLLOW_PITCH_MIN := -25.0
const CAM_FOLLOW_PITCH_MAX := 78.0
const CAM_OVERVIEW_PITCH_MIN := 30.0
const CAM_OVERVIEW_PITCH_MAX := 85.0
const CAM_COLLISION_MIN_DIST := 1.6
const CAM_COLLISION_MARGIN := 0.35
const CAM_COLLISION_STEPS := 28
const CAM_PLAYER_FADE_START := 2.4
const CAM_PLAYER_FADE_END := 1.6
const CAM_PLAYER_FADE_MAX := 0.85

# 角色移动与调试参数
const PLAYER_BASE_SPEED := 5.4
const DEBUG_SPEED_MULTS := [0.5, 1.0, 2.0, 4.0]
const DEBUG_TIME_SCALES := [1.0, 0.5, 0.25]

# 运行时支持的 PPWorld 命令行参数（-- 前后的参数都会被识别）
const PPWORLD_ARGS := [
	"data", "region", "chunk-size", "spawn", "cam", "dist", "pitch", "yaw", "noui",
	"quality", "shot", "metrics", "selftest", "stresstest", "qualitytest",
	"metrics-time", "warmup", "simulate-missing", "speed-mult", "noclip", "time-scale",
]

var data
var manager
var _mats := {}
var _terrain_mat: ShaderMaterial
var _foliage_shader: Shader
var _road_dirt_mat: StandardMaterial3D
var _road_stone_mat: StandardMaterial3D
var _road_wood_mat: StandardMaterial3D
var _tunnel_mat: StandardMaterial3D
var _river_mat: StandardMaterial3D
var _lake_mat: StandardMaterial3D
var _sea_mat: StandardMaterial3D
var _fallback_mat: StandardMaterial3D
var _sg_stone_mat: StandardMaterial3D
var _sg_dark_mat: StandardMaterial3D
var _ledge_mat: StandardMaterial3D
var _waterfall_mat: StandardMaterial3D
var _lamp_glow_mat: StandardMaterial3D
var _metal_mat: StandardMaterial3D
var _sign_read_mat: StandardMaterial3D
var _env: Environment
var _sun: DirectionalLight3D
var _quality := "high"
var _ui_prompt: Label
var _interact_msg := ""
var _interact_msg_t := 0.0

var _player: Node3D
var _player_model: Node3D
var _player_leg_l: Node3D
var _player_leg_r: Node3D
var _player_arm_l: Node3D
var _player_arm_r: Node3D
var _walk_phase := 0.0
var _move_blend := 0.0
var _camera: Camera3D
var _cam_focus := Vector3.ZERO
var _cam_dist := 8.0
var _cam_dist_cur := 8.0
var _cam_pitch := 14.0
var _cam_pitch_cur := 14.0
var _cam_yaw := 0.0
var _cam_yaw_cur := 0.0
var _cam_pitch_min := CAM_FOLLOW_PITCH_MIN
var _cam_pitch_max := CAM_FOLLOW_PITCH_MAX
var _cam_fov_target := 50.0
var _cam_collision_dist := 8.0
var _cam_preset := "follow"
var _cam_focus_height := 1.45
var _cam_min_dist := 3.0
var _cam_max_dist := 20.0
var _mouse_look := true
var _player_meshes: Array = []
var _player_fade := 0.0
var _time := 0.0

var _buildings: Array = []
var _base_title := "宝可梦星球 · PPWorld 技术原型"
var _ui_title: Label
var _ui_sub: Label
var _ui_stats: Label
var _ui_debug_panel: PanelContainer
var _ui_hint: Label
var _font: SystemFont
var _stats_timer := 0.0
var _show_stats := true

# 调试系统状态
var _debug_speed_mult := 1.0
var _debug_collision := true
var _ledge_rects: Array = []
var _ledge_jump_active := false
var _ledge_jump_t := 0.0
var _ledge_jump_from := Vector3.ZERO
var _ledge_jump_to := Vector3.ZERO
var _ledge_jump_dur := 0.34
var _debug_time_scale_idx := 0
var _debug_actual_speed := 0.0
var _debug_points: Array = []
var _debug_teleport_idx := 0
var _debug_msg := ""
var _debug_msg_t := 0.0

var _args := {}
var _shot_path := ""
var _metrics_path := ""
var _selftest_path := ""
var _stress_path := ""
var _quality_path := ""
var _metrics_duration := 8.0
var _metrics_warmup := 3.0
var _metrics_elapsed := 0.0
var _metrics_active := false
var _metrics_dts: Array = []
var _metrics_sum_draw := 0
var _metrics_sum_prim := 0
var _metrics_sum_obj := 0
var _metrics_frames := 0
var _selftest_started := false


func _ready() -> void:
	_parse_args()
	data = DataScript.new()
	var data_root := _data_root()
	if not data.load_all(data_root):
		push_error("PPWorld prototype: failed to load data at " + data_root)
		get_tree().quit(1)
		return
	print("[PPWorld] region=%s data=%s" % [data.region_id() if data.has_region() else "baseline", data.root])
	_ledge_rects.clear()
	for sg in data.special_geometry:
		if str(sg.get("type", "")) != "ledge":
			continue
		var ab: Array = sg.get("aabb", [])
		if ab.size() >= 6:
			_ledge_rects.append(Rect2(float(ab[0]), float(ab[2]), float(ab[3]) - float(ab[0]), float(ab[5]) - float(ab[2])))
	if _args.has("simulate-missing"):
		var sp: PackedStringArray = str(_args["simulate-missing"]).split(",")
		if sp.size() == 2:
			data.set_simulate_missing(int(sp[0]), int(sp[1]))
	_build_materials()
	_build_environment()
	_build_buildings()
	_build_player()
	_build_camera()
	_setup_manager()
	_apply_quality_preset(_quality)
	NavigationServer3D.map_set_active(get_world_3d().navigation_map, true)
	NavigationServer3D.map_set_edge_connection_margin(get_world_3d().navigation_map, 0.6)
	_build_debug_points()
	_build_ui()
	if _args.has("spawn"):
		var sp2: PackedStringArray = str(_args["spawn"]).split(",")
		if sp2.size() == 2:
			_player.position = _ground_pos(float(sp2[0]), float(sp2[1]))
			_cam_focus = _player.position + Vector3(0, _cam_focus_height, 0)
	if _args.has("cam"):
		_apply_cam_preset(str(_args["cam"]))
	if _args.has("dist"):
		_cam_dist = clampf(float(_args["dist"]), _cam_min_dist, _cam_max_dist)
	if _args.has("pitch"):
		_cam_pitch = clampf(float(_args["pitch"]), _cam_pitch_min, _cam_pitch_max)
	if _args.has("yaw"):
		_cam_yaw = wrapf(float(_args["yaw"]), -180.0, 180.0)
	if _args.has("noui"):
		_show_stats = false
		if _ui_hint != null:
			_ui_hint.visible = false
		if _ui_debug_panel != null:
			_ui_debug_panel.visible = false
	_update_camera(1.0)
	if _selftest_path != "":
		_run_selftest(_selftest_path)
		return
	if _stress_path != "":
		_run_stress(_stress_path)
		return
	if _quality_path != "":
		_run_qualitytest(_quality_path)
		return
	if _shot_path != "":
		_take_shot(_shot_path)
	if _metrics_path != "":
		_metrics_active = true
		_metrics_elapsed = 0.0
	_apply_mouse_mode()


## 两种摄像机配置：follow（默认第三人称背后跟随，低俯角）与 overview（高视角总览）
## 地图引擎的可见性查询只依赖 Camera3D 的视锥与观察点，不绑定具体镜头构图
## 数据根目录：默认 PPWorld；--chunk-size=32/128 读取对应 Chunk 尺寸变体；--data=res://... 可覆盖
func _data_root() -> String:
	if _args.has("region"):
		return "res://data/ppworld_regions/%s/" % str(_args["region"])
	if _args.has("data"):
		var d := str(_args["data"])
		if not d.contains("://"):
			d = "res://data/ppworld_regions/%s/" % d
		return d
	if _args.has("chunk-size"):
		var cs := int(_args["chunk-size"])
		if cs != 64:
			return "res://data/ppworld_variants/chunk_%d/" % cs
	return "res://data/ppworld/"


func _apply_cam_preset(preset: String) -> void:
	if preset == "overview":
		_cam_preset = "overview"
		_cam_pitch = 68.0
		_cam_dist = 96.0
		_cam_focus_height = 0.9
		_cam_min_dist = 40.0
		_cam_max_dist = 140.0
		_cam_pitch_min = CAM_OVERVIEW_PITCH_MIN
		_cam_pitch_max = CAM_OVERVIEW_PITCH_MAX
		_cam_fov_target = 42.0
	else:
		_cam_preset = "follow"
		_cam_pitch = 14.0
		_cam_dist = 8.0
		_cam_focus_height = 1.45
		_cam_min_dist = 3.0
		_cam_max_dist = 20.0
		_cam_pitch_min = CAM_FOLLOW_PITCH_MIN
		_cam_pitch_max = CAM_FOLLOW_PITCH_MAX
		_cam_fov_target = 50.0
	_cam_yaw = 0.0
	_cam_yaw_cur = _cam_yaw
	_cam_pitch_cur = _cam_pitch
	_cam_dist_cur = _cam_dist
	_cam_collision_dist = _cam_dist
	if _camera != null:
		_camera.fov = _cam_fov_target


func _parse_args() -> void:
	# 同时兼容 `-- --data=...` 与 `--data=...` 两种写法（后者不经过用户参数列表）
	var sources: Array = [OS.get_cmdline_args(), OS.get_cmdline_user_args()]
	for src in sources:
		for raw in src:
			var a: String = str(raw)
			if not a.begins_with("--"):
				continue
			var body: String = a.substr(2)
			var eq: int = body.find("=")
			var key: String = body.substr(0, eq) if eq >= 0 else body
			if not (key in PPWORLD_ARGS):
				continue
			if eq >= 0:
				_args[key] = body.substr(eq + 1)
			else:
				_args[key] = true
	if _args.has("shot"):
		_shot_path = str(_args["shot"])
	if _args.has("metrics"):
		_metrics_path = str(_args["metrics"])
	if _args.has("selftest"):
		_selftest_path = str(_args["selftest"])
	if _args.has("stresstest"):
		_stress_path = str(_args["stresstest"])
	if _args.has("qualitytest"):
		_quality_path = str(_args["qualitytest"])
	if _args.has("metrics-time"):
		_metrics_duration = float(_args["metrics-time"])
	if _args.has("warmup"):
		_metrics_warmup = float(_args["warmup"])
	if _args.has("quality"):
		var q := str(_args["quality"]).to_lower()
		if q in ["low", "medium", "high"]:
			_quality = q
	if _args.has("speed-mult"):
		_debug_speed_mult = clampf(float(_args["speed-mult"]), 0.1, 20.0)
	if _args.has("noclip"):
		_debug_collision = false
	if _args.has("time-scale"):
		Engine.time_scale = clampf(float(_args["time-scale"]), 0.05, 4.0)
		_debug_time_scale_idx = 0


# ---------------------------------------------------------------------------
# 材质
# ---------------------------------------------------------------------------
func _pbr(name: String, tint := Color.WHITE, uv_scale := 0.45, triplanar := false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	var base := PBR_DIR + name + "/" + name
	m.albedo_texture = load(base + "_diff.jpg")
	m.albedo_color = tint
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	m.normal_enabled = true
	m.normal_texture = load(base + "_nor.jpg")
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
	return m


func _style_cfg() -> Dictionary:
	return data.style_config() if data != null else {}


func _color_from(v, default: Color) -> Color:
	if typeof(v) == TYPE_ARRAY and (v as Array).size() >= 3:
		var a: Array = v
		return Color(float(a[0]), float(a[1]), float(a[2]), float(a[3]) if a.size() > 3 else 1.0)
	if typeof(v) == TYPE_STRING:
		return Color(str(v))
	return default


func _style_material_tint(key: String, default: Color) -> Color:
	var st := _style_cfg()
	var mt = st.get("material_tints", {})
	if typeof(mt) == TYPE_DICTIONARY and mt.has(key):
		return _color_from(mt[key], default)
	return default


func _build_materials() -> void:
	var st := _style_cfg()
	# 建筑 / 道具 PBR（区域 style.material_tints 可覆盖色调，仅表现层）
	_mats["stucco"] = _pbr("white_stucco", _style_material_tint("stucco", Color(0.96, 0.95, 0.91)), 0.42, true)
	_mats["stucco_warm"] = _pbr("white_stucco", _style_material_tint("stucco_warm", Color(0.96, 0.88, 0.76)), 0.42, true)
	_mats["stucco_cool"] = _pbr("white_stucco", _style_material_tint("stucco_cool", Color(0.86, 0.92, 0.97)), 0.42, true)
	_mats["stone_wall"] = _pbr("old_stone_wall", _style_material_tint("stone_wall", Color.WHITE), 0.45, true)
	_mats["wood"] = _pbr("wood_planks", _style_material_tint("wood", Color(0.72, 0.55, 0.40)), 0.5, true)
	_mats["wood_dark"] = _pbr("wood_planks", _style_material_tint("wood_dark", Color(0.36, 0.25, 0.18)), 0.5, true)
	var roof_names := ["clay_roof_tiles", "grey_roof_tiles", "roof_slates_02", "clay_roof_tiles"]
	var roof_tints := [Color(0.95, 0.72, 0.62), Color(0.80, 0.92, 0.94), Color(0.82, 0.86, 0.95), Color(0.92, 0.68, 0.72)]
	for i in range(4):
		_mats["roof_%d" % i] = _pbr(roof_names[i], _style_material_tint("roof_%d" % i, roof_tints[i]), 0.55, true)
	_mats["ridge"] = _pbr("clay_roof_tiles", _style_material_tint("ridge", Color(0.60, 0.42, 0.36)), 0.6, true)
	_mats["shutter"] = _pbr("wood_planks", _style_material_tint("shutter", Color(0.28, 0.52, 0.38)), 0.65, true)
	_mats["glass"] = _flat(Color(0.10, 0.18, 0.26), 0.10, 0.25)
	_mats["brass"] = _flat(Color(0.85, 0.68, 0.32), 0.28, 0.85)
	_mats["flower_red"] = _flat(Color(0.82, 0.22, 0.24), 0.75)
	_mats["flower_yel"] = _flat(Color(0.95, 0.72, 0.16), 0.75)
	_mats["flower_white"] = _flat(Color(0.96, 0.94, 0.86), 0.75)
	_mats["soil"] = _flat(Color(0.32, 0.22, 0.15), 0.95)
	_mats["stem"] = _flat(Color(0.24, 0.46, 0.24), 0.80)

	# 地表 4 层混合 Shader
	_terrain_mat = ShaderMaterial.new()
	_terrain_mat.shader = load(TERRAIN_SHADER)
	_terrain_mat.set_shader_parameter("grass_tex", load(PBR_DIR + "leafy_grass/leafy_grass_diff.jpg"))
	_terrain_mat.set_shader_parameter("dirt_tex", load(PBR_DIR + "dirt/dirt_diff.jpg"))
	_terrain_mat.set_shader_parameter("rock_tex", load(PBR_DIR + "grey_stone_path/grey_stone_path_diff.jpg"))
	_terrain_mat.set_shader_parameter("sand_tex", load(PBR_DIR + "park_sand/park_sand_diff.jpg"))
	var tc = st.get("terrain", {})
	if typeof(tc) == TYPE_DICTIONARY:
		for key in ["grass_tint", "dirt_tint", "rock_tint", "sand_tint"]:
			if tc.has(key):
				var col := _color_from(tc[key], Color.WHITE)
				_terrain_mat.set_shader_parameter(key, Vector3(col.r, col.g, col.b))
		if tc.has("uv_scale"):
			_terrain_mat.set_shader_parameter("uv_scale", float(tc["uv_scale"]))

	_fallback_mat = StandardMaterial3D.new()
	_fallback_mat.albedo_color = Color(0.42, 0.58, 0.36)
	_fallback_mat.roughness = 0.95

	# 道路 / 桥面
	_road_dirt_mat = StandardMaterial3D.new()
	_road_dirt_mat.albedo_texture = load(PBR_DIR + "dirt/dirt_diff.jpg")
	_road_dirt_mat.albedo_color = Color(0.92, 0.82, 0.68)
	_road_dirt_mat.roughness = 0.95
	_road_dirt_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_road_stone_mat = _pbr("grey_stone_path", Color(0.88, 0.88, 0.85), 0.5, false)
	_road_stone_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_road_stone_mat.roughness = 0.86
	_road_wood_mat = StandardMaterial3D.new()
	_road_wood_mat.albedo_texture = load(PBR_DIR + "wood_planks/wood_planks_diff.jpg")
	_road_wood_mat.albedo_color = Color(0.78, 0.62, 0.46)
	_road_wood_mat.roughness = 0.9
	_road_wood_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_tunnel_mat = _pbr("old_stone_wall", Color(0.52, 0.52, 0.55), 0.55, true)
	_tunnel_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_tunnel_mat.roughness = 0.9

	# 河水
	_river_mat = StandardMaterial3D.new()
	_river_mat.albedo_color = Color(0.10, 0.34, 0.44, 0.80)
	_river_mat.roughness = 0.08
	_river_mat.metallic = 0.06
	_river_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_river_mat.normal_enabled = true
	_river_mat.normal_texture = load(WATER_NOR)
	_river_mat.normal_scale = 0.6
	_river_mat.uv1_scale = Vector3(0.5, 0.5, 1.0)
	_river_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_river_mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	_lake_mat = _river_mat.duplicate()
	_lake_mat.albedo_color = Color(0.08, 0.33, 0.40, 0.82)
	_sea_mat = _river_mat.duplicate()
	_sea_mat.albedo_color = Color(0.05, 0.24, 0.36, 0.88)
	_sea_mat.uv1_scale = Vector3(0.22, 0.22, 1.0)
	var wc = st.get("water", {})
	if typeof(wc) == TYPE_DICTIONARY:
		if wc.has("river_color"):
			_river_mat.albedo_color = _color_from(wc["river_color"], _river_mat.albedo_color)
		if wc.has("lake_color"):
			_lake_mat.albedo_color = _color_from(wc["lake_color"], _lake_mat.albedo_color)
		if wc.has("sea_color"):
			_sea_mat.albedo_color = _color_from(wc["sea_color"], _sea_mat.albedo_color)

	# Special Geometry / 地标材质
	_sg_stone_mat = _pbr("old_stone_wall", Color(0.84, 0.82, 0.78), 0.45, true)
	_sg_dark_mat = _flat(Color(0.015, 0.015, 0.02), 1.0)
	_ledge_mat = _flat(Color(0.46, 0.37, 0.25), 0.95)
	_waterfall_mat = StandardMaterial3D.new()
	_waterfall_mat.albedo_color = Color(0.30, 0.58, 0.78, 0.86)
	_waterfall_mat.roughness = 0.22
	_waterfall_mat.metallic = 0.05
	_waterfall_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_waterfall_mat.normal_enabled = true
	_waterfall_mat.normal_texture = load(WATER_NOR)
	_waterfall_mat.normal_scale = 1.2
	_waterfall_mat.uv1_scale = Vector3(1.2, 1.2, 1.0)
	_waterfall_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	_lamp_glow_mat = StandardMaterial3D.new()
	_lamp_glow_mat.albedo_color = Color(1.0, 0.88, 0.56)
	_lamp_glow_mat.emission_enabled = true
	_lamp_glow_mat.emission = Color(1.0, 0.72, 0.32)
	_lamp_glow_mat.emission_energy_multiplier = 2.2
	_lamp_glow_mat.roughness = 0.4
	_metal_mat = _flat(Color(0.16, 0.16, 0.18), 0.45, 0.7)
	_sign_read_mat = _pbr("wood_planks", Color(0.98, 0.90, 0.62), 0.5, true)
	_sign_read_mat.emission_enabled = true
	_sign_read_mat.emission = Color(0.22, 0.17, 0.07)

	_foliage_shader = load(FOLIAGE_SHADER)


func _build_environment() -> void:
	var st := _style_cfg()
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var sky_cfg = st.get("sky", {})
	if typeof(sky_cfg) == TYPE_DICTIONARY and str(sky_cfg.get("type", "")) == "procedural":
		var pm := ProceduralSkyMaterial.new()
		pm.sky_top_color = _color_from(sky_cfg.get("top_color"), Color(0.30, 0.56, 0.86))
		pm.sky_horizon_color = _color_from(sky_cfg.get("horizon_color"), Color(0.86, 0.92, 0.90))
		pm.ground_horizon_color = _color_from(sky_cfg.get("ground_horizon_color"), Color(0.78, 0.86, 0.80))
		pm.ground_bottom_color = _color_from(sky_cfg.get("ground_bottom_color"), Color(0.32, 0.46, 0.40))
		pm.sun_angle_max = float(sky_cfg.get("sun_angle_max", 20.0))
		sky.sky_material = pm
	else:
		var pm := PanoramaSkyMaterial.new()
		pm.panorama = load(HDRI_PATH)
		sky.sky_material = pm
	env.sky = sky
	env.sky_rotation = Vector3(0.0, deg_to_rad(35.0), 0.0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 1.0
	env.ambient_light_energy = 0.58
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.80
	env.glow_enabled = true
	env.glow_intensity = 0.16
	env.glow_bloom = 0.02
	env.ssao_enabled = true
	env.ssao_radius = 1.2
	env.ssao_intensity = 1.1
	env.fog_enabled = true
	env.fog_light_color = Color(0.70, 0.82, 0.90)
	env.fog_density = 0.0012
	env.fog_sky_affect = 0.15
	var amb = st.get("ambient", {})
	if typeof(amb) == TYPE_DICTIONARY:
		if amb.has("energy"):
			env.ambient_light_energy = float(amb["energy"])
		if amb.has("sky_contribution"):
			env.ambient_light_sky_contribution = float(amb["sky_contribution"])
		if str(amb.get("source", "")) == "color":
			env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
			env.ambient_light_color = _color_from(amb.get("color"), Color(0.70, 0.82, 0.96))
	var tm = st.get("tonemap", {})
	if typeof(tm) == TYPE_DICTIONARY and tm.has("exposure"):
		env.tonemap_exposure = float(tm["exposure"])
	var gl = st.get("glow", {})
	if typeof(gl) == TYPE_DICTIONARY:
		if gl.has("enabled"):
			env.glow_enabled = bool(gl["enabled"])
		if gl.has("intensity"):
			env.glow_intensity = float(gl["intensity"])
		if gl.has("bloom"):
			env.glow_bloom = float(gl["bloom"])
	var ss = st.get("ssao", {})
	if typeof(ss) == TYPE_DICTIONARY:
		if ss.has("enabled"):
			env.ssao_enabled = bool(ss["enabled"])
		if ss.has("radius"):
			env.ssao_radius = float(ss["radius"])
		if ss.has("intensity"):
			env.ssao_intensity = float(ss["intensity"])
	var fg = st.get("fog", {})
	if typeof(fg) == TYPE_DICTIONARY:
		if fg.has("enabled"):
			env.fog_enabled = bool(fg["enabled"])
		if fg.has("color"):
			env.fog_light_color = _color_from(fg["color"], env.fog_light_color)
		if fg.has("density"):
			env.fog_density = float(fg["density"])
		if fg.has("sky_affect"):
			env.fog_sky_affect = float(fg["sky_affect"])
	we.environment = env
	_env = env
	add_child(we)

	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.rotation_degrees = Vector3(-48, -40, 0)
	sun.light_color = Color(1.0, 0.98, 0.94)
	sun.light_energy = 1.65
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 160.0
	sun.shadow_blur = 1.2
	sun.shadow_bias = 0.035
	var sc = st.get("sun", {})
	if typeof(sc) == TYPE_DICTIONARY:
		if sc.has("rotation_deg"):
			var r = sc["rotation_deg"]
			if typeof(r) == TYPE_ARRAY and (r as Array).size() >= 3:
				sun.rotation_degrees = Vector3(float(r[0]), float(r[1]), float(r[2]))
		if sc.has("color"):
			sun.light_color = _color_from(sc["color"], sun.light_color)
		if sc.has("energy"):
			sun.light_energy = float(sc["energy"])
		if sc.has("shadow_max_distance"):
			sun.directional_shadow_max_distance = float(sc["shadow_max_distance"])
		if sc.has("shadow_blur"):
			sun.shadow_blur = float(sc["shadow_blur"])
		if sc.has("shadow_bias"):
			sun.shadow_bias = float(sc["shadow_bias"])
	_sun = sun
	add_child(sun)

	# 世界范围外的远景底色（原型地图边界之外）
	var far := MeshInstance3D.new()
	var pl := PlaneMesh.new()
	pl.size = Vector2(1800, 1800)
	far.mesh = pl
	var fm := StandardMaterial3D.new()
	fm.albedo_color = _color_from(st.get("far_plane_color"), Color(0.30, 0.46, 0.31))
	fm.roughness = 1.0
	far.material_override = fm
	far.position = Vector3(0, float(st.get("far_plane_y", -0.8)), 0)
	far.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(far)


func _collect_meshes_recursive(node: Node, out: Array) -> void:
	for ch in node.get_children():
		if ch is MeshInstance3D:
			out.append(ch)
		_collect_meshes_recursive(ch, out)


func _build_buildings() -> void:
	for spec in data.buildings:
		var root: Node3D = BuildingScript.build(spec, _mats)
		add_child(root)
		var meshes: Array = []
		_collect_meshes_recursive(root, meshes)
		var pos: Array = spec["position"]
		var size: Array = spec["size"]
		var w: float = float(size[0])
		var d: float = float(size[1])
		var bh: float = float(spec.get("height", 5.8 if str(spec.get("model", "")) != "" else 4.6))
		var yaw_b := deg_to_rad(float(spec.get("rotation_deg", 0.0)))
		var c_b := absf(cos(yaw_b))
		var s_b := absf(sin(yaw_b))
		var half_x: float = c_b * w * 0.5 + s_b * d * 0.5
		var half_z: float = s_b * w * 0.5 + c_b * d * 0.5
		var aabb := AABB(Vector3(float(pos[0]) - half_x, float(pos[1]), float(pos[2]) - half_z),
			Vector3(half_x * 2.0, bh, half_z * 2.0))
		# 独立建筑碰撞体（BoxShape3D），与渲染资源分离
		var body := StaticBody3D.new()
		body.name = "BuildingBody"
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		var ch_h: float = float(spec.get("collision_height", 4.8 if str(spec.get("model", "")) != "" else 4.6))
		bs.size = Vector3(w, ch_h, d)
		cs.shape = bs
		cs.position = Vector3(0, ch_h * 0.5, 0)
		body.add_child(cs)
		root.add_child(body)
		var lod_nodes: Array = root.get_meta("lod_nodes", [])
		var lod_switch: Array = root.get_meta("lod_switch", [])
		_buildings.append({"root": root, "meshes": meshes, "aabb": aabb, "fade": 0.0, "target": 0.0,
			"lod_nodes": lod_nodes, "lod_switch": lod_switch, "lod_cur": 0})


func _build_player() -> void:
	_player = Node3D.new()
	_player.name = "Player"
	add_child(_player)
	var sp: Vector2 = data.spawn_point()
	_player.position = _ground_pos(sp.x, sp.y)
	# 模型正面朝 +Z，出生时背对镜头（朝 -Z / 北）
	_player.rotation.y = PI
	_cam_focus = _player.position + Vector3(0, _cam_focus_height, 0)
	# 优先使用建模 GLB 训练家角色；缺失时回退程序化占位小人
	if not _build_player_modeled():
		_build_player_placeholder()


func _build_player_modeled() -> bool:
	var path := "res://assets/models_gl/props/player_trainer.glb"
	if not ResourceLoader.exists(path):
		return false
	var packed: PackedScene = load(path) as PackedScene
	if packed == null:
		return false
	var inst := packed.instantiate() as Node3D
	if inst == null:
		return false
	inst.name = "PlayerModel"
	_player_model = inst
	_player.add_child(inst)
	_player_leg_l = inst.find_child("LegL", true, false) as Node3D
	_player_leg_r = inst.find_child("LegR", true, false) as Node3D
	_player_arm_l = inst.find_child("ArmL", true, false) as Node3D
	_player_arm_r = inst.find_child("ArmR", true, false) as Node3D
	if _player_leg_l == null or _player_leg_r == null or _player_arm_l == null or _player_arm_r == null:
		_player.remove_child(inst)
		inst.queue_free()
		_player_model = null
		return false
	_player_meshes.clear()
	_collect_meshes_recursive(inst, _player_meshes)
	return true


func _build_player_placeholder() -> void:
	_player_model = Node3D.new()
	_player_model.name = "Placeholder"
	_player.add_child(_player_model)
	var m_cap := _flat(Color(0.80, 0.14, 0.12), 0.82)
	var m_white := _flat(Color(0.93, 0.92, 0.88), 0.85)
	var m_skin := _flat(Color(0.95, 0.78, 0.62), 0.86)
	var m_hair := _flat(Color(0.16, 0.11, 0.08), 0.9)
	var m_jacket := _flat(Color(0.16, 0.38, 0.68), 0.84)
	var m_pants := _flat(Color(0.15, 0.18, 0.27), 0.88)
	var m_shoe := _flat(Color(0.12, 0.12, 0.14), 0.8)
	var m_pack := _flat(Color(0.62, 0.43, 0.22), 0.88)
	var m_pack_dark := _flat(Color(0.46, 0.31, 0.16), 0.9)

	# 腿（髋部枢轴，行走时前后摆动）
	_player_leg_l = Node3D.new()
	_player_leg_l.position = Vector3(-0.11, 0.62, 0.0)
	_player_model.add_child(_player_leg_l)
	_add_player_part(_player_leg_l, _make_capsule(0.075, 0.56), m_pants, Vector3(0, -0.28, 0))
	_add_player_part(_player_leg_l, _make_box(Vector3(0.15, 0.09, 0.26)), m_shoe, Vector3(0, -0.565, 0.045))
	_player_leg_r = Node3D.new()
	_player_leg_r.position = Vector3(0.11, 0.62, 0.0)
	_player_model.add_child(_player_leg_r)
	_add_player_part(_player_leg_r, _make_capsule(0.075, 0.56), m_pants, Vector3(0, -0.28, 0))
	_add_player_part(_player_leg_r, _make_box(Vector3(0.15, 0.09, 0.26)), m_shoe, Vector3(0, -0.565, 0.045))

	# 躯干 + 背包
	_add_player_part(_player_model, _make_capsule(0.20, 0.60), m_jacket, Vector3(0, 0.92, 0))
	_add_player_part(_player_model, _make_box(Vector3(0.32, 0.36, 0.17)), m_pack, Vector3(0, 0.95, -0.22))
	_add_player_part(_player_model, _make_box(Vector3(0.33, 0.09, 0.19)), m_pack_dark, Vector3(0, 1.10, -0.22))
	_add_player_part(_player_model, _make_box(Vector3(0.20, 0.14, 0.06)), m_pack_dark, Vector3(0, 0.86, -0.32))

	# 手臂（肩部枢轴，与腿反向摆动）
	_player_arm_l = Node3D.new()
	_player_arm_l.position = Vector3(-0.255, 1.12, 0.0)
	_player_arm_l.rotation.z = -0.08
	_player_model.add_child(_player_arm_l)
	_add_player_part(_player_arm_l, _make_capsule(0.065, 0.44), m_jacket, Vector3(0, -0.21, 0))
	_add_player_part(_player_arm_l, _make_sphere(0.065), m_skin, Vector3(0, -0.45, 0))
	_player_arm_r = Node3D.new()
	_player_arm_r.position = Vector3(0.255, 1.12, 0.0)
	_player_arm_r.rotation.z = 0.08
	_player_model.add_child(_player_arm_r)
	_add_player_part(_player_arm_r, _make_capsule(0.065, 0.44), m_jacket, Vector3(0, -0.21, 0))
	_add_player_part(_player_arm_r, _make_sphere(0.065), m_skin, Vector3(0, -0.45, 0))

	# 脖子 + 头 + 头发 + 帽子
	_add_player_part(_player_model, _make_capsule(0.06, 0.12), m_skin, Vector3(0, 1.24, 0))
	_add_player_part(_player_model, _make_sphere(0.18), m_skin, Vector3(0, 1.40, 0.012))
	_add_player_part(_player_model, _make_sphere(0.19), m_hair, Vector3(0, 1.41, -0.045))
	var cap_crown: MeshInstance3D = _add_player_part(_player_model, _make_sphere(0.20), m_cap, Vector3(0, 1.51, 0))
	cap_crown.scale = Vector3(1.0, 0.58, 1.0)
	_add_player_part(_player_model, _make_box(Vector3(0.30, 0.032, 0.20)), m_cap, Vector3(0, 1.47, 0.19))
	_add_player_part(_player_model, _make_box(Vector3(0.15, 0.075, 0.02)), m_white, Vector3(0, 1.53, 0.188))


func _make_capsule(radius: float, height: float) -> CapsuleMesh:
	var m := CapsuleMesh.new()
	m.radius = radius
	m.height = height
	m.radial_segments = 10
	m.rings = 4
	return m


func _make_sphere(radius: float) -> SphereMesh:
	var m := SphereMesh.new()
	m.radius = radius
	m.height = radius * 2.0
	m.radial_segments = 12
	m.rings = 6
	return m


func _make_box(size: Vector3) -> BoxMesh:
	var m := BoxMesh.new()
	m.size = size
	return m


func _add_player_part(parent: Node3D, mesh: Mesh, mat: Material, pos: Vector3) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	_player_meshes.append(mi)
	return mi


func _update_player_anim(delta: float, moving: bool) -> void:
	_move_blend = move_toward(_move_blend, 1.0 if moving else 0.0, delta * 8.0)
	if moving:
		_walk_phase += delta * 10.0
	var sw: float = sin(_walk_phase) * _move_blend
	if _player_leg_l != null:
		_player_leg_l.rotation.x = sw * 0.62
		_player_leg_r.rotation.x = -sw * 0.62
		_player_arm_l.rotation.x = -sw * 0.48
		_player_arm_r.rotation.x = sw * 0.48
	if _player_model != null:
		var bob: float = absf(sin(_walk_phase)) * 0.045 * _move_blend
		var breathe: float = sin(_time * 2.2) * 0.008 * (1.0 - _move_blend)
		_player_model.position.y = bob + breathe


func _build_camera() -> void:
	_camera = Camera3D.new()
	_camera.name = "Camera"
	_camera.fov = 50.0
	_camera.far = 900.0
	_camera.near = 0.1
	add_child(_camera)
	_camera.make_current()


func _build_canopy_mesh() -> ArrayMesh:
	# 低面数树冠代理：4 个球体合并，约 200 三角形
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var blobs := [
		[Vector3(0.0, 0.0, 0.0), Vector3(1.0, 0.82, 1.0)],
		[Vector3(0.62, 0.18, 0.22), Vector3(0.68, 0.62, 0.68)],
		[Vector3(-0.58, 0.12, -0.26), Vector3(0.62, 0.58, 0.62)],
		[Vector3(0.05, 0.52, -0.05), Vector3(0.60, 0.55, 0.60)],
	]
	for b in blobs:
		var sm := SphereMesh.new()
		sm.radius = 1.0
		sm.height = 2.0
		sm.radial_segments = 10
		sm.rings = 6
		st.append_from(sm, 0, Transform3D(Basis().scaled(b[1]), b[0]))
	return st.commit()


func _setup_manager() -> void:
	manager = ManagerScript.new()
	manager.name = "PPChunkManager"
	add_child(manager)
	manager.setup(data, _camera, _player, {
		"terrain": _terrain_mat, "fallback": _fallback_mat,
		"road_dirt": _road_dirt_mat, "road_stone": _road_stone_mat, "road_wood": _road_wood_mat,
		"tunnel": _tunnel_mat, "water": _river_mat, "lake": _lake_mat, "sea": _sea_mat,
		"sg_stone": _sg_stone_mat, "sg_dark": _sg_dark_mat, "waterfall": _waterfall_mat, "ledge": _ledge_mat,
		"foliage_shader": _foliage_shader, "canopy_mesh": _build_canopy_mesh(),
		"wood": _mats["wood"], "wood_dark": _mats["wood_dark"], "metal": _metal_mat,
		"lamp_glow": _lamp_glow_mat, "sign_read": _sign_read_mat,
		"soil": _mats["soil"], "stem": _mats["stem"],
		"flower_red": _mats["flower_red"], "flower_yel": _mats["flower_yel"], "flower_white": _mats["flower_white"],
		"sg_roof": _mats["roof_0"],
	})


func _apply_quality_preset(name: String) -> void:
	_quality = name if name in ["low", "medium", "high"] else "high"
	var cfg := {"preset": _quality}
	match _quality:
		"low":
			cfg.merge({"veg_small_density": 0.4, "lod_sse_px": 3.5, "load_radius": 140.0,
				"unload_radius": 156.0, "max_loaded": 22})
			if _sun != null:
				_sun.shadow_enabled = false
			if _env != null:
				_env.ssao_enabled = false
		"medium":
			cfg.merge({"veg_small_density": 0.75, "lod_sse_px": 2.2, "load_radius": 170.0,
				"unload_radius": 186.0, "max_loaded": 30})
			if _sun != null:
				_sun.shadow_enabled = true
				_sun.directional_shadow_max_distance = 110.0
			if _env != null:
				_env.ssao_enabled = true
				_env.ssao_radius = 1.0
				_env.ssao_intensity = 0.9
		_:
			cfg.merge({"veg_small_density": 1.0, "lod_sse_px": 1.6, "load_radius": 190.0,
				"unload_radius": 206.0, "max_loaded": 40})
			if _sun != null:
				_sun.shadow_enabled = true
				_sun.directional_shadow_max_distance = 180.0
			if _env != null:
				_env.ssao_enabled = true
				_env.ssao_radius = 1.2
				_env.ssao_intensity = 1.1
	if manager != null:
		manager.set_quality(cfg)
	_update_quality_ui()


func _update_quality_ui() -> void:
	if _ui_title != null:
		_ui_title.text = "%s  [画质 %s]" % [_base_title, _quality.to_upper()]


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
func _build_ui() -> void:
	if data != null and data.has_region():
		_base_title = data.region_title()
		if _base_title == "":
			_base_title = data.region_name()
	_font = SystemFont.new()
	_font.font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", "SimHei"])
	_font.font_weight = 700
	var ui := CanvasLayer.new()
	add_child(ui)

	var panel := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.05, 0.08, 0.13, 0.72)
	sb.set_corner_radius_all(10)
	sb.content_margin_left = 16
	sb.content_margin_right = 16
	sb.content_margin_top = 7
	sb.content_margin_bottom = 7
	panel.add_theme_stylebox_override("panel", sb)
	panel.position = Vector2(20, 20)
	var vb := VBoxContainer.new()
	panel.add_child(vb)
	_ui_title = Label.new()
	_ui_title.text = _base_title
	_ui_title.add_theme_font_override("font", _font)
	_ui_title.add_theme_font_size_override("font_size", 21)
	_ui_title.add_theme_color_override("font_color", Color.WHITE)
	vb.add_child(_ui_title)
	_ui_sub = Label.new()
	_ui_sub.add_theme_font_override("font", _font)
	_ui_sub.add_theme_font_size_override("font_size", 14)
	_ui_sub.add_theme_color_override("font_color", Color(0.80, 0.90, 1.0))
	vb.add_child(_ui_sub)
	ui.add_child(panel)

	_ui_debug_panel = PanelContainer.new()
	var dsb := StyleBoxFlat.new()
	dsb.bg_color = Color(0.03, 0.05, 0.09, 0.62)
	dsb.set_corner_radius_all(8)
	dsb.content_margin_left = 12
	dsb.content_margin_right = 12
	dsb.content_margin_top = 8
	dsb.content_margin_bottom = 8
	_ui_debug_panel.add_theme_stylebox_override("panel", dsb)
	_ui_debug_panel.position = Vector2(20, 102)
	_ui_stats = Label.new()
	_ui_stats.add_theme_font_override("font", _font)
	_ui_stats.add_theme_font_size_override("font_size", 13)
	_ui_stats.add_theme_color_override("font_color", Color(0.92, 0.96, 1.0, 0.95))
	_ui_stats.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.7))
	_ui_stats.add_theme_constant_override("outline_size", 3)
	_ui_debug_panel.add_child(_ui_stats)
	ui.add_child(_ui_debug_panel)

	_ui_hint = Label.new()
	_ui_hint.text = "WASD / 方向键：移动    Enter：交互    移动鼠标 / Q/E：360°旋转镜头    滚轮：缩放    F：镜头回正    C：切换镜头    Alt / Esc：显示光标    F3：调试面板"
	_ui_hint.position = Vector2(22, 760)
	_ui_hint.add_theme_font_override("font", _font)
	_ui_hint.add_theme_font_size_override("font_size", 14)
	_ui_hint.add_theme_color_override("font_color", Color(1, 1, 1, 0.86))
	_ui_hint.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.7))
	_ui_hint.add_theme_constant_override("outline_size", 4)
	ui.add_child(_ui_hint)

	_ui_prompt = Label.new()
	_ui_prompt.position = Vector2(22, 730)
	_ui_prompt.add_theme_font_override("font", _font)
	_ui_prompt.add_theme_font_size_override("font_size", 16)
	_ui_prompt.add_theme_color_override("font_color", Color(1.0, 0.94, 0.62))
	_ui_prompt.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.75))
	_ui_prompt.add_theme_constant_override("outline_size", 5)
	ui.add_child(_ui_prompt)
	_update_quality_ui()
	_update_zone_ui()


func _zone_name(p: Vector3) -> String:
	if data != null and data.has_region():
		return data.zone_name_at(p.x, p.z)
	if p.x < -150.0 and data.sample_height_world(p.x, p.z) < 1.2:
		return "西侧海岸（海洋）"
	for lake in data.lakes:
		if data.lake_distance_to_center(lake, p.x, p.z) < 24.0:
			return "原型湖泊（%s）" % str(lake.get("name", ""))
	if manager != null and manager.surface_type_at(p.x, p.z) == data.SURF_TUNNEL:
		return "山脚隧道"
	if manager != null and (manager.mask_at(p.x, p.z) & 4) != 0:
		return "湖岸/河岸湿地"
	var dv := Vector2(p.x + 105.0, p.z + 58.0).length()
	if dv < 38.0:
		return "原型村庄（整平台地）"
	var fd := Vector2((p.x - 95.0) / 86.0, (p.z + 95.0) / 64.0).length()
	if fd < 1.05:
		return "原型密林（东北）"
	var h: float = data.sample_height_world(p.x, p.z)
	if h > 20.0:
		return "原型山地与陡崖（东南）"
	var wi: Dictionary = manager.water_info_at(p.x, p.z)
	if float(wi.get("distance", 99.0)) < float(wi.get("half", 0.0)) + 4.0:
		return "原型河谷"
	return "原型起伏平原"


func _update_zone_ui() -> void:
	if _ui_sub == null or _player == null:
		return
	_ui_sub.text = "%s   |   世界坐标 (%.1f, %.1f)   海拔 %.1f m" % [
		_zone_name(_player.position), _player.position.x, _player.position.z, _player.position.y]


func _update_stats_ui() -> void:
	if _ui_stats == null or not _show_stats or manager == null or _player == null:
		return
	var ms: Dictionary = manager.get_stats()
	var draw := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
	var prim := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
	var fps := Engine.get_frames_per_second()
	var px: float = _player.position.x
	var pz: float = _player.position.z
	var surf: int = manager.surface_type_at(px, pz)
	var factor: float = manager.speed_factor_at(px, pz)
	var eff_speed: float = PLAYER_BASE_SPEED * factor * _debug_speed_mult
	var wi: Dictionary = manager.water_info_at(px, pz)
	var on_bridge: bool = bool(manager.bridge_deck_at(px, pz).get("on", false))
	var nav_ok: bool = manager.nav_walkable_at(px, pz)
	var tele_name := "-"
	if not _debug_points.is_empty():
		tele_name = str((_debug_points[_debug_teleport_idx % _debug_points.size()] as Dictionary).get("name", "-"))
	var cam_dist_now: float = minf(_cam_dist_cur, _cam_collision_dist) if _cam_preset == "follow" else _cam_dist_cur
	var cam_fov: float = _camera.fov if _camera != null else 0.0
	var lines: Array = [
		"[调试] F3 面板  F4 速度  F5 传送  F6 穿墙  F7 慢动作  F8 重置",
		"区域 %s  数据 %s" % [data.region_name() if data.has_region() else "基线原型", str(data.root)],
		"FPS %d (%.1f ms)  DrawCalls %d  Primitives %d" % [int(fps), 1000.0 / maxf(1.0, float(fps)), draw, prim],
		"角色 (%.2f, %.2f, %.2f)  朝向 %.1f°  %s" % [px, _player.position.y, pz,
			wrapf(rad_to_deg(_player.rotation.y), -180.0, 180.0), _zone_name(_player.position)],
		"行走 基础 %.2f × 地表 %.2f × 倍率 %.2fx = %.2f m/s  实测 %.2f m/s" % [
			PLAYER_BASE_SPEED, factor, _debug_speed_mult, eff_speed, _debug_actual_speed],
		"地表 %s(%d)  水域 %s  桥梁 %s  导航 %s  碰撞 %s  时间 %.2fx  传送点 %s" % [
			_surface_type_name(surf), surf,
			("是(%s)" % str(wi.get("kind", ""))) if bool(wi.get("water", false)) else "否",
			"是" if on_bridge else "否", "可走" if nav_ok else "阻挡",
			"开" if _debug_collision else "关(穿墙)", Engine.time_scale, tele_name],
		"镜头 %s  yaw %.1f°  pitch %.1f°  dist %.1f/%.1f m  FOV %.1f°" % [
			_cam_preset, _cam_yaw_cur, _cam_pitch_cur, cam_dist_now, _cam_dist_cur, cam_fov],
		"Chunks 已加载 %d / 队列 %d  LOD(SSE) %s  阈值 %.1fpx  切换 %d" % [
			int(ms["chunks_loaded"]), int(ms["chunks_queued"]),
			str(ms["lod_counts"]), float(ms["lod_sse_px"]), int(ms["lod_switches"])],
		"实例植被节点 %d  树实例 %d  回退 %d  最大构建 %.1f ms" % [
			int(ms["multi_mesh_nodes"]), int(ms["tree_instances"]), int(ms["fallback_loaded"]),
			float(ms["max_build_ms"])],
		"地标 %d  特殊几何 %d  水面片 %d  观察点 %d" % [
			int(ms["landmarks_loaded"]), int(ms["special_geometry_loaded"]),
			int(ms["water_fragments_loaded"]), int(ms["observers_active"])],
	]
	_ui_stats.text = "\n".join(PackedStringArray(lines))


# ---------------------------------------------------------------------------
# 调试系统：速度倍率 / 快速传送 / 穿墙 / 时间流速 / 调试面板
# ---------------------------------------------------------------------------
func _build_debug_points() -> void:
	_debug_points.clear()
	var sp: Vector2 = data.spawn_point()
	_add_debug_point("出生点", sp.x, sp.y)
	for rd in data.roads:
		if str(rd.get("id", "")) == "road_seam":
			continue
		var nodes: Array = rd.get("nodes", [])
		if nodes.is_empty():
			continue
		var rname := str(rd.get("name", rd.get("id", "道路")))
		var p0: Array = (nodes[0] as Dictionary).get("position", [])
		if p0.size() >= 3:
			_add_debug_point("%s 起点" % rname, float(p0[0]), float(p0[2]))
		for n in nodes:
			var kind := str((n as Dictionary).get("kind", ""))
			if kind == "village_center" or kind == "midpoint":
				var pc: Array = (n as Dictionary).get("position", [])
				if pc.size() >= 3:
					_add_debug_point("%s 中段" % rname, float(pc[0]), float(pc[2]))
				break
		if nodes.size() > 1:
			var pl: Array = (nodes[nodes.size() - 1] as Dictionary).get("position", [])
			if pl.size() >= 3:
				_add_debug_point("%s 终点" % rname, float(pl[0]), float(pl[2]))
	var seen_types := {}
	for l in data.landmarks:
		var t := str(l.get("type", ""))
		if t == "fence" or seen_types.has(t):
			continue
		seen_types[t] = true
		var lp: Array = l.get("position", [])
		if lp.size() >= 3:
			_add_debug_point(str(l.get("name", t)), float(lp[0]), float(lp[2]))
	for o in data.special_geometry:
		if str(o.get("type", "")) == "ledge":
			continue
		var op: Array = o.get("position", [])
		if op.size() >= 3:
			_add_debug_point(str(o.get("name", o.get("type", "特殊几何"))), float(op[0]), float(op[2]))


func _add_debug_point(label: String, x: float, z: float) -> void:
	for p in _debug_points:
		if Vector2(float(p["x"]) - x, float(p["z"]) - z).length() < 2.0:
			return
	_debug_points.append({"name": label, "x": x, "z": z})


func _surface_type_name(s: int) -> String:
	if s == DataScript.SURF_NATURAL:
		return "自然地表"
	if s == DataScript.SURF_DIRT:
		return "土路"
	if s == DataScript.SURF_ROCK:
		return "岩石"
	if s == DataScript.SURF_SAND:
		return "沙地"
	if s == DataScript.SURF_STONE_PAVED:
		return "石板路"
	if s == DataScript.SURF_STONE_BRIDGE:
		return "石桥"
	if s == DataScript.SURF_WOOD_BRIDGE:
		return "木桥"
	if s == DataScript.SURF_MUD:
		return "泥地"
	if s == DataScript.SURF_TUNNEL:
		return "隧道"
	if s == DataScript.SURF_WATER:
		return "水域"
	return "未知(%d)" % s


func _current_surface_factor() -> float:
	if manager == null or _player == null:
		return 1.0
	return manager.speed_factor_at(_player.position.x, _player.position.z)


func _debug_notify(msg: String) -> void:
	_debug_msg = msg
	_debug_msg_t = 1.8
	_update_stats_ui()


func _debug_cycle_speed() -> void:
	var idx: int = DEBUG_SPEED_MULTS.find(_debug_speed_mult)
	_debug_speed_mult = float(DEBUG_SPEED_MULTS[(idx + 1) % DEBUG_SPEED_MULTS.size()])
	_debug_notify("调试：行走速度倍率 %.1fx（当前地表实际 %.2f m/s）" % [
		_debug_speed_mult, PLAYER_BASE_SPEED * _current_surface_factor() * _debug_speed_mult])


func _debug_toggle_collision() -> void:
	_debug_collision = not _debug_collision
	_debug_notify("调试：障碍碰撞 %s" % ("开" if _debug_collision else "关（穿墙 / 无视水域与障碍）"))


func _debug_cycle_time_scale() -> void:
	_debug_time_scale_idx = (_debug_time_scale_idx + 1) % DEBUG_TIME_SCALES.size()
	Engine.time_scale = float(DEBUG_TIME_SCALES[_debug_time_scale_idx])
	_debug_notify("调试：时间流速 %.2fx" % Engine.time_scale)


func _debug_reset() -> void:
	_debug_speed_mult = 1.0
	_debug_collision = true
	_debug_time_scale_idx = 0
	Engine.time_scale = 1.0
	_debug_actual_speed = 0.0
	_debug_notify("调试：已重置速度 / 碰撞 / 时间流速")


func _find_walkable_near(x: float, z: float) -> Vector2:
	if _can_walk(x, z):
		return Vector2(x, z)
	for r in [1.2, 2.0, 3.0, 4.5]:
		for k in range(8):
			var a: float = TAU * float(k) / 8.0
			var nx: float = x + cos(a) * float(r)
			var nz: float = z + sin(a) * float(r)
			if _can_walk(nx, nz):
				return Vector2(nx, nz)
	return Vector2(x, z)


func _debug_cycle_teleport() -> void:
	if _debug_points.is_empty():
		return
	_debug_teleport_idx = (_debug_teleport_idx + 1) % _debug_points.size()
	var pt: Dictionary = _debug_points[_debug_teleport_idx]
	var target: Vector2 = _find_walkable_near(float(pt["x"]), float(pt["z"]))
	_teleport_player(target.x, target.y)
	_debug_notify("调试：传送到测试点 %d/%d %s (%.1f, %.1f)" % [
		_debug_teleport_idx + 1, _debug_points.size(), str(pt["name"]), target.x, target.y])


# ---------------------------------------------------------------------------
# 输入 / 移动 / 摄像机
# ---------------------------------------------------------------------------
func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		if not _mouse_look:
			# 光标可见时点击窗口任意位置恢复鼠标视角
			_set_mouse_look(true)
		if event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_UP:
			_cam_dist = clampf(_cam_dist * 0.9, _cam_min_dist, _cam_max_dist)
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_cam_dist = clampf(_cam_dist * 1.1, _cam_min_dist, _cam_max_dist)
	elif event is InputEventMouseMotion and _mouse_look:
		_cam_yaw = wrapf(_cam_yaw - event.relative.x * CAM_MOUSE_SENS, -180.0, 180.0)
		_cam_pitch = clampf(_cam_pitch + event.relative.y * CAM_MOUSE_SENS, _cam_pitch_min, _cam_pitch_max)
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE or event.keycode == KEY_ALT:
			_set_mouse_look(not _mouse_look)
		elif event.keycode == KEY_F:
			_reset_camera()
		elif event.keycode == KEY_C:
			_apply_cam_preset("overview" if _cam_preset == "follow" else "follow")
		elif event.keycode == KEY_F3:
			_show_stats = not _show_stats
			_ui_debug_panel.visible = _show_stats
			if _show_stats:
				_update_stats_ui()
		elif event.keycode == KEY_F4:
			_debug_cycle_speed()
		elif event.keycode == KEY_F5:
			_debug_cycle_teleport()
		elif event.keycode == KEY_F6:
			_debug_toggle_collision()
		elif event.keycode == KEY_F7:
			_debug_cycle_time_scale()
		elif event.keycode == KEY_F8:
			_debug_reset()
		elif event.keycode == KEY_ENTER or event.keycode == KEY_KP_ENTER or event.keycode == KEY_SPACE:
			_try_interact()


## 鼠标视角：窗口聚焦即捕获鼠标，移动鼠标直接 360° 旋转镜头，无需按住任何按键
## 按 Alt / Esc 释放光标（用于操作界面），点击窗口任意位置重新锁定
func _mouse_look_enabled() -> bool:
	if DisplayServer.get_name() == "headless":
		return false
	if _shot_path != "" or _metrics_path != "" or _selftest_path != "" or _stress_path != "" or _quality_path != "":
		return false
	return _mouse_look


func _apply_mouse_mode() -> void:
	Input.set_mouse_mode(Input.MOUSE_MODE_CAPTURED if _mouse_look_enabled() else Input.MOUSE_MODE_VISIBLE)


func _set_mouse_look(on: bool) -> void:
	if _mouse_look == on:
		return
	_mouse_look = on
	_apply_mouse_mode()


func _reset_camera() -> void:
	_cam_yaw = 0.0
	if _cam_preset == "follow":
		_cam_pitch = 14.0
		_cam_dist = 8.0
	else:
		_cam_pitch = 68.0
		_cam_dist = 96.0


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)
	elif what == NOTIFICATION_WM_WINDOW_FOCUS_IN:
		_apply_mouse_mode()


func _exit_tree() -> void:
	Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)


func _try_interact() -> void:
	if manager == null or _player == null:
		return
	var res: Dictionary = manager.interact_nearest(_player.position.x, _player.position.z, 2.8)
	if res.is_empty():
		return
	var state: Dictionary = res.get("state", {})
	var txt := ""
	match str(res.get("type", "")):
		"crate":
			txt = "已打开" if bool(state.get("opened", false)) else "已关闭"
		"lamp":
			txt = "已点亮" if bool(state.get("lit", true)) else "已熄灭"
		"signpost":
			txt = "已阅读" if bool(state.get("read", false)) else "已查看"
		_:
			txt = str(state)
	_interact_msg = "交互：%s（%s）" % [str(res.get("name", res.get("id", ""))), txt]
	_interact_msg_t = 2.6


func _update_prompt(delta: float) -> void:
	if _ui_prompt == null or manager == null or _player == null:
		return
	if _interact_msg_t > 0.0:
		_interact_msg_t -= delta
		_ui_prompt.text = _interact_msg
		return
	if _debug_msg_t > 0.0:
		_debug_msg_t -= delta
		_ui_prompt.text = _debug_msg
		return
	var l: Dictionary = manager.nearest_interactive(_player.position.x, _player.position.z, 2.8)
	if l.is_empty():
		_ui_prompt.text = ""
	else:
		_ui_prompt.text = "按 Enter 交互：%s" % str(l.get("name", l.get("id", "")))


func _physics_process(delta: float) -> void:
	_time += delta
	if _river_mat != null:
		_river_mat.uv1_offset = Vector3(_time * 0.03, _time * 0.02, 0.0)
	if _player == null:
		return
	var p0: Vector3 = _player.position
	if Input.is_key_pressed(KEY_Q):
		_cam_yaw = wrapf(_cam_yaw + delta * CAM_KEY_YAW_SPEED, -180.0, 180.0)
	if Input.is_key_pressed(KEY_E):
		_cam_yaw = wrapf(_cam_yaw - delta * CAM_KEY_YAW_SPEED, -180.0, 180.0)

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
	var moving: bool = dir.length() > 0.0
	if _ledge_jump_active:
		_ledge_jump_t += delta / _ledge_jump_dur
		var jt: float = clampf(_ledge_jump_t, 0.0, 1.0)
		var je: float = jt * jt * (3.0 - 2.0 * jt)
		var jp: Vector3 = _ledge_jump_from.lerp(_ledge_jump_to, je)
		jp.y = lerpf(_ledge_jump_from.y, _ledge_jump_to.y, je) + sin(PI * jt) * 0.55
		_player.position = jp
		_update_player_anim(delta, true)
		if _ledge_jump_t >= 1.0:
			_ledge_jump_active = false
			_player.position = _ledge_jump_to
		_update_prompt(delta)
		return
	if moving:
		dir = dir.normalized().rotated(Vector3.UP, deg_to_rad(_cam_yaw_cur))
		if _try_ledge_jump(dir):
			_update_player_anim(delta, true)
			_update_prompt(delta)
			return
		var factor: float = manager.speed_factor_at(_player.position.x, _player.position.z) if manager != null else 1.0
		var speed: float = PLAYER_BASE_SPEED * factor * _debug_speed_mult
		var np: Vector3 = _player.position + dir * speed * delta
		if _debug_collision:
			if _can_walk(np.x, _player.position.z):
				_player.position.x = np.x
			if _can_walk(_player.position.x, np.z):
				_player.position.z = np.z
		else:
			_player.position.x = clampf(np.x, data.world_min_x + 1.5, data.world_max_x - 1.5)
			_player.position.z = clampf(np.z, data.world_min_z + 1.5, data.world_max_z - 1.5)
		var target_yaw := atan2(dir.x, dir.z)
		_player.rotation.y = lerp_angle(_player.rotation.y, target_yaw, minf(1.0, delta * 14.0))
	_update_player_anim(delta, moving)
	_player.position.y = _ground_y(_player.position.x, _player.position.z)
	# 调试：实测行走速度（水平位移 / 时间，平滑避免抖动）
	var moved: float = Vector2(_player.position.x - p0.x, _player.position.z - p0.z).length()
	var inst_speed: float = moved / maxf(delta, 0.0001)
	_debug_actual_speed = lerpf(_debug_actual_speed, inst_speed, 1.0 - exp(-delta * 14.0))
	_update_prompt(delta)


func _process(delta: float) -> void:
	if _camera != null and _player != null:
		_update_camera(delta)
		_update_occlusion(delta)
	_stats_timer += delta
	if _stats_timer >= 0.25:
		_stats_timer = 0.0
		_update_stats_ui()
		_update_zone_ui()
	if _metrics_active:
		_metrics_elapsed += delta
		if _metrics_elapsed >= _metrics_warmup:
			_metrics_frames += 1
			_metrics_sum_draw += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
			_metrics_sum_prim += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
			_metrics_sum_obj += RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME)
			_metrics_dts.append(delta)
			if _metrics_elapsed >= _metrics_warmup + _metrics_duration:
				_metrics_active = false
				_finish_metrics()


func _update_camera(delta: float) -> void:
	if _camera == null or _player == null:
		return
	var target_focus: Vector3 = _player.position + Vector3(0, _cam_focus_height, 0)
	# 帧率无关的平滑跟随：人物移动时镜头有轻微拖尾，但不会脱离人物
	var follow_k: float = 1.0 - exp(-delta * 9.0)
	_cam_focus = _cam_focus.lerp(target_focus, follow_k)
	# 帧率无关的视角平滑：鼠标 / 按键只修改目标角度，实际镜头平滑追随
	var angle_k: float = 1.0 - exp(-delta * 22.0)
	_cam_yaw_cur = wrapf(rad_to_deg(lerp_angle(deg_to_rad(_cam_yaw_cur), deg_to_rad(_cam_yaw), angle_k)), -180.0, 180.0)
	_cam_pitch_cur = lerpf(_cam_pitch_cur, _cam_pitch, angle_k)
	_cam_dist_cur = lerpf(_cam_dist_cur, _cam_dist, 1.0 - exp(-delta * 10.0))
	_camera.fov = lerpf(_camera.fov, _cam_fov_target, 1.0 - exp(-delta * 8.0))
	var p := deg_to_rad(_cam_pitch_cur)
	var yw := deg_to_rad(_cam_yaw_cur)
	# 从注视点指向相机的单位向量（yaw=0 时相机位于人物正后方 +Z，朝 -Z 看）
	var back_dir := Vector3(sin(yw) * cos(p), sin(p), cos(yw) * cos(p))
	var dist: float = _cam_dist_cur
	if _cam_preset == "follow":
		var hit_dist: float = _cam_collision_distance(_cam_focus, back_dir, _cam_dist_cur)
		if hit_dist < _cam_dist_cur - 0.01:
			# 出现遮挡时立即拉近，避免镜头穿入地形 / 建筑
			_cam_collision_dist = hit_dist
		elif _cam_collision_dist < _cam_dist_cur:
			# 遮挡解除后缓慢推远，避免镜头突然弹出
			_cam_collision_dist = lerpf(_cam_collision_dist, _cam_dist_cur, 1.0 - exp(-delta * 5.0))
		else:
			_cam_collision_dist = _cam_dist_cur
		dist = minf(_cam_dist_cur, _cam_collision_dist)
	else:
		_cam_collision_dist = _cam_dist_cur
	var cam_pos: Vector3 = _cam_focus + back_dir * dist
	var cam_ground: float = _ground_y(cam_pos.x, cam_pos.z)
	if cam_pos.y < cam_ground + 0.4:
		cam_pos.y = cam_ground + 0.4
	_camera.position = cam_pos
	_camera.look_at(_cam_focus, Vector3.UP)
	# 镜头被障碍物挤到人物身边时淡化角色，避免模型挡住视野
	_set_player_fade(clampf((CAM_PLAYER_FADE_START - dist) / (CAM_PLAYER_FADE_START - CAM_PLAYER_FADE_END), 0.0, CAM_PLAYER_FADE_MAX))


func _set_player_fade(amount: float) -> void:
	if absf(amount - _player_fade) < 0.005:
		return
	_player_fade = amount
	for mi in _player_meshes:
		if is_instance_valid(mi):
			(mi as MeshInstance3D).transparency = amount


## 第三人称镜头避障：地形或建筑挡住人物到相机的连线时把相机拉近
func _cam_collision_distance(focus: Vector3, back_dir: Vector3, max_dist: float) -> float:
	var prev_t := 0.0
	for i in range(1, CAM_COLLISION_STEPS + 1):
		var t: float = max_dist * float(i) / float(CAM_COLLISION_STEPS)
		var pos: Vector3 = focus + back_dir * t
		var blocked: bool = pos.y < _ground_y(pos.x, pos.z) + 0.45
		if not blocked:
			for b in _buildings:
				if (b["aabb"] as AABB).grow(CAM_COLLISION_MARGIN).has_point(pos):
					blocked = true
					break
		if blocked:
			return clampf(prev_t - CAM_COLLISION_MARGIN, CAM_COLLISION_MIN_DIST, max_dist)
		prev_t = t
	return max_dist


func _ground_y(x: float, z: float) -> float:
	var bd: Dictionary = manager.bridge_deck_at(x, z) if manager != null else {"on": false, "y": 0.0}
	if bool(bd.get("on", false)):
		return float(bd["y"])
	return data.sample_height_world(x, z)


func _ground_pos(x: float, z: float) -> Vector3:
	return Vector3(x, _ground_y(x, z), z)


func _can_walk(x: float, z: float) -> bool:
	if x < data.world_min_x + 1.5 or x > data.world_max_x - 1.5 or z < data.world_min_z + 1.5 or z > data.world_max_z - 1.5:
		return false
	var bd: Dictionary = manager.bridge_deck_at(x, z)
	if bool(bd.get("on", false)):
		return true
	var wi: Dictionary = manager.water_info_at(x, z)
	if bool(wi.get("water", false)):
		return false
	for b in _buildings:
		var bb: AABB = b["aabb"]
		if x >= bb.position.x - 0.45 and x <= bb.position.x + bb.size.x + 0.45 \
				and z >= bb.position.z - 0.45 and z <= bb.position.z + bb.size.z + 0.45:
			return false
	# 统一导航障碍：坡度 / 树木岩石简化碰撞 / 地标 / Special Geometry / 建筑 / 水域
	if manager != null and not manager.nav_walkable_at(x, z):
		return false
	return true


# ---------------------------------------------------------------------------
# 遮挡处理：建筑 transparency + 树冠逐实例淡化
# ---------------------------------------------------------------------------
func _ray_hits_aabb(from: Vector3, to: Vector3, box: AABB) -> bool:
	var dir: Vector3 = to - from
	var tmin := 0.0
	var tmax := 1.0
	for axis in range(3):
		var o: float = from[axis]
		var d: float = dir[axis]
		var mn: float = box.position[axis]
		var mx: float = box.position[axis] + box.size[axis]
		if absf(d) < 1e-6:
			if o < mn or o > mx:
				return false
		else:
			var t1: float = (mn - o) / d
			var t2: float = (mx - o) / d
			if t1 > t2:
				var tmp := t1
				t1 = t2
				t2 = tmp
			tmin = maxf(tmin, t1)
			tmax = minf(tmax, t2)
			if tmin > tmax:
				return false
	return tmax >= 0.0 and tmin <= 1.0


func _update_occlusion(delta: float) -> void:
	if manager == null or _player == null or _camera == null:
		return
	var from: Vector3 = _camera.global_position
	var to: Vector3 = _player.global_position + Vector3(0, 1.0, 0)
	manager.update_tree_occlusion(from, to, delta)
	var b_policy: String = str(manager.occlusion_policy.get("buildings", "fade"))
	var b_target: float = float(manager.occlusion_policy.get("building_target", 0.55))
	for b in _buildings:
		var hit: bool = b_policy != "none" and _ray_hits_aabb(from, to, b["aabb"])
		b["target"] = b_target if hit else 0.0
		var cur: float = float(b["fade"])
		var tgt: float = float(b["target"])
		if absf(cur - tgt) > 0.001:
			cur = move_toward(cur, tgt, delta * 2.5)
			b["fade"] = cur
			for mi in b["meshes"]:
				(mi as MeshInstance3D).transparency = cur
	# 建筑 LOD 切换（catalog 的 suggested_switch_m；lod_nodes[0]=LOD0 …）
	for b in _buildings:
		var lns: Array = b.get("lod_nodes", [])
		if lns.size() <= 1:
			continue
		var bb_l: AABB = b["aabb"]
		var d_l: float = from.distance_to(bb_l.position + bb_l.size * 0.5)
		var sw: Array = b.get("lod_switch", [])
		var lvl := 0
		for i in range(1, lns.size()):
			var swm: float = float(sw[i]) if i < sw.size() else (55.0 if i == 1 else 140.0)
			if d_l >= swm:
				lvl = i
		if lvl != int(b.get("lod_cur", 0)):
			b["lod_cur"] = lvl
			for i in range(lns.size()):
				var nd = lns[i]
				if is_instance_valid(nd):
					(nd as Node3D).visible = (i == lvl)
	manager.update_landmark_occlusion(from, to, delta)


# ---------------------------------------------------------------------------
# 截图 / 性能采集 / 自动化自检
# ---------------------------------------------------------------------------
func _take_shot(path: String) -> void:
	await get_tree().process_frame
	await get_tree().create_timer(maxf(_metrics_warmup, 0.5)).timeout
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	img.save_png(path)
	print("[PPWorld] shot saved: ", path)
	if _metrics_path == "":
		get_tree().quit()


func _finish_metrics() -> void:
	var dts: Array = _metrics_dts.duplicate()
	dts.sort()
	var n: int = dts.size()
	var sum := 0.0
	for d in dts:
		sum += float(d)
	var avg_dt: float = sum / maxf(1.0, float(n))
	var p99_idx: int = clampi(int(floor(float(n) * 0.99)), 0, maxi(0, n - 1))
	var p99_dt: float = float(dts[p99_idx]) if n > 0 else avg_dt
	var ms: Dictionary = manager.get_stats()
	var ram_mb: float = float(OS.get_static_memory_usage()) / 1048576.0
	var vram_mb := 0.0
	if RenderingServer.has_method("get_rendering_info"):
		vram_mb = float(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED)) / 1048576.0
	var report := {
		"format_version": 1,
		"scene": "pp_prototype",
		"engine": Engine.get_version_info().get("string", ""),
		"renderer": "Forward+",
		"viewport": [int(get_viewport().get_visible_rect().size.x), int(get_viewport().get_visible_rect().size.y)],
		"frames": n,
		"duration_s": snappedf(sum, 0.001),
		"fps_avg": snappedf(float(n) / maxf(sum, 0.001), 0.01),
		"fps_1pct_low": snappedf(1.0 / maxf(p99_dt, 0.0001), 0.01),
		"frame_ms_avg": snappedf(avg_dt * 1000.0, 0.001),
		"frame_ms_p99": snappedf(p99_dt * 1000.0, 0.001),
		"draw_calls_avg": snappedf(float(_metrics_sum_draw) / maxf(1.0, float(n)), 0.1),
		"primitives_avg": snappedf(float(_metrics_sum_prim) / maxf(1.0, float(n)), 1.0),
		"objects_avg": snappedf(float(_metrics_sum_obj) / maxf(1.0, float(n)), 0.1),
		"ram_static_mb": snappedf(ram_mb, 0.1),
		"vram_mb": snappedf(vram_mb, 0.1),
		"camera": {"preset": _cam_preset, "pitch_deg": _cam_pitch, "yaw_deg": _cam_yaw, "distance_m": _cam_dist},
		"quality": _quality,
		"lod_mode": "sse",
		"surface_at_player": manager.surface_type_at(_player.position.x, _player.position.z),
		"player": [snappedf(_player.position.x, 0.01), snappedf(_player.position.y, 0.01), snappedf(_player.position.z, 0.01)],
		"chunks": ms,
	}
	var f := FileAccess.open(_metrics_path, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(report, "  "))
		f.close()
	print("[PPWorld] metrics saved: ", _metrics_path)
	get_tree().quit()


func _run_selftest(path: String) -> void:
	var checks: Array = []
	var ok_box := [true]

	var add_check := func(name: String, ok: bool, detail: String) -> void:
		checks.append({"name": name, "ok": ok, "detail": detail})
		if not ok:
			ok_box[0] = false
		print("[%s] %s: %s" % ["PASS" if ok else "FAIL", name, detail])
	var st_cfg: Dictionary = data.selftest_config()

	# 1. 坐标转换
	var ct: Dictionary = data.coords.self_test()
	add_check.call("coordinate_roundtrip", bool(ct.get("ok", false)),
		"roundtrip=%.10f deg, projection err=%.6f m" % [float(ct["origin_roundtrip_err_deg"]), float(ct["projection_consistency_err_m"])])

	# 2. 全量同步加载 + 边界高度/法线/网格检查
	manager.clear_all()
	manager.load_all_sync()
	add_check.call("all_chunks_loaded", manager.loaded_count() == data.chunks.size(),
		"loaded=%d / %d" % [manager.loaded_count(), data.chunks.size()])
	var max_hdiff := 0.0
	for cz in range(data.nch_z):
		for cx in range(data.nch_x):
			var ta: Dictionary = data.get_tile(cx, cz)
			if ta.is_empty():
				continue
			if cx + 1 < data.nch_x:
				var tb: Dictionary = data.get_tile(cx + 1, cz)
				if not tb.is_empty():
					var g: int = data.grid
					for lz in range(g):
						max_hdiff = maxf(max_hdiff, absf(float(ta["heights"][lz * g + g - 1]) - float(tb["heights"][lz * g])))
			if cz + 1 < data.nch_z:
				var td: Dictionary = data.get_tile(cx, cz + 1)
				if not td.is_empty():
					var g2: int = data.grid
					for lx in range(g2):
						max_hdiff = maxf(max_hdiff, absf(float(ta["heights"][(g2 - 1) * g2 + lx]) - float(td["heights"][lx])))
	add_check.call("chunk_boundary_heights", max_hdiff < 0.0001, "max boundary diff=%.9f m" % max_hdiff)

	# 3. 道路 / 河流跨 Chunk 片段
	var road_chunks := 0
	var river_chunks := 0
	var bridge_chunks := 0
	for id in manager.loaded_ids():
		var ch: Dictionary = manager._chunks[id]
		if ch["road_mi"] != null:
			road_chunks += 1
		if ch["river_mi"] != null:
			river_chunks += 1
		if ch["road_mi"] != null and int(ch["lod"]) >= 0:
			var mesh: Mesh = (ch["road_mi"] as MeshInstance3D).mesh
			if mesh != null and mesh.get_surface_count() > 1:
				bridge_chunks += 1
	var road_min_chunks: int = int(st_cfg.get("road_min_chunks", 2))
	var river_min_chunks: int = int(st_cfg.get("river_min_chunks", 2))
	var bridge_min_chunks: int = int(st_cfg.get("bridge_min_chunks", 1))
	if bool(st_cfg.get("expect_road", true)):
		add_check.call("road_cross_chunk", road_chunks >= road_min_chunks,
			"road fragments in %d chunks (min %d)" % [road_chunks, road_min_chunks])
	else:
		add_check.call("road_cross_chunk", true, "region has no vector road (tile-based paths)")
	if bool(st_cfg.get("expect_river", true)):
		add_check.call("river_cross_chunk", river_chunks >= river_min_chunks,
			"river fragments in %d chunks (min %d)" % [river_chunks, river_min_chunks])
	else:
		add_check.call("river_cross_chunk", true, "region has no river")
	if bool(st_cfg.get("expect_bridge", true)):
		add_check.call("road_bridge_fragment", bridge_chunks >= bridge_min_chunks,
			"bridge (stone/wood bridge surface) chunks=%d (min %d)" % [bridge_chunks, bridge_min_chunks])
	else:
		add_check.call("road_bridge_fragment", true, "region has no bridge")

	# 4. 建筑实例仍在场景中
	var bld_ok: bool = _buildings.size() == data.buildings.size() and _buildings.size() > 0
	for b in _buildings:
		if not is_instance_valid(b["root"]) or not b["root"].is_inside_tree():
			bld_ok = false
	add_check.call("buildings_persist", bld_ok, "buildings=%d" % _buildings.size())

	# 5. 植被实例与地形贴合
	var veg_ok := true
	var veg_err := 0.0
	var veg_count := 0
	for id in manager.loaded_ids():
		var ch: Dictionary = manager._chunks[id]
		var recs: Array = ch["tile"].get("veg", [])
		veg_count += recs.size()
		for r in recs:
			var p: Vector3 = r["pos"]
			veg_err = maxf(veg_err, absf(p.y - data.sample_height_world(p.x, p.z)))
	add_check.call("vegetation_fit", veg_ok and veg_err < 0.01 and veg_count > 0,
		"instances=%d max fit err=%.5f m" % [veg_count, veg_err])

	# 6. LOD 切换与网格覆盖范围
	var ch0: Dictionary = manager._chunks[manager.loaded_ids()[0]]
	var sw_before: int = int(manager.stats["lod_switches"])
	manager._set_chunk_lod(ch0, 1)
	manager._set_chunk_lod(ch0, 2)
	manager._set_chunk_lod(ch0, 0)
	var sw_after: int = int(manager.stats["lod_switches"])
	var lod_ok: bool = sw_after >= sw_before + 3 and ch0["meshes"].has(1) and ch0["meshes"].has(2)
	var aabb_ok := true
	for li in ch0["meshes"].keys():
		var m: ArrayMesh = ch0["meshes"][li]
		var ab: AABB = m.get_aabb()
		if ab.position.x > 0.01 or ab.position.z > 0.01 or ab.end.x < float(data.cells) - 0.01 or ab.end.z < float(data.cells) - 0.01:
			aabb_ok = false
	add_check.call("lod_switch", lod_ok and aabb_ok,
		"switches %d -> %d, meshes=%s, aabb_ok=%s" % [sw_before, sw_after, str(ch0["meshes"].keys()), str(aabb_ok)])

	# 7. 树冠遮挡：射线穿过第一棵树的树冠应触发淡化目标
	var occ_tested := false
	var occ_target := 1.0
	for id in manager.loaded_ids():
		var ch: Dictionary = manager._chunks[id]
		if ch["tree_occluders"].size() > 0:
			var occ: Dictionary = ch["tree_occluders"][0]
			var c: Vector3 = occ["center"]
			manager.update_tree_occlusion(c + Vector3(0, 8, 0), c - Vector3(0, 8, 0), 0.5)
			occ_target = float(occ["target"])
			occ_tested = true
			break
	add_check.call("tree_occlusion_fade", occ_tested and occ_target < 0.5,
		"tested=%s target_fade=%.2f" % [str(occ_tested), occ_target])

	# 8. 建筑遮挡射线检测（合成 AABB 单测）
	var fake := AABB(Vector3(-1, 0, -1), Vector3(2, 3, 2))
	var hit_block := _ray_hits_aabb(Vector3(0, 1.5, 5), Vector3(0, 1.5, -5), fake)
	var hit_free := _ray_hits_aabb(Vector3(5, 1.5, 5), Vector3(5, 1.5, -5), fake)
	add_check.call("building_occlusion_ray", hit_block and not hit_free,
		"blocked_ray=%s clear_ray=%s" % [str(hit_block), str(hit_free)])

	# 9. 资源缺失回退
	manager.clear_all()
	var last_meta: Dictionary = data.chunks[data.chunks.size() - 1]
	var last_cx: int = int(last_meta["cx"])
	var last_cz: int = int(last_meta["cz"])
	var last_id: String = str(last_meta["id"])
	data.set_simulate_missing(last_cx, last_cz)
	manager.load_all_sync()
	var fb_ch: Dictionary = manager._chunks.get(last_id, {})
	var fb_ok: bool = not fb_ch.is_empty() and bool(fb_ch.get("fallback", false)) and int(manager.stats["fallback_activations"]) >= 1
	add_check.call("missing_tile_fallback", fb_ok,
		"chunk %s fallback=%s activations=%d" % [last_id, str(fb_ch.get("fallback", false)), int(manager.stats["fallback_activations"])])
	data.clear_simulate_missing(last_cx, last_cz)
	manager.clear_all()

	# 10. 异步加载与卸载
	manager._update_desired()
	var queued: int = manager.queued_count()
	var waited := 0.0
	while manager.loaded_count() < 1 and waited < 8.0:
		await get_tree().process_frame
		waited += 0.05
	var async_loaded: int = manager.loaded_count()
	add_check.call("async_streaming_load", queued >= 1 and async_loaded >= 1,
		"queued=%d loaded=%d wait=%.2fs" % [queued, async_loaded, waited])
	# 卸载测试
	manager.clear_all()
	add_check.call("chunk_unload", manager.loaded_count() == 0, "loaded after clear=%d" % manager.loaded_count())

	# 11. 镜头无关的可见性与资源加载：两种摄像机配置下都能按视锥/观察点正确加载
	var cam_results: Array = []
	var cam_ok := true
	for preset in ["follow", "overview"]:
		_apply_cam_preset(preset)
		_cam_yaw = 0.0
		_update_camera(1.0)
		manager.clear_all()
		manager._update_desired()
		var waited_cam := 0.0
		while manager.loaded_count() < 2 and waited_cam < 6.0:
			await get_tree().process_frame
			waited_cam += 0.05
		var ld: int = manager.loaded_count()
		cam_results.append("%s=%d" % [preset, ld])
		if ld < 2:
			cam_ok = false
	add_check.call("camera_configs_visibility", cam_ok,
		"follow/overview presets load visible chunks: %s" % str(cam_results))

	# 12/13. 碰撞与导航：加载全部 Chunk 后验证物理与 NavigationServer3D
	manager.max_loaded = 64
	manager.unload_radius = 1000.0
	manager.load_radius = 1000.0
	manager.clear_all()
	manager.set_process(false)
	manager.load_all_sync()
	await get_tree().physics_frame
	await get_tree().physics_frame
	var space: PhysicsDirectSpaceState3D = get_world_3d().direct_space_state
	var test_pts: Array = []
	if st_cfg.has("collision_points"):
		for cp in st_cfg["collision_points"]:
			test_pts.append(Vector2(float(cp[0]), float(cp[1])))
	else:
		test_pts = [Vector2(-104, -56), Vector2(-70, -35), Vector2(0, 0), Vector2(30, 66),
			Vector2(60, 80), Vector2(95, -95), Vector2(-150, 58), Vector2(40, 40),
			Vector2(-30, 120), Vector2(100, -40)]
	var ground_hits := 0
	var ground_err := 0.0
	for tp in test_pts:
		var h: float = data.sample_height_world(tp.x, tp.y)
		var q := PhysicsRayQueryParameters3D.create(Vector3(tp.x, h + 40.0, tp.y), Vector3(tp.x, h - 20.0, tp.y))
		var hit: Dictionary = space.intersect_ray(q)
		if not hit.is_empty():
			var hy: float = float(hit["position"].y)
			if absf(hy - h) < 0.12:
				ground_hits += 1
			ground_err = maxf(ground_err, absf(hy - h))
	add_check.call("collision_terrain_consistency", ground_hits >= test_pts.size() - 1 and ground_err < 0.12,
		"rays=%d/%d max |hit-heightfield|=%.4f m" % [ground_hits, test_pts.size(), ground_err])

	var bhit_ok := true
	for b in _buildings:
		var bb: AABB = b["aabb"]
		var c: Vector3 = bb.position + bb.size * 0.5
		var q2 := PhysicsRayQueryParameters3D.create(Vector3(c.x, bb.position.y + 30.0, c.z), Vector3(c.x, bb.position.y - 5.0, c.z))
		var hit2: Dictionary = space.intersect_ray(q2)
		if hit2.is_empty() or float(hit2["position"].y) < bb.position.y + 1.0:
			bhit_ok = false
	add_check.call("collision_building_hit", bhit_ok, "buildings ray-hit above terrain=%s (%d)" % [str(bhit_ok), _buildings.size()])

	var map_rid: RID = get_world_3d().navigation_map
	var route_cfg: Dictionary = {}
	if st_cfg.get("nav_route", null) is Dictionary:
		route_cfg = st_cfg["nav_route"]
	if route_cfg.is_empty():
		route_cfg = {"id": "main", "from": [-104.0, -56.0], "to": [78.0, 122.0],
			"expect_bridge": true, "bridge_road": ""}
	var r_from: Array = route_cfg.get("from", [-104.0, -56.0])
	var r_to: Array = route_cfg.get("to", [78.0, 122.0])
	var nav_from := Vector3(float(r_from[0]), _ground_y(float(r_from[0]), float(r_from[1])) + 0.3, float(r_from[1]))
	var nav_to := Vector3(float(r_to[0]), _ground_y(float(r_to[0]), float(r_to[1])) + 0.3, float(r_to[1]))
	# 导航地图同步是异步的（区域 navmesh 解析在工作线程）；沿所有道路抽样探测点，等待整张地图就绪
	var nav_probes: Array = [nav_from, nav_to]
	for er0 in st_cfg.get("extra_nav_routes", []):
		if typeof(er0) != TYPE_DICTIONARY:
			continue
		var ef0: Array = er0.get("from", r_from)
		var et0: Array = er0.get("to", r_to)
		nav_probes.append(Vector3(float(ef0[0]), _ground_y(float(ef0[0]), float(ef0[1])) + 0.3, float(ef0[1])))
		nav_probes.append(Vector3(float(et0[0]), _ground_y(float(et0[0]), float(et0[1])) + 0.3, float(et0[1])))
	for rd in data.roads:
		var rsmp: Array = manager._road_samples.get(str(rd["id"]), {}).get("samples", [])
		var probe_i := 0
		for smp in rsmp:
			if probe_i % 60 == 0:
				var pp: Vector2 = smp["pos"]
				nav_probes.append(Vector3(pp.x, _ground_y(pp.x, pp.y) + 0.3, pp.y))
			probe_i += 1
	var nav_wait := 0
	while nav_wait < 2400:
		await get_tree().physics_frame
		nav_wait += 1
		var all_ready := true
		for pr in nav_probes:
			var cl: Vector3 = NavigationServer3D.map_get_closest_point(map_rid, pr)
			if Vector2(cl.x - pr.x, cl.z - pr.z).length() > 1.5:
				all_ready = false
				break
		if all_ready:
			break
	for _extra in range(4):
		await get_tree().physics_frame
	var nav_path: PackedVector3Array = _nav_path(map_rid, nav_from, nav_to)
	var path_ok: bool = nav_path.size() >= 2
	var end_dist := 999.0
	var min_bridge_dist := 0.0
	var bridge_ok := true
	if path_ok:
		end_dist = nav_path[nav_path.size() - 1].distance_to(nav_to)
	if bool(route_cfg.get("expect_bridge", true)):
		min_bridge_dist = _nav_bridge_min_dist(nav_path, str(route_cfg.get("bridge_road", "")))
		bridge_ok = min_bridge_dist < 6.0
	add_check.call("navigation_path_cross_chunk", path_ok and end_dist < 3.0 and bridge_ok,
		"waypoints=%d end_dist=%.2f m bridge_dist=%.2f m" % [nav_path.size(), end_dist, min_bridge_dist])
	var extra_routes: Array = st_cfg.get("extra_nav_routes", [])
	for er in extra_routes:
		if typeof(er) != TYPE_DICTIONARY:
			continue
		var ef: Array = er.get("from", r_from)
		var et: Array = er.get("to", r_to)
		var ev_from := Vector3(float(ef[0]), _ground_y(float(ef[0]), float(ef[1])) + 0.3, float(ef[1]))
		var ev_to := Vector3(float(et[0]), _ground_y(float(et[0]), float(et[1])) + 0.3, float(et[1]))
		var epath: PackedVector3Array = _nav_path(map_rid, ev_from, ev_to)
		var e_ok: bool = epath.size() >= 2
		var e_end := 999.0
		var e_bridge := 0.0
		var e_bridge_ok := true
		if e_ok:
			e_end = epath[epath.size() - 1].distance_to(ev_to)
		if bool(er.get("expect_bridge", false)):
			e_bridge = _nav_bridge_min_dist(epath, str(er.get("bridge_road", "")))
			e_bridge_ok = e_bridge < 6.0
		add_check.call("navigation_path_%s" % str(er.get("id", "extra")),
			e_ok and e_end < 3.0 and e_bridge_ok,
			"waypoints=%d end_dist=%.2f m bridge_dist=%.2f m" % [epath.size(), e_end, e_bridge])

	var nav_map_ok := true
	var nav_detail: Array = []
	var nav_check_pts: Array = []
	if st_cfg.has("nav_check_points"):
		for np in st_cfg["nav_check_points"]:
			nav_check_pts.append(Vector3(float(np[0]), 0.0, float(np[1])))
	else:
		nav_check_pts = [Vector3(-104.0, 0, -56.0), Vector3(95.0, 0, -95.0), Vector3(0.0, 0, 52.0), Vector3(-103.0, 0, -72.0)]
	# 等待可走测试点所在区域完成导航网格同步（NavigationServer 区域解析在工作线程异步进行）
	var sync_wait := 0
	while sync_wait < 1800:
		await get_tree().physics_frame
		sync_wait += 1
		var all_ready := true
		for tp3 in nav_check_pts:
			if not _can_walk(tp3.x, tp3.z):
				continue
			var fp := Vector3(tp3.x, _ground_y(tp3.x, tp3.z) + 0.3, tp3.z)
			var cl: Vector3 = NavigationServer3D.map_get_closest_point(map_rid, fp)
			if Vector2(cl.x - tp3.x, cl.z - tp3.z).length() > 1.5:
				all_ready = false
				break
		if all_ready:
			break
	for tp3 in nav_check_pts:
		var from_p := Vector3(tp3.x, _ground_y(tp3.x, tp3.z) + 0.3, tp3.z)
		var close: Vector3 = NavigationServer3D.map_get_closest_point(map_rid, from_p)
		var dist: float = Vector2(close.x - tp3.x, close.z - tp3.z).length()
		var expect_walk: bool = _can_walk(tp3.x, tp3.z)
		var nav_cell: bool = manager.nav_walkable_at(tp3.x, tp3.z)
		var nav_walkable: bool = dist < 1.5
		nav_detail.append("%s(%.0f,%.0f)->%.2f" % ["W" if nav_cell else "X", tp3.x, tp3.z, dist])
		if expect_walk:
			if not nav_cell or not nav_walkable:
				nav_map_ok = false
		elif nav_cell:
			nav_map_ok = false
	add_check.call("navigation_walkable_consistency", nav_map_ok, str(nav_detail))

	# 14. Special Geometry：加载数量 / 程序化网格 / 碰撞
	var sg_types := {}
	for o in data.special_geometry:
		sg_types[str(o["type"])] = true
	var sg_req: Array = st_cfg.get("sg_required_types", ["stone_arch", "cave_entrance", "waterfall"])
	var sg_types_ok := true
	for rt in sg_req:
		if not sg_types.has(str(rt)):
			sg_types_ok = false
	var sg_nodes_ok: bool = manager.loaded_special_geometry_count() == data.special_geometry.size() and sg_types_ok
	var arch_hit_ok := false
	var arch_detail := "none"
	if data.special_geometry.is_empty():
		arch_hit_ok = true
		arch_detail = "no special geometry"
	else:
		for o in data.special_geometry:
			var node = manager._sg_nodes.get(str(o["id"]), null)
			if node == null or node.find_child("SGBody", true, false) == null:
				continue
			var cols: Array = o.get("collision", [])
			if cols.is_empty():
				continue
			var cc: Array = cols[0]["center"]
			var csz: Array = cols[0].get("size", [1.0, 1.0, 1.0])
			var q_sg := PhysicsRayQueryParameters3D.create(Vector3(float(cc[0]), float(cc[1]) + 12.0, float(cc[2])),
				Vector3(float(cc[0]), float(cc[1]) - 8.0, float(cc[2])))
			var hit_sg: Dictionary = space.intersect_ray(q_sg)
			if not hit_sg.is_empty():
				var hy_sg: float = float(hit_sg["position"].y)
				var half_h: float = float(csz[1]) * 0.5
				arch_hit_ok = hy_sg > float(cc[1]) - half_h - 0.8 and hy_sg <= float(cc[1]) + half_h + 1.0
				arch_detail = "%s hit y=%.2f (center %.2f)" % [str(o["type"]), hy_sg, float(cc[1])]
			break
	add_check.call("special_geometry_nodes_collision", sg_nodes_ok and arch_hit_ok,
		"loaded=%d/%d types=%s; %s" % [manager.loaded_special_geometry_count(), data.special_geometry.size(),
			str(sg_types.keys()), arch_detail])

	# 15. Surface Type / Geographic Mask 查询与泥地减速
	var tile_check: Dictionary = data.get_tile(0, 0)
	var layer_ok: bool = tile_check.has("surface") and (tile_check["surface"] as PackedByteArray).size() == data.grid * data.grid \
		and tile_check.has("mask") and (tile_check["mask"] as PackedByteArray).size() == data.grid * data.grid
	var wet_ok := false
	var wet_detail := ""
	for c in data.chunks:
		var t: Dictionary = data.get_tile(int(c["cx"]), int(c["cz"]))
		if t.is_empty() or not t.has("mask"):
			continue
		var mk: PackedByteArray = t["mask"]
		for lz in range(0, data.grid, 2):
			for lx in range(0, data.grid, 2):
				var mval: int = int(mk[lz * data.grid + lx])
				if (mval & 4) != 0:
					var wx: float = float(c["origin"][0]) + float(lx)
					var wz: float = float(c["origin"][1]) + float(lz)
					var sf: int = data.surface_type_world(wx, wz)
					var fac: float = float(manager.speed_factor_at(wx, wz))
					if sf == data.SURF_MUD and fac < 0.7:
						wet_ok = true
						wet_detail = "(%.0f,%.0f) surf=%d factor=%.2f" % [wx, wz, sf, fac]
						break
			if wet_ok:
				break
		if wet_ok:
			break
	if st_cfg.is_empty():
		var stone_s: int = data.surface_type_world(-104.0, -56.0)
		var stone_m: int = data.mask_at_world(-104.0, -56.0)
		var lake_wi: Dictionary = manager.water_info_at(4.0, -78.0)
		var lake_s: int = data.surface_type_world(4.0, -78.0)
		var lake_m: int = data.mask_at_world(4.0, -78.0)
		var sea_wi: Dictionary = manager.water_info_at(-180.0, 120.0)
		var sea_m: int = data.mask_at_world(-180.0, 120.0)
		var river_wi: Dictionary = manager.water_info_at(0.0, 52.0)
		var tun: Dictionary = data.roads[0]["tunnel"]
		var rs: Array = manager._road_samples[str(data.roads[0]["id"])]["samples"]
		var tun_mid: Dictionary = RoadRiver._sample_nearest(rs, (float(tun["s0"]) + float(tun["s1"])) * 0.5)
		var tun_s: int = data.surface_type_world(tun_mid["pos"].x, tun_mid["pos"].y)
		var surf_mask_ok: bool = layer_ok and stone_s == data.SURF_STONE_PAVED and (stone_m & 1) != 0 \
			and lake_s == data.SURF_WATER and (lake_m & 2) != 0 and (sea_m & 2) != 0 \
			and bool(lake_wi.get("water", false)) and str(lake_wi.get("kind", "")) == "lake" \
			and bool(sea_wi.get("water", false)) and str(sea_wi.get("kind", "")) == "sea" \
			and bool(river_wi.get("water", false)) and str(river_wi.get("kind", "")) == "river" \
			and tun_s == data.SURF_TUNNEL and wet_ok and absf(manager.speed_factor_at(-104.0, -56.0) - 1.05) < 0.01
		add_check.call("surface_type_and_masks", surf_mask_ok,
			"tiles=%s stone=s%d/m%d lake=s%d/m%d/%s sea=%s river=%s tunnel=s%d wet=%s %s" % [
				str(layer_ok), stone_s, stone_m, lake_s, lake_m, str(lake_wi.get("kind", "")),
				str(sea_wi.get("kind", "")), str(river_wi.get("kind", "")), tun_s, str(wet_ok), wet_detail])
	else:
		var resolved: Array = st_cfg.get("resolved_samples", [])
		var all_ok: bool = layer_ok and resolved.size() > 0
		var parts: Array = []
		var stone_pt := Vector2.ZERO
		var has_stone := false
		for sp in resolved:
			var sx := float(sp["x"])
			var sz := float(sp["z"])
			var es := int(sp["surface"])
			var ew := bool(sp.get("water", false))
			var s_val: int = data.surface_type_world(sx, sz)
			var m_val: int = data.mask_at_world(sx, sz)
			var ok: bool = s_val == es and ((m_val & 2) != 0) == ew and ((m_val & 1) != 0) == (not ew)
			var wk := str(sp.get("water_kind", ""))
			if ok and ew and wk != "":
				var wi: Dictionary = manager.water_info_at(sx, sz)
				ok = bool(wi.get("water", false)) and str(wi.get("kind", "")) == wk
			if es == data.SURF_STONE_PAVED and not has_stone:
				stone_pt = Vector2(sx, sz)
				has_stone = true
			if not ok:
				all_ok = false
			parts.append("%s=s%d/m%d" % [str(sp.get("name", "?")), s_val, m_val])
		var wet_req: bool = bool(st_cfg.get("wet_required", true))
		var speed_ok := true
		if has_stone:
			speed_ok = absf(manager.speed_factor_at(stone_pt.x, stone_pt.y) - float(st_cfg.get("speed_stone", 1.05))) < 0.01
		var surf_mask_ok: bool = all_ok and (wet_ok or not wet_req) and speed_ok
		add_check.call("surface_type_and_masks", surf_mask_ok,
			"tiles=%s %s wet=%s %s speed_ok=%s" % [str(layer_ok), ", ".join(parts), str(wet_ok), wet_detail, str(speed_ok)])

	# 16. 水体渲染片段（湖泊 / 海洋）与道路扩展 surface 渲染
	var lake_nodes := 0
	var sea_nodes := 0
	var stone_road_chunks := 0
	var wood_road_chunks := 0
	var tunnel_chunks := 0
	var bridge_chunks2 := 0
	for id in manager.loaded_ids():
		var ch: Dictionary = manager._chunks[id]
		for wn in ch.get("water_nodes", []):
			if not is_instance_valid(wn):
				continue
			var wk: String = str(wn.get_meta("water_kind", ""))
			if wk == "lake":
				lake_nodes += 1
			elif wk == "sea":
				sea_nodes += 1
		var surf_keys: Array = ch.get("road_surfaces", [])
		if "stone" in surf_keys:
			stone_road_chunks += 1
		if "wood" in surf_keys:
			wood_road_chunks += 1
		if bool(ch.get("has_tunnel", false)) and "tunnel" in surf_keys:
			tunnel_chunks += 1
		if bool(ch.get("has_bridge", false)) and ("stone" in surf_keys or "wood" in surf_keys):
			bridge_chunks2 += 1
	if st_cfg.is_empty():
		var rb2: Dictionary = data.roads[0]["bridge"]
		var bridge_mid_s: float = (float(rb2["s0"]) + float(rb2["s1"])) * 0.5
		var rs2: Array = manager._road_samples[str(data.roads[0]["id"])]["samples"]
		var bridge_mid: Dictionary = RoadRiver._sample_nearest(rs2, bridge_mid_s)
		var bd2: Dictionary = manager.bridge_deck_at(bridge_mid["pos"].x, bridge_mid["pos"].y)
		var water_render_ok: bool = lake_nodes >= 2 and sea_nodes >= 1 and stone_road_chunks >= 2 \
			and tunnel_chunks >= 1 and bridge_chunks2 >= 1 and bool(bd2.get("on", false)) \
			and int(data.roads[0]["nodes"].size()) >= 8
		add_check.call("water_and_road_surfaces_render", water_render_ok,
			"lake_meshes=%d sea_meshes=%d stone_road_chunks=%d tunnel_chunks=%d stone_bridge_chunks=%d nodes=%d" % [
				lake_nodes, sea_nodes, stone_road_chunks, tunnel_chunks, bridge_chunks2, data.roads[0]["nodes"].size()])
	else:
		var total_nodes := 0
		for rr in data.roads:
			total_nodes += (rr.get("nodes", []) as Array).size()
		var bd_on := true
		var bchk = st_cfg.get("bridge_check", {})
		if typeof(bchk) == TYPE_DICTIONARY and bchk.has("road_id"):
			for rr in data.roads:
				if str(rr["id"]) == str(bchk["road_id"]) and rr.get("bridge", null) != null:
					var rb3: Dictionary = rr["bridge"]
					var rs3: Array = manager._road_samples[str(rr["id"])]["samples"]
					var bm: Dictionary = RoadRiver._sample_nearest(rs3, (float(rb3["s0"]) + float(rb3["s1"])) * 0.5)
					bd_on = bool(manager.bridge_deck_at(bm["pos"].x, bm["pos"].y).get("on", false))
					break
		var ex: Dictionary = st_cfg.get("render_expect", {})
		var water_render_ok: bool = lake_nodes >= int(ex.get("lake_meshes", 0)) \
			and sea_nodes >= int(ex.get("sea_meshes", 0)) \
			and stone_road_chunks >= int(ex.get("stone_road_chunks", 0)) \
			and bridge_chunks2 >= int(ex.get("bridge_chunks", 0)) \
			and tunnel_chunks >= int(ex.get("tunnel_chunks", 0)) \
			and total_nodes >= int(ex.get("nodes", 0)) and bd_on
		add_check.call("water_and_road_surfaces_render", water_render_ok,
			"lake_meshes=%d/%d sea_meshes=%d/%d stone_road_chunks=%d/%d wood_road_chunks=%d bridge_chunks=%d/%d tunnel_chunks=%d nodes=%d/%d bridge_deck=%s" % [
				lake_nodes, int(ex.get("lake_meshes", 0)), sea_nodes, int(ex.get("sea_meshes", 0)),
				stone_road_chunks, int(ex.get("stone_road_chunks", 0)), wood_road_chunks,
				bridge_chunks2, int(ex.get("bridge_chunks", 0)), tunnel_chunks,
				total_nodes, int(ex.get("nodes", 0)), str(bd_on)])

	# 17. 地标交互与状态持久化
	var crate_id := str(st_cfg.get("crate_id", ""))
	if crate_id == "" or not data.landmark_by_id.has(crate_id):
		for l in data.landmarks:
			if bool(l.get("interactive", false)):
				crate_id = str(l["id"])
				break
	var crate_spec: Dictionary = data.landmark_by_id.get(crate_id, {})
	var crate_pos: Array = crate_spec.get("position", [0, 0, 0])
	var near_l: Dictionary = manager.nearest_interactive(float(crate_pos[0]), float(crate_pos[2]), 2.5)
	var before_state: Dictionary = manager.get_landmark_state(crate_id)
	var interact_res: Dictionary = manager.interact(crate_id)
	var state_after: Dictionary = manager.get_landmark_state(crate_id)
	var state_changed := false
	for k in state_after.keys():
		if state_after[k] != before_state.get(k, null):
			state_changed = true
	var lamp_id := ""
	for l in data.landmarks:
		if str(l["type"]) == "lamp":
			lamp_id = str(l["id"])
			break
	var lamp_toggled := true
	if lamp_id != "":
		lamp_toggled = false
		var before_lit: bool = bool(manager.get_landmark_state(lamp_id).get("lit", true))
		manager.interact(lamp_id)
		lamp_toggled = bool(manager.get_landmark_state(lamp_id).get("lit", true)) != before_lit
		manager.interact(lamp_id)
	var lm_loaded_before: int = manager.loaded_landmark_count()
	var state_persist_ok := false
	if not interact_res.is_empty() and state_changed and str(near_l.get("id", "")) == crate_id:
		manager.clear_all()
		await get_tree().process_frame
		manager.load_all_sync()
		await get_tree().physics_frame
		await get_tree().physics_frame
		var st_reload: Dictionary = manager.get_landmark_state(crate_id)
		state_persist_ok = st_reload == state_after and manager._landmark_nodes.has(crate_id)
		manager.interact(crate_id)
	add_check.call("landmarks_interaction_and_state", lm_loaded_before == data.landmarks.size() and state_persist_ok and lamp_toggled,
		"loaded=%d/%d nearest=%s changed=%s persisted_after_reload=%s lamp_toggle=%s" % [
			lm_loaded_before, data.landmarks.size(), str(near_l.get("id", "")), str(state_changed),
			str(state_persist_ok), str(lamp_toggled)])

	# 18. 树木 / 岩石简化碰撞与导航排除
	space = get_world_3d().direct_space_state
	var tree_ok := false
	var tree_nav_blocked := false
	var tree_detail := "none"
	var rock_ok := false
	var rock_detail := "none"
	for id in manager.loaded_ids():
		var ch: Dictionary = manager._chunks[id]
		if ch["fallback"]:
			continue
		for r in ch["tile"].get("veg", []):
			var info: Dictionary = data.veg_by_id.get(int(r["asset_id"]), {})
			var kind := str(info.get("kind", ""))
			var p: Vector3 = r["pos"]
			if kind == "tree" and not tree_ok:
				var h0: float = data.sample_height_world(p.x, p.z)
				var q := PhysicsRayQueryParameters3D.create(Vector3(p.x, h0 + 8.0, p.z), Vector3(p.x, h0 - 2.0, p.z))
				var hit: Dictionary = space.intersect_ray(q)
				if not hit.is_empty():
					var hy: float = float(hit["position"].y)
					tree_ok = hy > h0 + 0.4
					tree_detail = "hit_y-h=%.2f" % (hy - h0)
				tree_nav_blocked = not manager.nav_walkable_at(p.x, p.z) and not _can_walk(p.x, p.z)
			elif kind == "rock" and not rock_ok:
				var h1: float = data.sample_height_world(p.x, p.z)
				var q2 := PhysicsRayQueryParameters3D.create(Vector3(p.x, h1 + 5.0, p.z), Vector3(p.x, h1 - 1.0, p.z))
				var hit2: Dictionary = space.intersect_ray(q2)
				if not hit2.is_empty():
					var hy2: float = float(hit2["position"].y)
					rock_ok = hy2 > h1 + 0.05
					rock_detail = "hit_y-h=%.2f" % (hy2 - h1)
			if tree_ok and rock_ok:
				break
		if tree_ok and rock_ok:
			break
	if not rock_ok and rock_detail == "none":
		rock_ok = true
		rock_detail = "no rock"
	add_check.call("vegetation_simplified_collision", tree_ok and tree_nav_blocked and rock_ok and int(manager.stats["veg_collision_shapes"]) > 0,
		"tree=%s(%s) nav_block=%s rock=%s(%s) shapes=%d" % [str(tree_ok), tree_detail, str(tree_nav_blocked),
			str(rock_ok), rock_detail, int(manager.stats["veg_collision_shapes"])])

	# 19. SSE LOD 选择与阈值响应
	var lod_err_ok := true
	var near_lod_ok := true
	var mid_cx := -1
	var mid_cz := -1
	var mid_d := 0.0
	for id in manager.loaded_ids():
		var ch: Dictionary = manager._chunks[id]
		if ch["fallback"]:
			continue
		var errs: Array = ch.get("lod_errors", [])
		if errs.size() != 3 or float(errs[0]) != 0.0 or float(errs[1]) < 0.0 or float(errs[2]) < 0.0:
			lod_err_ok = false
		var d: float = manager._chunk_cam_distance(int(ch["cx"]), int(ch["cz"]))
		if d <= manager.near_full_dist and int(ch["lod"]) != 0:
			near_lod_ok = false
		if mid_cx < 0 and d > manager.near_full_dist + 10.0 and d < manager.far_coarse_dist - 10.0:
			mid_cx = int(ch["cx"])
			mid_cz = int(ch["cz"])
			mid_d = d
	var sse_respond := false
	var sse_detail := ""
	if mid_cx >= 0:
		var synth: Array = [0.0, 0.15, 0.6]
		var old_px: float = manager.lod_sse_px
		manager.lod_sse_px = 80.0
		var t_coarse: int = manager._choose_lod_sse(mid_cx, mid_cz, synth)
		manager.lod_sse_px = 0.0001
		var t_fine: int = manager._choose_lod_sse(mid_cx, mid_cz, synth)
		manager.lod_sse_px = old_px
		sse_respond = t_coarse > t_fine
		sse_detail = "d=%.1f coarse_thresh=%d fine_thresh=%d" % [mid_d, t_coarse, t_fine]
	add_check.call("lod_sse_selection", lod_err_ok and near_lod_ok and sse_respond,
		"errors_ok=%s near_lod0=%s %s" % [str(lod_err_ok), str(near_lod_ok), sse_detail])

	# 20. 多观察点可见性接口
	var old_max: int = manager.max_loaded
	var old_ur: float = manager.unload_radius
	var old_lr: float = manager.load_radius
	manager.max_loaded = 64
	manager.unload_radius = 1000.0
	manager.load_radius = 1000.0
	manager.set_process(false)
	manager.clear_all()
	var obs_pts: Array = []
	if st_cfg.has("observer_points"):
		for op in st_cfg["observer_points"]:
			obs_pts.append(Vector2(float(op[0]), float(op[1])))
	else:
		obs_pts = [Vector2(-104.0, -56.0), Vector2(95.0, -95.0)]
	var obs_a: Vector2 = obs_pts[0]
	var obs_b: Vector2 = obs_pts[1]
	manager.set_observers([
		{"position": Vector3(obs_a.x, data.sample_height_world(obs_a.x, obs_a.y) + 0.3, obs_a.y), "radius": 70.0, "name": "obs_a"},
		{"position": Vector3(obs_b.x, data.sample_height_world(obs_b.x, obs_b.y) + 0.3, obs_b.y), "radius": 70.0, "name": "obs_b"},
	])
	var vchunk: Vector2i = data.world_to_chunk(obs_a.x, obs_a.y)
	var fchunk: Vector2i = data.world_to_chunk(obs_b.x, obs_b.y)
	var vcid := "c_%d_%d" % [vchunk.x, vchunk.y]
	var fcid := "c_%d_%d" % [fchunk.x, fchunk.y]
	manager._update_desired()
	var obs_wait := 0
	while obs_wait < 200:
		manager._poll_tasks()
		if manager._chunks.has(vcid) and manager._chunks.has(fcid):
			break
		await get_tree().process_frame
		obs_wait += 1
	var had_village: bool = manager._chunks.has(vcid)
	var had_forest: bool = manager._chunks.has(fcid)
	var obs_loaded: int = manager.loaded_count()
	var obs_ok: bool = manager.observer_count() == 2 and had_village and had_forest
	manager.set_observers([])
	manager.clear_all()
	manager.set_process(true)
	manager.max_loaded = old_max
	manager.unload_radius = old_ur
	manager.load_radius = old_lr
	manager.load_all_sync()
	await get_tree().physics_frame
	await get_tree().physics_frame
	add_check.call("multi_observer_visibility", obs_ok,
		"observers=2 loaded=%d village_chunk=%s forest_chunk=%s wait=%d" % [
			obs_loaded, str(had_village), str(had_forest), obs_wait])

	# 21. 重要对象可见性锁定 / 可配置遮挡策略
	var imp_id := ""
	var norm_id := ""
	for l in data.landmarks:
		if bool(l.get("important", false)) and str(l["type"]) == "signpost" and imp_id == "":
			imp_id = str(l["id"])
		if str(l["type"]) == "crate" and norm_id == "":
			norm_id = str(l["id"])
	if norm_id == "":
		for l in data.landmarks:
			if not bool(l.get("important", false)) and bool(l.get("solid", false)) and not bool(l.get("interactive", false)) and norm_id == "":
				norm_id = str(l["id"])
	var imp_spec: Dictionary = data.landmark_by_id.get(imp_id, {})
	var norm_spec: Dictionary = data.landmark_by_id.get(norm_id, {})
	var imp_ok := false
	var norm_ok := false
	var lock_ok := false
	var imp_policy_ok := false
	if not imp_spec.is_empty():
		var a: Array = imp_spec["aabb"]
		var cx0: float = (float(a[0]) + float(a[3])) * 0.5
		var cy0: float = (float(a[1]) + float(a[4])) * 0.5
		var cz0: float = (float(a[2]) + float(a[5])) * 0.5
		var sz: float = maxf(float(a[3]) - float(a[0]), float(a[5]) - float(a[2])) + 4.0
		var ray_a := Vector3(cx0, cy0 + 5.0, cz0 + sz)
		var ray_b := Vector3(cx0, cy0, cz0)
		manager.update_landmark_occlusion(ray_a, ray_b, 0.5)
		imp_ok = manager.get_landmark_fade_target(imp_id) == 0.0
		manager.set_occlusion_policy({"important": "fade"})
		manager.update_landmark_occlusion(ray_a, ray_b, 0.5)
		imp_policy_ok = manager.get_landmark_fade_target(imp_id) > 0.0
		manager.set_occlusion_policy({"important": "lock"})
		manager.update_landmark_occlusion(ray_a, ray_b, 0.5)
	if not norm_spec.is_empty():
		var a2: Array = norm_spec["aabb"]
		var cx1: float = (float(a2[0]) + float(a2[3])) * 0.5
		var cy1: float = (float(a2[1]) + float(a2[4])) * 0.5
		var cz1: float = (float(a2[2]) + float(a2[5])) * 0.5
		var sz1: float = maxf(float(a2[3]) - float(a2[0]), float(a2[5]) - float(a2[2])) + 4.0
		var ra := Vector3(cx1, cy1 + 5.0, cz1 + sz1)
		var rb := Vector3(cx1, cy1, cz1)
		manager.update_landmark_occlusion(ra, rb, 0.5)
		norm_ok = manager.get_landmark_fade_target(norm_id) > 0.0
		manager.set_visibility_lock(norm_id, true)
		manager.update_landmark_occlusion(ra, rb, 0.5)
		lock_ok = manager.is_visibility_locked(norm_id) and manager.get_landmark_fade_target(norm_id) == 0.0
		manager.set_visibility_lock(norm_id, false)
		manager.update_landmark_occlusion(ra, rb, 0.5)
	var tree_policy_ok := false
	var tree_occ: Dictionary = {}
	for id in manager.loaded_ids():
		var ch: Dictionary = manager._chunks[id]
		if ch["tree_occluders"].size() > 0:
			tree_occ = ch["tree_occluders"][0]
			break
	if not tree_occ.is_empty():
		var c: Vector3 = tree_occ["center"]
		manager.set_occlusion_policy({"trees": "none"})
		manager.update_tree_occlusion(c + Vector3(0, 8, 0), c - Vector3(0, 8, 0), 0.5)
		var target_none: float = float(tree_occ["target"])
		manager.set_occlusion_policy({"trees": "fade"})
		manager.update_tree_occlusion(c + Vector3(0, 8, 0), c - Vector3(0, 8, 0), 0.5)
		var target_fade: float = float(tree_occ["target"])
		tree_policy_ok = target_none > 0.99 and target_fade < 0.5
	add_check.call("occlusion_policy_and_visibility_lock",
		imp_ok and norm_ok and lock_ok and imp_policy_ok and tree_policy_ok,
		"important_never_fade=%s normal_fades=%s lock=%s important_policy_switch=%s tree_policy=%s" % [
			str(imp_ok), str(norm_ok), str(lock_ok), str(imp_policy_ok), str(tree_policy_ok)])
	manager.update_landmark_occlusion(Vector3(0, 100, 0), Vector3(0, 100, 1), 0.5)
	manager.update_tree_occlusion(Vector3(0, 100, 0), Vector3(0, 100, 1), 0.5)

	# 22. 版本与迁移状态检测
	var v_cur: Dictionary = data.check_manifest_version(data.manifest)
	var v_old: Dictionary = data.check_manifest_version({"format": "PPWorld", "format_version": 1})
	var v_legacy: Dictionary = data.check_manifest_version({"format": "KMAP", "format_version": 2})
	var ver_ok: bool = int(data.manifest.get("format_version", 0)) == 2 and not data.needs_migration() \
		and str(v_cur.get("status", "")) == "up_to_date" \
		and bool(v_old.get("needs_migration", false)) and str(v_old.get("status", "")) == "needs_migration" \
		and bool(v_legacy.get("needs_migration", false))
	add_check.call("version_and_migration_status", ver_ok,
		"current=v%d(%s) v1_needs_migration=%s legacy=%s" % [
			int(v_cur.get("version", 0)), str(v_cur.get("status", "")),
			str(v_old.get("needs_migration", false)), str(v_legacy.get("status", ""))])

	manager.clear_all()
	await get_tree().process_frame
	manager.set_process(true)
	manager.max_loaded = 24
	manager.unload_radius = 245.0
	manager.load_radius = 190.0

	var all_ok: bool = bool(ok_box[0])
	var report := {
		"format_version": 1,
		"all_passed": all_ok,
		"checks": checks,
		"stats": manager.get_stats(),
	}
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(report, "  "))
		f.close()
	else:
		push_error("PPWorld: cannot write selftest report " + path)
	print("[PPWorld] selftest saved: ", path, " all_passed=", all_ok)
	get_tree().quit(0 if all_ok else 1)


# ---------------------------------------------------------------------------
# P10 压力与稳定性测试：快速传送、连续加载/卸载、队列清空、缓存上限
# ---------------------------------------------------------------------------
## 导航路径查询：提高搜索多边形上限，避免多 Chunk 大范围寻路被默认上限截断
func _nav_path(map_rid: RID, from: Vector3, to: Vector3) -> PackedVector3Array:
	var params := NavigationPathQueryParameters3D.new()
	params.map = map_rid
	params.start_position = from
	params.target_position = to
	params.path_search_max_polygons = 200000
	var result := NavigationPathQueryResult3D.new()
	NavigationServer3D.query_path(params, result)
	return result.path


func _nav_bridge_min_dist(nav_path: PackedVector3Array, road_id: String) -> float:
	if nav_path.is_empty() or manager == null:
		return 0.0
	var road: Dictionary = {}
	for r in data.roads:
		if road_id != "" and str(r["id"]) == road_id and r.get("bridge", null) != null:
			road = r
			break
	if road.is_empty():
		for r in data.roads:
			if r.get("bridge", null) != null:
				road = r
				break
	if road.is_empty():
		return 0.0
	var rb: Dictionary = road["bridge"]
	var rsmp: Array = manager._road_samples[str(road["id"])]["samples"]
	var mid_s: float = (float(rb["s0"]) + float(rb["s1"])) * 0.5
	var bp: Vector2 = rsmp[0]["pos"]
	var best_ds := 1e9
	for smp in rsmp:
		var ds: float = absf(float(smp["s"]) - mid_s)
		if ds < best_ds:
			best_ds = ds
			bp = smp["pos"]
	var min_d := 999.0
	for wp in nav_path:
		min_d = minf(min_d, Vector2(wp.x - bp.x, wp.z - bp.y).length())
	return min_d


func _try_ledge_jump(dir: Vector3) -> bool:
	if not _debug_collision or _ledge_rects.is_empty() or _player == null:
		return false
	# 传统 RPG 土坎：只能从北侧向南跳下，北向行走被阻挡
	if dir.z < 0.35:
		return false
	var probe: Vector3 = _player.position + dir * 0.55
	for r in _ledge_rects:
		var rect: Rect2 = r
		if not rect.grow(0.04).has_point(Vector2(probe.x, probe.z)):
			continue
		if _player.position.z > rect.position.y + 0.45:
			continue
		var lx: float = clampf(_player.position.x + dir.x * 1.2, rect.position.x + 0.3, rect.end.x - 0.3)
		var lz: float = rect.end.y + 0.6
		if not _can_walk(lx, rect.end.y + 0.15) or not _can_walk(lx, lz):
			continue
		_ledge_jump_active = true
		_ledge_jump_t = 0.0
		_ledge_jump_from = _player.position
		_ledge_jump_to = _ground_pos(lx, lz)
		_player.rotation.y = atan2(dir.x, dir.z)
		return true
	return false


func _teleport_player(x: float, z: float) -> void:
	_ledge_jump_active = false
	_player.position = _ground_pos(x, z)
	_cam_focus = _player.position + Vector3(0, _cam_focus_height, 0)
	_debug_actual_speed = 0.0
	_update_camera(1.0)
	manager._update_desired()


func _avg_arr(a: Array) -> float:
	if a.is_empty():
		return 0.0
	var s := 0.0
	for v in a:
		s += float(v)
	return s / float(a.size())


func _run_stress(path: String) -> void:
	await get_tree().create_timer(2.0).timeout
	var stats0: Dictionary = manager.stats.duplicate()
	var route := [Vector2(-104, -56), Vector2(95, -95), Vector2(66, 92), Vector2(112, 104), Vector2(-60, 40)]
	var steps: Array = []
	var max_loaded := 0
	var fps_samples: Array = []
	var draw_max := 0
	var prim_max := 0
	var start_ms := Time.get_ticks_msec()
	for cycle in range(2):
		for rp in route:
			_teleport_player(rp.x, rp.y)
			await get_tree().create_timer(0.9).timeout
			var ms: Dictionary = manager.get_stats()
			max_loaded = maxi(max_loaded, int(ms["chunks_loaded"]))
			var fps: float = Engine.get_frames_per_second()
			fps_samples.append(fps)
			draw_max = maxi(draw_max, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
			prim_max = maxi(prim_max, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
			steps.append({
				"cycle": cycle, "pos": [rp.x, rp.y],
				"loaded": int(ms["chunks_loaded"]), "queued": int(ms["chunks_queued"]),
				"lod": ms["lod_counts"], "fps": fps,
			})
	# 快速往返传送：验证加载取消/超时/队列不会失控
	var rapid_ok := true
	var rapid_peak_loaded := 0
	var rapid_peak_queued := 0
	for k in range(12):
		var a: Vector2 = route[k % route.size()]
		_teleport_player(a.x, a.y)
		for _f in range(3):
			await get_tree().process_frame
		rapid_peak_loaded = maxi(rapid_peak_loaded, manager.loaded_count())
		rapid_peak_queued = maxi(rapid_peak_queued, manager.queued_count())
		if manager.loaded_count() > manager.max_loaded + 3 or manager.queued_count() > manager.max_concurrent + 2:
			rapid_ok = false
	_teleport_player(-104.0, -56.0)
	await get_tree().create_timer(2.5).timeout
	var ms_end: Dictionary = manager.get_stats()
	var stats1: Dictionary = manager.stats
	var d_loaded_total: int = int(stats1["chunks_loaded_total"]) - int(stats0["chunks_loaded_total"])
	var d_unloaded: int = int(stats1["chunks_unloaded"]) - int(stats0["chunks_unloaded"])
	var d_lod: int = int(stats1["lod_switches"]) - int(stats0["lod_switches"])
	var d_fallback: int = int(stats1["fallback_activations"]) - int(stats0["fallback_activations"])
	var checks := {
		"rapid_teleport_bounded": rapid_ok,
		"queue_drained": int(ms_end["chunks_queued"]) == 0,
		"loaded_bounded": int(ms_end["chunks_loaded"]) <= int(manager.max_loaded),
		"no_fallback_needed": d_fallback == 0,
		"unload_exercised": d_unloaded > 0,
		"chunks_reloaded": d_loaded_total > 0,
		"lod_switching_exercised": d_lod > 0,
	}
	var all_ok := true
	for k in checks.keys():
		if not bool(checks[k]):
			all_ok = false
	var report := {
		"format_version": 1,
		"scene": "pp_prototype",
		"engine": Engine.get_version_info().get("string", ""),
		"route_steps": steps,
		"rapid_teleports": 12,
		"rapid_peak_loaded": rapid_peak_loaded,
		"rapid_peak_queued": rapid_peak_queued,
		"duration_s": snappedf(float(Time.get_ticks_msec() - start_ms) / 1000.0, 0.01),
		"max_loaded_observed": max_loaded,
		"loaded_at_end": int(ms_end["chunks_loaded"]),
		"queued_at_end": int(ms_end["chunks_queued"]),
		"chunks_loaded_total": d_loaded_total,
		"chunks_unloaded": d_unloaded,
		"lod_switches": d_lod,
		"fallback_activations": d_fallback,
		"max_build_ms": snappedf(float(stats1["max_build_ms"]), 0.01),
		"fps_avg": snappedf(_avg_arr(fps_samples), 0.1),
		"fps_min": fps_samples.min() if fps_samples.size() > 0 else 0.0,
		"draw_calls_max": draw_max,
		"primitives_max": prim_max,
		"ram_static_mb": snappedf(float(OS.get_static_memory_usage()) / 1048576.0, 0.1),
		"vram_mb": snappedf(float(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED)) / 1048576.0, 0.1),
		"checks": checks,
		"all_passed": all_ok,
	}
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(report, "  "))
		f.close()
	print("[PPWorld] stress saved: ", path, " all_passed=", all_ok)
	get_tree().quit(0 if all_ok else 1)


# ---------------------------------------------------------------------------
# P10 质量与可靠性测试：解析容错 / 版本 / 损坏回退 / LOD 边界 / 缓存上限 / 取消 / 稳定性
# ---------------------------------------------------------------------------
func _count_small_veg_instances() -> int:
	var total := 0
	if manager == null:
		return 0
	for id in manager.loaded_ids():
		var ch: Dictionary = manager._chunks[id]
		if ch["fallback"]:
			continue
		for n in ch.get("veg_nodes", []):
			if not is_instance_valid(n):
				continue
			var mmi := n as MultiMeshInstance3D
			if mmi == null or mmi.multimesh == null:
				continue
			var nm := str(mmi.name)
			if nm.begins_with("Veg_"):
				var parts := nm.split("_")
				var aid: int = int(parts[1]) if parts.size() > 1 else -1
				var info: Dictionary = data.veg_by_id.get(aid, {})
				if str(info.get("kind", "")) == "small":
					total += mmi.multimesh.instance_count
	return total


func _run_qualitytest(path: String) -> void:
	var checks: Array = []
	var ok_box := [true]
	var add_check := func(name: String, ok: bool, detail: String) -> void:
		checks.append({"name": name, "ok": ok, "detail": detail})
		if not ok:
			ok_box[0] = false
		print("[%s] %s: %s" % ["PASS" if ok else "FAIL", name, detail])

	# 1. 二进制解析容错与版本检测
	var hb := FileAccess.get_file_as_bytes(data.root + "terrain/height/c_0_0.hgt")
	var bad_trunc := hb.slice(0, 100)
	var bad_ver := hb.duplicate()
	bad_ver.encode_u16(4, 3)
	var bad_magic := hb.duplicate()
	bad_magic.encode_u8(0, 0)
	var bad_cx := hb.duplicate()
	bad_cx.encode_u16(8, 99)
	var parse_ok: bool = not data.parse_height_bytes(hb, 0, 0).is_empty() \
		and data.parse_height_bytes(bad_trunc, 0, 0).is_empty() \
		and data.parse_height_bytes(bad_ver, 0, 0).is_empty() \
		and data.parse_height_bytes(bad_magic, 0, 0).is_empty() \
		and data.parse_height_bytes(bad_cx, 0, 0).is_empty()
	var wb := FileAccess.get_file_as_bytes(data.root + "terrain/material_weights/c_0_0.wgt")
	var bad_w := wb.duplicate()
	bad_w.encode_u8(0, 0)
	var nb := FileAccess.get_file_as_bytes(data.root + "build/navigation/c_0_0.nav")
	var parse_ok2: bool = not data.parse_weight_bytes(wb, 0, 0).is_empty() \
		and data.parse_weight_bytes(bad_w, 0, 0).is_empty() \
		and not data.parse_nav_bytes(nb, 0, 0).is_empty() \
		and data.parse_nav_bytes(nb.slice(0, 20), 0, 0).is_empty()
	var sb := FileAccess.get_file_as_bytes(data.root + "terrain/surface_type/c_0_0.srf")
	var bad_s_ver := sb.duplicate()
	bad_s_ver.encode_u16(4, 3)
	var bad_s_magic := sb.duplicate()
	bad_s_magic.encode_u8(0, 0)
	var mb := FileAccess.get_file_as_bytes(data.root + "geography/surface_masks/c_0_0.msk")
	var bad_m_ver := mb.duplicate()
	bad_m_ver.encode_u16(4, 3)
	var parse_ok3: bool = not data.parse_surface_bytes(sb, 0, 0).is_empty() \
		and data.parse_surface_bytes(bad_s_ver, 0, 0).is_empty() \
		and data.parse_surface_bytes(bad_s_magic, 0, 0).is_empty() \
		and data.parse_surface_bytes(sb.slice(0, 20), 0, 0).is_empty() \
		and not data.parse_mask_bytes(mb, 0, 0).is_empty() \
		and data.parse_mask_bytes(bad_m_ver, 0, 0).is_empty() \
		and data.parse_mask_bytes(mb.slice(0, 20), 0, 0).is_empty()
	add_check.call("parser_rejects_corrupt_and_version", parse_ok and parse_ok2 and parse_ok3,
		"truncated / version=3 / bad magic / bad coords rejected for height/weight/nav/surface/mask; valid tiles accepted")
	add_check.call("format_version_check", int(data.manifest.get("format_version", 0)) == 2 and int(data.index.get("format_version", 0)) == 2,
		"manifest/index format_version=2")

	# 2. 损坏瓦片回退
	manager.clear_all()
	var fb0: int = int(manager.stats["fallback_activations"])
	data.set_simulate_corrupt(0, 0)
	manager.load_all_sync()
	var cor_ch: Dictionary = manager._chunks.get("c_0_0", {})
	var cor_ok: bool = not cor_ch.is_empty() and bool(cor_ch.get("fallback", false)) \
		and int(manager.stats["fallback_activations"]) == fb0 + 1
	add_check.call("corrupt_tile_fallback", cor_ok, "corrupt c_0_0 fallback=%s" % str(cor_ch.get("fallback", false)))
	data.clear_simulate_corrupt(0, 0)
	manager.clear_all()

	# 3. LOD 边界：共享边界采样一致；LOD1 线性插值偏差小于裙边深度；网格含裙边顶点
	var ta: Dictionary = data.read_chunk_cpu(0, 0)
	var tb: Dictionary = data.read_chunk_cpu(1, 0)
	data.put_tile(0, 0, ta)
	data.put_tile(1, 0, tb)
	var g: int = data.grid
	var max_edge_diff := 0.0
	var max_dev := 0.0
	for lz in range(g):
		var ha: float = float(ta["heights"][lz * g + g - 1])
		var hb2: float = float(tb["heights"][lz * g])
		max_edge_diff = maxf(max_edge_diff, absf(ha - hb2))
	for lz in range(0, g - 2, 2):
		var h0: float = float(tb["heights"][lz * g])
		var h2: float = float(tb["heights"][(lz + 2) * g])
		var h1: float = float(tb["heights"][(lz + 1) * g])
		max_dev = maxf(max_dev, absf((h0 + h2) * 0.5 - h1))
	var lod0_mesh: ArrayMesh = TerrainChunk.build_mesh(data, 0, 0, ta, 1)
	var lod1_mesh: ArrayMesh = TerrainChunk.build_mesh(data, 1, 0, tb, 2)
	var v0: int = lod0_mesh.surface_get_array_len(0)
	var n1: int = int((g - 1) / 2) + 1
	var v1: int = lod1_mesh.surface_get_array_len(0)
	var skirt_ok: bool = v0 > g * g and v1 > n1 * n1
	add_check.call("lod_boundary_no_crack", max_edge_diff < 1e-4 and max_dev < float(TerrainChunk.SKIRT_DEPTH) and skirt_ok,
		"edge_diff=%.5f m, LOD1 interp dev=%.4f m < skirt %.1f m, skirt_ok=%s" % [
			max_edge_diff, max_dev, float(TerrainChunk.SKIRT_DEPTH), str(skirt_ok)])

	# 4. 缓存上限（LRU 不无限增长）
	manager.clear_all()
	var old_tl: int = data._tile_limit
	var old_hl: int = data._height_limit
	data._tile_limit = 6
	data._height_limit = 6
	manager.load_all_sync()
	var cs1: Dictionary = data.cache_sizes()
	for cx in range(data.nch_x):
		for cz in range(data.nch_z):
			data.height_at_global(cx * data.cells, cz * data.cells)
	var cs2: Dictionary = data.cache_sizes()
	var cache_ok: bool = int(cs1["tiles"]) <= 6 and int(cs2["height_tiles"]) <= 6
	add_check.call("cache_budget_lru", cache_ok,
		"tiles=%d (<=6), height_tiles=%d (<=6)" % [int(cs1["tiles"]), int(cs2["height_tiles"])])
	data._tile_limit = old_tl
	data._height_limit = old_hl
	manager.clear_all()

	# 5. 加载取消：任务在途时清空，不产生迟到激活
	manager.set_process(false)
	_teleport_player(95.0, -95.0)
	manager._update_desired()
	var queued_before: int = manager.queued_count()
	manager.clear_all()
	await get_tree().create_timer(0.4).timeout
	var cancel_ok: bool = manager.loaded_count() == 0 and manager.queued_count() == 0
	add_check.call("load_cancel", cancel_ok,
		"queued=%d -> after cancel loaded=%d queued=%d" % [queued_before, manager.loaded_count(), manager.queued_count()])
	manager.set_process(true)

	# 6. 快速往返 + 内存/缓存稳定性
	manager.clear_all()
	await get_tree().create_timer(0.5).timeout
	var mem0: int = OS.get_static_memory_usage()
	var route := [Vector2(-104, -56), Vector2(95, -95), Vector2(66, 92), Vector2(-60, 40)]
	var bounded := true
	var peak_loaded := 0
	for k in range(12):
		var rp: Vector2 = route[k % route.size()]
		_teleport_player(rp.x, rp.y)
		await get_tree().create_timer(0.45).timeout
		peak_loaded = maxi(peak_loaded, manager.loaded_count())
		if manager.loaded_count() > int(manager.max_loaded) + 1:
			bounded = false
	_teleport_player(-104.0, -56.0)
	await get_tree().create_timer(1.5).timeout
	var mem1: int = OS.get_static_memory_usage()
	var growth_mb := float(mem1 - mem0) / 1048576.0
	var ms: Dictionary = manager.get_stats()
	# 内存上限按已加载 Chunk 数线性约束（每 Chunk 约 4~5 MB 的网格/导航/碰撞数据）
	var mem_limit_mb: float = 6.0 * float(maxi(1, int(ms["chunks_loaded"])))
	var stable_ok: bool = bounded and int(ms["chunks_queued"]) == 0 \
		and int(ms["chunks_loaded"]) <= int(manager.max_loaded) and growth_mb < mem_limit_mb
	add_check.call("rapid_roundtrip_memory_stable", stable_ok,
		"peak_loaded=%d, loaded=%d, queued=%d, static_mem_delta=%.1f MB (limit %.1f MB)" % [
			peak_loaded, int(ms["chunks_loaded"]), int(ms["chunks_queued"]), growth_mb, mem_limit_mb])

	# 7. 资源释放
	manager.clear_all()
	var cache_after: Dictionary = data.cache_sizes()
	add_check.call("resource_release", manager.loaded_count() == 0 and int(cache_after["tiles"]) <= int(data._tile_limit),
		"loaded=0, tile_cache=%d/%d" % [int(cache_after["tiles"]), int(data._tile_limit)])

	# 8. 画质档位（只影响运行时参数与密度，不修改源数据）
	manager.set_process(false)
	manager.clear_all()
	_apply_quality_preset("low")
	var low_shadows: bool = _sun.shadow_enabled
	var low_ssao: bool = _env.ssao_enabled
	var low_density: float = manager.veg_small_density
	var low_sse: float = manager.lod_sse_px
	manager.load_all_sync()
	var low_small: int = _count_small_veg_instances()
	_apply_quality_preset("high")
	await get_tree().process_frame
	await get_tree().process_frame
	var high_shadows: bool = _sun.shadow_enabled
	var high_ssao: bool = _env.ssao_enabled
	var high_density: float = manager.veg_small_density
	var high_sse: float = manager.lod_sse_px
	var high_small: int = _count_small_veg_instances()
	var quality_ok: bool = (not low_shadows) and (not low_ssao) and high_shadows and high_ssao \
		and low_density < high_density and low_sse > high_sse \
		and low_small < high_small and high_small > 0 \
		and int(data.manifest.get("format_version", 0)) == 2
	add_check.call("quality_presets", quality_ok,
		"low: shadows=%s ssao=%s density=%.2f sse=%.1f small=%d | high: shadows=%s ssao=%s density=%.2f sse=%.1f small=%d" % [
			str(low_shadows), str(low_ssao), low_density, low_sse, low_small,
			str(high_shadows), str(high_ssao), high_density, high_sse, high_small])
	_apply_quality_preset("high")
	manager.clear_all()
	manager.set_process(true)

	var all_ok: bool = bool(ok_box[0])
	var report := {
		"format_version": 1,
		"scene": "pp_prototype",
		"all_passed": all_ok,
		"checks": checks,
		"stats": manager.get_stats(),
	}
	var f := FileAccess.open(path, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(report, "  "))
		f.close()
	print("[PPWorld] qualitytest saved: ", path, " all_passed=", all_ok)
	get_tree().quit(0 if all_ok else 1)
