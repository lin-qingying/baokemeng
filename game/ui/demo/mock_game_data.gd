extends RefCounted
## 数据门面（当前为内置示例数据）：在 Inventory / Party / Quest / Bestiary / WorldMap / Travel / Interaction
## 正式系统接入之前，为 UI 提供与正式系统一致的接口、信号与词条 key。
## 约定：UI 只读这里的数据、只通过这里的方法发起操作；正式系统接入后保持同一套方法与信号即可平滑替换。
## 所有可显示文本都用词条 key，由 TranslationServer 翻译。

signal hp_changed(current: int, maximum: int)
signal level_changed(level: int)
signal status_changed(status_key: String)
signal money_changed(money: int)
signal items_changed()
signal item_used(item: Dictionary)
signal party_changed()
signal quests_changed()
signal tracked_quest_changed(quest: Dictionary)
signal bestiary_changed()
signal player_moved(pos: Vector2, heading: float)
signal region_changed(region: Dictionary)
signal interaction_changed(target_key: String, actions: Array)
signal hints_changed()

const PARTY_LIMIT := 6
const ITEM_CATEGORIES := ["all", "recovery", "consumable", "battle", "equipment", "material", "key"]
const CATEGORY_KEYS := {
	"all": "CAT_ALL",
	"recovery": "CAT_RECOVERY",
	"consumable": "CAT_CONSUMABLE",
	"battle": "CAT_BATTLE",
	"equipment": "CAT_EQUIPMENT",
	"material": "CAT_MATERIAL",
	"key": "CAT_KEY",
}

var player: Dictionary = {}
var items: Array = []
var party: Array = []
var quests: Array = []
var tracked_quest_id := ""
var bestiary: Array = []
var regions: Array = []
var region_links: Array = []
var current_region_id := "route3"
var map: Dictionary = {}
var player_pos := Vector2(49, 48)
var player_heading := -PI * 0.5
var interaction_target_key := ""
var interaction_actions: Array = []
var hints: Array = []
## 当前输入设备（"kbd" 键鼠 / "pad" 手柄）：HUD 按键提示按它选择键名
var input_device := "kbd"


func _init() -> void:
	_build_player()
	_build_items()
	_build_party()
	_build_quests()
	_build_bestiary()
	_build_regions()
	_build_map()
	_refresh_hints()
	_update_interaction()


# =====================================================================
# 玩家
# =====================================================================
func _build_player() -> void:
	player = {
		"name_key": "HUD_PLAYER_NAME",
		"glyph": "星",
		"level": 12,
		"hp": 42,
		"max_hp": 42,
		"exp": 1280,
		"exp_max": 2000,
		"status_key": "",
		"money": 1280,
		"stats": [
			{"key": "STAT_HP", "value": 42},
			{"key": "STAT_ATK", "value": 28},
			{"key": "STAT_DEF", "value": 22},
			{"key": "STAT_SPD", "value": 25},
			{"key": "STAT_LUK", "value": 9},
		],
		"equipment": ["eq_branch", "eq_cloak"],
	}


func player_display_name() -> String:
	return TranslationServer.translate(str(player["name_key"]))


func set_status(status_key: String) -> void:
	if str(player["status_key"]) == status_key:
		return
	player["status_key"] = status_key
	status_changed.emit(status_key)
	hp_changed.emit(int(player["hp"]), int(player["max_hp"]))


