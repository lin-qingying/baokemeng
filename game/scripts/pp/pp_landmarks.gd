extends RefCounted
## 地标 / 静态物体运行时构建（路牌 / 路灯 / 围栏 / 箱子）
## - 稳定唯一 ID（来自 objects/landmarks/landmarks.json）
## - 可交互状态（lit / read / opened）由 ChunkManager 持久化并调用 apply_state 应用
## - 重要对象（important）与可见性锁定由遮挡策略控制


const AssetCatalogScript := preload("res://scripts/pp/pp_asset_catalog.gd")

static var _static_parts_cache := {}
static var _model_scene_cache := {}
static var _catalog_cache = null

const MODEL_PATHS := {
	"signpost": "res://assets/models_gl/props/signpost.glb",
	"lamp": "res://assets/models_gl/props/street_lamp.glb",
	"fence": "res://assets/models_gl/props/fence.glb",
	"crate": "res://assets/models_gl/props/crate.glb",
	"flower_bed": "res://assets/models_gl/props/flower_bed.glb",
	"bench": "res://assets/models_gl/props/bench.glb",
	"well": "res://assets/models_gl/props/well.glb",
	"market_stall": "res://assets/models_gl/props/market_stall.glb",
	"barrel": "res://assets/models_gl/props/barrel.glb",
	"hay_bale": "res://assets/models_gl/props/hay_bale.glb",
	"boat": "res://assets/models_gl/props/boat.glb",
}


static func prewarm(t: String, mats: Dictionary) -> void:
	_get_static_parts(t, mats)


static func build(spec: Dictionary, mats: Dictionary) -> Node3D:
	var root := Node3D.new()
	root.name = "LM_" + str(spec["id"])
	root.set_meta("landmark_id", str(spec["id"]))
	var pos: Array = spec["position"]
	root.position = Vector3(float(pos[0]), float(pos[1]), float(pos[2]))
	root.rotation_degrees.y = float(spec.get("rotation_deg", 0.0))
	var wood: Material = mats.get("wood", null)
	var wood_dark: Material = mats.get("wood_dark", null)
	var metal: Material = mats.get("metal", wood_dark)
	var t := str(spec["type"])
	# 模型来源优先级：spec.model → catalog：asset_id → catalog：placeholders.landmarks[type] → 旧 props GLB → 程序化部件
	var model_path := str(spec.get("model", ""))
	if model_path == "":
		var cat = _get_catalog()
		if cat != null:
			var aid := str(spec.get("asset_id", ""))
			if aid == "":
				aid = cat.placeholder_to_asset("landmarks", t)
			if aid != "" and cat.has_asset(aid):
				var lod0: Dictionary = cat.lod_for_distance(aid, 0.0, 0)
				var rp := str(lod0.get("runtime_glb", ""))
				if rp != "" and ResourceLoader.exists(rp):
					model_path = rp
	if model_path == "":
		model_path = str(MODEL_PATHS.get(t, ""))
	var inst: Node3D = null
	if model_path != "":
		var packed: PackedScene = _model_scene_cache.get(model_path, null)
		if packed == null and ResourceLoader.exists(model_path):
			packed = load(model_path) as PackedScene
			if packed != null:
				_model_scene_cache[model_path] = packed
		if packed != null:
			inst = packed.instantiate() as Node3D
			if inst != null:
				_strip_proxy_nodes(inst)
				inst.name = "Model"
				root.add_child(inst)
	if inst == null:
		# 无建模资产时回退程序化部件（静态部件按材质合批并共享缓存）
		var parts: Array = _get_static_parts(t, mats)
		for i in range(parts.size()):
			var p: Dictionary = parts[i]
			var mi := MeshInstance3D.new()
			mi.name = "Static_%d" % i
			mi.mesh = p["mesh"]
			mi.material_override = p["material"]
			root.add_child(mi)
		# 需响应交互状态的部件单独保留
		if t == "signpost":
			_box(Vector3(1.15, 0.56, 0.09), Vector3(0.0, 1.62, 0.09), wood, root, "Board")
		elif t == "lamp":
			_box(Vector3(0.28, 0.36, 0.28), Vector3(0.38, 2.34, 0.0), metal, root, "Lantern")
		elif t == "crate":
			var pivot := Node3D.new()
			pivot.name = "LidPivot"
			pivot.position = Vector3(0.0, 0.74, -0.42)
			root.add_child(pivot)
			_box(Vector3(0.86, 0.1, 0.86), Vector3(0.0, 0.05, 0.42), wood_dark, pivot, "Lid")
	# 碰撞（独立于渲染）
	if bool(spec.get("solid", false)):
		var col: Dictionary = spec.get("collision", {})
		if str(col.get("shape", "box")) == "box":
			var body := StaticBody3D.new()
			body.name = "LandmarkBody"
			var cs := CollisionShape3D.new()
			var bs := BoxShape3D.new()
			var size: Array = col.get("size", [0.5, 1.0, 0.5])
			bs.size = Vector3(float(size[0]), float(size[1]), float(size[2]))
			cs.shape = bs
			var off: Array = col.get("offset", [0.0, float(size[1]) * 0.5, 0.0])
			cs.position = Vector3(float(off[0]), float(off[1]), float(off[2]))
			body.add_child(cs)
			root.add_child(body)
	return root


static func _get_catalog():
	if _catalog_cache == null:
		_catalog_cache = AssetCatalogScript.new()
		_catalog_cache.load_catalog("res://data/assets/catalog.json")
	return _catalog_cache


static func _strip_proxy_nodes(node: Node) -> void:
	for ch in node.get_children():
		if str(ch.name).begins_with("COL_"):
			node.remove_child(ch)
			ch.queue_free()
			continue
		_strip_proxy_nodes(ch)


static func _cache_key(t: String, mats: Dictionary) -> String:
	var ids: Array = []
	for k in ["wood", "wood_dark", "metal", "soil", "stem", "flower_red", "flower_yel", "flower_white"]:
		var m = mats.get(k, null)
		ids.append(str(m.get_instance_id()) if m != null else "0")
	return t + "|" + ",".join(ids)


static func _get_static_parts(t: String, mats: Dictionary) -> Array:
	var key := _cache_key(t, mats)
	if _static_parts_cache.has(key):
		return _static_parts_cache[key]
	var parts: Array = _build_static_parts(t, mats)
	_static_parts_cache[key] = parts
	return parts


static func _build_static_parts(t: String, mats: Dictionary) -> Array:
	var wood: Material = mats.get("wood", null)
	var wood_dark: Material = mats.get("wood_dark", null)
	var metal: Material = mats.get("metal", wood_dark)
	var batch := {}
	if t == "signpost":
		_add_box(batch, Vector3(0.14, 1.95, 0.14), Vector3(0.0, 0.975, 0.0), wood_dark)
		_add_box(batch, Vector3(1.25, 0.08, 0.14), Vector3(0.0, 1.94, 0.08), wood_dark)
	elif t == "lamp":
		_add_box(batch, Vector3(0.3, 0.16, 0.3), Vector3(0.0, 0.08, 0.0), metal)
		_add_box(batch, Vector3(0.12, 2.55, 0.12), Vector3(0.0, 1.3, 0.0), metal)
		_add_box(batch, Vector3(0.48, 0.08, 0.08), Vector3(0.2, 2.52, 0.0), metal)
	elif t == "fence":
		for sx in [-0.92, 0.92]:
			_add_box(batch, Vector3(0.12, 1.0, 0.12), Vector3(float(sx), 0.5, 0.0), wood_dark)
		_add_box(batch, Vector3(2.05, 0.1, 0.07), Vector3(0.0, 0.78, 0.0), wood)
		_add_box(batch, Vector3(2.05, 0.1, 0.07), Vector3(0.0, 0.46, 0.0), wood)
	elif t == "crate":
		_add_box(batch, Vector3(0.8, 0.72, 0.8), Vector3(0.0, 0.36, 0.0), wood)
		_add_box(batch, Vector3(0.84, 0.07, 0.84), Vector3(0.0, 0.08, 0.0), wood_dark)
	elif t == "flower_bed":
		var soil: Material = mats.get("soil", wood_dark)
		var stem: Material = mats.get("stem", mats.get("shutter", wood))
		var fcols := [
			mats.get("flower_red", wood),
			mats.get("flower_yel", wood),
			mats.get("flower_white", mats.get("flower_yel", wood)),
		]
		_add_box(batch, Vector3(1.8, 0.32, 1.1), Vector3(0.0, 0.16, 0.0), wood_dark)
		_add_box(batch, Vector3(1.62, 0.10, 0.92), Vector3(0.0, 0.34, 0.0), soil)
		for ix in range(4):
			for iz in range(2):
				var px: float = -0.57 + float(ix) * 0.38
				var pz: float = -0.23 + float(iz) * 0.46
				_add_box(batch, Vector3(0.05, 0.18, 0.05), Vector3(px, 0.45, pz), stem)
				_add_sphere(batch, 0.11, Vector3(px, 0.56, pz), fcols[(ix + iz) % 3])
	return _commit_batch(batch)


