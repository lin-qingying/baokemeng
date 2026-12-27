extends RefCounted
## 连续矢量源（道路 / 河流 / 湖泊 / 海洋）采样与按 Chunk 裁切生成渲染片段
## - 道路支持 surface 段：dirt / stone_paved / stone_bridge / wood_bridge / tunnel
## - 隧道段生成石壁、拱顶与洞口框；石桥生成石护栏
## - 湖泊多边形按 Chunk 矩形裁切并三角化；海洋按海平面生成 Chunk 水面片
## 采样规则与 tools/ppworld_build.py 的 sample_polyline 一致（0.5m 步长）。


static func sample_polyline(points: Array, step: float = 0.5) -> Dictionary:
	var pts: Array = []
	for p in points:
		if typeof(p) == TYPE_VECTOR2:
			pts.append(p)
		else:
			pts.append(Vector2(float(p[0]), float(p[1])))
	var samples: Array = []
	var cum := 0.0
	for i in range(pts.size() - 1):
		var a: Vector2 = pts[i]
		var b: Vector2 = pts[i + 1]
		var seg := a.distance_to(b)
		if seg <= 0.0001:
			continue
		var n: int = maxi(1, int(ceil(seg / step)))
		for k in range(n):
			var u := float(k) / float(n)
			samples.append({"pos": a.lerp(b, u), "s": cum + seg * u, "t": 0.0, "tangent": Vector2(1, 0)})
		cum += seg
	if pts.size() > 0:
		samples.append({"pos": pts[pts.size() - 1], "s": cum, "t": 0.0, "tangent": Vector2(1, 0)})
	var total: float = maxf(cum, 0.001)
	var count := samples.size()
	for i in range(count):
		var prev_p: Vector2 = samples[maxi(0, i - 1)]["pos"]
		var next_p: Vector2 = samples[mini(count - 1, i + 1)]["pos"]
		var tan := next_p - prev_p
		if tan.length_squared() > 1e-8:
			tan = tan.normalized()
		else:
			tan = Vector2(1, 0)
		samples[i]["tangent"] = tan
		samples[i]["t"] = float(samples[i]["s"]) / total
	return {"samples": samples, "length": total}


static func river_level(t: float, river: Dictionary) -> float:
	var wl: Dictionary = river["water_level"]
	return float(wl["base"]) + float(wl["gain"]) * pow(clampf(1.0 - t, 0.0, 1.0), float(wl["power"]))


static func river_half_width(t: float, river: Dictionary) -> float:
	var hw: Dictionary = river["half_width"]
	return float(hw["downstream"]) + float(hw["source_extra"]) * pow(clampf(1.0 - t, 0.0, 1.0), float(hw["power"]))


## 道路在弧长 s 处的桥面权重 (0=贴地, 1=桥面)
static func _bridge_weight(s: float, bridge: Dictionary) -> float:
	if bridge.is_empty():
		return 0.0
	var s0: float = float(bridge["s0"])
	var s1: float = float(bridge["s1"])
	var ramp := 2.5
	if s <= s0 - ramp or s >= s1 + ramp:
		return 0.0
	if s < s0 + 0.5:
		return smoothstep(s0 - ramp, s0 + 0.5, s)
	if s > s1 - 0.5:
		return 1.0 - smoothstep(s1 - 0.5, s1 + ramp, s)
	return 1.0


static func road_y(data, sample: Dictionary, bridge: Dictionary) -> float:
	var p: Vector2 = sample["pos"]
	var y: float = data.sample_height_world(p.x, p.y) + 0.07
	if not bridge.is_empty():
		var w: float = _bridge_weight(float(sample["s"]), bridge)
		if w > 0.0:
			var deck_y: float = float(bridge["water_level_at_cross"]) + float(bridge["deck_above_water"])
			y = lerpf(y, deck_y, w)
	return y


