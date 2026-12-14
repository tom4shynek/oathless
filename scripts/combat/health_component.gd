class_name HealthComponent
extends Node
## Hit points for anything that can be hurt (player, enemies, later breakable
## objects). Knows nothing about who owns it: owners listen to the signals.

signal health_changed(current: int, maximum: int)
signal damaged(hit: HitInfo)
signal died

@export var max_health: int = 3

var current: int = 0
## While true, hits are ignored (dodge i-frames, cutscenes …).
var invulnerable: bool = false


func _ready() -> void:
	reset()


## Back to full health (optionally with a new maximum).
func reset(new_max: int = -1) -> void:
	if new_max > 0:
		max_health = new_max
	current = max_health
	health_changed.emit(current, max_health)


func is_dead() -> bool:
	return current <= 0


## Returns true when the hit was taken (not dodged, not already dead).
func apply_hit(hit: HitInfo) -> bool:
	if invulnerable or is_dead() or hit.damage <= 0:
		return false
	current = maxi(current - hit.damage, 0)
	damaged.emit(hit)
	health_changed.emit(current, max_health)
	if current == 0:
		died.emit()
	return true


func heal(amount: int) -> void:
	if is_dead() or amount <= 0:
		return
	current = mini(current + amount, max_health)
	health_changed.emit(current, max_health)
