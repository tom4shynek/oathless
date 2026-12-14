class_name SlashEffect
extends Node2D
## A quick crescent "swoosh" in front of the player when a swing becomes
## active. Drawn procedurally, squashed vertically to match the 48° camera.

@export var color: Color = Color(1.0, 0.98, 0.88, 0.9)
@export var duration: float = 0.18
@export var radius: float = 70.0
@export var thickness: float = 24.0
@export var arc_degrees: float = 140.0
## Vertical squash for the top-down perspective.
@export var squash: float = 0.72

var _combat: PlayerCombat
var _time: float = -1.0
var _direction: Vector2 = Vector2.DOWN
var _delay: float = 0.0


func _ready() -> void:
	_combat = get_parent().get_node_or_null("Combat") as PlayerCombat
	if _combat != null:
		_combat.attack_started.connect(_on_attack_started)
	z_index = 1


func _on_attack_started(direction: Vector2) -> void:
	_direction = direction
	_delay = _combat.weapon.windup * 0.8
	_time = 0.0


func _process(delta: float) -> void:
	if _time < 0.0:
		return
	_time += delta
	if _time > _delay + duration:
		_time = -1.0
	queue_redraw()


func _draw() -> void:
	if _time < _delay:
		return
	var t: float = clampf((_time - _delay) / duration, 0.0, 1.0)
	var half: float = deg_to_rad(arc_degrees) * 0.5
	var base: float = _direction.angle()
	# The visible part sweeps across the arc, then fades.
	var head: float = lerpf(-half, half, minf(t * 1.6, 1.0))
	var tail: float = lerpf(-half, half, maxf(t * 1.6 - 0.6, 0.0))
	var steps: int = 14
	var outer: PackedVector2Array = []
	var inner: PackedVector2Array = []
	for i: int in steps + 1:
		var f: float = float(i) / float(steps)
		var a: float = base + lerpf(tail, head, f)
		var w: float = thickness * sin(f * PI) + 1.0
		var dir: Vector2 = Vector2.from_angle(a)
		outer.append(Vector2(dir.x * (radius + w * 0.5), dir.y * (radius + w * 0.5) * squash) + Vector2(0, -24))
		inner.append(Vector2(dir.x * (radius - w * 0.5), dir.y * (radius - w * 0.5) * squash) + Vector2(0, -24))
	inner.reverse()
	var points: PackedVector2Array = outer + inner
	var c: Color = color
	c.a *= 1.0 - t * t
	draw_colored_polygon(points, c)