## 道路弧长 s 处的 surface 名称
static func road_surface_at(road: Dictionary, s: float) -> String:
	var bridge = road.get("bridge", null)
	if bridge != null:
		if s >= float(bridge["s0"]) - 0.35 and s <= float(bridge["s1"]) + 0.35:
			return str(bridge.get("surface", "wood_bridge"))
	for seg in road.get("surface_segments", []):
		if s >= float(seg["s0"]) and s <= float(seg["s1"]):
			return str(seg["surface"])
	return str(road.get("surface", "dirt"))


static func _surface_key(surface: String) -> String:
	match surface:
		"stone_paved", "stone_bridge":
			return "stone"
		"wood_bridge":
			return "wood"
		"tunnel":
			return "tunnel"
		_:
			return "dirt"


static func _new_surf() -> Dictionary:
	return {"v": [], "n": [], "uv": [], "i": []}


static func _append_quad(surf: Dictionary, p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3,
		nrm: Vector3, uv0: Vector2, uv1: Vector2, uv2: Vector2, uv3: Vector2) -> void:
	var base: int = surf["v"].size()
	surf["v"].append(p0); surf["v"].append(p1); surf["v"].append(p2); surf["v"].append(p3)
	for _k in range(4):
		surf["n"].append(nrm)
	surf["uv"].append(uv0); surf["uv"].append(uv1); surf["uv"].append(uv2); surf["uv"].append(uv3)
	var idx: Array = surf["i"]
	idx.append(base); idx.append(base + 2); idx.append(base + 1)
	idx.append(base); idx.append(base + 3); idx.append(base + 2)


static func _append_quad_auto(surf: Dictionary, p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3,
		uv0: Vector2, uv1: Vector2, uv2: Vector2, uv3: Vector2) -> void:
	var nrm: Vector3 = (p1 - p0).cross(p3 - p0)
	if nrm.length_squared() > 1e-10:
		nrm = nrm.normalized()
	else:
		nrm = Vector3.UP
	_append_quad(surf, p0, p1, p2, p3, nrm, uv0, uv1, uv2, uv3)


static func _append_oriented_box(surf: Dictionary, center: Vector3, perp: Vector2, tan: Vector2,
		half_perp: float, half_up: float, half_tan: float, uv_scale: float = 1.0) -> void:
	var up := Vector3.UP
	var p := Vector3(perp.x, 0.0, perp.y) * half_perp
	var t := Vector3(tan.x, 0.0, tan.y) * half_tan
	var u := up * half_up
	var c := center
	# 8 个角点
	var a0 := c - p - t - u
	var a1 := c + p - t - u
	var a2 := c + p + t - u
	var a3 := c - p + t - u
	var b0 := c - p - t + u
	var b1 := c + p - t + u
	var b2 := c + p + t + u
	var b3 := c - p + t + u
	var s: float = uv_scale
	# 底面/顶面
	_append_quad_auto(surf, a0, a1, a2, a3, Vector2(0, 0), Vector2(s, 0), Vector2(s, s), Vector2(0, s))
	_append_quad_auto(surf, b0, b1, b2, b3, Vector2(0, 0), Vector2(s, 0), Vector2(s, s), Vector2(0, s))
	# 四个侧面
	_append_quad_auto(surf, a0, a1, b1, b0, Vector2(0, 0), Vector2(s, 0), Vector2(s, s), Vector2(0, s))
	_append_quad_auto(surf, a1, a2, b2, b1, Vector2(0, 0), Vector2(s, 0), Vector2(s, s), Vector2(0, s))
	_append_quad_auto(surf, a2, a3, b3, b2, Vector2(0, 0), Vector2(s, 0), Vector2(s, s), Vector2(0, s))
	_append_quad_auto(surf, a3, a0, b0, b3, Vector2(0, 0), Vector2(s, 0), Vector2(s, s), Vector2(0, s))


static func _commit_surf(mesh: ArrayMesh, surf: Dictionary) -> void:
	if surf["v"].is_empty():
		return
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = PackedVector3Array(surf["v"])
	arrays[Mesh.ARRAY_NORMAL] = PackedVector3Array(surf["n"])
	arrays[Mesh.ARRAY_TEX_UV] = PackedVector2Array(surf["uv"])
	var tangents := PackedFloat32Array()
	tangents.resize(surf["v"].size() * 4)
	for k in range(surf["v"].size()):
		tangents[k * 4] = 1.0
		tangents[k * 4 + 1] = 0.0
		tangents[k * 4 + 2] = 0.0
		tangents[k * 4 + 3] = 1.0
	arrays[Mesh.ARRAY_TANGENT] = tangents
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array(surf["i"])
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)


