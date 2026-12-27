extends RefCounted
## Special Geometry 运行时构建（石拱门 / 洞穴口 / 瀑布）
## - 程序化网格 + 独立 Box 碰撞体（StaticBody3D）
## - 节点位于世界坐标（由 ChunkManager 按 Chunk 引用计数创建/释放）
## - 导航障碍在离线构建阶段已写入 PPNV（nav_blocks）


static func build(spec: Dictionary, mats: Dictionary) -> Node3D:
	var root := Node3D.new()
	root.name = "SG_" + str(spec["id"])
	root.set_meta("sg_id", str(spec["id"]))
	var pos: Array = spec["position"]
	root.position = Vector3(float(pos[0]), float(pos[1]), float(pos[2]))
	var yaw := deg_to_rad(float(spec.get("rotation_deg", 0.0)))
	root.rotation.y = yaw
	var stone: Material = mats.get("sg_stone", mats.get("stone", null))
	var dark: Material = mats.get("sg_dark", null)
	var water: Material = mats.get("waterfall", mats.get("water", null))
	var t := str(spec["type"])
	if t == "stone_arch":
		_build_arch(root, spec, stone)
	elif t == "cave_entrance":
		_build_cave(root, spec, stone, dark)
	elif t == "waterfall":
		_build_waterfall(root, spec, water)
	elif t == "wood_arch":
		if not _try_arch_model(root, spec):
			_build_wood_arch(root, spec, mats)
	elif t == "ledge":
		_build_ledge(root, spec, mats.get("ledge", stone))
	_build_collision(root, spec)
	return root


static func _try_arch_model(root: Node3D, spec: Dictionary) -> bool:
	var model_path := "res://assets/models_gl/props/wood_arch.glb"
	if not ResourceLoader.exists(model_path):
		return false
	var packed: PackedScene = load(model_path) as PackedScene
	if packed == null:
		return false
	var inst := packed.instantiate() as Node3D
	if inst == null:
		return false
	var p: Dictionary = spec.get("params", {})
	var s: float = float(p.get("post_height", 3.4)) / 3.4
	inst.name = "Model"
	inst.scale = Vector3.ONE * s
	root.add_child(inst)
	return true


static func _build_ledge(root: Node3D, spec: Dictionary, mat: Material) -> void:
	var p: Dictionary = spec.get("params", {})
	var length: float = float(p.get("length", 4.0))
	var height: float = float(p.get("height", 0.42))
	var depth: float = float(p.get("depth", 0.9))
	_box(Vector3(length, height, depth), Vector3(0.0, height * 0.5, 0.0), mat, root).name = "LedgeBody"
	_box(Vector3(length + 0.04, 0.08, depth * 0.6), Vector3(0.0, height + 0.02, -depth * 0.16), mat, root).name = "LedgeTop"


static func _build_arch(root: Node3D, spec: Dictionary, mat: Material) -> void:
	var p: Dictionary = spec.get("params", {})
	var pc: float = float(p.get("pillar_center", 2.525))
	var pw: float = float(p.get("pillar_width", 0.85))
	var ph: float = float(p.get("pillar_height", 3.3))
	var depth: float = float(p.get("depth", 1.05))
	var r_out: float = float(p.get("ring_outer", 2.95))
	var r_in: float = float(p.get("ring_inner", 2.1))
	for sx in [-1.0, 1.0]:
		var mi := _box(Vector3(pw, ph, depth), Vector3(float(sx) * pc, ph * 0.5, 0.0), mat, root)
		mi.name = "Pillar"
	var ring := _arch_ring_mesh(r_in, r_out, depth, 14)
	var rmi := MeshInstance3D.new()
	rmi.name = "ArchRing"
	rmi.mesh = ring
	rmi.material_override = mat
	rmi.position = Vector3(0.0, ph, 0.0)
	root.add_child(rmi)
	# 拱顶石
	_box(Vector3(pw * 0.9, 0.42, depth + 0.08), Vector3(0.0, ph + r_out - 0.12, 0.0), mat, root).name = "Keystone"


