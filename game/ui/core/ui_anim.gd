extends RefCounted
## 统一 UI 动画：淡入 / 淡出 / 弹出 / 滑入 / Toast。
## 支持中途取消、连续切换、减少动态效果（reduce_motion）。

static var reduce_motion := false
const REDUCE_MOTION_META := "ui_anim_reduce"


static func tween_for(c: Node, key := "ui_tween") -> Tween:
	if c.has_meta(key):
		var old = c.get_meta(key)
		if old != null and old is Tween and old.is_valid():
			old.kill()
	var tw := c.create_tween()
	c.set_meta(key, tw)
	return tw


static func kill(c: Node, key := "ui_tween") -> void:
	if c.has_meta(key):
		var old = c.get_meta(key)
		if old != null and old is Tween and old.is_valid():
			old.kill()
		c.set_meta(key, null)


## 淡入：界面 / 遮罩打开
static func fade_in(c: CanvasItem, dur := 0.2, from_alpha := 0.0) -> void:
	var tw := tween_for(c, "ui_fade_tween")
	if reduce_motion or dur <= 0.0:
		c.modulate.a = 1.0
		return
	c.modulate.a = from_alpha
	tw.tween_property(c, "modulate:a", 1.0, dur).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)


## 淡出：需要调用方在结束后隐藏节点（回调由调用方处理）
static func fade_out(c: CanvasItem, dur := 0.16, from_alpha := -1.0, done: Callable = Callable()) -> void:
	var tw := tween_for(c, "ui_fade_tween")
	if reduce_motion or dur <= 0.0:
		c.modulate.a = 0.0
		if done.is_valid():
			done.call()
		return
	if from_alpha >= 0.0:
		c.modulate.a = from_alpha
	tw.tween_property(c, "modulate:a", 0.0, dur).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	if done.is_valid():
		tw.tween_callback(done)


## 缩放淡入：弹窗 / 菜单面板出现（pivot 由 _apply_pivot 在布局完成后设置）
static func pop_in(c: Control, dur := 0.22) -> void:
	var tw := tween_for(c, "ui_pop_tween")
	if reduce_motion or dur <= 0.0:
		c.modulate.a = 1.0
		c.scale = Vector2.ONE
		return
	_apply_pivot(c)
	c.modulate.a = 0.0
	c.scale = Vector2(0.96, 0.96)
	tw.set_parallel(true)
	tw.tween_property(c, "modulate:a", 1.0, dur).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_property(c, "scale", Vector2.ONE, dur).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


## 滑动淡入：对话条 / 通知等非锚定面板进入
static func slide_in(c: Control, from_offset := Vector2(0, 24), dur := 0.22) -> void:
	var tw := tween_for(c, "ui_slide_tween")
	var key := "ui_slide_base"
	if not c.has_meta(key):
		c.set_meta(key, c.position)
	var base: Vector2 = c.get_meta(key)
	if reduce_motion or dur <= 0.0:
		c.position = base
		c.modulate.a = 1.0
		return
	c.position = base + from_offset
	c.modulate.a = 0.0
	tw.set_parallel(true)
	tw.tween_property(c, "position", base, dur).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.tween_property(c, "modulate:a", 1.0, dur).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)


## Toast：淡入 → 停留 → 淡出 → 释放
static func toast_in(c: Control, hold := 2.4) -> void:
	var tw := tween_for(c, "ui_toast_tween")
	c.modulate.a = 0.0
	if reduce_motion:
		c.modulate.a = 1.0
		tw.tween_interval(hold)
		tw.tween_callback(c.queue_free)
		return
	tw.tween_property(c, "modulate:a", 1.0, 0.18).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_interval(hold)
	tw.tween_property(c, "modulate:a", 0.0, 0.25).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_callback(c.queue_free)


static func _apply_pivot(c: Control) -> void:
	if c.size.x > 0.0 and c.size.y > 0.0:
		c.pivot_offset = c.size * 0.5
	else:
		c.pivot_offset = Vector2.ZERO
		var on_resized := func() -> void:
			if is_instance_valid(c):
				c.pivot_offset = c.size * 0.5
		c.resized.connect(on_resized, CONNECT_ONE_SHOT)