static func build_road_fragment(data, road: Dictionary, samples: Array, cx: int, cz: int,
		mats: Dictionary) -> Dictionary:
	var width: float = float(road["width"])
	var half: float = width * 0.5
	var bridge: Dictionary = {}
	if road.get("bridge", null) != null:
		bridge = road["bridge"]
	var tunnel: Dictionary = {}
	if road.get("tunnel", null) != null:
		tunnel = road["tunnel"]
	var surf_map := {
		"dirt": _new_surf(), "stone": _new_surf(), "wood": _new_surf(), "tunnel": _new_surf(),
	}
	var has_bridge := false
	var has_tunnel := false

	for i in range(samples.size() - 1):
		var a: Dictionary = samples[i]
		var b: Dictionary = samples[i + 1]
		var pa: Vector2 = a["pos"]
		var pb: Vector2 = b["pos"]
		var mid: Vector2 = (pa + pb) * 0.5
		var chunk: Vector2i = data.world_to_chunk(mid.x, mid.y)
		if chunk.x != cx or chunk.y != cz:
			continue
		var ta: Vector2 = a["tangent"]
		var tb: Vector2 = b["tangent"]
		var perp_a := Vector2(-ta.y, ta.x)
		var perp_b := Vector2(-tb.y, tb.x)
		var ya: float = road_y(data, a, bridge)
		var yb: float = road_y(data, b, bridge)
		var smid: float = (float(a["s"]) + float(b["s"])) * 0.5
		var surface: String = road_surface_at(road, smid)
		var key: String = _surface_key(surface)
		var surf: Dictionary = surf_map[key]
		var la := Vector3(pa.x - perp_a.x * half, ya, pa.y - perp_a.y * half)
		var ra := Vector3(pa.x + perp_a.x * half, ya, pa.y + perp_a.y * half)
		var lb := Vector3(pb.x - perp_b.x * half, yb, pb.y - perp_b.y * half)
		var rb := Vector3(pb.x + perp_b.x * half, yb, pb.y + perp_b.y * half)
		var va: float = float(a["s"]) * 0.5
		var vb: float = float(b["s"]) * 0.5
		_append_quad(surf, la, ra, rb, lb, Vector3.UP,
			Vector2(0.0, va), Vector2(1.0, va), Vector2(1.0, vb), Vector2(0.0, vb))

		var is_bridge: bool = surface == "stone_bridge" or surface == "wood_bridge"
		if is_bridge:
			has_bridge = true
			var rail_h: float = float(bridge.get("rail_height", 0.95 if surface == "stone_bridge" else 0.85))
			if surface == "stone_bridge":
				var thick := 0.28
				for side in [-1.0, 1.0]:
					var off_in: float = float(side) * (half + 0.02)
					var off_out: float = float(side) * (half + 0.02 + thick)
					var a_in_b := Vector3(pa.x + perp_a.x * off_in, ya, pa.y + perp_a.y * off_in)
					var a_in_t := Vector3(pa.x + perp_a.x * off_in, ya + rail_h, pa.y + perp_a.y * off_in)
					var b_in_b := Vector3(pb.x + perp_b.x * off_in, yb, pb.y + perp_b.y * off_in)
					var b_in_t := Vector3(pb.x + perp_b.x * off_in, yb + rail_h, pb.y + perp_b.y * off_in)
					var a_out_b := Vector3(pa.x + perp_a.x * off_out, ya, pa.y + perp_a.y * off_out)
					var a_out_t := Vector3(pa.x + perp_a.x * off_out, ya + rail_h, pa.y + perp_a.y * off_out)
					var b_out_b := Vector3(pb.x + perp_b.x * off_out, yb, pb.y + perp_b.y * off_out)
					var b_out_t := Vector3(pb.x + perp_b.x * off_out, yb + rail_h, pb.y + perp_b.y * off_out)
					var n_in := Vector3(-perp_a.x * float(side), 0.0, -perp_a.y * float(side))
					var n_out := Vector3(perp_a.x * float(side), 0.0, perp_a.y * float(side))
					_append_quad(surf, a_in_b, a_in_t, b_in_t, b_in_b, n_in,
						Vector2(0, va), Vector2(0.3, va), Vector2(0.3, vb), Vector2(0, vb))
					_append_quad(surf, a_out_b, a_out_t, b_out_t, b_out_b, n_out,
						Vector2(0, va), Vector2(0.3, va), Vector2(0.3, vb), Vector2(0, vb))
					_append_quad(surf, a_in_t, a_out_t, b_out_t, b_in_t, Vector3.UP,
						Vector2(0, va), Vector2(0.4, va), Vector2(0.4, vb), Vector2(0, vb))
			else:
				for side in [-1.0, 1.0]:
					var off: float = float(side) * (half + 0.10)
					var a0 := Vector3(pa.x + perp_a.x * off, ya, pa.y + perp_a.y * off)
					var a1 := Vector3(pa.x + perp_a.x * off, ya + rail_h, pa.y + perp_a.y * off)
					var b0 := Vector3(pb.x + perp_b.x * off, yb, pb.y + perp_b.y * off)
					var b1 := Vector3(pb.x + perp_b.x * off, yb + rail_h, pb.y + perp_b.y * off)
					var nrm := Vector3(perp_a.x * float(side), 0.0, perp_a.y * float(side))
					_append_quad(surf, a0, a1, b1, b0, nrm,
						Vector2(0.0, va * 2.0), Vector2(0.0, va * 2.0), Vector2(0.0, vb * 2.0), Vector2(0.0, vb * 2.0))

		if not tunnel.is_empty() and surface == "tunnel":
			has_tunnel = true
			var thalf: float = float(tunnel.get("half_width", 2.6))
			var wall_h := 1.9
			var arch_rise: float = maxf(float(tunnel.get("height", 3.2)) - wall_h, 0.6)
			var tsurf: Dictionary = surf_map["tunnel"]
			# 侧墙（内表面）
			for side in [-1.0, 1.0]:
				var a_b := Vector3(pa.x + perp_a.x * thalf * float(side), ya, pa.y + perp_a.y * thalf * float(side))
				var a_t := a_b + Vector3(0, wall_h, 0)
				var b_b := Vector3(pb.x + perp_b.x * thalf * float(side), yb, pb.y + perp_b.y * thalf * float(side))
				var b_t := b_b + Vector3(0, wall_h, 0)
				var nrm := Vector3(-perp_a.x * float(side), 0.0, -perp_a.y * float(side))
				_append_quad(tsurf, a_b, a_t, b_t, b_b, nrm,
					Vector2(0.0, va * 0.8), Vector2(1.0, va * 0.8), Vector2(1.0, vb * 0.8), Vector2(0.0, vb * 0.8))
			# 拱顶（5 点折线近似半椭圆）
			var seg_arch := 4
			for k in range(seg_arch):
				var ang0: float = PI * float(k) / float(seg_arch)
				var ang1: float = PI * float(k + 1) / float(seg_arch)
				var off0: float = -thalf * cos(ang0)
				var off1: float = -thalf * cos(ang1)
				var rise0: float = arch_rise * sin(ang0)
				var rise1: float = arch_rise * sin(ang1)
				var a0 := Vector3(pa.x + perp_a.x * off0, ya + wall_h + rise0, pa.y + perp_a.y * off0)
				var a1 := Vector3(pa.x + perp_a.x * off1, ya + wall_h + rise1, pa.y + perp_a.y * off1)
				var b0 := Vector3(pb.x + perp_b.x * off0, yb + wall_h + rise0, pb.y + perp_b.y * off0)
				var b1 := Vector3(pb.x + perp_b.x * off1, yb + wall_h + rise1, pb.y + perp_b.y * off1)
				_append_quad_auto(tsurf, a0, a1, b1, b0,
					Vector2(float(k) / float(seg_arch), va * 0.8), Vector2(float(k + 1) / float(seg_arch), va * 0.8),
					Vector2(float(k + 1) / float(seg_arch), vb * 0.8), Vector2(float(k) / float(seg_arch), vb * 0.8))

	# 隧道洞口框（两端）
	if not tunnel.is_empty():
		var s0: float = float(tunnel["s0"])
		var s1: float = float(tunnel["s1"])
		var thalf: float = float(tunnel.get("half_width", 2.6))
		var th: float = float(tunnel.get("height", 3.2))
		var tsurf2: Dictionary = surf_map["tunnel"]
		for end_s in [s0, s1]:
			var smp: Dictionary = _sample_nearest(samples, end_s)
			var p2: Vector2 = smp["pos"]
			var chunk2: Vector2i = data.world_to_chunk(p2.x, p2.y)
			if chunk2.x != cx or chunk2.y != cz:
				continue
			var tan2: Vector2 = smp["tangent"]
			var perp2 := Vector2(-tan2.y, tan2.x)
			var y2: float = road_y(data, smp, bridge)
			for side in [-1.0, 1.0]:
				var c := Vector3(p2.x + perp2.x * (thalf + 0.38) * float(side), y2 + (th + 0.45) * 0.5,
					p2.y + perp2.y * (thalf + 0.38) * float(side))
				_append_oriented_box(tsurf2, c, perp2, tan2, 0.38, (th + 0.45) * 0.5, 0.32)
			var c_top := Vector3(p2.x, y2 + th + 0.5, p2.y)
			_append_oriented_box(tsurf2, c_top, perp2, tan2, thalf + 0.8, 0.4, 0.34)

	var any := false
	for k in surf_map.keys():
		if not surf_map[k]["v"].is_empty():
			any = true
	if not any:
		return {"mesh": null, "has_bridge": false, "has_tunnel": false, "materials": [], "surface_keys": []}
	var mesh := ArrayMesh.new()
	var materials: Array = []
	var keys: Array = []
	for k in ["dirt", "stone", "wood", "tunnel"]:
		var sf: Dictionary = surf_map[k]
		if sf["v"].is_empty():
			continue
		_commit_surf(mesh, sf)
		materials.append(mats.get(k, mats.get("dirt", null)))
		keys.append(k)
	return {"mesh": mesh, "has_bridge": has_bridge, "has_tunnel": has_tunnel,
		"materials": materials, "surface_keys": keys}


