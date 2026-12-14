class_name ResourceDrop
extends Area2D
## A physical item lying in the world (a piece of wood, a stone).
## Pops out in a little arc, rests with a gentle bob, and once a
## PickupCollector notices it, flies to it and is collected.
## Layer 7 (pickups); it never looks for anything itself.

const POP_TIME: float = 0.45
const POP_HEIGHT: float = 46.0
## Seconds after landing before it can be picked up (lets the player see it).
const PICKUP_DELAY: float = 0.25
const ATTRACT_ACCEL: float = 2800.0
const COLLECT_DISTANCE: float = 18.0
## Icons are scaled to fit this size.
const ICON_SIZE: float = 52.0

@export var item: ItemDefinition
@export var amount: int = 1

var _age: float = 0.0
var _landed: bool = true
var _collector: Node2D
var _speed: float = 0.0
var _collected: bool = false
var _bob_phase: float = 0.0

@onready var _sprite: Sprite2D = $Sprite
@onready var _shadow: Sprite2D = $Shadow


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_bob_phase = randf() * TAU
	if item != null and item.icon != null:
		_sprite.texture = item.icon
		var size: Vector2 = item.icon.get_size()
		var fit: float = ICON_SIZE / maxf(size.x, size.y)
		_sprite.scale = Vector2(fit, fit)


## Fly from `from` to `to` in a small hop (both world positions).
func launch(from: Vector2, to: Vector2) -> void:
	global_position = from
	_landed = false
	var tween: Tween = create_tween()
	tween.tween_property(self, "global_position", to, POP_TIME).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.parallel().tween_method(_set_hop, 0.0, 1.0, POP_TIME)
	tween.tween_callback(func() -> void:
		_landed = true
		_age = 0.0)


func can_be_collected() -> bool:
	return _landed and not _collected and _collector == null and _age >= PICKUP_DELAY


func attract(collector: Node2D) -> void:
	_collector = collector


func _set_hop(t: float) -> void:
	_sprite.position.y = -4.0 * POP_HEIGHT * t * (1.0 - t)


func _physics_process(delta: float) -> void:
	_age += delta
	if _collector == null or not is_instance_valid(_collector):
		_collector = null
		if _landed:
			_sprite.position.y = -3.0 - sin(_age * 3.0 + _bob_phase) * 2.5
		return
	var target: Vector2 = _collector.global_position + Vector2(0.0, -10.0)
	var to_target: Vector2 = target - global_position
	_speed += ATTRACT_ACCEL * delta
	if to_target.length() <= maxf(COLLECT_DISTANCE, _speed * delta):
		_collect()
		return
	global_position += to_target.normalized() * _speed * delta
	_sprite.position.y = move_toward(_sprite.position.y, -12.0, delta * 60.0)
	_shadow.modulate.a = move_toward(_shadow.modulate.a, 0.0, delta * 4.0)


func _collect() -> void:
	if _collected:
		return
	if _collector.has_method("collect") and not _collector.call("collect", self):
		_drop_back()  # no room: fall back onto the ground
		return
	_collected = true
	queue_free()


func _drop_back() -> void:
	_collector = null
	_speed = 0.0
	_age = 0.0
	_shadow.modulate.a = 0.75
	var away: Vector2 = Vector2.from_angle(randf() * TAU) * 40.0
	launch(global_position, global_position + away)
