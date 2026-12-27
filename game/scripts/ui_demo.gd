extends Control
## 宝可梦星球 · 3号道路 UI 场景（独立场景，不依赖 3D 世界；接入世界时把同一套 GameUI 挂到 3D 场景即可）
## 包含：探索 HUD、主菜单、背包、队伍、图鉴、任务日志、世界地图、角色信息、设置与通知。
## 用法：
##   Godot --path game res://scenes/ui_demo.tscn
##   Godot --path game res://scenes/ui_demo.tscn -- --screen=inventory --lang=en --shot=out.png
##   Godot --headless --path game res://scenes/ui_demo.tscn -- --selftest
## 命令行参数（写在 -- 之后）：
##   --screen=<id>   启动后直接打开某个界面（main_menu/inventory/party/bestiary/quest_log/world_map/system_menu/settings/character）
##   --lang=<locale> 指定语言（zh_CN / en）
##   --shot=<path>   等待画面稳定后保存截图并退出
##   --selftest      运行无头自测（框架 / 导航 / 焦点 / 输入锁定 / 数据刷新），全部通过退出码 0

const GameUIScript := preload("res://ui/core/game_ui.gd")
const Registry := preload("res://ui/ui_registry.gd")
const MockData := preload("res://ui/demo/mock_game_data.gd")
const StateScript := preload("res://ui/core/ui_state.gd")
const BackdropScript := preload("res://ui/demo/demo_backdrop.gd")
const Anim := preload("res://ui/core/ui_anim.gd")
const L10n := preload("res://ui/core/ui_l10n.gd")
const UiAssets := preload("res://ui/core/ui_assets.gd")

const MOVE_SPEED := 16.0     # 地图单位 / 秒
const SPRINT_MULT := 1.8

var data = null
var ui = null
var _backdrop: Control = null
var _pos := Vector2(50, 44)
var _heading := 0.0
var _args := {}
var _last_locale := ""
var _selftest := false
var _failures := 0
var _checks := 0
var _quit_after := false


func _ready() -> void:
	name = "UIDemo"
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_parse_args()
	L10n.ensure_loaded()

	data = MockData.new()
	_pos = data.player_pos
	_heading = data.player_heading

	ui = GameUIScript.new()
	ui.name = "GameUI"
	add_child(ui)

	Registry.install(ui, data)

	_backdrop = BackdropScript.new()
	_backdrop.name = "DemoBackdrop"
	_backdrop.setup(data.map)
	_backdrop.set_player(_pos, _heading)
	ui.layers.layer("background").add_child(_backdrop)

	if _args.has("lang"):
		ui.set_locale(str(_args["lang"]))
	if _args.has("device"):
		ui.input_mgr.force_device(str(_args["device"]))
	_last_locale = ui.current_locale()

	if _selftest:
		_run_selftest()
	else:
		_run_showcase()


func _parse_args() -> void:
	for a in OS.get_cmdline_user_args():
		if a == "--selftest":
			_selftest = true
		elif a.begins_with("--shot="):
			_args["shot"] = a.substr(7)
		elif a.begins_with("--screen="):
			_args["screen"] = a.substr(9)
		elif a.begins_with("--lang="):
			_args["lang"] = a.substr(7)
		elif a.begins_with("--device="):
			_args["device"] = a.substr(9)


# ---------------------------------------------------------------------
# 探索角色占位（验证输入锁定 / 小地图联动 / 交互提示）
# ---------------------------------------------------------------------
func _process(delta: float) -> void:
	if _quit_after or ui == null:
		return
	if ui.current_locale() != _last_locale:
		_last_locale = ui.current_locale()
		if _backdrop != null:
			_backdrop.queue_redraw()

	# 只有 UI 状态允许时才响应探索操作（菜单 / 对话 / 战斗等状态由 UIManager 统一关闭）
	if ui.input_mgr.is_gameplay_input_enabled():
		var dir := Vector2(
			Input.get_axis("pp_move_left", "pp_move_right"),
			Input.get_axis("pp_move_up", "pp_move_down")
		)
		if dir.length() > 0.05:
			_step_player(dir, delta)
		if Input.is_action_just_pressed("pp_interact"):
			_do_interact()