static func _arch_ring_mesh(r_in: float, r_out: float, depth: float, segs: int) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var hd := depth * 0.5
	for i in range(segs):
		var a0: float = PI * float(i) / float(segs)
		var a1: float = PI * float(i + 1) / float(segs)
		var c0: float = cos(a0)
		var s0: float = sin(a0)
		var c1: float = cos(a1)
		var s1: float = sin(a1)
		var o0 := Vector3(c0 * r_out, s0 * r_out, 0.0)
		var o1 := Vector3(c1 * r_out, s1 * r_out, 0.0)
		var i0 := Vector3(c0 * r_in, s0 * r_in, 0.0)
		var i1 := Vector3(c1 * r_in, s1 * r_in, 0.0)
		# 正面 / 背面
		_quad(st, o0 + Vector3(0, 0, hd), o1 + Vector3(0, 0, hd), i1 + Vector3(0, 0, hd), i0 + Vector3(0, 0, hd),
			Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))
		_quad(st, o0 + Vector3(0, 0, -hd), i0 + Vector3(0, 0, -hd), i1 + Vector3(0, 0, -hd), o1 + Vector3(0, 0, -hd),
			Vector2(0, 0), Vector2(0, 1), Vector2(1, 1), Vector2(1, 0))
		# 外弧面 / 内弧面
		_quad(st, o0 + Vector3(0, 0, hd), o0 + Vector3(0, 0, -hd), o1 + Vector3(0, 0, -hd), o1 + Vector3(0, 0, hd),
			Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))
		_quad(st, i0 + Vector3(0, 0, hd), i1 + Vector3(0, 0, hd), i1 + Vector3(0, 0, -hd), i0 + Vector3(0, 0, -hd),
			Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))
	st.generate_normals()
	return st.commit()


static func _build_wood_arch(root: Node3D, spec: Dictionary, mats: Dictionary) -> void:
	var p: Dictionary = spec.get("params", {})
	var oh: float = float(p.get("opening_half", 2.2))
	var pw: float = float(p.get("post_width", 0.5))
	var ph: float = float(p.get("post_height", 3.3))
	var bh: float = float(p.get("beam_height", 0.45))
	var depth: float = float(p.get("depth", 0.55))
	var rh: float = float(p.get("roof_height", 0.55))
	var sw: float = float(p.get("sign_width", 2.4))
	var sh: float = float(p.get("sign_height", 0.7))
	var wood: Material = mats.get("wood", mats.get("sg_stone", null))
	var dark: Material = mats.get("wood_dark", wood)
	var roof: Material = mats.get("sg_roof", dark)
	var sx_post: float = oh + pw * 0.5
	for sx in [-1.0, 1.0]:
		_box(Vector3(pw, ph, depth), Vector3(float(sx) * sx_post, ph * 0.5, 0.0), wood, root).name = "Post"
		_box(Vector3(pw + 0.16, 0.16, depth + 0.16), Vector3(float(sx) * sx_post, 0.08, 0.0), dark, root).name = "PostBase"
		_box(Vector3(pw + 0.12, 0.14, depth + 0.12), Vector3(float(sx) * sx_post, ph - 0.07, 0.0), dark, root).name = "PostCap"
	var beam_w: float = (sx_post + pw * 0.5) * 2.0 + 0.3
	_box(Vector3(beam_w, bh, depth + 0.1), Vector3(0.0, ph + bh * 0.5, 0.0), dark, root).name = "Beam"
	_box(Vector3(sw, sh, 0.10), Vector3(0.0, ph - sh * 0.5 - 0.04, depth * 0.5 + 0.09), wood, root).name = "SignBoard"
	_box(Vector3(sw + 0.16, 0.08, 0.14), Vector3(0.0, ph + 0.02, depth * 0.5 + 0.08), dark, root).name = "SignCap"
	_box(Vector3(sw + 0.16, 0.08, 0.14), Vector3(0.0, ph - sh - 0.10, depth * 0.5 + 0.08), dark, root).name = "SignSill"
	if rh > 0.01:
		for sz in [-1.0, 1.0]:
			var slope_len: float = sqrt(depth * depth * 0.62 + rh * rh)
			var rb := _box(Vector3(beam_w + 0.4, 0.10, slope_len),
				Vector3(0.0, ph + bh + rh * 0.42, float(sz) * depth * 0.34), roof, root)
			rb.name = "Roof"
			rb.rotation_degrees.x = -float(sz) * 32.0
		_box(Vector3(beam_w + 0.5, 0.10, 0.12), Vector3(0.0, ph + bh + rh * 0.86, 0.0), dark, root).name = "Ridge"


