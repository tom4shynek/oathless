class_name Interactor
extends Area2D
## The player's reach for E: picks the nearest enabled Interactable inside its
## shape (mask: layer 9). The HUD shows `target`'s prompt.

signal target_changed(target: Interactable)
## Emitted after an interactable was used (HUD opens the crafting window).
signal interacted(target: Interactable)

var target: Interactable


func _physics_process(_delta: float) -> void:
	var best: Interactable = null
	var best_distance: float = INF
	for area: Area2D in get_overlapping_areas():
		var candidate: Interactable = area as Interactable
		if candidate == null or not candidate.enabled:
			continue
		var distance: float = candidate.global_position.distance_to(global_position)
		if distance < best_distance:
			best_distance = distance
			best = candidate
	if best != target:
		target = best
		target_changed.emit(target)


## Uses the current target. Returns false if nothing is in reach.
func try_interact() -> bool:
	if target == null or not is_instance_valid(target):
		return false
	target.interact(owner if owner != null else get_parent())
	interacted.emit(target)
	return true


## Distance to an interactable (crafting window closes when you walk away).
func distance_to(node: Node2D) -> float:
	return global_position.distance_to(node.global_position)
