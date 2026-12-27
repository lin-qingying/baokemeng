@tool
extends EditorPlugin
## PPWorld Editor（第一阶段最小实现）
## 提供：Spatial Inspector（Chunk 查询）、LOD / Collision / Navigation 信息查看、
## Build Manager（增量构建 / 校验）、3D 视口 Chunk 边界与导航可走性叠加显示。
## 编辑器只读写 PPWorld 源数据与构建产物，不把运行时 Mesh 当作唯一数据源。

const DATA_ROOT := "res://data/ppworld_regions/pallet_town/"
const REGION_ID := "pallet_town"
const BUILD_SCRIPT := "res://tools/ppworld_build.py"
const VERIFY_SCRIPT := "res://tools/ppworld_verify.py"
const PYTHON_ENV := "PPWORLD_PYTHON"
const PYTHON_DEFAULT := "C:/Users/lin17/AppData/Local/Programs/OfficeAce/tools/python/python.exe"

var _dock: PanelContainer
var _chunk_option: OptionButton
var _info_label: Label
var _output: TextEdit
var _bounds_check: CheckBox
var _index: Dictionary = {}
var _chunks: Array = []
var _selected := 0
var _show_bounds := false


func _enter_tree() -> void:
	_build_dock()
	add_control_to_dock(DOCK_SLOT_RIGHT_UL, _dock)
	add_tool_menu_item("PPWorld: 重新构建数据", _on_rebuild)
	add_tool_menu_item("PPWorld: 校验数据", _on_verify)
	_load_index()


func _exit_tree() -> void:
	remove_tool_menu_item("PPWorld: 重新构建数据")
	remove_tool_menu_item("PPWorld: 校验数据")
	if _dock != null:
		remove_control_from_docks(_dock)
		_dock.queue_free()


func _build_dock() -> void:
	_dock = PanelContainer.new()
	_dock.name = "PPWorld"
	var vb := VBoxContainer.new()
	_dock.add_child(vb)
	var title := Label.new()
	title.text = "PPWorld 地图引擎"
	vb.add_child(title)

	var btns := HBoxContainer.new()
	vb.add_child(btns)
	for item in [["刷新", _on_refresh], ["构建", _on_rebuild], ["校验", _on_verify]]:
		var b := Button.new()
		b.text = item[0]
		b.pressed.connect(item[1])
		btns.add_child(b)

	_chunk_option = OptionButton.new()
	_chunk_option.item_selected.connect(_on_chunk_selected)
	vb.add_child(_chunk_option)

	_bounds_check = CheckBox.new()
	_bounds_check.text = "在 3D 视图显示 Chunk 边界"
	_bounds_check.toggled.connect(_on_toggle_bounds)
	vb.add_child(_bounds_check)

	_info_label = Label.new()
	_info_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vb.add_child(_info_label)

	_output = TextEdit.new()
	_output.editable = false
	_output.custom_minimum_size = Vector2(0, 150)
	vb.add_child(_output)


func _load_index() -> void:
	_index = {}
	_chunks = []
	var txt := FileAccess.get_file_as_string(DATA_ROOT + "build/index.json")
	if txt == "":
		_info_label.text = "未找到 data/ppworld_regions/%s/build/index.json，请先执行「构建」。" % REGION_ID
		return
	var d = JSON.parse_string(txt)
	if typeof(d) != TYPE_DICTIONARY:
		_info_label.text = "index.json 解析失败。"
		return
	_index = d
	_chunks = _index.get("chunks", [])
	_chunk_option.clear()
	for c in _chunks:
		_chunk_option.add_item("%s  [%s, %s]" % [str(c["id"]), str(c["origin"][0]), str(c["origin"][1])])
	if _selected >= _chunks.size():
		_selected = 0
	if not _chunks.is_empty():
		_chunk_option.select(_selected)
	_update_info()
	update_overlays()