func _step_player(dir: Vector2, delta: float) -> void:
	var speed := MOVE_SPEED
	if Input.is_action_pressed("pp_sprint"):
		speed *= SPRINT_MULT
	_pos += dir.normalized() * speed * delta
	_pos = Vector2(clampf(_pos.x, 3.0, 97.0), clampf(_pos.y, 3.0, 97.0))
	_heading = dir.normalized().angle()
	data.set_player_pos(_pos, _heading)
	if _backdrop != null:
		_backdrop.set_player(_pos, _heading)


func _do_interact() -> Dictionary:
	var res: Dictionary = data.interact()
	if bool(res.get("ok", false)):
		ui.notify(
			TranslationServer.translate(str(res.get("title_key", "HINT_INVESTIGATE"))),
			TranslationServer.translate(str(res.get("text_key", ""))),
			"", 3.0, "menu/menu_quest"
		)
	return res


# ---------------------------------------------------------------------
# 展示模式：打开指定界面 / 截图
# ---------------------------------------------------------------------
func _run_showcase() -> void:
	if _args.has("screen"):
		_screen_arg_open.call_deferred(str(_args["screen"]))
	if _args.has("shot"):
		_take_shot(str(_args["shot"]))


func _screen_arg_open(screen_id: String) -> void:
	await get_tree().process_frame
	if screen_id == "hud" or screen_id == "":
		return
	var id := StringName(screen_id)
	if id != &"main_menu":
		ui.open_ui(&"main_menu")
		await get_tree().process_frame
		await get_tree().process_frame
	ui.open_ui(id)


func _take_shot(path: String) -> void:
	await get_tree().process_frame
	# 截图前把鼠标移出 HUD 按钮区域，避免悬停态干扰截图
	var vp := get_viewport()
	if vp != null:
		vp.warp_mouse(Vector2(6.0, vp.get_visible_rect().size.y - 6.0))
	await get_tree().create_timer(0.9).timeout
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	var err := img.save_png(path)
	print("[UIDemo] shot saved: %s (err=%d)" % [path, err])
	_quit_after = true
	get_tree().quit()


# ---------------------------------------------------------------------
# 无头自测
# ---------------------------------------------------------------------
func _check(cond: bool, label: String) -> void:
	_checks += 1
	if cond:
		print("[SELFTEST] PASS  %s" % label)
	else:
		_failures += 1
		print("[SELFTEST] FAIL  %s" % label)


func _frames(n := 1) -> void:
	for i in range(n):
		await get_tree().process_frame


func _wait(sec: float) -> void:
	await get_tree().create_timer(sec).timeout


