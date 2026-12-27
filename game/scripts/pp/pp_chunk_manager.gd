extends Node3D
## PPWorld Chunk 流式加载 / SSE LOD / 矢量片段 / 水体 / Special Geometry / 地标 / 植被与碰撞
## - 文件读取与 CPU 解析在 WorkerThreadPool 工作线程完成
## - ArrayMesh、ImageTexture、SceneTree 节点与 MultiMesh 只在主线程创建
## - 可见性查询使用观察点（可多个）的视锥 + 距离；LOD 使用屏幕空间误差(SSE)
## - 渲染 / 碰撞 / 导航分离构建；遮挡策略与重要对象可见性锁定可配置

const TerrainChunk := preload("res://scripts/pp/pp_terrain_chunk.gd")
const RoadRiver := preload("res://scripts/pp/pp_road_river.gd")
const SpecialGeometry := preload("res://scripts/pp/pp_special_geometry.gd")
const Landmarks := preload("res://scripts/pp/pp_landmarks.gd")

const MASK_WATER := 2
const MASK_WETLAND := 4
const SURF_DIRT := 1
const SURF_STONE_PAVED := 4
const SURF_MUD := 7
const SURF_TUNNEL := 8
# 植被资产：变体集最多保留的变体数、单记录变体总面数上限、最小有效尺寸（m）、树木保留部件的面数上限
const MAX_VARIANTS_PER_ASSET := 4
const MAX_VARIANT_TRIS := 2500
const MIN_VARIANT_EXTENT := 0.2
const TREE_PART_MAX_TRIS := 2000

var data
var camera: Camera3D
var target: Node3D
var mats: Dictionary = {}
var terrain_material: ShaderMaterial
var fallback_material: StandardMaterial3D
var road_dirt_mat: Material
var road_stone_mat: Material
var road_wood_mat: Material
var tunnel_mat: Material
var river_mat: Material
var lake_mat: Material
var sea_mat: Material
var foliage_shader: Shader
var canopy_mesh: ArrayMesh
var _white_tex: ImageTexture

var load_radius := 190.0
var unload_radius := 245.0
var max_loaded := 24
var max_concurrent := 3
var lod_dist: Array = [78.0, 150.0]
var lod_hysteresis := 10.0
var near_full_dist := 36.0
var far_coarse_dist := 150.0
var lod_sse_px := 2.0
var veg_small_density := 1.0
var quality_preset := "high"

var observers: Array = []
var occlusion_policy := {
	"trees": "fade",
	"buildings": "fade",
	"landmarks": "fade",
	"important": "lock",
	"tree_target": 0.35,
	"building_target": 0.55,
	"landmark_target": 0.6,
}

var _chunks := {}
var _queue := {}
var _results := {}
var _mutex := Mutex.new()
var _meta_by_id := {}
var _road_samples := {}
var _river_samples := {}
var _bridge_segments: Array = []
var _river_grid := {}
const RIVER_GRID_CELL := 16.0
var _gl_parts_cache := {}
var _library_veg_cache := {}
var _gl_scene_cache := {}
var _asset_meta := {}
var _time_accum := 0.0
var _desired_interval := 0.15
var _sg_nodes := {}
var _landmark_nodes := {}
var _landmark_states := {}
var _visibility_locks := {}
var _landmark_fade := {}
var _landmark_fade_target := {}

var stats := {
	"chunks_loaded_total": 0,
	"chunks_unloaded": 0,
	"fallback_activations": 0,
	"lod_switches": 0,
	"last_build_ms": 0.0,
	"max_build_ms": 0.0,
	"bridge_chunks": 0,
	"tunnel_chunks": 0,
	"worker_tasks_started": 0,
	"collision_bodies": 0,
	"nav_regions": 0,
	"nav_polygons": 0,
	"special_geometry_nodes": 0,
	"landmark_nodes": 0,
	"water_fragments": 0,
	"veg_collision_shapes": 0,
}


func setup(p_data, p_camera: Camera3D, p_target: Node3D, p_mats: Dictionary) -> void:
	data = p_data
	camera = p_camera
	target = p_target
	mats = p_mats
	terrain_material = mats.get("terrain", null)
	fallback_material = mats.get("fallback", null)
	road_dirt_mat = mats.get("road_dirt", null)
	road_stone_mat = mats.get("road_stone", mats.get("road_dirt", null))
	road_wood_mat = mats.get("road_wood", null)
	tunnel_mat = mats.get("tunnel", mats.get("sg_stone", null))
	river_mat = mats.get("water", null)
	lake_mat = mats.get("lake", mats.get("water", null))
	sea_mat = mats.get("sea", mats.get("water", null))
	foliage_shader = mats.get("foliage_shader", null)
	canopy_mesh = mats.get("canopy_mesh", null)
	var img := Image.create(2, 2, false, Image.FORMAT_RGBA8)
	img.fill(Color(1, 1, 1, 1))
	_white_tex = ImageTexture.create_from_image(img)
	for meta in data.chunks:
		_meta_by_id[str(meta["id"])] = meta
	for road in data.roads:
		_road_samples[str(road["id"])] = RoadRiver.sample_polyline(road["points_local"], 0.5)
		var bridge = road.get("bridge", null)
		if bridge != null:
			var bsamples: Array = _road_samples[str(road["id"])]["samples"]
			var s0: float = float(bridge["s0"]) - 2.5
			var s1: float = float(bridge["s1"]) + 2.5
			var sub: Array = []
			for smp in bsamples:
				var s: float = float(smp["s"])
				if s >= s0 and s <= s1:
					sub.append(smp)
			_bridge_segments.append({"samples": sub, "half": float(road["width"]) * 0.5 + 0.45, "bridge": bridge})
	for river in data.rivers:
		_river_samples[str(river["id"])] = RoadRiver.sample_polyline(river["points_local"], 0.5)
		# 河流采样按 16m 网格分桶，避免每帧查询水域时遍历整条河流采样
		for smp in _river_samples[str(river["id"])]["samples"]:
			var rp: Vector2 = smp["pos"]
			var rkey := "%d,%d" % [int(floor(rp.x / RIVER_GRID_CELL)), int(floor(rp.y / RIVER_GRID_CELL))]
			if not _river_grid.has(rkey):
				_river_grid[rkey] = []
			_river_grid[rkey].append({
				"pos": rp,
				"half": RoadRiver.river_half_width(float(smp["t"]), river),
				"level": RoadRiver.river_level(float(smp["t"]), river),
			})
	for lm in data.landmarks:
		var lid := str(lm["id"])
		if not _landmark_states.has(lid):
			_landmark_states[lid] = (lm.get("initial_state", {}) as Dictionary).duplicate(true)
		Landmarks.prewarm(str(lm["type"]), mats)
	# 预加载植被 GLB 并预构建轻量部件/变体，避免首次进入 Chunk 时在主线程卡顿
	for a in data.veg_assets:
		var vpath := str(a.get("path", ""))
		if vpath != "" and not _gl_scene_cache.has(vpath):
			var ps: PackedScene = load(vpath)
			if ps != null:
				_gl_scene_cache[vpath] = ps
	for a in data.veg_assets:
		_get_asset_meta(int(a["id"]))
	_time_accum = _desired_interval


func _exit_tree() -> void:
	# 退出前等待在途工作线程任务，避免管理器释放后线程访问成员
	for id in _queue.keys():
		var tid: int = int(_queue[id])
		if WorkerThreadPool.is_task_completed(tid) or not WorkerThreadPool.is_task_completed(tid):
			WorkerThreadPool.wait_for_task_completion(tid)
	_queue.clear()


func _process(delta: float) -> void:
	if data == null or camera == null:
		return
	_poll_tasks()
	_time_accum += delta
	if _time_accum >= _desired_interval:
		_time_accum = 0.0
		_update_desired()
	_update_lods()
	_update_unload()


# ---------------------------------------------------------------------------
# 观察点（多观察点可见性接口）
# ---------------------------------------------------------------------------
func set_observers(list: Array) -> void:
	observers.clear()
	for o in list:
		if typeof(o) != TYPE_DICTIONARY:
			continue
		var e: Dictionary = (o as Dictionary).duplicate()
		if not e.has("position"):
			continue
		var p = e["position"]
		if typeof(p) == TYPE_VECTOR2:
			e["position"] = Vector3(p.x, data.sample_height_world(p.x, p.y) if data != null else 0.0, p.y)
		elif typeof(p) == TYPE_ARRAY:
			e["position"] = Vector3(float(p[0]), float(p[1]), float(p[2]))
		observers.append(e)


func observer_count() -> int:
	return observers.size()


func _active_observers() -> Array:
	if observers.size() > 0:
		return observers
	if target == null:
		return []
	return [{"position": target.global_position, "camera": camera, "radius": load_radius}]


func _primary_camera() -> Camera3D:
	if observers.size() > 0:
		var c = observers[0].get("camera", null)
		if c != null and is_instance_valid(c):
			return c as Camera3D
	return camera