func _update_info() -> void:
	if _chunks.is_empty():
		return
	var c: Dictionary = _chunks[_selected]
	var counts: Dictionary = _index.get("counts", {})
	var world: Dictionary = _index.get("world", {})
	var nav_walk := int(c.get("nav_walkable", 0))
	var nav_pct := 100.0 * float(nav_walk) / float(int(world.get("grid", 65)) * int(world.get("grid", 65)))
	var he: Dictionary = world.get("height_encoding", {})
	var lines: Array = []
	lines.append("世界：%d×%d Chunk，Chunk %dm，采样间距 %sm，高度 %d-bit" % [
		int(world.get("chunks_x", 0)), int(world.get("chunks_z", 0)), int(world.get("chunk_size", 0)),
		str(world.get("sample_spacing", 1.0)), int(he.get("bits", 16))])
	lines.append("总计：%d 建筑 / %d 植被实例" % [int(counts.get("buildings", 0)), int(counts.get("vegetation_total", 0))])
	lines.append("—— 空间块 %s ——" % str(c["id"]))
	lines.append("原点 (%s, %s)，尺寸 %sm" % [str(c["origin"][0]), str(c["origin"][1]), str(c["size"])])
	lines.append("高度 %.2f .. %.2f m" % [float(c["height_min"]), float(c["height_max"])])
	lines.append("LOD 网格：%s（stride 采样）" % str(c.get("lods", [])))
	lines.append("植被实例：%d" % int(c.get("vegetation_count", 0)))
	lines.append("导航可走采样：%d（%.1f%%）" % [nav_walk, nav_pct])
	lines.append("碰撞：地形=%s / 建筑=%s / 水域=%s" % [
		str(c.get("collision", {}).get("terrain", "?")),
		str(c.get("collision", {}).get("buildings", "?")),
		str(c.get("collision", {}).get("water", "?"))])
	var objs: Dictionary = c.get("objects", {})
	lines.append("跨块对象：道路=%s 河流=%s" % [str(objs.get("roads", [])), str(objs.get("rivers", []))])
	lines.append("源文件：%s" % str(c.get("files", {}).keys()))
	_info_label.text = "\n".join(lines)


func _on_refresh() -> void:
	_load_index()
	_output.text = "已刷新索引：%d 个 Chunk" % _chunks.size()


func _on_chunk_selected(idx: int) -> void:
	_selected = idx
	_update_info()
	update_overlays()


func _on_toggle_bounds(pressed: bool) -> void:
	_show_bounds = pressed
	update_overlays()


func _python_path() -> String:
	var env := OS.get_environment(PYTHON_ENV)
	if env != "":
		return env
	if FileAccess.file_exists(PYTHON_DEFAULT):
		return PYTHON_DEFAULT
	return "python"


func _run_script(script_res: String, extra_args: Array = []) -> String:
	var script_path := ProjectSettings.globalize_path(script_res)
	var out: Array = []
	var args: Array = [script_path]
	args.append_array(extra_args)
	var code := OS.execute(_python_path(), args, out, true)
	var text := ""
	for o in out:
		text += str(o)
	_output.text = text
	return text


func _on_rebuild() -> void:
	_output.text = "正在增量构建..."
	var text := _run_script(BUILD_SCRIPT, ["--region=%s" % REGION_ID])
	_load_index()
	_output.text = text


func _on_verify() -> void:
	_output.text = "正在校验..."
	var text := _run_script(VERIFY_SCRIPT, ["--region=%s" % REGION_ID])
	_output.text = text
	_load_index()


func _forward_3d_draw_over_viewport(overlay: Control) -> void:
	if not _show_bounds or _chunks.is_empty():
		return
	var vp: SubViewport = EditorInterface.get_editor_viewport_3d()
	if vp == null:
		return
	var cam := vp.get_camera_3d()
	if cam == null:
		return
	for i in range(_chunks.size()):
		var c: Dictionary = _chunks[i]
		var ox: float = float(c["origin"][0])
		var oz: float = float(c["origin"][1])
		var sz: float = float(c["size"])
		var y: float = float(c["height_max"]) + 1.0
		var corners := [
			Vector3(ox, y, oz), Vector3(ox + sz, y, oz),
			Vector3(ox + sz, y, oz + sz), Vector3(ox, y, oz + sz),
		]
		var pts: Array = []
		var behind := false
		for p in corners:
			if cam.is_position_behind(p):
				behind = true
				break
			pts.append(cam.unproject_position(p))
		if behind or pts.size() < 4:
			continue
		var col := Color(1.0, 0.85, 0.2, 0.85) if i == _selected else Color(0.4, 0.75, 1.0, 0.35)
		for k in range(4):
			overlay.draw_line(pts[k], pts[(k + 1) % 4], col, 1.5 if i == _selected else 1.0)
		if i == _selected:
			overlay.draw_string(ThemeDB.fallback_font, pts[0] + Vector2(4, -4), str(c["id"]), HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(1, 0.9, 0.4))