# =====================================================================
# 背包（Inventory System 占位）
# =====================================================================
func _build_items() -> void:
	items = [
		{"id": "heal", "icon": "items/item_heal", "name_key": "ITEM_HEAL", "desc_key": "ITEM_HEAL_DESC", "glyph": "药", "color": "success", "cat": "recovery", "count": 5, "usable": true, "heal": 20, "sell": 20},
		{"id": "heal_hi", "icon": "items/item_heal_hi", "name_key": "ITEM_HEAL_HI", "desc_key": "ITEM_HEAL_HI_DESC", "glyph": "药", "color": "success", "cat": "recovery", "count": 1, "usable": true, "heal": 50, "sell": 50},
		{"id": "berry", "icon": "items/item_berry", "name_key": "ITEM_BERRY", "desc_key": "ITEM_BERRY_DESC", "glyph": "果", "color": "accent", "cat": "consumable", "count": 3, "usable": true, "heal": 10, "sell": 8},
		{"id": "energy", "icon": "items/item_energy", "name_key": "ITEM_ENERGY", "desc_key": "ITEM_ENERGY_DESC", "glyph": "饮", "color": "accent", "cat": "consumable", "count": 2, "usable": false, "sell": 15},
		{"id": "smoke", "icon": "items/item_smoke", "name_key": "ITEM_SMOKE", "desc_key": "ITEM_SMOKE_DESC", "glyph": "烟", "color": "sky", "cat": "battle", "count": 2, "usable": false, "sell": 30},
		{"id": "eq_branch", "icon": "items/item_eq_branch", "name_key": "ITEM_EQ_BRANCH", "desc_key": "ITEM_EQ_BRANCH_DESC", "glyph": "杖", "color": "primary", "cat": "equipment", "count": 1, "usable": false, "sell": 120},
		{"id": "eq_cloak", "icon": "items/item_eq_cloak", "name_key": "ITEM_EQ_CLOAK", "desc_key": "ITEM_EQ_CLOAK_DESC", "glyph": "篷", "color": "primary", "cat": "equipment", "count": 1, "usable": false, "sell": 150},
		{"id": "mat_fang", "icon": "items/item_mat_fang", "name_key": "ITEM_MAT_FANG", "desc_key": "ITEM_MAT_FANG_DESC", "glyph": "牙", "color": "ink", "cat": "material", "count": 4, "usable": false, "sell": 12},
		{"id": "mat_leaf", "icon": "items/item_mat_leaf", "name_key": "ITEM_MAT_LEAF", "desc_key": "ITEM_MAT_LEAF_DESC", "glyph": "叶", "color": "secondary", "cat": "material", "count": 7, "usable": false, "sell": 5},
		{"id": "key_stone", "icon": "items/item_key_stone", "name_key": "ITEM_KEY_STONE", "desc_key": "ITEM_KEY_STONE_DESC", "glyph": "钥", "color": "accent_dark", "cat": "key", "count": 1, "usable": false, "sell": 0},
	]


func get_items(cat := "all") -> Array:
	var out: Array = []
	for it in items:
		if int(it["count"]) <= 0:
			continue
		if cat == "all" or str(it["cat"]) == cat:
			out.append(it)
	return out


func get_item(id: String) -> Dictionary:
	for it in items:
		if str(it["id"]) == id:
			return it
	return {}


## 使用物品：返回 {ok, healed, reason}；规则由 Inventory / Character 系统决定，UI 只展示结果
func use_item(id: String) -> Dictionary:
	var it := get_item(id)
	if it.is_empty():
		return {"ok": false, "reason": "missing"}
	if not bool(it.get("usable", false)):
		return {"ok": false, "reason": "unusable"}
	if int(it["count"]) <= 0:
		return {"ok": false, "reason": "empty"}
	var heal := int(it.get("heal", 0))
	if heal > 0 and int(player["hp"]) >= int(player["max_hp"]):
		return {"ok": false, "reason": "full"}
	var healed := 0
	if heal > 0:
		var before := int(player["hp"])
		player["hp"] = mini(int(player["max_hp"]), before + heal)
		healed = int(player["hp"]) - before
		hp_changed.emit(int(player["hp"]), int(player["max_hp"]))
	it["count"] = int(it["count"]) - 1
	items_changed.emit()
	item_used.emit(it)
	return {"ok": true, "healed": healed, "item": it}


