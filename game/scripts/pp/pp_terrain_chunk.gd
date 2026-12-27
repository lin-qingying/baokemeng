extends RefCounted
## Heightfield -> ArrayMesh（规则网格拓扑 + 跨块中心差分法线 + 边界裙边）
## 离线构建产物是 16-bit 高度瓦片；运行时按 LOD stride 生成 ArrayMesh 并缓存。

const SKIRT_DEPTH := 4.0


## 纯 CPU 计算：生成指定 LOD 的地形顶点/法线/UV/索引（可在工作线程调用）
## edges 提供四邻边界高度（n/s/w/e，长度 grid），缺失时回退到自身边界采样
static func build_mesh_arrays(tile: Dictionary, cells: int, stride: int, edges: Dictionary = {}) -> Dictionary:
	var g: int = int(tile["grid"])
	var heights: PackedFloat32Array = tile["heights"]
	var n: int = cells / stride + 1
	var fstride := float(stride)
	var e_w: PackedFloat32Array = edges.get("w", PackedFloat32Array())
	var e_e: PackedFloat32Array = edges.get("e", PackedFloat32Array())
	var e_n: PackedFloat32Array = edges.get("n", PackedFloat32Array())
	var e_s: PackedFloat32Array = edges.get("s", PackedFloat32Array())

	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var uvs := PackedVector2Array()
	var idx := PackedInt32Array()
	verts.resize(n * n)
	norms.resize(n * n)
	uvs.resize(n * n)

	var k := 0
	for j in range(n):
		var lz: int = j * stride
		for i in range(n):
			var lx: int = i * stride
			var h: float = heights[lz * g + lx]
			verts[k] = Vector3(float(lx), h, float(lz))

			var hL: float
			var hR: float
			var hU: float
			var hD: float
			if lx > 0:
				hL = heights[lz * g + lx - 1]
			elif not e_w.is_empty():
				hL = e_w[lz]
			else:
				hL = heights[lz * g]
			if lx < cells:
				hR = heights[lz * g + lx + 1]
			elif not e_e.is_empty():
				hR = e_e[lz]
			else:
				hR = heights[lz * g + cells]
			if lz > 0:
				hU = heights[(lz - 1) * g + lx]
			elif not e_n.is_empty():
				hU = e_n[lx]
			else:
				hU = heights[lx]
			if lz < cells:
				hD = heights[(lz + 1) * g + lx]
			elif not e_s.is_empty():
				hD = e_s[lx]
			else:
				hD = heights[cells * g + lx]
			norms[k] = Vector3(hL - hR, 2.0 * fstride, hU - hD).normalized()
			uvs[k] = Vector2((float(lx) + 0.5) / float(g), (float(lz) + 0.5) / float(g))
			k += 1

	for j in range(n - 1):
		for i in range(n - 1):
			var a: int = j * n + i
			var b: int = a + 1
			var c: int = a + n + 1
			var d: int = a + n
			idx.append(a); idx.append(b); idx.append(c)
			idx.append(a); idx.append(c); idx.append(d)

	var res: Array = _with_skirts(verts, norms, uvs, idx, n)
	return {"verts": res[0], "norms": res[1], "uvs": res[2], "idx": res[3]}


## 主线程创建 ArrayMesh（RenderingServer 资源只在主线程创建）
static func arrays_to_mesh(a: Dictionary) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = a["verts"]
	arrays[Mesh.ARRAY_NORMAL] = a["norms"]
	arrays[Mesh.ARRAY_TEX_UV] = a["uvs"]
	arrays[Mesh.ARRAY_INDEX] = a["idx"]
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


static func build_mesh(data, cx: int, cz: int, tile: Dictionary, stride: int) -> ArrayMesh:
	var edges: Dictionary = data.read_edge_heights(cx, cz) if data.has_method("read_edge_heights") else {}
	return arrays_to_mesh(build_mesh_arrays(tile, int(data.cells), stride, edges))


static func _with_skirts(verts: PackedVector3Array, norms: PackedVector3Array,
		uvs: PackedVector2Array, idx: PackedInt32Array, n: int) -> Array:
	var out_v := verts.duplicate()
	var out_n := norms.duplicate()
	var out_uv := uvs.duplicate()
	var out_i := idx.duplicate()
	# 每条边界边：[top0, top1, 向外法线]
	var edges: Array = []
	for i in range(n - 1):
		edges.append([i, i + 1, Vector3(0, 0, -1)])  # 北边 j=0
		edges.append([(n - 1) * n + i, (n - 1) * n + i + 1, Vector3(0, 0, 1)])  # 南边
	for j in range(n - 1):
		edges.append([j * n, (j + 1) * n, Vector3(-1, 0, 0)])  # 西边 i=0
		edges.append([j * n + (n - 1), (j + 1) * n + (n - 1), Vector3(1, 0, 0)])  # 东边
	for e in edges:
		var top0: int = e[0]
		var top1: int = e[1]
		var nrm: Vector3 = e[2]
		var v0: Vector3 = out_v[top0]
		var v1: Vector3 = out_v[top1]
		var s0: int = out_v.size()
		out_v.append(Vector3(v0.x, v0.y - SKIRT_DEPTH, v0.z))
		out_n.append(nrm)
		out_uv.append(out_uv[top0])
		var s1: int = out_v.size()
		out_v.append(Vector3(v1.x, v1.y - SKIRT_DEPTH, v1.z))
		out_n.append(nrm)
		out_uv.append(out_uv[top1])
		out_i.append(top0); out_i.append(s0); out_i.append(s1)
		out_i.append(top0); out_i.append(s1); out_i.append(top1)
	return [out_v, out_n, out_uv, out_i]


## 低精度回退网格：4m 粗网格（17x17 采样），资源缺失时使用
static func build_fallback_mesh(data, cx: int, cz: int) -> ArrayMesh:
	var cells: int = data.cells
	var stride := 4
	var n: int = cells / stride + 1
	var bx: int = cx * cells
	var bz: int = cz * cells
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var uvs := PackedVector2Array()
	var idx := PackedInt32Array()
	verts.resize(n * n)
	norms.resize(n * n)
	uvs.resize(n * n)
	var fstride := float(stride)
	var k := 0
	for j in range(n):
		var lz: int = j * stride
		for i in range(n):
			var lx: int = i * stride
			var h: float = data.coarse_height_global(float(bx + lx), float(bz + lz))
			verts[k] = Vector3(float(lx), h, float(lz))
			var hL: float = data.coarse_height_global(float(bx + lx - 1), float(bz + lz))
			var hR: float = data.coarse_height_global(float(bx + lx + 1), float(bz + lz))
			var hU: float = data.coarse_height_global(float(bx + lx), float(bz + lz - 1))
			var hD: float = data.coarse_height_global(float(bx + lx), float(bz + lz + 1))
			norms[k] = Vector3(hL - hR, 2.0 * fstride, hU - hD).normalized()
			uvs[k] = Vector2((float(lx) + 0.5) / float(cells), (float(lz) + 0.5) / float(cells))
			k += 1
	for j in range(n - 1):
		for i in range(n - 1):
			var a: int = j * n + i
			var b: int = a + 1
			var c: int = a + n + 1
			var d: int = a + n
			idx.append(a); idx.append(b); idx.append(c)
			idx.append(a); idx.append(c); idx.append(d)
	var res: Array = _with_skirts(verts, norms, uvs, idx, n)
	verts = res[0]
	norms = res[1]
	uvs = res[2]
	idx = res[3]
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh
