extends RefCounted
## 建筑实例（PackedScene/程序化模块化资产的程序化等价实现）
## 建筑外部属于世界地图；运行时按 settlements/buildings.json 实例化。

const STYLE_STYLES := ["stucco", "stucco_cool", "stucco_warm", "stucco"]
const AssetCatalogScript := preload("res://scripts/pp/pp_asset_catalog.gd")

static var _catalog_cache = null


static func build(spec: Dictionary, mats: Dictionary) -> Node3D:
	var root := Node3D.new()
	root.name = str(spec["id"])
	var size: Array = spec["size"]
	var bw: float = float(size[0])
	var depth: float = float(size[1])
	var pos: Array = spec["position"]
	root.position = Vector3(float(pos[0]), float(pos[1]), float(pos[2]))
	root.rotation_degrees.y = float(spec.get("rotation_deg", 0.0))

	# 优先使用建模 GLB 资产（Blender 导出的建筑模型）：asset_id → catalog 的 LOD0-2；没有模型时回退程序化建筑
	var model_path := str(spec.get("model", ""))
	var lod_paths: Array = []
	var lod_switch: Array = []
	var asset_id := str(spec.get("asset_id", ""))
	if asset_id != "":
		var cat = _get_catalog()
		if cat != null and cat.has_asset(asset_id):
			for l in cat.lods(asset_id):
				var rp := str(l.get("runtime_glb", ""))
				if rp != "" and ResourceLoader.exists(rp):
					lod_paths.append(rp)
					lod_switch.append(float(l.get("switch_m", 0.0)))
	if lod_paths.is_empty() and model_path != "" and ResourceLoader.exists(model_path):
		lod_paths = [model_path]
		lod_switch = [0.0]
	var lod_nodes: Array = []
	for i in range(lod_paths.size()):
		var packed: PackedScene = load(str(lod_paths[i])) as PackedScene
		if packed == null:
			continue
		var inst := packed.instantiate() as Node3D
		if inst == null:
			continue
		_strip_proxy_nodes(inst)
		inst.name = "Model" if lod_nodes.is_empty() else ("Model_LOD%d" % i)
		inst.visible = lod_nodes.is_empty()
		root.add_child(inst)
		lod_nodes.append(inst)
	if not lod_nodes.is_empty():
		if lod_switch.size() != lod_nodes.size():
			lod_switch = [0.0]
			for i in range(1, lod_nodes.size()):
				lod_switch.append(55.0 if i == 1 else 140.0)
		root.set_meta("lod_nodes", lod_nodes)
		root.set_meta("lod_switch", lod_switch)
		root.set_meta("lod_initial", 0)
		return root

	var style: int = int(spec.get("style", 0))
	var wall_mat: Material = mats[STYLE_STYLES[style % 4]]
	var roof_mat: Material = mats["roof_%d" % (style % 4)]
	var beam: Material = mats["wood_dark"]
	var stone: Material = mats["stone_wall"]
	var wall_h: float = 2.55 if style != 3 else 3.4
	var roof_h: float = 1.55 if style != 3 else 2.05

	# 石砌台基 + 勒脚
	_box(bw + 0.14, 0.42, depth + 0.14, Vector3(0, 0.21, 0), stone, root)
	_box(bw + 0.04, 0.12, depth + 0.04, Vector3(0, 0.46, 0), stone, root)
	# 主体墙
	_box(bw, wall_h - 0.42, depth, Vector3(0, 0.42 + (wall_h - 0.42) * 0.5, 0), wall_mat, root)

	# 木构半露框架
	for sz in [-1.0, 1.0]:
		var zz: float = float(sz) * (depth * 0.5 + 0.025)
		for sx in [-1.0, 1.0]:
			_box(0.15, wall_h - 0.42, 0.07, Vector3(float(sx) * (bw * 0.5 - 0.07), 0.42 + (wall_h - 0.42) * 0.5, zz), beam, root)
		_box(bw, 0.16, 0.07, Vector3(0, wall_h - 0.08, zz), beam, root)
		_box(bw, 0.10, 0.07, Vector3(0, 0.50, zz), beam, root)
		if style == 2:
			_box(bw, 0.09, 0.07, Vector3(0, 1.42, zz), beam, root)
	for sx in [-1.0, 1.0]:
		var xx: float = float(sx) * (bw * 0.5 + 0.025)
		_box(0.07, wall_h - 0.42, depth, Vector3(xx, 0.42 + (wall_h - 0.42) * 0.5, 0), beam, root)

	# 双坡屋顶 + 山墙 + 屋脊
	var roof := MeshInstance3D.new()
	roof.mesh = _gable_roof_mesh(bw, depth, roof_h)
	roof.material_override = roof_mat
	roof.position = Vector3(0, wall_h, 0)
	root.add_child(roof)
	_gable_caps(bw, depth, wall_h, roof_h, wall_mat, root)
	for sz in [-1.0, 1.0]:
		var ez: float = float(sz) * (depth * 0.5 + 0.43)
		_box(bw + 0.72, 0.14, 0.07, Vector3(0, wall_h - 0.02, ez), beam, root)
	var ridge := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	cm.top_radius = 0.12
	cm.bottom_radius = 0.12
	cm.height = bw + 0.74
	cm.radial_segments = 12
	ridge.mesh = cm
	ridge.material_override = mats["ridge"]
	ridge.rotation_degrees = Vector3(0, 0, 90)
	ridge.position = Vector3(0, wall_h + roof_h, 0)
	root.add_child(ridge)

	# 烟囱
	var ch_x: float = bw * (0.28 if style % 2 == 0 else -0.28)
	var ch_z: float = -depth * 0.16
	var ch_y: float = wall_h + roof_h * 0.55
	_box(0.58, 1.35, 0.58, Vector3(ch_x, ch_y + 0.45, ch_z), stone, root)
	_box(0.74, 0.13, 0.74, Vector3(ch_x, ch_y + 1.18, ch_z), stone, root)

	# 门、门楣、台阶、雨棚
	var fz: float = depth * 0.5 + 0.05
	var door_x: float = -bw * 0.5 + (float(spec.get("door_offset", 0)) + 0.5)
	_box(1.22, 1.92, 0.10, Vector3(door_x, 0.96, fz), beam, root)
	_box(1.02, 1.76, 0.08, Vector3(door_x, 0.92, fz + 0.05), mats["wood"], root)
	_box(1.44, 0.16, 0.18, Vector3(door_x, 1.94, fz + 0.04), beam, root)
	_box(0.07, 0.14, 0.07, Vector3(door_x + 0.36, 0.94, fz + 0.10), mats["brass"], root)
	_box(1.56, 0.14, 0.52, Vector3(door_x, 0.07, fz + 0.28), stone, root)
	_box(1.36, 0.12, 0.24, Vector3(door_x, 0.19, fz + 0.10), stone, root)
	var awning := _box(1.9, 0.09, 0.72, Vector3(door_x, 2.12, fz + 0.32), roof_mat, root)
	awning.rotation_degrees.x = -10.0
	for sx in [-1.0, 1.0]:
		_box(0.10, 1.95, 0.10, Vector3(door_x + float(sx) * 0.84, 1.0, fz + 0.60), beam, root)

	# 窗（框、玻璃、十字棂、石窗台、百叶、花箱）
	for i in range(int(bw)):
		if absf(float(i) - float(spec.get("door_offset", 0))) < 1.2:
			continue
		if i == 0 or i == int(bw) - 1:
			continue
		if i % 2 == 1:
			var wx: float = -bw * 0.5 + float(i) + 0.5
			var wy := 1.48
			_box(1.24, 1.06, 0.10, Vector3(wx, wy, fz), beam, root)
			_box(1.04, 0.86, 0.06, Vector3(wx, wy, fz + 0.04), mats["glass"], root)
			_box(0.055, 0.86, 0.08, Vector3(wx, wy, fz + 0.075), beam, root)
			_box(1.04, 0.055, 0.08, Vector3(wx, wy + 0.08, fz + 0.075), beam, root)
			_box(1.36, 0.10, 0.22, Vector3(wx, wy - 0.56, fz + 0.06), stone, root)
			_box(0.26, 1.06, 0.05, Vector3(wx - 0.75, wy, fz + 0.02), mats["shutter"], root)
			_box(0.26, 1.06, 0.05, Vector3(wx + 0.75, wy, fz + 0.02), mats["shutter"], root)
			_box(1.14, 0.18, 0.26, Vector3(wx, wy - 0.70, fz + 0.14), mats["wood"], root)
			for fx in [-0.34, 0.0, 0.34]:
				_sphere(0.10, Vector3(wx + fx, wy - 0.54, fz + 0.16), mats["flower_red"] if fx != 0.0 else mats["flower_yel"], root)
	return root