# =====================================================================
# 队伍（Party System 占位）
# =====================================================================
func _build_party() -> void:
	party = [
		{
			"id": "cr_miao", "icon": "creatures/cr_miao", "name_key": "CR_MIAO", "glyph": "茸", "color": "primary",
			"elem_key": "ELEM_GRASS", "elem_color": "primary",
			"level": 12, "hp": 34, "max_hp": 42, "exp": 640, "exp_max": 1000, "status_key": "",
			"trait_key": "TRAIT_LEAF_GUARD", "nature_key": "NATURE_GENTLE", "bond": 3,
			"skills": [
				{"name_key": "SK_VINE_WHIP", "elem_key": "ELEM_GRASS", "elem_color": "primary", "power": 40},
				{"name_key": "SK_RAZOR_LEAF", "elem_key": "ELEM_GRASS", "elem_color": "primary", "power": 55},
				{"name_key": "SK_GROWTH", "elem_key": "ELEM_GRASS", "elem_color": "primary", "power": 0},
				{"name_key": "SK_TACKLE", "elem_key": "ELEM_NORMAL", "elem_color": "ink_faint", "power": 35},
			],
		},
		{
			"id": "cr_yan", "icon": "creatures/cr_yan", "name_key": "CR_YAN", "glyph": "焰", "color": "accent",
			"elem_key": "ELEM_FIRE", "elem_color": "danger",
			"level": 11, "hp": 38, "max_hp": 46, "exp": 420, "exp_max": 900, "status_key": "",
			"trait_key": "TRAIT_BLAZE_BODY", "nature_key": "NATURE_BRAVE", "bond": 2,
			"skills": [
				{"name_key": "SK_EMBER", "elem_key": "ELEM_FIRE", "elem_color": "danger", "power": 40},
				{"name_key": "SK_SCRATCH", "elem_key": "ELEM_NORMAL", "elem_color": "ink_faint", "power": 35},
				{"name_key": "SK_CHARGE", "elem_key": "ELEM_FIRE", "elem_color": "danger", "power": 0},
			],
		},
		{
			"id": "cr_shui", "icon": "creatures/cr_shui", "name_key": "CR_SHUI", "glyph": "泡", "color": "sky",
			"elem_key": "ELEM_WATER", "elem_color": "sky",
			"level": 10, "hp": 41, "max_hp": 44, "exp": 300, "exp_max": 800, "status_key": "",
			"trait_key": "TRAIT_WET_SKIN", "nature_key": "NATURE_CALM", "bond": 2,
			"skills": [
				{"name_key": "SK_WATER_BALL", "elem_key": "ELEM_WATER", "elem_color": "sky", "power": 40},
				{"name_key": "SK_BUBBLE", "elem_key": "ELEM_WATER", "elem_color": "sky", "power": 30},
				{"name_key": "SK_SLAP", "elem_key": "ELEM_NORMAL", "elem_color": "ink_faint", "power": 35},
			],
		},
		{
			"id": "cr_feng", "icon": "creatures/cr_feng", "name_key": "CR_FENG", "glyph": "铃", "color": "secondary",
			"elem_key": "ELEM_WIND", "elem_color": "secondary",
			"level": 9, "hp": 12, "max_hp": 30, "exp": 210, "exp_max": 700, "status_key": "STATUS_POISON",
			"trait_key": "TRAIT_TAILWIND", "nature_key": "NATURE_LIVELY", "bond": 1,
			"skills": [
				{"name_key": "SK_WIND_BLADE", "elem_key": "ELEM_WIND", "elem_color": "secondary", "power": 45},
				{"name_key": "SK_LIGHT_FEATHER", "elem_key": "ELEM_WIND", "elem_color": "secondary", "power": 0},
				{"name_key": "SK_HUM", "elem_key": "ELEM_NORMAL", "elem_color": "ink_faint", "power": 0},
			],
		},
	]


func get_member(id: String) -> Dictionary:
	for m in party:
		if str(m["id"]) == id:
			return m
	return {}


## 调整队伍顺序（delta = -1 上移 / +1 下移），返回新的下标
func move_party_member(index: int, delta: int) -> int:
	var to := clampi(index + delta, 0, party.size() - 1)
	if to == index or index < 0 or index >= party.size():
		return index
	var m = party[index]
	party.remove_at(index)
	party.insert(to, m)
	party_changed.emit()
	return to