# ---------------------------------------------------------------------------
# 异步任务
# ---------------------------------------------------------------------------
func _worker_read(id: String, cx: int, cz: int) -> void:
	var res: Dictionary = data.read_chunk_cpu(cx, cz)
	if bool(res.get("ok", false)):
		# 纯 CPU 计算在工作线程完成：3 级 LOD 地形顶点数组 + 导航网格，主线程只负责创建渲染/物理资源
		var edges: Dictionary = data.read_edge_heights(cx, cz)
		var lod_arrays := {}
		for li in range(data.lods.size()):
			lod_arrays[li] = TerrainChunk.build_mesh_arrays(res, data.cells, int(data.lods[li]), edges)
		res["lod_arrays"] = lod_arrays
		res["nav_mesh"] = _build_nav_mesh_for_tile(res, data.grid, data.cells, data.nav_mode == "cell")
	_mutex.lock()
	_results[id] = res
	_mutex.unlock()


func _poll_tasks() -> void:
	# 每帧最多激活 1 个 Chunk，避免多个 Chunk 同步构建叠加造成明显掉帧
	var activated := 0
	for id in _queue.keys():
		if activated >= 1:
			break
		var tid: int = int(_queue[id])
		if WorkerThreadPool.is_task_completed(tid):
			WorkerThreadPool.wait_for_task_completion(tid)
			_queue.erase(id)
			_mutex.lock()
			var res = _results.get(id, null)
			_results.erase(id)
			_mutex.unlock()
			if res != null and bool(res.get("ok", false)):
				_activate_chunk(id, res)
			else:
				_activate_fallback(id)
			activated += 1


func _update_desired() -> void:
	var obs_list: Array = _active_observers()
	if obs_list.is_empty():
		return
	var wanted: Array = []
	for meta in data.chunks:
		var id: String = str(meta["id"])
		if _chunks.has(id) or _queue.has(id):
			continue
		var origin: Array = meta["origin"]
		var cx: float = float(origin[0]) + float(data.chunk_size) * 0.5
		var cz: float = float(origin[1]) + float(data.chunk_size) * 0.5
		var center := Vector3(cx, (float(meta["height_min"]) + float(meta["height_max"])) * 0.5, cz)
		var best_prio := 1e18
		var any := false
		for obs in obs_list:
			var op: Vector3 = obs["position"]
			var dx: float = cx - op.x
			var dz: float = cz - op.z
			var dist: float = sqrt(dx * dx + dz * dz)
			var radius: float = float(obs.get("radius", load_radius))
			if dist > radius:
				continue
			# 视野内 Chunk 优先加载，但视野外（背面/侧后）只要在半径内也加载，避免转头时地形缺失
			var cam: Camera3D = obs.get("camera", null)
			var vis := true
			if cam != null and is_instance_valid(cam):
				vis = cam.is_position_in_frustum(center) or dist < 48.0
			var prio: float = dist * (0.5 if vis else 1.0)
			if prio < best_prio:
				best_prio = prio
			any = true
		if any:
			wanted.append([best_prio, meta])
	wanted.sort_custom(func(a, b): return float(a[0]) < float(b[0]))
	for w in wanted:
		if _queue.size() >= max_concurrent or _chunks.size() + _queue.size() >= max_loaded:
			break
		var meta: Dictionary = w[1]
		var id: String = str(meta["id"])
		var tid: int = WorkerThreadPool.add_task(_worker_read.bind(id, int(meta["cx"]), int(meta["cz"])))
		_queue[id] = tid
		stats["worker_tasks_started"] += 1


# ---------------------------------------------------------------------------
# LOD 误差与 SSE 选择
# ---------------------------------------------------------------------------
func _compute_lod_errors(tile: Dictionary) -> Array:
	var g: int = int(tile["grid"])
	var h: PackedFloat32Array = tile["heights"]
	var out: Array = [0.0, 0.0, 0.0]
	for li in range(1, 3):
		var stride: int = int(data.lods[li])
		var maxe := 0.0
		for lz in range(0, g, 2):
			for lx in range(0, g, 2):
				if lx % stride == 0 and lz % stride == 0:
					continue
				var x0: int = (lx / stride) * stride
				var z0: int = (lz / stride) * stride
				var x1: int = mini(x0 + stride, g - 1)
				var z1: int = mini(z0 + stride, g - 1)
				var tx: float = float(lx - x0) / float(stride)
				var tz: float = float(lz - z0) / float(stride)
				var h00: float = h[z0 * g + x0]
				var h10: float = h[z0 * g + x1]
				var h01: float = h[z1 * g + x0]
				var h11: float = h[z1 * g + x1]
				var interp: float = (h00 * (1.0 - tx) + h10 * tx) * (1.0 - tz) + (h01 * (1.0 - tx) + h11 * tx) * tz
				maxe = maxf(maxe, absf(interp - h[lz * g + lx]))
		out[li] = maxe
	return out


func _lod_factor(dist: float) -> float:
	var cam: Camera3D = _primary_camera()
	var fov: float = cam.fov if cam != null else 42.0
	var vh := 900.0
	if is_inside_tree():
		vh = get_viewport().get_visible_rect().size.y
	return (vh * 0.5) / (maxf(dist, 1.0) * tan(deg_to_rad(fov * 0.5)))


func _choose_lod_sse(cx: int, cz: int, errors: Array) -> int:
	var d: float = _chunk_cam_distance(cx, cz)
	if d <= near_full_dist:
		return 0
	if d >= far_coarse_dist:
		return 2
	var factor: float = _lod_factor(d)
	var thresh: float = lod_sse_px
	var target := 0
	for li in [1, 2]:
		if float(errors[li]) * factor <= thresh:
			target = li
	return target


func _choose_lod(cx: int, cz: int) -> int:
	var key := "%d,%d" % [cx, cz]
	var tile: Dictionary = data.get_tile(cx, cz)
	if tile.is_empty():
		return 0
	var errors: Array = _compute_lod_errors(tile)
	return _choose_lod_sse(cx, cz, errors)


func _set_chunk_lod(ch: Dictionary, lod_idx: int) -> void:
	if ch["fallback"]:
		return
	var meshes: Dictionary = ch["meshes"]
	if not meshes.has(lod_idx):
		var cx: int = int(ch["cx"])
		var cz: int = int(ch["cz"])
		meshes[lod_idx] = TerrainChunk.build_mesh(data, cx, cz, ch["tile"], int(data.lods[lod_idx]))
	ch["terrain_mi"].mesh = meshes[lod_idx]
	ch["lod"] = lod_idx
	stats["lod_switches"] += 1


func _update_lods() -> void:
	for id in _chunks.keys():
		var ch: Dictionary = _chunks[id]
		if ch["fallback"]:
			continue
		var cur: int = int(ch["lod"])
		var d: float = _chunk_cam_distance(int(ch["cx"]), int(ch["cz"]))
		var errors: Array = ch.get("lod_errors", [0.0, 0.0, 0.0])
		var target: int = _choose_lod_sse(int(ch["cx"]), int(ch["cz"]), errors)
		var nl: int = cur
		if target > cur:
			nl = target
		elif target < cur:
			var cur_err: float = float(errors[cur]) * _lod_factor(d)
			if d <= near_full_dist or cur_err > lod_sse_px * 1.35:
				nl = target
		if nl != cur:
			_set_chunk_lod(ch, nl)


# ---------------------------------------------------------------------------
# 激活 Chunk
# ---------------------------------------------------------------------------
func _activate_chunk(id: String, tile: Dictionary) -> void:
	var t0: int = Time.get_ticks_usec()
	var meta: Dictionary = _meta_by_id[id]
	var cx: int = int(meta["cx"])
	var cz: int = int(meta["cz"])
	var lod_arrays = tile.get("lod_arrays", null)
	var nav_mesh_pre = tile.get("nav_mesh", null)
	tile.erase("lod_arrays")
	tile.erase("nav_mesh")
	data.put_tile(cx, cz, tile)
	var origin: Array = meta["origin"]
	var root := Node3D.new()
	root.name = "Chunk_" + id
	root.position = Vector3(float(origin[0]), 0.0, float(origin[1]))
	add_child(root)

	var lod_errors: Array = _compute_lod_errors(tile)
	var lod_idx: int = _choose_lod_sse(cx, cz, lod_errors)
	# 预生成全部 LOD 网格（工作线程已完成顶点数组计算），运行时 LOD 切换直接换引用
	var lod_meshes := {}
	if lod_arrays != null:
		for li in range(data.lods.size()):
			lod_meshes[li] = TerrainChunk.arrays_to_mesh(lod_arrays[li])
	else:
		var edges: Dictionary = data.read_edge_heights(cx, cz)
		for li in range(data.lods.size()):
			lod_meshes[li] = TerrainChunk.arrays_to_mesh(TerrainChunk.build_mesh_arrays(tile, data.cells, int(data.lods[li]), edges))
	var mesh: ArrayMesh = lod_meshes[lod_idx]
	var mi := MeshInstance3D.new()
	mi.name = "Terrain"
	mi.mesh = mesh
	root.add_child(mi)
	var mat: ShaderMaterial = terrain_material.duplicate()
	var img := Image.create_from_data(data.grid, data.grid, false, Image.FORMAT_RGBA8, tile["weights"])
	var wtex := ImageTexture.create_from_image(img)
	mat.set_shader_parameter("weights_tex", wtex)
	mi.material_override = mat

	var chunk := {
		"id": id,
		"cx": cx,
		"cz": cz,
		"meta": meta,
		"tile": tile,
		"root": root,
		"terrain_mi": mi,
		"terrain_mat": mat,
		"weights_tex": wtex,
		"lod": lod_idx,
		"lod_errors": lod_errors,
		"meshes": lod_meshes,
		"road_mi": null,
		"road_nodes": [],
		"river_mi": null,
		"water_nodes": [],
		"road_surfaces": [],
		"has_bridge": false,
		"has_tunnel": false,
		"sg_ids": [],
		"landmark_ids": [],
		"veg_nodes": [],
		"veg_collision_body": null,
		"tree_occluders": [],
		"fallback": false,
		"build_usec": 0,
	}
	_chunks[id] = chunk
	_build_collision_for_chunk(chunk)
	_build_navigation_for_chunk(chunk, nav_mesh_pre)
	_build_vectors_for_chunk(chunk)
	_build_water_for_chunk(chunk)
	_build_special_geometry_for_chunk(chunk)
	_build_landmarks_for_chunk(chunk)
	_build_vegetation_for_chunk(chunk)
	chunk["build_usec"] = Time.get_ticks_usec() - t0
	stats["chunks_loaded_total"] += 1
	stats["last_build_ms"] = float(chunk["build_usec"]) / 1000.0
	stats["max_build_ms"] = maxf(float(stats["max_build_ms"]), float(stats["last_build_ms"]))


