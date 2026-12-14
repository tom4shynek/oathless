class_name FlickerLight
extends PointLight2D
## Fire-like light: energy and size wobble with layered noise.

@export var base_energy: float = 0.9
@export var flicker_amount: float = 0.22
@export var speed: float = 9.0

var _time: float = 0.0
var _base_scale: float = 1.0


func _ready() -> void:
	_time = randf() * 10.0
	_base_scale = texture_scale


func _process(delta: float) -> void:
	_time += delta
	var wave: float = sin(_time * speed) * 0.5 + sin(_time * speed * 2.31 + 1.3) * 0.3 + randf_range(-0.2, 0.2)
	energy = base_energy + wave * flicker_amount
	texture_scale = _base_scale * (1.0 + wave * 0.03)