func _run_selftest() -> void:
	await _frames(3)
	_quit_after = true   # 自测期间冻结演示移动，改用 Input 动作单独验证
	await _wait(0.35)

	var hud = ui.hud
	# ---- 0. 原创美术资源 ----
	var missing := 0
	for it in data.items:
		if UiAssets.icon(str(it["icon"])) == null:
			missing += 1
	for m in data.party:
		if UiAssets.icon(str(m["icon"])) == null:
			missing += 1
	for c in data.bestiary:
		if UiAssets.icon(str(c["icon"])) == null:
			missing += 1
	for e in [
		"menu/menu_bestiary", "menu/menu_inventory", "menu/menu_party", "menu/menu_quest", "menu/menu_map", "menu/menu_system",
		"system/sys_character", "system/sys_settings", "system/sys_save", "system/sys_title",
		"categories/cat_all", "categories/cat_recovery", "categories/cat_consumable", "categories/cat_battle", "categories/cat_equipment", "categories/cat_material", "categories/cat_key",
		"elements/elem_grass", "elements/elem_fire", "elements/elem_water", "elements/elem_wind", "elements/elem_thunder", "elements/elem_rock", "elements/elem_normal",
		"map/map_town", "map/map_route", "map/map_forest", "map/map_cave", "map/map_mystery", "creatures/cr_mystery",
	]:
		if UiAssets.icon(e) == null:
			missing += 1
	_check(missing == 0, "原创 SVG 资源全部可加载（图标 / 生物 / 物品 / 分类 / 属性）")
	_check(UiAssets.avatar("player") != null, "玩家头像立绘可加载")
	_check(_has_texture(hud._player_status), "HUD 玩家状态使用立绘头像")
	_check(_has_texture(hud.get_menu_button("inventory")), "HUD 菜单栏使用原创图标")
	_check(hud.emblem_node() != null and hud.emblem_node().visible, "左下角圆形徽标已显示")
	_check(_hud_top_row_ok(hud), "右上结构：菜单图标与小地图位于同一顶行（图标在左、小地图贴右）")
	_check(absf(hud.quest_tracker_node().size.x - 398.0) < 2.0, "任务追踪正文宽度为 398px")
	_check(_quest_fits(hud), "任务说明按实际行高完整换行")
	_check(_menu_fits(hud), "六个 HUD 入口图标与中文标签完整显示")
	_check(_map_edges_visible(hud), "地图四角和南侧的箭头不会被边框或地区条遮挡")
	_check(UiAssets.hud_portrait() != null, "探索立绘资源可加载")

	# ---- 1. 初始状态 ----
	_check(ui.get_state() == StateScript.State.EXPLORATION, "初始状态为 EXPLORATION")
	_check(hud != null and hud.visible and absf(hud.modulate.a - 1.0) < 0.05, "探索 HUD 可见且完全不透明")
	_check(hud.menu_button_ids().size() == 6, "HUD 菜单栏有 6 个入口")
	_check(data.items.size() == 10 and data.party.size() == 4, "假数据已就绪（10 物品 / 4 伙伴）")
	_check(data.interaction_target_key == "" and not hud.prompt_node().visible, "初始探索态远离石碑：交互提示隐藏")
	_check(data.hints.size() == 4, "探索态操作提示来自 Input 数据（4 条：互动 / 菜单 / 镜头 / 冲刺）")
	_check(ui.input_mgr.is_gameplay_input_enabled(), "探索状态下允许角色输入")

	# ---- 2. 打开主菜单：状态 / 输入锁定 / 焦点 / HUD 弱化 ----
	ui.open_ui(&"main_menu")
	await _frames(2)
	_check(ui.get_state() == StateScript.State.MENU, "打开主菜单后状态为 MENU")
	_check(not ui.input_mgr.is_gameplay_input_enabled(), "菜单打开时角色输入被锁定")
	_check(ui.open_stack() == [&"main_menu"], "打开栈为 [main_menu]")
	await _wait(0.3)
	_check(hud.modulate.a < 0.6, "菜单打开时 HUD 被弱化（alpha=%.2f）" % hud.modulate.a)
	var mm = ui.get_screen(&"main_menu")
	_check(mm != null and mm.is_open_flag and mm.visible, "主菜单界面已显示")
	_check(mm.tile_ids() == ["bestiary", "inventory", "party", "quest_log", "world_map", "system_menu"], "主菜单六个入口顺序正确")
	_check(_focus_owner() == mm.get_tile("bestiary"), "主菜单默认焦点在第一个入口")

	# 输入锁定实测：按住右移，角色不动
	var before_pos: Vector2 = data.player_pos
	Input.action_press("pp_move_right")
	await _wait(0.18)
	Input.action_release("pp_move_right")
	_check(data.player_pos == before_pos, "菜单期间模拟移动无效（输入锁定）")

	# ---- 3. 背包：数据、使用物品、分类筛选、返回焦点恢复 ----
	var tile_inv = mm.get_tile("inventory")
	tile_inv.grab_focus()
	await _frames(1)
	tile_inv.pressed.emit()
	await _frames(2)
	_check(ui.open_stack() == [&"main_menu", &"inventory"], "从主菜单进入背包：栈 [main_menu, inventory]")
	var inv = ui.get_screen(&"inventory")
	_check(inv != null and inv.is_open_flag, "背包界面已打开")
	_check(not mm.visible and inv._dimmer.material is ShaderMaterial, "背包隐藏下层菜单并对游戏画面实时采样")
	_check(inv.item_count() == 10 and inv.selected_item_id() == "heal", "背包显示全部 10 件物品，默认选中生命恢复药")
	await _frames(1)
	_check(_focus_owner() is Button and inv.is_ancestor_of(_focus_owner()), "背包默认焦点落在物品格子上")
	# 模拟受伤（初始满血 42/42 对应参考图），验证恢复药与 HUD HP 条联动
	data.player["hp"] = 34
	data.hp_changed.emit(34, 42)
	await _frames(2)
	_check(int(hud._player_status._hp_bar.value) == 34, "模拟受伤后 HUD HP 条同步为 34/42")
	var heal_before := int(data.get_item("heal")["count"])
	inv.use_button.pressed.emit()
	await _frames(2)
	_check(int(data.player["hp"]) == 42, "使用生命恢复药后 HP 34 -> 42（数据由 Inventory 系统修改）")
	_check(int(data.get_item("heal")["count"]) == heal_before - 1, "药品数量 -1")
	_check(hud._player_status != null, "玩家状态面板存在")
	inv.use_button.pressed.emit()
	await _frames(2)
	_check(int(data.get_item("heal")["count"]) == heal_before - 1, "满血时再次使用被拒绝，不消耗药品")
	_check(_toast_count() > 0, "使用结果通过通知（Toast）反馈")
	var previous_items: Array = data.items.duplicate(true)
	inv.select_item("key_stone")
	inv.set_list_mode(true)
	await _frames(5)
	_check(inv.selected_item_id() == "key_stone" and inv._scroll.scroll_vertical > 0, "切换列表保留选中物品并滚动至最后一项")
	_check(inv.use_button.disabled, "关键物品禁用使用按钮")
	inv.toggle_sort()
	await _frames(4)
	_check(inv._slots.keys()[0] == "mat_leaf" and inv.selected_item_id() == "key_stone", "按持有量排序且保留选择")
	_check(data.items == previous_items, "整理不修改物品数据和原始顺序")
	inv.toggle_sort()
	inv.set_list_mode(false)
	await _frames(4)
	_check(inv._grid.columns == 5 and inv._grid.size.y <= inv._scroll.size.y, "五列网格完整容纳两行物品")
	inv._show_details()
	await _frames(2)
	_check(inv._expanded and inv._preview.visible and not inv._panel.visible, "物品大图使用独立焦点")
	inv._close_preview()
	_check(_focus_owner() == inv.get_default_focus(), "收起详情时回到选中的物品")
	inv.select_category("material")
	await _frames(2)
	_check(inv.item_count() == 2 and inv.selected_item_id() == "mat_fang", "切换到材料分类：2 件材料")
	_check(_focus_owner() is Button and inv.is_ancestor_of(_focus_owner()), "切换分类后焦点仍在物品格子")
	ui.close_ui(&"inventory")
	await _frames(3)
	_check(ui.open_stack() == [&"main_menu"] and ui.get_state() == StateScript.State.MENU, "关闭背包回到主菜单，状态保持 MENU")
	_check(_focus_owner() == tile_inv, "关闭背包后焦点恢复到「背包」入口")
	_check(mm.visible, "关闭背包后主菜单重新可见")

	# ---- 4. 队伍：重排 ----
	ui.open_ui(&"party")
	await _frames(2)
	var party = ui.get_screen(&"party")
	_check(party.selected_member_id() == "cr_miao" and party.detail_name_text() == TranslationServer.translate("CR_MIAO"), "队伍界面默认选中茸茸并显示详情")
	party.select_member("cr_yan")
	party.move_selected(-1)
	await _frames(2)
	_check(str(data.party[0]["id"]) == "cr_yan" and str(data.party[1]["id"]) == "cr_miao", "焰尾上移后成为队长（Party 系统数据已变）")
	_check(party.selected_member_id() == "cr_yan", "重排后仍选中被移动的成员")
	party.move_selected(1)
	await _frames(2)
	_check(str(data.party[0]["id"]) == "cr_miao", "下移后恢复原顺序")
	ui.close_top_ui()
	await _frames(2)

	# ---- 5. 图鉴：筛选 + 未发现资料隐藏 ----
	ui.open_ui(&"bestiary")
	await _frames(2)
	var best = ui.get_screen(&"bestiary")
	_check(best.entry_count() == 8, "图鉴显示全部 8 个条目")
	best.select_element("ELEM_FIRE")
	await _frames(4)
	_check(best.entry_count() == 1 and best.selected_entry_id() == "cr_yan", "火属性筛选显示焰尾")
	best._show_habitat()
	await _frames(2)
	_check(best._expanded and best._preview.visible, "已发现生物可打开栖息地插画")
	best._close_preview()
	best.select_element("ELEM_ROCK")
	await _frames(3)
	_check(best.entry_count() == 0 and best._empty_label.visible and best.detail_name_text().is_empty(), "属性筛选不暴露未发现的生物，空列表清除旧资料")
	best.select_filter("caught")
	await _frames(2)
	_check(best.entry_count() == 3, "已收集筛选 = 3 个条目")
	best.select_filter("all")
	await _frames(2)
	best.select_entry("cr_dian")
	await _frames(1)
	_check(best.detail_name_text() == TranslationServer.translate("CR_DIAN"), "已发现未收集条目显示名称")
	best.select_entry("cr_yanzai")
	await _frames(1)
	_check(best.detail_name_text() == TranslationServer.translate("BEST_UNKNOWN_NAME"), "未发现条目隐藏名称（显示 ？？？）")
	_check(best.detail_desc_text() == TranslationServer.translate("BEST_UNKNOWN_DESC"), "未发现条目隐藏描述")
	best._show_habitat()
	_check(not best._expanded, "未发现条目禁止打开栖息地")
	ui.close_top_ui()
	await _frames(2)

	# ---- 6. 任务日志：切换追踪，HUD 同步 ----
	ui.open_ui(&"quest_log")
	await _frames(2)
	var qlog = ui.get_screen(&"quest_log")
	_check(qlog.selected_quest_id() == "q_main_1", "任务日志默认选中追踪中的主线任务")
	_check(hud.quest_tracker_node().tracked_title() == TranslationServer.translate("Q_MAIN_1_TITLE"), "HUD 任务追踪显示主线任务")
	qlog.select_filter("side")
	await _frames(2)
	qlog.select_quest("q_side_1")
	await _frames(1)
	_check(qlog.track_button.disabled == false, "未追踪的支线任务「追踪」按钮可用")
	qlog.track_button.pressed.emit()
	await _frames(2)
	_check(data.tracked_quest_id == "q_side_1", "追踪任务切换为 q_side_1")
	_check(hud.quest_tracker_node().tracked_title() == TranslationServer.translate("Q_SIDE_1_TITLE"), "HUD 任务追踪同步为支线任务")
	_check(qlog.track_button.disabled == true, "已追踪任务的按钮变为「追踪中」禁用")
	data.set_tracked_quest("q_main_1")
	await _frames(2)
	ui.close_top_ui()
	await _frames(2)

	# ---- 7. 世界地图：未探索隐藏、旅行判定 ----
	ui.open_ui(&"world_map")
	await _frames(2)
	var wm = ui.get_screen(&"world_map")
	_check(wm.selected_region_id() == "route3", "世界地图默认定位到当前位置（3号道路）")
	_check(wm.region_rows().size() == 12, "世界地图有 12 个地区节点")
	_check(wm.travel_button.disabled == true, "当前位置不可传送")
	wm.select_region("mt_moon")
	await _frames(2)
	_check(wm.detail_title_text() == TranslationServer.translate("MAP_UNKNOWN_NAME") and wm.travel_button.disabled, "未探索地区显示 ？？？ 且不可传送")
	wm.select_region("pallet")
	await _frames(2)
	_check(wm.detail_title_text() == TranslationServer.translate("AREA_PALLET"), "已探索地区显示真实地名")
	_check(wm.travel_button.disabled == false, "Travel 系统判定可传送的地点按钮可用")
	# 通知栈满时新消息会替换最早的一条，直接校验目的地文案。
	var travel_message := TranslationServer.translate("MAP_TRAVEL_TOAST_FMT") % TranslationServer.translate("AREA_PALLET")
	_check(not _find_label_text(ui.layers.layer("notification"), travel_message), "传送前未显示该目的地反馈")
	wm.travel_button.pressed.emit()
	await _frames(2)
	_check(_find_label_text(ui.layers.layer("notification"), travel_message), "传送操作给出正确的目的地反馈提示（Toast）")
	ui.close_top_ui()
	await _frames(2)

	# ---- 8. 系统菜单 → 设置：减少动态效果 + 语言切换 ----
	var tile_sys = mm.get_tile("system_menu")
	tile_sys.grab_focus()
	await _frames(1)
	tile_sys.pressed.emit()
	await _frames(2)
	_check(ui.open_stack() == [&"main_menu", &"system_menu"], "系统菜单入栈")
	var sysm = ui.get_screen(&"system_menu")
	ui.open_ui(&"settings")
	await _frames(2)
	_check(ui.open_stack() == [&"main_menu", &"system_menu", &"settings"], "三层界面栈 [main_menu, system_menu, settings]")
	var st = ui.get_screen(&"settings")
	_check(Anim.reduce_motion == false, "默认开启动画")
	st.toggle_reduce_motion()
	await _frames(1)
	_check(Anim.reduce_motion == true, "减少动态效果切换为开启")
	st.toggle_reduce_motion()
	await _frames(1)
	_check(Anim.reduce_motion == false, "减少动态效果切换回关闭")
	st.toggle_language()
	await _frames(2)
	_check(ui.current_locale() == "en", "语言切换为 English")
	_check(mm.get_tile("inventory") != null and _find_label_text(mm, "Inventory"), "主菜单已即时刷新为英文（Inventory）")
	_check(hud.quest_tracker_node().tracked_title() == "To Cerulean City", "HUD 任务追踪已即时刷新为英文")
	await _frames(3)
	_check(_quest_fits(hud), "英文任务说明完整显示")
	_check(_menu_fits(hud), "英文标签按字宽扩展且不覆盖相邻入口")
	_check(data.hint_key(data.hints[2]) == ("R" if data.input_device == "pad" else "Mouse"), "镜头提示随语言和设备切换")
	_check(st.language_button_text() == "English", "设置界面语言按钮显示当前语言")
	st.toggle_language()
	await _frames(2)
	_check(ui.current_locale() == "zh_CN", "语言切回简体中文")
	_check(_find_label_text(mm, "背包"), "主菜单已刷新回中文（背包）")
	ui.close_top_ui()
	await _frames(3)
	_check(_focus_owner() is Button and sysm.is_ancestor_of(_focus_owner()), "关闭设置后焦点回到系统菜单")
	ui.close_top_ui()
	await _frames(3)
	_check(_focus_owner() == tile_sys, "关闭系统菜单后焦点恢复到「菜单」入口")
	ui.close_top_ui()
	await _frames(3)
	_check(ui.open_stack().is_empty() and ui.get_state() == StateScript.State.EXPLORATION, "关闭主菜单回到 EXPLORATION")
	_check(_focus_owner() == null, "回到探索后释放 UI 焦点")
	await _wait(0.3)
	_check(hud.visible and absf(hud.modulate.a - 1.0) < 0.05, "HUD 恢复完整显示")

	# ---- 9. 探索输入与交互 ----
	_quit_after = false
	Input.action_press("pp_move_left")
	await _wait(0.2)
	Input.action_release("pp_move_left")
	_check(data.player_pos.x < before_pos.x, "回到探索后模拟移动生效（x: %.1f -> %.1f）" % [before_pos.x, data.player_pos.x])
	_quit_after = true
	data.set_player_pos(Vector2(56, 36), 0.0)
	await _frames(2)
	_check(data.interaction_target_key == "OBJ_ANCIENT_STONE" and hud.prompt_node().visible, "走到石碑旁：交互提示出现")
	var res := _do_interact()
	await _frames(2)
	_check(bool(res.get("ok", false)) and _toast_count() > 0, "互动键触发调查并弹出通知")
	data.set_player_pos(Vector2(10, 10), 0.0)
	await _frames(2)
	_check(data.interaction_target_key == "" and not hud.prompt_node().visible, "离开石碑：交互提示消失")
	_check(data.hints.size() == 4, "离开交互对象后操作提示恢复为探索态（4 条）")
	ui.input_mgr.force_device("pad")
	await _frames(2)
	_check(data.input_device == "pad" and data.hint_key(data.hints[0]) == "A", "切换到手柄：操作提示键名变为手柄键 A")
	ui.input_mgr.force_device("kbd")
	await _frames(2)
	_check(data.input_device == "kbd" and data.hint_key(data.hints[0]) == "Z", "切回键鼠：操作提示键名变为键盘键 Z")

	# ---- 10. UIManager 其余 API：replace_ui / close_all_ui / 重复打开 ----
	ui.open_ui(&"main_menu")
	await _frames(2)
	ui.open_ui(&"inventory")
	await _frames(2)
	ui.replace_ui(&"inventory", &"settings")
	await _frames(2)
	_check(ui.open_stack() == [&"main_menu", &"settings"] and ui.get_state() == StateScript.State.MENU, "replace_ui 用设置替换背包")
	_check(not ui.is_ui_open(&"inventory") and ui.is_ui_open(&"settings"), "is_ui_open 反映替换结果")
	ui.open_ui(&"party")
	await _frames(2)
	_check(ui.open_stack().size() == 3, "继续打开队伍")
	ui.close_all_ui()
	await _frames(3)
	_check(ui.open_stack().is_empty() and ui.get_state() == StateScript.State.EXPLORATION, "close_all_ui 关闭全部界面并回到 EXPLORATION")
	_check(ui.input_mgr.is_gameplay_input_enabled(), "close_all_ui 后角色输入恢复")
	ui.open_ui(&"inventory")
	await _frames(2)
	ui.open_ui(&"party")
	await _frames(2)
	ui.open_ui(&"inventory")
	await _frames(2)
	_check(ui.open_stack() == [&"party", &"inventory"] and ui.top_ui() == &"inventory", "重复打开已打开界面会提到最前")
	ui.close_all_ui()
	await _frames(3)
	_check(ui.open_stack().is_empty(), "收尾清理完成")

	print("[SELFTEST] ===== %d checks, %d failed =====" % [_checks, _failures])
	get_tree().quit(0 if _failures == 0 else 1)