func _activate_fallback(id: String) -> void:
	var meta: Dictionary = _meta_by_id[id]
	var cx: int = int(meta["cx"])
	var cz: int = int(meta["cz"])
	var origin: Array = meta["origin"]
	var root := Node3D.new()
	root.name = "ChunkFallback_" + id
	root.position = Vector3(float(origin[0]), 0.0, float(origin[1]))
	add_child(root)
	var mesh: ArrayMesh = TerrainChunk.build_fallback_mesh(data, cx, cz)
	var mi := MeshInstance3D.new()
	mi.name = "TerrainFallback"
	mi.mesh = mesh
	mi.material_override = fallback_material
	root.add_child(mi)
	_chunks[id] = {
		"id": id, "cx": cx, "cz": cz, "meta": meta, "tile": {},
		"root": root, "terrain_mi": mi, "terrain_mat": null, "weights_tex": null,
		"lod": 2, "lod_errors": [0.0, 0.0, 0.0], "meshes": {}, "road_mi": null, "road_nodes": [], "river_mi": null,
		"water_nodes": [], "road_surfaces": [], "has_bridge": false, "has_tunnel": false,
		"sg_ids": [], "landmark_ids": [], "veg_nodes": [], "veg_collision_body": null,
		"tree_occluders": [], "fallback": true, "build_usec": 0,
	}
	stats["fallback_activations"] += 1
	push_warning("PPWorld: chunk %s 资源缺失，使用低精度回退" % id)


# ---------------------------------------------------------------------------
# 碰撞与导航（渲染 / 碰撞 / 导航分离构建）
# ---------------------------------------------------------------------------
## 地形碰撞：HeightMapShape3D（来自 16-bit 高度瓦片，1m 网格）
func _build_collision_for_chunk(chunk: Dictionary) -> void:
	var tile: Dictionary = chunk["tile"]
	var body := StaticBody3D.new()
	body.name = "TerrainBody"
	var shape := HeightMapShape3D.new()
	shape.map_width = data.grid
	shape.map_depth = data.grid
	shape.map_data = tile["heights"]
	var cs := CollisionShape3D.new()
	cs.shape = shape
	cs.position = Vector3(float(data.cells) * 0.5, 0.0, float(data.cells) * 0.5)
	body.add_child(cs)
	chunk["root"].add_child(body)
	chunk["collision_body"] = body
	stats["collision_bodies"] += 1


## 导航区域：由 PPNV 可行走网格生成 1m 单元四边形 NavigationMesh，跨块边界顶点重合自动连接
func _build_navigation_for_chunk(chunk: Dictionary, pre_mesh = null) -> void:
	var nm: NavigationMesh = pre_mesh if pre_mesh != null else _build_nav_mesh_for_tile(chunk["tile"], data.grid, data.cells, data.nav_mode == "cell")
	if nm == null or nm.get_polygon_count() == 0:
		return
	var region := NavigationRegion3D.new()
	region.name = "NavRegion"
	region.navigation_mesh = nm
	chunk["root"].add_child(region)
	chunk["nav_region"] = region
	stats["nav_regions"] += 1
	stats["nav_polygons"] += nm.get_polygon_count()


## 纯数据计算：由 PPNV 可行走网格生成 1m 单元四边形 NavigationMesh（可在工作线程调用）
static func _build_nav_mesh_for_tile(tile: Dictionary, grid: int, cells: int, cell_mode: bool = false) -> NavigationMesh:
	var nav: Dictionary = tile.get("nav", {})
	if nav.is_empty():
		return null
	var walk: PackedByteArray = nav["walkable"]
	var hs: PackedFloat32Array = nav["heights"]
	var step := 1
	var n: int = cells / step + 1
	var verts := PackedVector3Array()
	var vid := PackedInt32Array()
	vid.resize(n * n)
	vid.fill(-1)
	var polys: Array = []
	for j in range(n - 1):
		for i in range(n - 1):
			var lx0: int = i * step
			var lz0: int = j * step
			var lx1: int = lx0 + step
			var lz1: int = lz0 + step
			var i00: int = lz0 * grid + lx0
			var i10: int = lz0 * grid + lx1
			var i01: int = lz1 * grid + lx0
			var i11: int = lz1 * grid + lx1
			if cell_mode:
				if walk[j * grid + i] == 0:
					continue
			elif walk[i00] == 0 or walk[i10] == 0 or walk[i01] == 0 or walk[i11] == 0:
				continue
			var corners := [[i, j, lx0, lz0, i00], [i + 1, j, lx1, lz0, i10],
				[i + 1, j + 1, lx1, lz1, i11], [i, j + 1, lx0, lz1, i01]]
			var idxs := PackedInt32Array()
			for c in corners:
				var vi: int = int(c[0]) + int(c[1]) * n
				if vid[vi] == -1:
					vid[vi] = verts.size()
					verts.append(Vector3(float(c[2]), hs[int(c[4])], float(c[3])))
				idxs.append(vid[vi])
			polys.append(idxs)
	if polys.is_empty():
		return null
	var nm := NavigationMesh.new()
	nm.vertices = verts
	for p in polys:
		nm.add_polygon(p)
	return nm


# ---------------------------------------------------------------------------
# 道路 / 河流片段（按 Chunk 裁切）
# ---------------------------------------------------------------------------
func _build_vectors_for_chunk(chunk: Dictionary) -> void:
	var meta: Dictionary = chunk["meta"]
	var objs: Dictionary = meta.get("objects", {})
	var cx: int = int(chunk["cx"])
	var cz: int = int(chunk["cz"])
	var road_ids: Array = objs.get("roads", [])
	var road_mats := {
		"dirt": road_dirt_mat, "stone": road_stone_mat,
		"wood": road_wood_mat, "tunnel": tunnel_mat,
	}
	for road in data.roads:
		if not (str(road["id"]) in road_ids):
			continue
		var samples: Array = _road_samples[str(road["id"])]["samples"]
		var frag: Dictionary = RoadRiver.build_road_fragment(data, road, samples, cx, cz, road_mats)
		if frag["mesh"] != null:
			var mi := MeshInstance3D.new()
			mi.name = "Road_" + str(road["id"])
			mi.mesh = frag["mesh"]
			var fmats: Array = frag["materials"]
			if fmats.size() == 1:
				mi.material_override = fmats[0]
			else:
				for s in range(fmats.size()):
					mi.set_surface_override_material(s, fmats[s])
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mi)
			if chunk["road_mi"] == null:
				chunk["road_mi"] = mi
			chunk["road_nodes"].append(mi)
			for sk in frag["surface_keys"]:
				if not (sk in chunk["road_surfaces"]):
					chunk["road_surfaces"].append(sk)
			if bool(frag["has_bridge"]):
				chunk["has_bridge"] = true
				stats["bridge_chunks"] += 1
			if bool(frag["has_tunnel"]):
				chunk["has_tunnel"] = true
				stats["tunnel_chunks"] += 1
	var river_ids: Array = objs.get("rivers", [])
	for river in data.rivers:
		if not (str(river["id"]) in river_ids):
			continue
		var rsamples: Array = _river_samples[str(river["id"])]["samples"]
		var rmesh: ArrayMesh = RoadRiver.build_river_fragment(data, river, rsamples, cx, cz)
		if rmesh != null:
			var rmi := MeshInstance3D.new()
			rmi.name = "River_" + str(river["id"])
			rmi.mesh = rmesh
			rmi.material_override = river_mat
			rmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(rmi)
			chunk["river_mi"] = rmi


