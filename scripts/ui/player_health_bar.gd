class_name PlayerHealthBar
extends Control
## The player's health on the HUD: a framed red bar with "HP x / y" that
## drains smoothly (a pale trail shows what was just lost), plus a red flash
## over the screen edges when hurt. Listens to a HealthComponent.

const BAR_SIZE: Vector2 = Vector2(300, 26)
const PAD: float = 4.0

var _fill: ColorRect
var _trail: ColorRect
var _label: Label
var _vignette: ColorRect
var _shown: float = 1.0
var _target: float = 1.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var frame: ColorRect = ColorRect.new()
	frame.color = Color(0.06, 0.05, 0.04, 0.72)
	frame.size = BAR_SIZE
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(frame)
	_trail = _rect(Color(0.95, 0.85, 0.7, 0.8))
	frame.add_child(_trail)
	_fill = _rect(Color(0.84, 0.2, 0.17))
	frame.add_child(_fill)
	_label = Label.new()
	_label.position = Vector2(10, -1)
	_label.add_theme_font_size_override("font_size", 19)
	_label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	_label.add_theme_constant_override("outline_size", 6)
	frame.add_child(_label)
	custom_minimum_size = BAR_SIZE


## Follows `health`; `vignette` (optional) is a full-screen rect to flash red.
func setup(health: HealthComponent, vignette: ColorRect = null) -> void:
	_vignette = vignette
	if _vignette:
		_vignette.color = Color(0.7, 0.05, 0.02, 0.0)
		_vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	health.health_changed.connect(_on_changed)
	health.damaged.connect(func(_hit: HitInfo) -> void: _flash())
	_on_changed(health.current, health.max_health)
	_shown = _target


func text() -> String:
	return _label.text


func _on_changed(current: int, maximum: int) -> void:
	_target = float(current) / float(maxi(maximum, 1))
	_label.text = "HP %d / %d" % [current, maximum]
	_fill.size.x = (BAR_SIZE.x - PAD * 2.0) * _target


func _process(delta: float) -> void:
	_shown = move_toward(_shown, _target, delta * 0.6) if _shown > _target else _target
	_trail.size.x = (BAR_SIZE.x - PAD * 2.0) * _shown


func _flash() -> void:
	if _vignette == null:
		return
	var tw: Tween = create_tween()
	_vignette.color.a = 0.32
	tw.tween_property(_vignette, "color:a", 0.0, 0.45)


func _rect(c: Color) -> ColorRect:
	var r: ColorRect = ColorRect.new()
	r.color = c
	r.position = Vector2(PAD, PAD)
	r.size = BAR_SIZE - Vector2(PAD, PAD) * 2.0
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r
