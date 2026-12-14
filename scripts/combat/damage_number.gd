class_name DamageNumber
extends Node2D
## Floating number that pops up, rises and fades. Spawned in world space.

const RISE: float = 46.0
const LIFETIME: float = 0.75

var _label: Label
var _time: float = 0.0
var _drift: float = 0.0


static func spawn(parent: Node, world_position: Vector2, amount: int, color: Color = Color(1.0, 0.92, 0.55)) -> DamageNumber:
	var number: DamageNumber = DamageNumber.new()
	number.top_level = true
	number.z_index = 40
	number.global_position = world_position
	number._drift = randf_range(-18.0, 18.0)
	var label: Label = Label.new()
	label.text = str(amount)
	label.add_theme_font_size_override("font_size", 30)
	label.add_theme_color_override("font_color", color)
	label.add_theme_color_override("font_outline_color", Color(0.12, 0.05, 0.02, 0.9))
	label.add_theme_constant_override("outline_size", 8)
	label.position = Vector2(-12, -22)
	number._label = label
	number.add_child(label)
	parent.add_child(number)
	return number


func _process(delta: float) -> void:
	_time += delta
	var t: float = _time / LIFETIME
	position += Vector2(_drift, -RISE / LIFETIME) * delta
	var pop: float = 1.0 + 0.5 * maxf(0.0, 1.0 - t * 6.0)
	scale = Vector2(pop, pop)
	modulate.a = 1.0 - maxf(0.0, t - 0.5) * 2.0
	if _time >= LIFETIME:
		queue_free()