## 湖泊多边形水面片 + 海洋海平面水面片
func _build_water_for_chunk(chunk: Dictionary) -> void:
	var meta: Dictionary = chunk["meta"]
	var objs: Dictionary = meta.get("objects", {})
	var cx: int = int(chunk["cx"])
	var cz: int = int(chunk["cz"])
	var lake_ids: Array = objs.get("lakes", [])
	for lake in data.lakes:
		if not (str(lake["id"]) in lake_ids):
			continue
		var mesh: ArrayMesh = RoadRiver.build_lake_fragment(data, lake, cx, cz)
		if mesh != null:
			var mi := MeshInstance3D.new()
			mi.name = "Lake_%s_%d_%d" % [str(lake["id"]), cx, cz]
			mi.set_meta("water_kind", "lake")
			mi.set_meta("lake_id", str(lake["id"]))
			mi.mesh = mesh
			mi.material_override = lake_mat
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mi)
			chunk["water_nodes"].append(mi)
			stats["water_fragments"] += 1
	var ocean_chunks: Array = data.ocean.get("chunks", [])
	if str(meta["id"]) in ocean_chunks and float(meta.get("height_min", 99.0)) < float(data.sea_level) - 0.02:
		var smesh: ArrayMesh = RoadRiver.build_sea_fragment(data, cx, cz)
		if smesh != null:
			var smi := MeshInstance3D.new()
			smi.name = "Sea_%d_%d" % [cx, cz]
			smi.set_meta("water_kind", "sea")
			smi.mesh = smesh
			smi.material_override = sea_mat
			smi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(smi)
			chunk["water_nodes"].append(smi)
			stats["water_fragments"] += 1


# ---------------------------------------------------------------------------
# Special Geometry / 地标
# ---------------------------------------------------------------------------
func _build_special_geometry_for_chunk(chunk: Dictionary) -> void:
	var meta: Dictionary = chunk["meta"]
	var ids: Array = meta.get("objects", {}).get("special_geometry", [])
	chunk["sg_ids"] = ids.duplicate()
	for sid in ids:
		var id := str(sid)
		if _sg_nodes.has(id):
			continue
		var spec: Dictionary = data.special_by_id.get(id, {})
		if spec.is_empty():
			continue
		var node: Node3D = SpecialGeometry.build(spec, mats)
		add_child(node)
		_sg_nodes[id] = node
		stats["special_geometry_nodes"] += 1


func _build_landmarks_for_chunk(chunk: Dictionary) -> void:
	var meta: Dictionary = chunk["meta"]
	var ids: Array = meta.get("objects", {}).get("landmarks", [])
	chunk["landmark_ids"] = ids.duplicate()
	for lid in ids:
		var id := str(lid)
		if _landmark_nodes.has(id):
			continue
		var spec: Dictionary = data.landmark_by_id.get(id, {})
		if spec.is_empty():
			continue
		var node: Node3D = Landmarks.build(spec, mats)
		add_child(node)
		_landmark_nodes[id] = node
		if not _landmark_states.has(id):
			_landmark_states[id] = (spec.get("initial_state", {}) as Dictionary).duplicate(true)
		Landmarks.apply_state(node, spec, _landmark_states[id], mats)
		if bool(_visibility_locks.get(id, false)):
			Landmarks.set_fade(node, 0.0)
			_landmark_fade[id] = 0.0
			_landmark_fade_target[id] = 0.0
		stats["landmark_nodes"] += 1


# ---------------------------------------------------------------------------
# 植被 MultiMesh（按 Chunk 分组，可随 Chunk 卸载）
# ---------------------------------------------------------------------------
## 收集 GLB 中每个 MeshInstance3D（按节点分组：多节点 GLB 视为变体集，单节点 GLB 视为单个对象）
func _collect_glb_nodes(node: Node, xform: Transform3D, out: Array) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null and mi.mesh.get_surface_count() > 0:
			out.append({"mesh": mi.mesh, "xform": xform * mi.transform})
	for ch in node.get_children():
		if ch is Node3D:
			_collect_glb_nodes(ch, xform * (ch as Node3D).transform, out)


static func _surface_tris(mesh: Mesh, surface: int) -> int:
	var idx_len: int = mesh.surface_get_array_index_len(surface)
	if idx_len > 0:
		return idx_len / 3
	return mesh.surface_get_array_len(surface) / 3


static func _mesh_tris(mesh: Mesh) -> int:
	var total := 0
	for s in range(mesh.get_surface_count()):
		total += _surface_tris(mesh, s)
	return total


## 加载 GLB 并拆分为变体（一次缓存）：
## - 多节点 GLB（草/花/蕨/岩石集）：每个节点是一个独立变体，只保留少量低面数且尺寸正常的变体
## - 单节点 GLB（树/灌木/巨石）：按材质合并；树过滤掉高面数枝叶，由树冠代理替代
## - 每个变体以保留几何的底面中心为原点，避免变体在 GLB 内的摆放偏移影响实例落点
func _load_glb_asset(path: String, is_tree: bool) -> Dictionary:
	if _gl_parts_cache.has(path):
		return _gl_parts_cache[path]
	var result := {"variants": []}
	var packed: PackedScene = _gl_scene_cache.get(path, null)
	if packed == null:
		packed = load(path)
	if packed == null:
		push_error("PPWorld: missing GLB " + path)
		_gl_parts_cache[path] = result
		return result
	var root := packed.instantiate()
	var nodes: Array = []
	_collect_glb_nodes(root, Transform3D.IDENTITY, nodes)
	root.queue_free()
	var variants: Array = []
	for nd in nodes:
		var mesh: Mesh = nd["mesh"]
		var xform: Transform3D = nd["xform"]
		var full_aabb: AABB = xform * mesh.get_aabb()
		# 先筛选表面，再解压数组（高面数枝叶不解压，避免主线程卡顿）
		var surfaces: Array = []
		var kept_aabb := AABB()
		var has_kept := false
		for s in range(mesh.get_surface_count()):
			var mat: Material = mesh.surface_get_material(s)
			var mname := _mat_name(mat).to_lower()
			if _is_tiny_leaf_name(mname):
				continue
			var tris: int = _surface_tris(mesh, s)
			if is_tree and tris > TREE_PART_MAX_TRIS:
				continue
			var ex: Dictionary = _extract_surface(mesh, s, xform)
			var ev: PackedVector3Array = ex["verts"]
			if ev.is_empty():
				continue
			var sa := AABB(ev[0], Vector3.ZERO)
			for v in ev:
				sa = sa.expand(v)
			kept_aabb = sa if not has_kept else kept_aabb.merge(sa)
			has_kept = true
			surfaces.append({"material": mat, "key": _material_key(mat), "ex": ex, "tris": tris})
		if not has_kept:
			continue
		var base := Vector3(kept_aabb.get_center().x, kept_aabb.position.y, kept_aabb.get_center().z)
		var groups := {}
		for sf in surfaces:
			var key: String = sf["key"]
			if not groups.has(key):
				groups[key] = {"material": sf["material"], "items": []}
			groups[key]["items"].append(sf["ex"])
		var parts: Array = []
		var tris_total := 0
		for key in groups.keys():
			var g: Dictionary = groups[key]
			var all_v := PackedVector3Array()
			var all_n := PackedVector3Array()
			var all_uv := PackedVector2Array()
			var all_i := PackedInt32Array()
			for ex in g["items"]:
				var base_i: int = all_v.size()
				var ev: PackedVector3Array = ex["verts"]
				var en: PackedVector3Array = ex["normals"]
				var euv: PackedVector2Array = ex["uvs"]
				var ei: PackedInt32Array = ex["indices"]
				for k in range(ev.size()):
					all_v.append(ev[k] - base)
				all_n.append_array(en)
				all_uv.append_array(euv)
				for k in range(ei.size()):
					all_i.append(base_i + ei[k])
			if all_v.is_empty():
				continue
			var arrays := []
			arrays.resize(Mesh.ARRAY_MAX)
			arrays[Mesh.ARRAY_VERTEX] = all_v
			arrays[Mesh.ARRAY_NORMAL] = all_n
			arrays[Mesh.ARRAY_TEX_UV] = all_uv
			arrays[Mesh.ARRAY_INDEX] = all_i
			var m := ArrayMesh.new()
			m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			tris_total += all_i.size() / 3
			parts.append({"mesh": m, "material": g["material"], "material_name": key})
		if parts.is_empty():
			continue
		var extent: float = maxf(full_aabb.size.x, full_aabb.size.z)
		variants.append({
			"parts": parts,
			"tris": tris_total,
			"extent": extent,
			"base": base,
			"canopy_offset": full_aabb.get_center() - base,
			"canopy_radius": extent * 0.5,
		})
	# 变体集：剔除过小变体（如单根草叶），在低面数候选里按空间分散挑选若干变体
	if variants.size() > 1:
		var filtered: Array = []
		for v in variants:
			if float(v["extent"]) >= MIN_VARIANT_EXTENT:
				filtered.append(v)
		if filtered.is_empty():
			filtered = variants
		filtered.sort_custom(func(a, b): return int(a["tris"]) < int(b["tris"]))
		var min_tris: int = int(filtered[0]["tris"])
		var cand: Array = []
		for v in filtered:
			if int(v["tris"]) <= maxi(min_tris * 3, min_tris + 1):
				cand.append(v)
		var sel_idx: Array = [0]
		var sel_tris: int = int(cand[0]["tris"])
		while sel_idx.size() < MAX_VARIANTS_PER_ASSET and sel_idx.size() < cand.size():
			var best_i := -1
			var best_score := -1.0
			for ci in range(cand.size()):
				if ci in sel_idx:
					continue
				if sel_tris + int(cand[ci]["tris"]) > MAX_VARIANT_TRIS:
					continue
				var bp: Vector3 = cand[ci]["base"]
				var md := 1e9
				for si in sel_idx:
					var sp: Vector3 = cand[si]["base"]
					md = minf(md, Vector2(bp.x - sp.x, bp.z - sp.z).length())
				var score: float = md / maxf(1.0, float(cand[ci]["tris"]) / 500.0)
				if score > best_score:
					best_score = score
					best_i = ci
			if best_i < 0:
				break
			sel_idx.append(best_i)
			sel_tris += int(cand[best_i]["tris"])
		var picked: Array = []
		for si in sel_idx:
			picked.append(cand[si])
		variants = picked
	# 整组变体以组合底面中心为原点，实例落在记录点附近
	var gc := Vector3.ZERO
	for v in variants:
		var vb: Vector3 = v["base"]
		gc += vb
	gc /= float(variants.size())
	for v in variants:
		var bb: Vector3 = v["base"]
		v["offset"] = Vector3(bb.x - gc.x, 0.0, bb.z - gc.z)
	result["variants"] = variants
	_gl_parts_cache[path] = result
	return result


