class_name Hurtbox
extends Area2D
## The part of a character that can be hit. Attacks find hurtboxes with a
## physics shape query on the hurtbox layers and call receive_hit().
## Layers: 4 player_hurtbox, 5 enemy_hurtbox.

signal hit_received(hit: HitInfo)

@export var health: HealthComponent


func _ready() -> void:
	monitoring = false  # it is only ever *found*, it never looks for others


func receive_hit(hit: HitInfo) -> bool:
	if health == null or not monitorable:
		return false
	var taken: bool = health.apply_hit(hit)
	if taken:
		hit_received.emit(hit)
	return taken