static func _build_cave(root: Node3D, spec: Dictionary, stone: Material, dark: Material) -> void:
	var p: Dictionary = spec.get("params", {})
	var ow: float = float(p.get("opening_width", 3.4))
	var oh: float = float(p.get("opening_height", 3.0))
	var fw: float = float(p.get("frame_width", 1.1))
	# 黑暗洞口
	_box(Vector3(ow, oh, 1.4), Vector3(0.0, oh * 0.5, -0.65), dark, root).name = "CaveDark"
	# 石框：两侧立柱 + 门楣 + 顶部压石
	for sx in [-1.0, 1.0]:
		_box(Vector3(fw, oh + 0.8, 1.5), Vector3(float(sx) * (ow * 0.5 + fw * 0.5), (oh + 0.8) * 0.5, 0.0), stone, root).name = "CavePillar"
	_box(Vector3(ow + fw * 2.0 + 0.3, 1.1, 1.65), Vector3(0.0, oh + 0.95, 0.0), stone, root).name = "CaveLintel"
	_box(Vector3(ow + fw * 2.0 - 0.8, 0.8, 1.3), Vector3(0.0, oh + 1.85, 0.0), stone, root).name = "CaveCap"


static func _build_waterfall(root: Node3D, spec: Dictionary, mat: Material) -> void:
	var p: Dictionary = spec.get("params", {})
	var w: float = float(p.get("width", 2.6))
	var h: float = float(p.get("height", 10.0))
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rows := 6
	for i in range(rows):
		var y0: float = h * float(i) / float(rows)
		var y1: float = h * float(i + 1) / float(rows)
		var bulge0: float = 0.18 + 0.22 * sin(float(i) / float(rows) * PI)
		var bulge1: float = 0.18 + 0.22 * sin(float(i + 1) / float(rows) * PI)
		var a := Vector3(-w * 0.5, y0, bulge0)
		var b := Vector3(w * 0.5, y0, bulge0)
		var c := Vector3(w * 0.5, y1, bulge1)
		var d := Vector3(-w * 0.5, y1, bulge1)
		var v0: float = float(i) / float(rows) * 4.0
		var v1: float = float(i + 1) / float(rows) * 4.0
		_quad(st, a, b, c, d, Vector2(0, v0), Vector2(1, v0), Vector2(1, v1), Vector2(0, v1))
	st.generate_normals()
	var mi := MeshInstance3D.new()
	mi.name = "WaterfallCurtain"
	mi.mesh = st.commit()
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(mi)
	# 底部水雾片
	var mist := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(w * 1.4, w * 0.9)
	mist.mesh = pm
	mist.material_override = mat
	mist.position = Vector3(0.0, 0.12, 0.9)
	mist.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(mist)


static func _build_collision(root: Node3D, spec: Dictionary) -> void:
	var cols: Array = spec.get("collision", [])
	if cols.is_empty():
		return
	var body := StaticBody3D.new()
	body.name = "SGBody"
	var node_pos: Vector3 = root.position
	var yaw := deg_to_rad(float(spec.get("rotation_deg", 0.0)))
	var c := cos(yaw)
	var s := sin(yaw)
	for col in cols:
		var center: Array = col["center"]
		var size: Array = col["size"]
		var dx: float = float(center[0]) - node_pos.x
		var dy: float = float(center[1]) - node_pos.y
		var dz: float = float(center[2]) - node_pos.z
		var lx: float = dx * c - dz * s
		var lz: float = dx * s + dz * c
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = Vector3(float(size[0]), float(size[1]), float(size[2]))
		cs.shape = bs
		cs.position = Vector3(lx, dy, lz)
		body.add_child(cs)
	root.add_child(body)


static func _box(size: Vector3, pos: Vector3, mat: Material, parent: Node3D) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi


static func _quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3,
		uva: Vector2, uvb: Vector2, uvc: Vector2, uvd: Vector2) -> void:
	st.set_uv(uva); st.add_vertex(a)
	st.set_uv(uvb); st.add_vertex(b)
	st.set_uv(uvc); st.add_vertex(c)
	st.set_uv(uva); st.add_vertex(a)
	st.set_uv(uvc); st.add_vertex(c)
	st.set_uv(uvd); st.add_vertex(d)