## 把单个 primitive 的数组解压、变换到部件空间；缺失法线时按三角形面积加权生成
func _extract_surface(mesh: Mesh, surface: int, xform: Transform3D) -> Dictionary:
	var arr: Array = mesh.surface_get_arrays(surface)
	var src_v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var verts := PackedVector3Array()
	verts.resize(src_v.size())
	for i in range(src_v.size()):
		verts[i] = xform * src_v[i]
	var uvs = arr[Mesh.ARRAY_TEX_UV]
	if uvs == null:
		uvs = PackedVector2Array()
		uvs.resize(src_v.size())
	var indices = arr[Mesh.ARRAY_INDEX]
	if indices == null:
		var idx0 := PackedInt32Array()
		idx0.resize(src_v.size())
		for i in range(src_v.size()):
			idx0[i] = i
		indices = idx0
	var normals = arr[Mesh.ARRAY_NORMAL]
	if normals == null:
		var n := PackedVector3Array()
		n.resize(src_v.size())
		for i in range(src_v.size()):
			n[i] = Vector3.ZERO
		for i in range(0, indices.size() - 2, 3):
			var ia: int = indices[i]
			var ib: int = indices[i + 1]
			var ic: int = indices[i + 2]
			var fn: Vector3 = (verts[ib] - verts[ia]).cross(verts[ic] - verts[ia])
			n[ia] = n[ia] + fn
			n[ib] = n[ib] + fn
			n[ic] = n[ic] + fn
		for i in range(n.size()):
			n[i] = n[i].normalized() if n[i].length_squared() > 1e-12 else Vector3.UP
		normals = n
	else:
		var nb: Basis = xform.basis
		var nn := PackedVector3Array()
		nn.resize(normals.size())
		for i in range(normals.size()):
			nn[i] = (nb * normals[i]).normalized()
		normals = nn
	return {"verts": verts, "normals": normals, "uvs": uvs, "indices": indices}


func _get_asset_meta(aid: int) -> Dictionary:
	if _asset_meta.has(aid):
		return _asset_meta[aid]
	var info: Dictionary = data.veg_by_id.get(aid, {})
	var lib_lods = info.get("library_lods", null)
	if typeof(lib_lods) == TYPE_ARRAY and not (lib_lods as Array).is_empty():
		# 资产库资产（01/02/03）：直接走 catalog 运行时 GLB，不走旧照片模型的分面筛选/树冠代理
		var meta_lib := {"variants": [], "info": info}
		_asset_meta[aid] = meta_lib
		return meta_lib
	var loaded: Dictionary = _load_glb_asset(str(info.get("path", "")), str(info.get("kind", "")) == "tree")
	var meta := {"variants": loaded.get("variants", []), "info": info}
	_asset_meta[aid] = meta
	return meta


func _mat_name(mat: Material) -> String:
	if mat == null:
		return ""
	if mat.resource_name != "":
		return mat.resource_name
	if mat is StandardMaterial3D:
		var tex: Texture2D = (mat as StandardMaterial3D).albedo_texture
		if tex != null and tex.resource_path != "":
			return tex.resource_path.get_file().to_lower()
	return ""


func _material_key(mat: Material) -> String:
	if mat == null:
		return "null"
	if mat.resource_name != "":
		return mat.resource_name
	if mat is StandardMaterial3D:
		var std := mat as StandardMaterial3D
		var tid: int = std.albedo_texture.get_instance_id() if std.albedo_texture != null else 0
		return "std_%d_%d" % [tid, int(std.transparency)]
	return "mat_%d" % mat.get_instance_id()


func _is_leaf_name(n: String) -> bool:
	return ("leaf" in n) or ("leaves" in n) or ("twig" in n) or ("shrub" in n) or ("grass" in n) \
		or ("fern" in n) or ("flower" in n)


## 乔木的细小叶片面（数厘米单叶），由树冠代理替代，不参与合并与渲染
func _is_tiny_leaf_name(n: String) -> bool:
	return ("leaves" in n) or ("twig" in n)


func _make_canopy_material(tint: Color) -> ShaderMaterial:
	var sm := ShaderMaterial.new()
	sm.shader = foliage_shader
	sm.set_shader_parameter("albedo_tex", _white_tex)
	sm.set_shader_parameter("foliage_tint", Vector3(tint.r, tint.g, tint.b))
	return sm


func _make_fade_material(mat: Material, tint: Color) -> ShaderMaterial:
	var sm := ShaderMaterial.new()
	sm.shader = foliage_shader
	var tex: Texture2D = null
	var col := Color.WHITE
	var mname := _mat_name(mat).to_lower()
	if mat is StandardMaterial3D:
		var std := mat as StandardMaterial3D
		tex = std.albedo_texture
		col = std.albedo_color
	sm.set_shader_parameter("albedo_tex", tex)
	var t := Color.WHITE
	if _is_leaf_name(mname):
		t = tint
	sm.set_shader_parameter("foliage_tint", Vector3(t.r * col.r, t.g * col.g, t.b * col.b))
	return sm


func _make_static_material(mat: Material, tint: Color) -> Material:
	if mat is StandardMaterial3D:
		var sm: StandardMaterial3D = mat.duplicate()
		sm.normal_enabled = false
		sm.cull_mode = BaseMaterial3D.CULL_DISABLED
		if _is_leaf_name(_mat_name(mat).to_lower()):
			sm.albedo_color = Color(tint.r, tint.g, tint.b)
		return sm
	return mat


func _clear_vegetation_for_chunk(ch: Dictionary) -> void:
	for n in ch.get("veg_nodes", []):
		if is_instance_valid(n):
			if n.get_parent() != null:
				n.get_parent().remove_child(n)
			n.queue_free()
	ch["veg_nodes"].clear()
	ch["tree_occluders"].clear()
	var body = ch.get("veg_collision_body", null)
	if body != null and is_instance_valid(body):
		if body.get_parent() != null:
			body.get_parent().remove_child(body)
		body.queue_free()
	ch["veg_collision_body"] = null


func _build_vegetation_for_chunk(chunk: Dictionary) -> void:
	var tile: Dictionary = chunk["tile"]
	var recs: Array = tile.get("veg", [])
	if recs.is_empty():
		return
	var groups := {}
	for r in recs:
		var aid: int = int(r["asset_id"])
		var info: Dictionary = data.veg_by_id.get(aid, {})
		if str(info.get("kind", "")) == "small" and veg_small_density < 0.999:
			var p: Vector3 = r["pos"]
			var hv: float = fposmod(p.x * 0.137 + p.z * 0.291 + p.y * 0.071, 1.0)
			if hv >= veg_small_density:
				continue
		if not groups.has(aid):
			groups[aid] = []
		groups[aid].append(r)
	var ox: float = float(chunk["meta"]["origin"][0])
	var oz: float = float(chunk["meta"]["origin"][1])
	for aid in groups.keys():
		var info: Dictionary = data.veg_by_id.get(aid, {})
		if info.is_empty():
			continue
		var lib_lods = info.get("library_lods", null)
		if typeof(lib_lods) == TYPE_ARRAY and not (lib_lods as Array).is_empty():
			if _build_library_veg_for_chunk(chunk, aid, info, groups[aid], ox, oz):
				continue
		var am: Dictionary = _get_asset_meta(aid)
		var variants: Array = am["variants"]
		if variants.is_empty():
			continue
		var is_tree: bool = str(info.get("kind", "")) == "tree"
		var ta: Array = info.get("tint", [1.0, 1.0, 1.0])
		var tint := Color(float(ta[0]), float(ta[1]), float(ta[2]))
		# 变体集（草/花/蕨/岩石集）按组渲染低面数变体，保留原本成簇散布的视觉密度
		var list: Array = groups[aid]
		for vi in range(variants.size()):
			var variant: Dictionary = variants[vi]
			var parts: Array = variant["parts"]
			var off: Vector3 = variant.get("offset", Vector3.ZERO)
			var xforms: Array = []
			for r in list:
				var p: Vector3 = r["pos"]
				var yaw: float = float(r["yaw"])
				var sc: float = float(r["scale"])
				var basis := Basis(Vector3.UP, yaw).scaled(Vector3.ONE * sc)
				var wo: Vector3 = Basis(Vector3.UP, yaw) * (off * sc)
				xforms.append(Transform3D(basis, Vector3(p.x + wo.x - ox, p.y, p.z + wo.z - oz)))
			for part in parts:
				var mm := MultiMesh.new()
				mm.transform_format = MultiMesh.TRANSFORM_3D
				mm.mesh = part["mesh"]
				mm.instance_count = xforms.size()
				var mm_mat: Material = _make_static_material(part["material"], tint)
				for i in range(xforms.size()):
					mm.set_instance_transform(i, xforms[i])
				var mmi := MultiMeshInstance3D.new()
				mmi.name = "Veg_%d_%d_%s" % [aid, vi, str(part["material_name"])]
				mmi.multimesh = mm
				mmi.material_override = mm_mat
				if not bool(info.get("shadow", true)):
					mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				chunk["root"].add_child(mmi)
				chunk["veg_nodes"].append(mmi)
			if is_tree:
				# 树冠代理：低面数球体合并的冠层，替代照片级枝叶（单叶仅数厘米，远景不可见且面数极高）
				var local_center: Vector3 = variant["canopy_offset"]
				var r_local: float = float(variant["canopy_radius"])
				var canopy_mat: ShaderMaterial = _make_canopy_material(tint)
				var cmm := MultiMesh.new()
				cmm.transform_format = MultiMesh.TRANSFORM_3D
				cmm.mesh = canopy_mesh
				cmm.use_custom_data = true
				cmm.instance_count = list.size()
				var centers: Array = []
				for i in range(list.size()):
					var r: Dictionary = list[i]
					var sc: float = float(r["scale"])
					var yaw: float = float(r["yaw"])
					var b := Basis(Vector3.UP, yaw)
					var c_local: Vector3 = b * (local_center * sc)
					var pw: Vector3 = r["pos"]
					var center_w := Vector3(pw.x + c_local.x, pw.y + c_local.y, pw.z + c_local.z)
					var hs: float = r_local * sc / 1.55
					var vs: float = r_local * sc * 0.62
					var cb := Basis(Vector3.UP, yaw).scaled(Vector3(hs, vs, hs))
					cmm.set_instance_transform(i, Transform3D(cb, Vector3(center_w.x - ox, center_w.y, center_w.z - oz)))
					var vary: float = fposmod(yaw * 0.1591 + float(pw.x) * 0.0137 + float(pw.z) * 0.0073, 1.0)
					cmm.set_instance_custom_data(i, Color(1.0, vary, 0.0, 0.0))
					centers.append(center_w)
				var cmi := MultiMeshInstance3D.new()
				cmi.name = "Canopy_%d_%d" % [aid, vi]
				cmi.multimesh = cmm
				cmi.material_override = canopy_mat
				if not bool(info.get("shadow", true)):
					cmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				chunk["root"].add_child(cmi)
				chunk["veg_nodes"].append(cmi)
				var tree_mmis: Array = [cmi]
				for i in range(list.size()):
					chunk["tree_occluders"].append({
						"center": centers[i],
						"radius": r_local * float(list[i]["scale"]) * 0.95,
						"fade": 1.0,
						"target": 1.0,
						"mmis": tree_mmis,
						"index": i,
					})
	_build_veg_collision_for_chunk(chunk, recs)


## 树木/岩石简化碰撞：树干 CapsuleShape3D、岩石 BoxShape3D，按 Chunk 挂载
func _build_veg_collision_for_chunk(chunk: Dictionary, recs: Array) -> void:
	var ox: float = float(chunk["meta"]["origin"][0])
	var oz: float = float(chunk["meta"]["origin"][1])
	var body := StaticBody3D.new()
	body.name = "VegBody"
	var count := 0
	for r in recs:
		var aid: int = int(r["asset_id"])
		var info: Dictionary = data.veg_by_id.get(aid, {})
		var col: Dictionary = info.get("collision", {})
		var shape_kind := str(col.get("shape", "none"))
		if shape_kind == "none":
			continue
		var p: Vector3 = r["pos"]
		var sc: float = float(r["scale"])
		var cs := CollisionShape3D.new()
		if shape_kind == "capsule":
			var cap := CapsuleShape3D.new()
			var rad: float = maxf(0.22, float(col.get("radius", 0.32)) * sc)
			var hh: float = maxf(rad * 2.05, float(col.get("height", 3.2)) * sc)
			cap.radius = rad
			cap.height = hh
			cs.shape = cap
			cs.position = Vector3(p.x - ox, p.y + hh * 0.5, p.z - oz)
		else:
			var bs := BoxShape3D.new()
			var sz: Array = col.get("size", [1.0, 0.8, 1.0])
			var sx: float = float(sz[0]) * sc
			var sy: float = float(sz[1]) * sc
			var szz: float = float(sz[2]) * sc
			bs.size = Vector3(sx, sy, szz)
			cs.shape = bs
			cs.position = Vector3(p.x - ox, p.y + sy * 0.5, p.z - oz)
			cs.rotation.y = float(r["yaw"])
		body.add_child(cs)
		count += 1
	if count > 0:
		chunk["root"].add_child(body)
		chunk["veg_collision_body"] = body
		stats["veg_collision_shapes"] += count


## 资产库植被：GLB（LOD 按 kind 选取：乔木 LOD1、花草/岩石 LOD0）→ 每网格一个 MultiMesh，保留 GLB 自带材质与顶点色/alpha 裁切。
func _collect_library_meshes(node: Node, xform: Transform3D, out: Array) -> void:
	for ch in node.get_children():
		if ch is Node3D:
			if str(ch.name).begins_with("COL_"):
				continue
			var nx: Transform3D = xform * (ch as Node3D).transform
			if ch is MeshInstance3D:
				var mi := ch as MeshInstance3D
				if mi.mesh != null and mi.mesh.get_surface_count() > 0:
					out.append({"mesh": mi.mesh, "xform": nx})
			_collect_library_meshes(ch, nx, out)


func _load_library_veg(path: String) -> Dictionary:
	if _library_veg_cache.has(path):
		return _library_veg_cache[path]
	var result := {"ok": false, "parts": [], "aabb": AABB()}
	var packed: PackedScene = _gl_scene_cache.get(path, null)
	if packed == null and ResourceLoader.exists(path):
		packed = load(path) as PackedScene
		if packed != null:
			_gl_scene_cache[path] = packed
	if packed == null:
		_library_veg_cache[path] = result
		return result
	var root := packed.instantiate()
	var nodes: Array = []
	_collect_library_meshes(root, Transform3D.IDENTITY, nodes)
	root.queue_free()
	if nodes.is_empty():
		_library_veg_cache[path] = result
		return result
	var first_xf: Transform3D = nodes[0]["xform"]
	var first_mesh: Mesh = nodes[0]["mesh"]
	var aabb: AABB = first_xf * first_mesh.get_aabb()
	for i in range(1, nodes.size()):
		var xf: Transform3D = nodes[i]["xform"]
		var ms: Mesh = nodes[i]["mesh"]
		aabb = aabb.merge(xf * ms.get_aabb())
	result["ok"] = true
	result["parts"] = nodes
	result["aabb"] = aabb
	_library_veg_cache[path] = result
	return result


func _build_library_veg_for_chunk(chunk: Dictionary, aid: int, info: Dictionary, list: Array, ox: float, oz: float) -> bool:
	var is_tree: bool = str(info.get("kind", "")) == "tree"
	var libs: Array = info.get("library_lods", [])
	var want_level: int = 1 if is_tree else 0
	var path := ""
	for l in libs:
		if int(l.get("level", 0)) == want_level:
			path = str(l.get("runtime_glb", ""))
			break
	if path == "":
		for l in libs:
			path = str(l.get("runtime_glb", ""))
			break
	if path == "" or not ResourceLoader.exists(path):
		return false
	var lr: Dictionary = _load_library_veg(path)
	if not bool(lr.get("ok", false)):
		return false
	var parts: Array = lr["parts"]
	var is_shadow: bool = bool(info.get("shadow", true))
	var mmis: Array = []
	for pi in range(parts.size()):
		var part: Dictionary = parts[pi]
		var mesh: Mesh = part["mesh"]
		var pxf: Transform3D = part["xform"]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		if is_tree:
			mm.use_custom_data = true
		mm.mesh = mesh
		mm.instance_count = list.size()
		for i in range(list.size()):
			var r: Dictionary = list[i]
			var p: Vector3 = r["pos"]
			var yaw: float = float(r["yaw"])
			var sc: float = float(r["scale"])
			var base := Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3.ONE * sc), Vector3(p.x - ox, p.y, p.z - oz))
			mm.set_instance_transform(i, base * pxf)
			if is_tree:
				mm.set_instance_custom_data(i, Color(1.0, 0.0, 0.0, 0.0))
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "VegLib_%d_%d" % [aid, pi]
		mmi.multimesh = mm
		if not is_shadow:
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		chunk["root"].add_child(mmi)
		chunk["veg_nodes"].append(mmi)
		mmis.append(mmi)
	if is_tree and not mmis.is_empty():
		var aabb: AABB = lr["aabb"]
		var c_local: Vector3 = aabb.get_center()
		var r_local: float = maxf(0.6, maxf(aabb.size.x, aabb.size.z) * 0.5)
		for i in range(list.size()):
			var r: Dictionary = list[i]
			var yaw: float = float(r["yaw"])
			var sc: float = float(r["scale"])
			var p: Vector3 = r["pos"]
			var cw: Vector3 = p + Basis(Vector3.UP, yaw) * (c_local * sc)
			chunk["tree_occluders"].append({"center": cw, "radius": r_local * sc * 0.95, "fade": 1.0, "target": 1.0,
				"mmis": mmis, "index": i})
	return true


