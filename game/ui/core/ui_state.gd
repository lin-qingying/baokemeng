extends RefCounted
## 全局 UI 状态机：决定 HUD 显示策略、玩家是否可移动、UI 输入优先级。
## 状态由 UIManager 根据“当前最上层界面”和“基础状态”自动推导，界面不直接改写它。

signal state_changed(previous: int, current: int)

enum State { EXPLORATION, MENU, DIALOGUE, INTERACTION, BATTLE, CUTSCENE, LOADING }

const NAMES := {
	State.EXPLORATION: "EXPLORATION",
	State.MENU: "MENU",
	State.DIALOGUE: "DIALOGUE",
	State.INTERACTION: "INTERACTION",
	State.BATTLE: "BATTLE",
	State.CUTSCENE: "CUTSCENE",
	State.LOADING: "LOADING",
}

var current: int = State.EXPLORATION


func set_state(next: int) -> void:
	if next == current:
		return
	var prev := current
	current = next
	state_changed.emit(prev, next)


func state_name() -> String:
	return str(NAMES.get(current, "UNKNOWN"))


## 玩家角色是否可以移动 / 响应探索操作。由 GameState 统一决定，UI 不直接改角色脚本。
static func gameplay_allowed(state: int) -> bool:
	return state == State.EXPLORATION


## HUD 显示策略：full 完整 / dim 弱化 / partial 按场景局部隐藏 / hidden 隐藏
static func hud_mode(state: int) -> String:
	match state:
		State.EXPLORATION:
			return "full"
		State.MENU:
			return "dim"
		State.DIALOGUE, State.INTERACTION:
			return "partial"
		_:
			return "hidden"
