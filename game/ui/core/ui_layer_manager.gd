extends Node
## UI 层级管理：每层一个独立 CanvasLayer，既决定显示顺序，也决定输入拦截边界。
## 层级由低到高：background < hud < interaction < menu < battle < notification < modal < debug
## 根 Control 默认 MOUSE_FILTER_IGNORE（空白处不吞点击）；具体面板自行 STOP 拦截。

const LAYERS := {
	"background": 5,
	"hud": 10,
	"interaction": 20,
	"menu": 30,
	"battle": 40,
	"notification": 50,
	"modal": 60,
	"debug": 90,
}

var _roots: Dictionary = {}


func _ready() -> void:
	for key in LAYERS.keys():
		var canvas := CanvasLayer.new()
		canvas.name = str(key).capitalize() + "Layer"
		canvas.layer = int(LAYERS[key])
		add_child(canvas)
		var root := Control.new()
		root.name = "Root"
		root.mouse_filter = Control.MOUSE_FILTER_IGNORE
		root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		canvas.add_child(root)
		_roots[key] = root


func layer_keys() -> Array:
	return LAYERS.keys()


func layer(key: String) -> Control:
	return _roots.get(key, null)


func layer_canvas(key: String) -> CanvasLayer:
	var root: Control = layer(key)
	return root.get_parent() as CanvasLayer if root != null else null