func rebuild_vegetation() -> void:
	for id in _chunks.keys():
		var ch: Dictionary = _chunks[id]
		if ch["fallback"]:
			continue
		_clear_vegetation_for_chunk(ch)
		_build_vegetation_for_chunk(ch)


func set_quality(config: Dictionary) -> void:
	var old_density: float = veg_small_density
	if config.has("preset"):
		quality_preset = str(config["preset"])
	if config.has("veg_small_density"):
		veg_small_density = clampf(float(config["veg_small_density"]), 0.0, 1.0)
	if config.has("lod_sse_px"):
		lod_sse_px = maxf(0.05, float(config["lod_sse_px"]))
	if config.has("load_radius"):
		load_radius = float(config["load_radius"])
	if config.has("unload_radius"):
		unload_radius = float(config["unload_radius"])
	if config.has("max_loaded"):
		max_loaded = int(config["max_loaded"])
	if absf(old_density - veg_small_density) > 0.0001 and _chunks.size() > 0:
		rebuild_vegetation()


# ---------------------------------------------------------------------------
# LOD 与卸载
# ---------------------------------------------------------------------------
func _chunk_cam_distance(cx: int, cz: int) -> float:
	var meta: Dictionary = data.chunk_meta(cx, cz)
	if meta.is_empty():
		return 1e9
	var origin: Array = meta["origin"]
	var cam: Camera3D = _primary_camera()
	var cp: Vector3
	if cam != null and is_instance_valid(cam):
		cp = cam.global_position
	elif target != null:
		cp = target.global_position + Vector3(0, 1.5, 0)
	else:
		return 1e9
	var nx: float = clampf(cp.x, float(origin[0]), float(origin[0]) + float(data.chunk_size))
	var nz: float = clampf(cp.z, float(origin[1]), float(origin[1]) + float(data.chunk_size))
	var ny: float = clampf(cp.y, float(meta["height_min"]), float(meta["height_max"]))
	return cp.distance_to(Vector3(nx, ny, nz))


func _update_unload() -> void:
	var obs_list: Array = _active_observers()
	if obs_list.is_empty():
		return
	var tpos: Vector3 = target.global_position if target != null else Vector3.ZERO
	var over_budget: bool = _chunks.size() > max_loaded
	for id in _chunks.keys():
		var ch: Dictionary = _chunks[id]
		var origin: Array = ch["meta"]["origin"]
		var cx: float = float(origin[0]) + float(data.chunk_size) * 0.5
		var cz: float = float(origin[1]) + float(data.chunk_size) * 0.5
		var nearest := 1e9
		var primary_d := 1e9
		for obs in obs_list:
			var op: Vector3 = obs["position"]
			var d: float = Vector2(cx - op.x, cz - op.z).length()
			var radius: float = float(obs.get("radius", load_radius))
			nearest = minf(nearest, d - radius)
			primary_d = minf(primary_d, d)
		var far_from_all := nearest > unload_radius - load_radius
		var td: float = Vector2(cx - tpos.x, cz - tpos.z).length()
		if far_from_all or (over_budget and td > load_radius * 0.75):
			_unload_chunk(id)
			over_budget = _chunks.size() > max_loaded


func _unload_chunk(id: String) -> void:
	var ch: Dictionary = _chunks[id]
	if ch["root"] != null:
		ch["root"].queue_free()
	if ch["road_mi"] != null:
		if is_instance_valid(ch["road_mi"]):
			ch["road_mi"].queue_free()
	for rn in ch.get("road_nodes", []):
		if is_instance_valid(rn) and rn != ch["road_mi"]:
			rn.queue_free()
	if ch["river_mi"] != null:
		ch["river_mi"].queue_free()
	for n in ch.get("water_nodes", []):
		if is_instance_valid(n):
			n.queue_free()
	for lid in ch.get("landmark_ids", []):
		if not _landmark_nodes.has(lid):
			continue
		var still := false
		for oid in _chunks.keys():
			if oid == id:
				continue
			if lid in _chunks[oid].get("landmark_ids", []):
				still = true
				break
		if not still:
			var ln = _landmark_nodes[lid]
			if is_instance_valid(ln):
				ln.queue_free()
			_landmark_nodes.erase(lid)
	for sid in ch.get("sg_ids", []):
		if not _sg_nodes.has(sid):
			continue
		var still2 := false
		for oid in _chunks.keys():
			if oid == id:
				continue
			if sid in _chunks[oid].get("sg_ids", []):
				still2 = true
				break
		if not still2:
			var sn = _sg_nodes[sid]
			if is_instance_valid(sn):
				sn.queue_free()
			_sg_nodes.erase(sid)
	_chunks.erase(id)
	stats["chunks_unloaded"] += 1


# ---------------------------------------------------------------------------
# 遮挡：树冠逐实例淡化 + 地标遮挡（重要对象/可见性锁定不淡化）
# ---------------------------------------------------------------------------
func update_tree_occlusion(ray_from: Vector3, ray_to: Vector3, delta: float) -> void:
	var dir: Vector3 = ray_to - ray_from
	var dist: float = dir.length()
	if dist < 0.05:
		return
	var nd: Vector3 = dir / dist
	var enabled: bool = str(occlusion_policy.get("trees", "fade")) != "none"
	var fade_target: float = float(occlusion_policy.get("tree_target", 0.35))
	var mid: Vector3 = (ray_from + ray_to) * 0.5
	var reach: float = dist * 0.5 + 12.0
	for id in _chunks.keys():
		var ch: Dictionary = _chunks[id]
		var occs: Array = ch["tree_occluders"]
		if occs.is_empty():
			continue
		# 只检测遮挡射线附近的 Chunk，避免遍历全部已加载 Chunk 的树木
		var co: Array = ch["meta"]["origin"]
		var nx: float = clampf(mid.x, float(co[0]), float(co[0]) + float(data.chunk_size))
		var nz: float = clampf(mid.z, float(co[1]), float(co[1]) + float(data.chunk_size))
		if Vector2(mid.x - nx, mid.z - nz).length() > reach:
			continue
		for occ in occs:
			var oc: Vector3 = occ["center"]
			var t: float = clampf((oc - ray_from).dot(nd), 0.0, dist)
			var closest: Vector3 = ray_from + nd * t
			var hit: bool = enabled and closest.distance_to(oc) < float(occ["radius"]) * 0.85
			occ["target"] = fade_target if hit else 1.0
			var f: float = float(occ["fade"])
			var tgt: float = float(occ["target"])
			if absf(f - tgt) > 0.001:
				f = move_toward(f, tgt, delta * 3.0)
				occ["fade"] = f
				for mmi in occ["mmis"]:
					var mm: MultiMesh = (mmi as MultiMeshInstance3D).multimesh
					mm.set_instance_custom_data(int(occ["index"]), Color(f, 0, 0, 0))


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


func set_occlusion_policy(p: Dictionary) -> void:
	for k in p.keys():
		occlusion_policy[k] = p[k]


func update_landmark_occlusion(ray_from: Vector3, ray_to: Vector3, delta: float) -> void:
	var enabled: bool = str(occlusion_policy.get("landmarks", "fade")) != "none"
	var important_lock: bool = str(occlusion_policy.get("important", "lock")) == "lock"
	var fade_target: float = float(occlusion_policy.get("landmark_target", 0.6))
	for id in _landmark_nodes.keys():
		var node = _landmark_nodes[id]
		if not is_instance_valid(node):
			continue
		var spec: Dictionary = data.landmark_by_id.get(id, {})
		var locked: bool = bool(_visibility_locks.get(id, false))
		var target := 0.0
		if enabled and not locked and not (important_lock and bool(spec.get("important", false))):
			if _ray_hits_aabb(ray_from, ray_to, Landmarks.world_aabb(spec)):
				target = fade_target
		var cur: float = float(_landmark_fade.get(id, 0.0))
		if absf(cur - target) > 0.001:
			cur = move_toward(cur, target, delta * 2.5)
			_landmark_fade[id] = cur
			Landmarks.set_fade(node, cur)
		_landmark_fade_target[id] = target