static func _sample_nearest(samples: Array, s: float) -> Dictionary:
	var best: Dictionary = samples[0]
	var best_d := 1e18
	for smp in samples:
		var d: float = absf(float(smp["s"]) - s)
		if d < best_d:
			best_d = d
			best = smp
	return best


static func build_river_fragment(data, river: Dictionary, samples: Array, cx: int, cz: int) -> ArrayMesh:
	var surf := _new_surf()
	for i in range(samples.size() - 1):
		var a: Dictionary = samples[i]
		var b: Dictionary = samples[i + 1]
		var pa: Vector2 = a["pos"]
		var pb: Vector2 = b["pos"]
		var mid: Vector2 = (pa + pb) * 0.5
		var chunk: Vector2i = data.world_to_chunk(mid.x, mid.y)
		if chunk.x != cx or chunk.y != cz:
			continue
		var ta: Vector2 = a["tangent"]
		var tb: Vector2 = b["tangent"]
		var perp_a := Vector2(-ta.y, ta.x)
		var perp_b := Vector2(-tb.y, tb.x)
		var ha: float = river_half_width(float(a["t"]), river)
		var hb: float = river_half_width(float(b["t"]), river)
		var ya: float = river_level(float(a["t"]), river) + 0.03
		var yb: float = river_level(float(b["t"]), river) + 0.03
		var la := Vector3(pa.x - perp_a.x * ha, ya, pa.y - perp_a.y * ha)
		var ra := Vector3(pa.x + perp_a.x * ha, ya, pa.y + perp_a.y * ha)
		var lb := Vector3(pb.x - perp_b.x * hb, yb, pb.y - perp_b.y * hb)
		var rb := Vector3(pb.x + perp_b.x * hb, yb, pb.y + perp_b.y * hb)
		var va: float = float(a["s"]) * 0.12
		var vb: float = float(b["s"]) * 0.12
		_append_quad(surf, la, ra, rb, lb, Vector3.UP,
			Vector2(0.0, va), Vector2(1.0, va), Vector2(1.0, vb), Vector2(0.0, vb))
	if surf["v"].is_empty():
		return null
	var mesh := ArrayMesh.new()
	_commit_surf(mesh, surf)
	return mesh


# ---------------------------------------------------------------------------
# 湖泊 / 海洋水面片
# ---------------------------------------------------------------------------
static func _clip_edge(poly: PackedVector2Array, axis: int, bound: float, keep_greater: bool) -> PackedVector2Array:
	var out := PackedVector2Array()
	var n := poly.size()
	if n == 0:
		return out
	for i in range(n):
		var a: Vector2 = poly[i]
		var b: Vector2 = poly[(i + 1) % n]
		var va: float = a.x if axis == 0 else a.y
		var vb: float = b.x if axis == 0 else b.y
		var ina: bool = (va >= bound) if keep_greater else (va <= bound)
		var inb: bool = (vb >= bound) if keep_greater else (vb <= bound)
		if ina:
			out.append(a)
		if ina != inb:
			var denom: float = vb - va
			if absf(denom) > 1e-9:
				var t: float = (bound - va) / denom
				out.append(a.lerp(b, t))
	return out


static func clip_polygon_rect(poly: PackedVector2Array, minx: float, minz: float, maxx: float, maxz: float) -> PackedVector2Array:
	var p := _clip_edge(poly, 0, minx, true)
	p = _clip_edge(p, 0, maxx, false)
	p = _clip_edge(p, 1, minz, true)
	p = _clip_edge(p, 1, maxz, false)
	return p