# =====================================================================
# 任务（Quest System 占位）
# =====================================================================
func _build_quests() -> void:
	quests = [
		{
			"id": "q_main_1", "kind": "main", "title_key": "Q_MAIN_1_TITLE", "desc_key": "Q_MAIN_1_DESC",
			"giver_key": "Q_MAIN_1_GIVER", "reward_key": "Q_MAIN_1_REWARD",
			"objectives": [{"text_key": "Q_MAIN_1_OBJ1", "current": 0, "target": 1}],
		},
		{
			"id": "q_side_1", "kind": "side", "title_key": "Q_SIDE_1_TITLE", "desc_key": "Q_SIDE_1_DESC",
			"giver_key": "Q_SIDE_1_GIVER", "reward_key": "Q_SIDE_1_REWARD",
			"objectives": [{"text_key": "Q_SIDE_1_OBJ1", "current": 0, "target": 1}],
		},
		{
			"id": "q_side_2", "kind": "side", "title_key": "Q_SIDE_2_TITLE", "desc_key": "Q_SIDE_2_DESC",
			"giver_key": "Q_SIDE_2_GIVER", "reward_key": "Q_SIDE_2_REWARD",
			"objectives": [{"text_key": "Q_SIDE_2_OBJ1", "current": 0, "target": 2}],
		},
		{
			"id": "q_done_1", "kind": "done", "title_key": "Q_DONE_1_TITLE", "desc_key": "Q_DONE_1_DESC",
			"giver_key": "Q_DONE_1_GIVER", "reward_key": "Q_DONE_1_REWARD",
			"objectives": [{"text_key": "Q_DONE_1_OBJ1", "current": 1, "target": 1}],
		},
	]
	tracked_quest_id = "q_main_1"


func get_quests(filter := "all") -> Array:
	var out: Array = []
	for q in quests:
		if filter == "all" or str(q["kind"]) == filter:
			out.append(q)
	return out


func get_quest(id: String) -> Dictionary:
	for q in quests:
		if str(q["id"]) == id:
			return q
	return {}


func get_tracked_quest() -> Dictionary:
	return get_quest(tracked_quest_id)


func is_quest_tracked(id: String) -> bool:
	return tracked_quest_id == id


## 设置追踪任务：只有进行中的任务（main / side）可以被追踪
func set_tracked_quest(id: String) -> bool:
	var q := get_quest(id)
	if q.is_empty() or str(q["kind"]) == "done":
		return false
	if tracked_quest_id == id:
		return true
	tracked_quest_id = id
	quests_changed.emit()
	tracked_quest_changed.emit(q)
	return true


# =====================================================================
# 图鉴（Creature / Bestiary System 占位）
# =====================================================================
func _build_bestiary() -> void:
	bestiary = [
		{"id": "cr_miao", "icon": "creatures/cr_miao", "no": "001", "name_key": "CR_MIAO", "glyph": "茸", "color": "primary", "elem_key": "ELEM_GRASS", "elem_color": "primary", "habitat_key": "HAB_ROUTE3_GRASS", "status": "caught", "desc_key": "CR_MIAO_DESC"},
		{"id": "cr_yan", "icon": "creatures/cr_yan", "no": "002", "name_key": "CR_YAN", "glyph": "焰", "color": "accent", "elem_key": "ELEM_FIRE", "elem_color": "danger", "habitat_key": "HAB_PEWTER", "status": "caught", "desc_key": "CR_YAN_DESC"},
		{"id": "cr_shui", "icon": "creatures/cr_shui", "no": "003", "name_key": "CR_SHUI", "glyph": "泡", "color": "sky", "elem_key": "ELEM_WATER", "elem_color": "sky", "habitat_key": "HAB_CERULEAN_BAY", "status": "caught", "desc_key": "CR_SHUI_DESC"},
		{"id": "cr_feng", "icon": "creatures/cr_feng", "no": "004", "name_key": "CR_FENG", "glyph": "铃", "color": "secondary", "elem_key": "ELEM_WIND", "elem_color": "secondary", "habitat_key": "HAB_ROUTE3_FOREST", "status": "seen", "desc_key": "CR_FENG_DESC"},
		{"id": "cr_dian", "icon": "creatures/cr_dian", "no": "005", "name_key": "CR_DIAN", "glyph": "电", "color": "accent", "elem_key": "ELEM_THUNDER", "elem_color": "accent", "habitat_key": "HAB_ROUTE1", "status": "seen", "desc_key": "CR_DIAN_DESC"},
		{"id": "cr_yanzai", "icon": "creatures/cr_yanzai", "no": "006", "name_key": "CR_YANZAI", "glyph": "岩", "color": "ink_soft", "elem_key": "ELEM_ROCK", "elem_color": "ink_soft", "habitat_key": "", "status": "unknown", "desc_key": "CR_YANZAI_DESC"},
		{"id": "cr_lian", "icon": "creatures/cr_lian", "no": "007", "name_key": "CR_LIAN", "glyph": "莲", "color": "secondary", "elem_key": "ELEM_WATER", "elem_color": "sky", "habitat_key": "", "status": "unknown", "desc_key": "CR_LIAN_DESC"},
		{"id": "cr_xing", "icon": "creatures/cr_xing", "no": "008", "name_key": "CR_XING", "glyph": "绒", "color": "accent", "elem_key": "ELEM_NORMAL", "elem_color": "ink_faint", "habitat_key": "", "status": "unknown", "desc_key": "CR_XING_DESC"},
	]


