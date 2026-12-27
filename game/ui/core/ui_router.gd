extends RefCounted
## 界面导航历史：维护打开顺序，保证「返回」能回到上一个界面并恢复其焦点与状态。
## 例：探索 HUD -> 主菜单 -> 背包 -> 返回 -> 主菜单 -> 返回 -> 探索 HUD

signal route_changed()

var _history: Array = []  # [{ "id": StringName, "params": Dictionary }]


func push(id: StringName, params: Dictionary = {}) -> void:
	remove(id, true)
	_history.append({"id": id, "params": params})
	route_changed.emit()


func pop() -> Dictionary:
	if _history.is_empty():
		return {}
	var e: Dictionary = _history.pop_back()
	route_changed.emit()
	return e


func replace_top(id: StringName, params: Dictionary = {}) -> void:
	if not _history.is_empty():
		_history.pop_back()
	remove(id, true)
	_history.append({"id": id, "params": params})
	route_changed.emit()


func remove(id: StringName, silent := false) -> bool:
	for i in range(_history.size() - 1, -1, -1):
		if _history[i]["id"] == id:
			_history.remove_at(i)
			if not silent:
				route_changed.emit()
			return true
	return false


func clear() -> void:
	if _history.is_empty():
		return
	_history.clear()
	route_changed.emit()


func has(id: StringName) -> bool:
	return find(id) >= 0


func find(id: StringName) -> int:
	for i in range(_history.size() - 1, -1, -1):
		if _history[i]["id"] == id:
			return i
	return -1


func top_id() -> StringName:
	if _history.is_empty():
		return &""
	return _history.back()["id"]


func top_params() -> Dictionary:
	if _history.is_empty():
		return {}
	return _history.back()["params"]


func ids() -> Array:
	var out: Array = []
	for e in _history:
		out.append(e["id"])
	return out


func size() -> int:
	return _history.size()


func is_empty() -> bool:
	return _history.is_empty()