static func build_lake_fragment(data, lake: Dictionary, cx: int, cz: int) -> ArrayMesh:
	var poly: PackedVector2Array = lake.get("poly", PackedVector2Array())
	if poly.size() < 3:
		return null
	var origin: Vector2 = data.chunk_origin(cx, cz)
	var size: float = float(data.chunk_size)
	var clipped: PackedVector2Array = clip_polygon_rect(poly, origin.x, origin.y, origin.x + size, origin.y + size)
	if clipped.size() < 3:
		return null
	var tris: PackedInt32Array = Geometry2D.triangulate_polygon(clipped)
	if tris.is_empty():
		return null
	var level: float = float(lake["water_level"]) + 0.03
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var uvs := PackedVector2Array()
	for p in clipped:
		verts.append(Vector3(p.x, level, p.y))
		norms.append(Vector3.UP)
		uvs.append(Vector2(p.x * 0.18, p.y * 0.18))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = tris
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


static func build_sea_fragment(data, cx: int, cz: int) -> ArrayMesh:
	var origin: Vector2 = data.chunk_origin(cx, cz)
	var size: float = float(data.chunk_size)
	var y: float = float(data.sea_level) + 0.03
	var surf := _new_surf()
	var x0 := origin.x
	var z0 := origin.y
	var x1 := origin.x + size
	var z1 := origin.y + size
	var p0 := Vector3(x0, y, z0)
	var p1 := Vector3(x1, y, z0)
	var p2 := Vector3(x1, y, z1)
	var p3 := Vector3(x0, y, z1)
	_append_quad(surf, p0, p1, p2, p3, Vector3.UP,
		Vector2(x0 * 0.12, z0 * 0.12), Vector2(x1 * 0.12, z0 * 0.12),
		Vector2(x1 * 0.12, z1 * 0.12), Vector2(x0 * 0.12, z1 * 0.12))
	var mesh := ArrayMesh.new()
	_commit_surf(mesh, surf)
	return mesh