func get_bestiary(filter := "all") -> Array:
	var out: Array = []
	for e in bestiary:
		var st := str(e["status"])
		if filter == "all":
			out.append(e)
		elif filter == "seen" and st != "unknown":
			out.append(e)
		elif filter == "caught" and st == "caught":
			out.append(e)
	return out


func get_creature(id: String) -> Dictionary:
	for e in bestiary:
		if str(e["id"]) == id:
			return e
	return {}


func bestiary_counts() -> Dictionary:
	var seen := 0
	var caught := 0
	for e in bestiary:
		if str(e["status"]) != "unknown":
			seen += 1
		if str(e["status"]) == "caught":
			caught += 1
	return {"seen": seen, "caught": caught, "total": bestiary.size()}


# =====================================================================
# 世界地图 / 地区（World Map + Travel System 占位）
# =====================================================================
func _build_regions() -> void:
	regions = [
		{"id": "pallet", "name_key": "AREA_PALLET", "pos": Vector2(110, 540), "kind": "town", "icon": "map/map_town", "unlocked": true, "explored": 100, "travel": "ok", "intro_key": "AREA_PALLET_INTRO", "quest_key": ""},
		{"id": "route1", "name_key": "AREA_ROUTE1", "pos": Vector2(155, 470), "kind": "route", "icon": "map/map_route", "unlocked": true, "explored": 100, "travel": "locked", "intro_key": "AREA_ROUTE1_INTRO", "quest_key": ""},
		{"id": "viridian", "name_key": "AREA_VIRIDIAN", "pos": Vector2(195, 390), "kind": "town", "icon": "map/map_town", "unlocked": true, "explored": 80, "travel": "locked", "intro_key": "AREA_VIRIDIAN_INTRO", "quest_key": ""},
		{"id": "route2", "name_key": "AREA_ROUTE2", "pos": Vector2(235, 315), "kind": "route", "icon": "map/map_route", "unlocked": true, "explored": 90, "travel": "locked", "intro_key": "AREA_ROUTE2_INTRO", "quest_key": ""},
		{"id": "forest", "name_key": "AREA_FOREST", "pos": Vector2(280, 245), "kind": "forest", "icon": "map/map_forest", "unlocked": true, "explored": 65, "travel": "locked", "intro_key": "AREA_FOREST_INTRO", "quest_key": ""},
		{"id": "pewter", "name_key": "AREA_PEWTER", "pos": Vector2(330, 170), "kind": "town", "icon": "map/map_town", "unlocked": true, "explored": 70, "travel": "locked", "intro_key": "AREA_PEWTER_INTRO", "quest_key": ""},
		{"id": "route3", "name_key": "AREA_ROUTE3", "pos": Vector2(450, 175), "kind": "route", "icon": "map/map_route", "unlocked": true, "explored": 35, "travel": "current", "intro_key": "AREA_ROUTE3_INTRO", "quest_key": "Q_SIDE_1_TITLE"},
		{"id": "mt_moon", "name_key": "AREA_MT_MOON", "pos": Vector2(575, 180), "kind": "cave", "icon": "map/map_cave", "unlocked": false, "explored": 0, "travel": "locked", "intro_key": "AREA_MT_MOON_INTRO", "quest_key": ""},
		{"id": "route4", "name_key": "AREA_ROUTE4", "pos": Vector2(680, 190), "kind": "route", "icon": "map/map_route", "unlocked": false, "explored": 0, "travel": "locked", "intro_key": "AREA_ROUTE4_INTRO", "quest_key": ""},
		{"id": "cerulean", "name_key": "AREA_CERULEAN", "pos": Vector2(795, 195), "kind": "town", "icon": "map/map_town", "unlocked": false, "explored": 0, "travel": "locked", "intro_key": "AREA_CERULEAN_INTRO", "quest_key": "Q_MAIN_1_TITLE"},
		{"id": "route24", "name_key": "AREA_ROUTE24", "pos": Vector2(875, 145), "kind": "route", "icon": "map/map_route", "unlocked": false, "explored": 0, "travel": "locked", "intro_key": "AREA_ROUTE24_INTRO", "quest_key": ""},
		{"id": "route25", "name_key": "AREA_ROUTE25", "pos": Vector2(930, 82), "kind": "route", "icon": "map/map_route", "unlocked": false, "explored": 0, "travel": "locked", "intro_key": "AREA_ROUTE25_INTRO", "quest_key": ""},
	]
	region_links = [
		["pallet", "route1"], ["route1", "viridian"], ["viridian", "route2"], ["route2", "forest"],
		["forest", "pewter"], ["pewter", "route3"], ["route3", "mt_moon"], ["mt_moon", "route4"],
		["route4", "cerulean"], ["cerulean", "route24"], ["route24", "route25"],
	]