func _focus_owner() -> Control:
	var vp := get_viewport()
	if vp == null:
		return null
	return vp.gui_get_focus_owner()


func _toast_count() -> int:
	var layer: Control = ui.layers.layer("notification")
	if layer == null:
		return 0
	for ch in layer.get_children():
		if ch.name == "ToastStack":
			return ch.get_child_count()
	return 0


func _quest_fits(hud) -> bool:
	var tracker = hud.quest_tracker_node()
	var label: Label = tracker._desc_label
	return label.get_line_count() > 1 and label.get_visible_line_count() == label.get_line_count() \
		and tracker.get_global_rect().encloses(label.get_global_rect()) \
		and label.get_global_rect().end.y <= tracker._objectives.global_position.y


func _menu_fits(hud) -> bool:
	var right: float = hud.quest_tracker_node().get_global_rect().end.x
	for id in hud.menu_button_ids():
		var button: Button = hud.get_menu_button(id)
		var label: Label = button.find_children("*", "Label", true, false)[0]
		var rect := button.get_global_rect()
		if not _has_texture(button) or not rect.encloses(label.get_global_rect()) or rect.position.x < right:
			return false
		right = rect.end.x
	return right <= hud.minimap_node().global_position.x


func _map_edges_visible(hud) -> bool:
	var canvas = hud.minimap_node()._canvas
	var center: Vector2 = canvas.size * 0.5
	for pos in [Vector2.ZERO, Vector2(0, 100), Vector2(100, 100), Vector2(100, 0), Vector2(50, 100)]:
		var point: Vector2 = canvas._indicator(pos, canvas.ARROW_RADIUS)
		if point.distance_to(center) + canvas.ARROW_RADIUS > center.x - canvas.INSET + 0.01:
			return false
		if point.y + canvas.ARROW_RADIUS > canvas.VISIBLE_BOTTOM:
			return false
	return true


func _hud_top_row_ok(hud) -> bool:
	var btn: Control = hud.get_menu_button("system_menu")
	var mm: Control = hud.minimap_node()
	if btn == null or mm == null:
		return false
	var br := btn.get_global_rect()
	var mr := mm.get_global_rect()
	return absf(br.position.y - mr.position.y) < 30.0 and br.end.x <= mr.position.x + 2.0


func _has_texture(root: Node) -> bool:
	if root is TextureRect and root.texture != null:
		return true
	if "icon" in root and root.get("icon") is Texture2D:
		return true
	for ch in root.get_children():
		if _has_texture(ch):
			return true
	return false


func _find_label_text(root: Node, needle: String) -> bool:
	if root is Label and root.text == needle:
		return true
	for ch in root.get_children():
		if _find_label_text(ch, needle):
			return true
	return false