func set_visibility_lock(id: String, locked: bool) -> void:
	_visibility_locks[id] = locked
	if _landmark_nodes.has(id):
		var node = _landmark_nodes[id]
		if is_instance_valid(node):
			if locked:
				_landmark_fade[id] = 0.0
				_landmark_fade_target[id] = 0.0
				Landmarks.set_fade(node, 0.0)
			else:
				Landmarks.set_fade(node, float(_landmark_fade.get(id, 0.0)))


func is_visibility_locked(id: String) -> bool:
	return bool(_visibility_locks.get(id, false))


func get_landmark_fade_target(id: String) -> float:
	return float(_landmark_fade_target.get(id, 0.0))


func get_landmark_fade(id: String) -> float:
	return float(_landmark_fade.get(id, 0.0))


# ---------------------------------------------------------------------------
# 地标交互 API
# ---------------------------------------------------------------------------
func _ensure_landmark_state(id: String) -> void:
	if not _landmark_states.has(id):
		var spec: Dictionary = data.landmark_by_id.get(id, {})
		_landmark_states[id] = (spec.get("initial_state", {}) as Dictionary).duplicate(true)


func get_landmark_state(id: String) -> Dictionary:
	_ensure_landmark_state(id)
	return (_landmark_states.get(id, {}) as Dictionary).duplicate(true)


func set_landmark_state(id: String, state: Dictionary) -> void:
	if not data.landmark_by_id.has(id):
		return
	_landmark_states[id] = state.duplicate(true)
	_apply_landmark_state_to_node(id)


func _apply_landmark_state_to_node(id: String) -> void:
	if not _landmark_nodes.has(id):
		return
	var node = _landmark_nodes[id]
	if is_instance_valid(node):
		Landmarks.apply_state(node, data.landmark_by_id.get(id, {}), _landmark_states.get(id, {}), mats)


func interact(id: String) -> Dictionary:
	if not data.landmark_by_id.has(id):
		return {}
	var spec: Dictionary = data.landmark_by_id[id]
	if not bool(spec.get("interactive", false)):
		return {}
	_ensure_landmark_state(id)
	_landmark_states[id] = Landmarks.toggle_state(spec, _landmark_states[id])
	_apply_landmark_state_to_node(id)
	return {"id": id, "name": str(spec.get("name", "")), "type": str(spec.get("type", "")),
		"state": (_landmark_states[id] as Dictionary).duplicate(true)}


func nearest_interactive(x: float, z: float, max_dist: float = 2.6) -> Dictionary:
	var best: Dictionary = {}
	var best_d: float = max_dist
	for l in data.landmarks:
		if not bool(l.get("interactive", false)):
			continue
		var id := str(l["id"])
		if not _landmark_nodes.has(id):
			continue
		var pos: Array = l["position"]
		var d: float = Vector2(x - float(pos[0]), z - float(pos[2])).length()
		if d <= best_d:
			best_d = d
			best = l
	return best


func interact_nearest(x: float, z: float, max_dist: float = 2.6) -> Dictionary:
	var l: Dictionary = nearest_interactive(x, z, max_dist)
	if l.is_empty():
		return {}
	return interact(str(l["id"]))


func landmark_ids() -> Array:
	var ids: Array = []
	for l in data.landmarks:
		ids.append(str(l["id"]))
	return ids


func loaded_landmark_count() -> int:
	return _landmark_nodes.size()


func loaded_special_geometry_count() -> int:
	return _sg_nodes.size()


# ---------------------------------------------------------------------------
# 查询辅助（玩家移动 / 桥面 / 水域 / 地表）
# ---------------------------------------------------------------------------
func bridge_deck_at(x: float, z: float) -> Dictionary:
	for seg in _bridge_segments:
		var half: float = float(seg["half"])
		var bridge: Dictionary = seg["bridge"]
		for smp in seg["samples"]:
			var p: Vector2 = smp["pos"]
			if Vector2(x - p.x, z - p.y).length() <= half:
				return {"on": true, "y": RoadRiver.road_y(data, smp, bridge)}
	return {"on": false, "y": 0.0}


func water_info_at(x: float, z: float) -> Dictionary:
	var best_d := 1e9
	var best_half := 0.0
	var best_level := 0.0
	var gx := int(floor(x / RIVER_GRID_CELL))
	var gz := int(floor(z / RIVER_GRID_CELL))
	for dx in range(-1, 2):
		for dz in range(-1, 2):
			var key := "%d,%d" % [gx + dx, gz + dz]
			if not _river_grid.has(key):
				continue
			for e in _river_grid[key]:
				var p: Vector2 = e["pos"]
				var d: float = Vector2(x - p.x, z - p.y).length()
				if d < best_d:
					best_d = d
					best_half = float(e["half"])
					best_level = float(e["level"])
	if best_d < best_half - 0.3:
		return {"water": true, "distance": best_d, "half": best_half, "level": best_level, "kind": "river"}
	var lake: Dictionary = data.lake_at_world(x, z)
	if not lake.is_empty():
		return {"water": true, "distance": 0.0, "half": 0.0, "level": float(lake["water_level"]),
			"kind": "lake", "lake_id": str(lake["id"]), "lake_name": str(lake.get("name", ""))}
	var m: int = data.mask_at_world(x, z)
	if (m & MASK_WATER) != 0:
		if best_d < best_half + 0.5:
			return {"water": true, "distance": best_d, "half": best_half, "level": best_level, "kind": "river"}
		return {"water": true, "distance": 0.0, "half": 0.0, "level": float(data.sea_level), "kind": "sea"}
	return {"water": false, "distance": best_d, "half": best_half, "level": best_level, "kind": "none"}


func surface_type_at(x: float, z: float) -> int:
	return data.surface_type_world(x, z)


func mask_at(x: float, z: float) -> int:
	return data.mask_at_world(x, z)


func speed_factor_at(x: float, z: float) -> float:
	var m: int = data.mask_at_world(x, z)
	if (m & MASK_WATER) != 0:
		return 0.0
	var s: int = data.surface_type_world(x, z)
	if s == SURF_MUD or (m & MASK_WETLAND) != 0:
		return 0.55
	if s == SURF_STONE_PAVED:
		return 1.05
	if s == SURF_DIRT:
		return 0.95
	return 1.0


func nav_walkable_at(x: float, z: float) -> bool:
	return data.nav_walkable_world(x, z)


# ---------------------------------------------------------------------------
# 统计与自检
# ---------------------------------------------------------------------------
func loaded_count() -> int:
	return _chunks.size()


func loaded_ids() -> Array:
	var ids: Array = _chunks.keys()
	ids.sort()
	return ids


func queued_count() -> int:
	return _queue.size()


func get_stats() -> Dictionary:
	var lod_counts := {0: 0, 1: 0, 2: 0}
	var veg_nodes := 0
	var trees := 0
	var fallback := 0
	var water_nodes := 0
	for id in _chunks.keys():
		var ch: Dictionary = _chunks[id]
		lod_counts[int(ch["lod"])] = int(lod_counts.get(int(ch["lod"]), 0)) + 1
		veg_nodes += ch["veg_nodes"].size()
		trees += ch["tree_occluders"].size()
		water_nodes += ch.get("water_nodes", []).size()
		if ch["fallback"]:
			fallback += 1
	var s: Dictionary = stats.duplicate()
	s["chunks_loaded"] = _chunks.size()
	s["chunks_queued"] = _queue.size()
	s["loaded_ids"] = loaded_ids()
	s["lod_counts"] = lod_counts
	s["lod_mode"] = "sse"
	s["lod_sse_px"] = lod_sse_px
	s["multi_mesh_nodes"] = veg_nodes
	s["tree_instances"] = trees
	s["fallback_loaded"] = fallback
	s["special_geometry_loaded"] = _sg_nodes.size()
	s["landmarks_loaded"] = _landmark_nodes.size()
	s["water_fragments_loaded"] = water_nodes
	s["observers_active"] = _active_observers().size()
	s["quality_preset"] = quality_preset
	s["veg_small_density"] = veg_small_density
	return s


## 同步加载全部 Chunk（仅用于自动化自检）
func load_all_sync() -> void:
	for meta in data.chunks:
		var id: String = str(meta["id"])
		if _chunks.has(id):
			continue
		var res: Dictionary = data.read_chunk_cpu(int(meta["cx"]), int(meta["cz"]))
		if bool(res.get("ok", false)):
			_activate_chunk(id, res)
		else:
			_activate_fallback(id)


func clear_all() -> void:
	# 取消/回收所有在途异步任务，避免卸载后迟到的结果重新激活 Chunk
	for id in _queue.keys():
		var tid: int = int(_queue[id])
		WorkerThreadPool.wait_for_task_completion(tid)
	_queue.clear()
	_mutex.lock()
	_results.clear()
	_mutex.unlock()
	for id in _chunks.keys():
		_unload_chunk(id)
	# 兜底释放残留节点（保持地标状态与可见性锁）
	for id in _sg_nodes.keys():
		var n = _sg_nodes[id]
		if is_instance_valid(n):
			n.queue_free()
	_sg_nodes.clear()
	for id in _landmark_nodes.keys():
		var ln = _landmark_nodes[id]
		if is_instance_valid(ln):
			ln.queue_free()
	_landmark_nodes.clear()
	_landmark_fade.clear()
	_landmark_fade_target.clear()