func get_region(id: String) -> Dictionary:
	for r in regions:
		if str(r["id"]) == id:
			return r
	return {}


func current_region() -> Dictionary:
	return get_region(current_region_id)


func region_display_name(id: String) -> String:
	var r := get_region(id)
	if r.is_empty() or not bool(r["unlocked"]):
		return TranslationServer.translate("MAP_UNKNOWN_NAME")
	return TranslationServer.translate(str(r["name_key"]))


## 快速旅行（Travel System 占位规则）：只有已解锁的城镇可以传送，当前位置不可传送
func can_travel(id: String) -> String:
	var r := get_region(id)
	if r.is_empty():
		return "none"
	return str(r["travel"])


func try_travel(id: String) -> bool:
	if can_travel(id) != "ok":
		return false
	return true


# =====================================================================
# 小地图 / 占位场景数据（路线 3）
# =====================================================================
func _build_map() -> void:
	var road_main := PackedVector2Array([
		Vector2(6, 96), Vector2(14, 86), Vector2(22, 76), Vector2(30, 68), Vector2(38, 60),
		Vector2(46, 52), Vector2(52, 45), Vector2(58, 38), Vector2(66, 31), Vector2(74, 24),
		Vector2(84, 17), Vector2(96, 10),
	])
	var road_branch := PackedVector2Array([
		Vector2(30, 68), Vector2(38, 72), Vector2(48, 76), Vector2(60, 78),
	])
	map = {
		"bounds": Rect2(0, 0, 100, 100),
		"roads": [
			{"pts": road_main, "width": 5.0, "main": true},
			{"pts": road_branch, "width": 3.0, "main": false},
		],
		"water": [{"pos": Vector2(79, 58), "radius": 13.0}],
		"areas": [
			{"rect": Rect2(6, 66, 15, 9)},
			{"rect": Rect2(32, 44, 17, 10)},
			{"rect": Rect2(54, 58, 14, 8)},
			{"rect": Rect2(68, 12, 14, 8)},
		],
		"buildings": [
			Rect2(21, 71, 3.4, 2.6), Rect2(25, 69, 4.0, 3.0), Rect2(69, 25, 3.6, 2.8),
			Rect2(73.5, 21.5, 4.4, 3.2), Rect2(45, 47, 3.0, 2.4),
		],
		"trees": PackedVector2Array([
			Vector2(8, 12), Vector2(16, 20), Vector2(25, 14), Vector2(34, 20), Vector2(44, 12),
			Vector2(54, 18), Vector2(63, 11), Vector2(72, 9), Vector2(9, 30), Vector2(18, 36),
			Vector2(27, 32), Vector2(36, 38), Vector2(45, 31), Vector2(64, 46), Vector2(10, 44),
			Vector2(17, 52), Vector2(26, 50), Vector2(12, 58), Vector2(60, 52), Vector2(94, 46),
			Vector2(90, 58), Vector2(68, 66), Vector2(74, 78), Vector2(58, 84), Vector2(42, 90),
			Vector2(80, 88), Vector2(90, 84), Vector2(95, 92), Vector2(66, 92), Vector2(8, 70),
			Vector2(16, 82), Vector2(26, 92),
		]),
		"markers": [
			{"pos": Vector2(89, 13), "kind": "quest"},
			{"pos": Vector2(41, 58), "kind": "npc"},
			{"pos": Vector2(56, 36), "kind": "landmark"},
		],
		"landmark": {"pos": Vector2(56, 36), "radius": 11.0, "target_key": "OBJ_ANCIENT_STONE"},
	}


