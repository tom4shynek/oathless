class_name HealthBar
extends Node2D
## Small bar above a character. Hidden at full health, appears when hurt.
## The red "recent damage" part drains a moment after the hit.

@export var health: HealthComponent
@export var width: float = 52.0
@export var height: float = 7.0
@export var fill_color: Color = Color(0.86, 0.22, 0.18)
@export var back_color: Color = Color(0.08, 0.05, 0.04, 0.75)
@export var trail_color: Color = Color(1.0, 0.85, 0.55)

var _shown: float = 1.0
var _trail: float = 1.0


func _ready() -> void:
	z_index = 20
	visible = false
	if health != null:
		health.health_changed.connect(_on_health_changed)


func _on_health_changed(current: int, maximum: int) -> void:
	_shown = float(current) / float(maxi(maximum, 1))
	visible = current < maximum and current > 0
	queue_redraw()


func _process(delta: float) -> void:
	if not visible:
		_trail = _shown
		return
	if _trail > _shown:
		_trail = move_toward(_trail, _shown, delta * 1.2)
		queue_redraw()


func _draw() -> void:
	var r: Rect2 = Rect2(-width * 0.5, -height * 0.5, width, height)
	draw_rect(r.grow(2.0), back_color)
	draw_rect(Rect2(r.position, Vector2(r.size.x * _trail, r.size.y)), trail_color)
	draw_rect(Rect2(r.position, Vector2(r.size.x * _shown, r.size.y)), fill_color)