static func _get_catalog():
	if _catalog_cache == null:
		_catalog_cache = AssetCatalogScript.new()
		_catalog_cache.load_catalog("res://data/assets/catalog.json")
	return _catalog_cache


static func _strip_proxy_nodes(node: Node) -> void:
	## GLB 内的 COL_* 碰撞代理网格不参与渲染（碰撞由地图数据 / 引擎 BuildingBody 提供）；ATT_* 空节点保留。
	for ch in node.get_children():
		if str(ch.name).begins_with("COL_"):
			node.remove_child(ch)
			ch.queue_free()
			continue
		_strip_proxy_nodes(ch)


static func _box(w: float, h: float, d: float, pos: Vector3, mat: Material, parent: Node3D) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(w, h, d)
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi


static func _sphere(r: float, pos: Vector3, mat: Material, parent: Node3D) -> MeshInstance3D:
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


static func _gable_roof_mesh(w: float, d: float, h: float) -> ArrayMesh:
	var ow := w + 0.72
	var od := d + 0.85
	var hw := ow * 0.5
	var hd := od * 0.5
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var pts := [
		Vector3(-hw, 0, -hd), Vector3(hw, 0, -hd), Vector3(hw, 0, hd), Vector3(-hw, 0, hd),
		Vector3(-hw, h, 0), Vector3(hw, h, 0),
	]
	_quad(st, [pts[4], pts[5], pts[2], pts[3]], Vector2(0, 0), Vector2(ow * 0.48, od * 0.46))
	_quad(st, [pts[0], pts[1], pts[5], pts[4]], Vector2(0, 0), Vector2(ow * 0.48, od * 0.46))
	st.generate_normals()
	return st.commit()


