class_name StatusEffects
extends Node
## What lingers on the player after a hit: poison (eats health a point at a
## time) and webs, roots or cold (walks slower or not at all). Hits bring them
## in HitInfo; the owner multiplies its speed by speed_scale().

signal changed

## Seconds between two points of poison.
const POISON_STEP: float = 0.8

@export var health: HealthComponent

## Share of the poison that does not take (0..1).
var poison_resistance: float = 0.0

var poison_left: int = 0
var slow_left: float = 0.0
var _slow: float = 1.0
var _poison_time: float = 0.0


func take(hit: HitInfo) -> void:
	var dose: int = roundi(hit.poison * (1.0 - clampf(poison_resistance, 0.0, 1.0)))
	if dose > 0:
		poison_left = maxi(poison_left, dose)
	if hit.slow_time > 0.0:
		_slow = minf(hit.slow_scale, _slow if slow_left > 0.0 else 1.0)
		slow_left = maxf(slow_left, hit.slow_time)
	if hit.poison > 0 or hit.slow_time > 0.0:
		changed.emit()


func clear() -> void:
	poison_left = 0
	slow_left = 0.0
	changed.emit()


func speed_scale() -> float:
	return _slow if slow_left > 0.0 else 1.0


func _physics_process(delta: float) -> void:
	if slow_left > 0.0:
		slow_left -= delta
		if slow_left <= 0.0:
			changed.emit()
	if poison_left <= 0:
		return
	_poison_time += delta
	if _poison_time < POISON_STEP:
		return
	_poison_time = 0.0
	poison_left -= 1
	if health != null and not health.is_dead():
		var tick: HitInfo = HitInfo.new(1)
		tick.lingering = true
		health.apply_hit(tick)
	if poison_left <= 0:
		changed.emit()