func set_player_pos(pos: Vector2, heading: float) -> void:
	var clamped := Vector2(clampf(pos.x, 2.0, 98.0), clampf(pos.y, 2.0, 98.0))
	player_pos = clamped
	player_heading = heading
	player_moved.emit(player_pos, player_heading)
	_update_interaction()


func _update_interaction() -> void:
	var lm: Dictionary = map.get("landmark", {})
	var new_key := ""
	var new_actions: Array = []
	if not lm.is_empty():
		var lp: Vector2 = lm["pos"]
		if player_pos.distance_to(lp) <= float(lm["radius"]):
			new_key = str(lm["target_key"])
			new_actions = [
				{"kbd": "Z", "pad": "A", "key": "HINT_INVESTIGATE"},
				{"kbd": "Esc", "pad": "B", "key": "HINT_CANCEL"},
			]
	if new_key != interaction_target_key:
		interaction_target_key = new_key
		interaction_actions = new_actions
		interaction_changed.emit(interaction_target_key, interaction_actions)
		_refresh_hints()


func set_interaction(target_key: String, actions: Array) -> void:
	if target_key == interaction_target_key:
		return
	interaction_target_key = target_key
	interaction_actions = actions.duplicate(true)
	interaction_changed.emit(interaction_target_key, interaction_actions)
	_refresh_hints()


func interact() -> Dictionary:
	if interaction_target_key == "":
		return {"ok": false}
	return {"ok": true, "text_key": "INTERACT_STONE_TEXT", "title_key": "HINT_INVESTIGATE"}


func _refresh_hints() -> void:
	if interaction_target_key != "":
		var h: Array = []
		for a in interaction_actions:
			h.append({"kbd": str(a.get("kbd", "")), "pad": str(a.get("pad", "")), "key": str(a["key"])})
		h.append({"kbd": "Tab", "pad": "Y", "key": "HINT_MENU"})
		hints = h
	else:
		hints = [
			{"kbd": "Z", "pad": "A", "key": "HINT_INTERACT"},
			{"kbd": "Tab", "pad": "Y", "key": "HINT_MENU"},
			{"kbd": "HUD_MOUSE", "pad": "R", "key": "HINT_CAMERA"},
			{"kbd": "Shift", "pad": "ZL", "key": "HINT_SPRINT"},
		]
	hints_changed.emit()


## 输入设备切换：当前键名选择（手柄 A / 键鼠 Z）
func hint_key(entry: Dictionary) -> String:
	if input_device == "pad":
		return str(entry.get("pad", ""))
	return TranslationServer.translate(str(entry["kbd"]))


func set_input_device(dev: String) -> void:
	if dev == input_device:
		return
	input_device = dev
	hints_changed.emit()


## 属性图标资源（原创 SVG）：ELEM_GRASS -> "elements/elem_grass"
func element_icon(elem_key: String) -> String:
	return "elements/elem_" + elem_key.replace("ELEM_", "").to_lower()