static func _quad(st: SurfaceTool, p: Array, uv0: Vector2, uv1: Vector2) -> void:
	_tri(st, p[0], p[1], p[2], [uv0, Vector2(uv1.x, uv0.y), uv1])
	_tri(st, p[0], p[2], p[3], [uv0, uv1, Vector2(uv0.x, uv1.y)])


static func _tri(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, uvs: Array) -> void:
	st.set_uv(uvs[0]); st.add_vertex(a)
	st.set_uv(uvs[1]); st.add_vertex(b)
	st.set_uv(uvs[2]); st.add_vertex(c)


static func _gable_caps(bw: float, depth: float, wall_h: float, roof_h: float, mat: Material, root: Node3D) -> void:
	for side in [-1.0, 1.0]:
		var x: float = float(side) * (bw * 0.5 - 0.02)
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		var a := Vector3(x, wall_h, -depth * 0.5)
		var b := Vector3(x, wall_h, depth * 0.5)
		var c := Vector3(x, wall_h + roof_h * 0.96, 0.0)
		if side > 0:
			_tri(st, a, b, c, [Vector2(0, 0), Vector2(depth * 0.5, 0), Vector2(depth * 0.25, roof_h * 0.5)])
		else:
			_tri(st, b, a, c, [Vector2(0, 0), Vector2(depth * 0.5, 0), Vector2(depth * 0.25, roof_h * 0.5)])
		st.generate_normals()
		var mi := MeshInstance3D.new()
		mi.mesh = st.commit()
		var m: StandardMaterial3D = mat.duplicate()
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
		mi.material_override = m
		root.add_child(mi)