static func apply_state(root: Node3D, spec: Dictionary, state: Dictionary, mats: Dictionary) -> void:
	if root == null:
		return
	var t := str(spec.get("type", ""))
	if t == "crate":
		var pivot := root.find_child("LidPivot", true, false) as Node3D
		if pivot != null:
			pivot.rotation_degrees.x = -72.0 if bool(state.get("opened", false)) else 0.0
	elif t == "lamp":
		var lantern := root.find_child("Lantern", true, false) as MeshInstance3D
		if lantern != null:
			var lit: bool = bool(state.get("lit", true))
			lantern.material_override = mats.get("lamp_glow", lantern.material_override) if lit else mats.get("metal", lantern.material_override)
	elif t == "signpost":
		var board := root.find_child("Board", true, false) as MeshInstance3D
		if board != null:
			var read: bool = bool(state.get("read", false))
			board.material_override = mats.get("sign_read", mats.get("wood", board.material_override)) if read else mats.get("wood", board.material_override)


static func toggle_state(spec: Dictionary, state: Dictionary) -> Dictionary:
	var out: Dictionary = state.duplicate()
	match str(spec.get("type", "")):
		"crate":
			out["opened"] = not bool(out.get("opened", false))
		"lamp":
			out["lit"] = not bool(out.get("lit", true))
		"signpost":
			out["read"] = not bool(out.get("read", false))
		_:
			out["used"] = not bool(out.get("used", false))
	return out


static func world_aabb(spec: Dictionary) -> AABB:
	var a: Array = spec.get("aabb", [0, 0, 0, 1, 1, 1])
	var mn := Vector3(float(a[0]), float(a[1]), float(a[2]))
	var mx := Vector3(float(a[3]), float(a[4]), float(a[5]))
	return AABB(mn, mx - mn)


static func set_fade(root: Node3D, fade: float) -> void:
	if root == null:
		return
	for ch in root.get_children():
		_set_fade_recursive(ch, fade)


static func _set_fade_recursive(node: Node, fade: float) -> void:
	if node is MeshInstance3D:
		(node as MeshInstance3D).transparency = fade
	for ch in node.get_children():
		_set_fade_recursive(ch, fade)


static func _add_box(batch: Dictionary, size: Vector3, pos: Vector3, mat: Material) -> void:
	var bm := BoxMesh.new()
	bm.size = size
	_add_batch_part(batch, bm, Transform3D(Basis(), pos), mat)


static func _add_sphere(batch: Dictionary, r: float, pos: Vector3, mat: Material) -> void:
	var sm := SphereMesh.new()
	sm.radius = r
	sm.height = r * 2.0
	sm.radial_segments = 8
	sm.rings = 5
	_add_batch_part(batch, sm, Transform3D(Basis(), pos), mat)


static func _add_batch_part(batch: Dictionary, mesh: Mesh, xform: Transform3D, mat: Material) -> void:
	var key: int = mat.get_instance_id() if mat != null else 0
	if not batch.has(key):
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		batch[key] = {"material": mat, "st": st}
	(batch[key]["st"] as SurfaceTool).append_from(mesh, 0, xform)


static func _commit_batch(batch: Dictionary) -> Array:
	var parts: Array = []
	for key in batch.keys():
		var g: Dictionary = batch[key]
		var mesh: ArrayMesh = (g["st"] as SurfaceTool).commit()
		if mesh == null or mesh.get_surface_count() == 0:
			continue
		parts.append({"mesh": mesh, "material": g["material"]})
	return parts


static func _box(size: Vector3, pos: Vector3, mat: Material, parent: Node3D, node_name: String) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = node_name
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi


static func _sphere(r: float, pos: Vector3, mat: Material, parent: Node3D) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = "Flower"
	var sm := SphereMesh.new()
	sm.radius = r
	sm.height = r * 2.0
	sm.radial_segments = 8
	sm.rings = 5
	mi.mesh = sm
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi
