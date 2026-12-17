class_name TargetSelector3D
extends Node
## Auto-targeting for ranged weapons: while the item in hand has a ranged_3d
## weapon, the nearest living Enemy3D within its range_3d is the target (those
## that fight before those that would, peaceful animals last) –
## outlined, a ring at its feet, its health bar shown (Enemy3D.set_targeted).
## Sticks to the current target unless another is clearly closer (1.5 m) or
## it leaves range / dies. Nothing is marked with a melee weapon or a tool.

signal target_changed(enemy: Enemy3D)

@export var player: Player3D
@export var tools: ToolBelt
@export var stats: PlayerStats
## How much closer another enemy must be to take over.
@export var switch_margin: float = 1.5

var target: Enemy3D


func _physics_process(_delta: float) -> void:
	if not is_instance_valid(target):  # gone from the world
		target = null
	var w: WeaponDefinition = _weapon()
	var best: Enemy3D = null
	if w != null and w.ranged_3d and player != null and not player.is_dead():
		var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
		var found: Array[Enemy3D] = Enemy3D.find_in_arc(get_tree(), me, Vector2.ZERO, player.prowess.reach(w))
		if not found.is_empty():
			best = Enemy3D.worst(found)
			if _valid(target) and found.has(target) and best != target and best.threat() <= target.threat():
				var dt: float = _dist(target, me)
				if _dist(best, me) > dt - switch_margin:
					best = target
	if best != target:
		if _valid(target):
			target.set_targeted(false)
		target = best
		if target != null:
			target.set_targeted(true)
		target_changed.emit(target)


func _weapon() -> WeaponDefinition:
	var item: ItemDefinition = tools.selected_item() if tools else null
	return item.weapon if item != null else null


func _valid(e: Enemy3D) -> bool:
	return e != null and is_instance_valid(e) and not e.is_dead()


func _dist(e: Enemy3D, me: Vector2) -> float:
	return Vector2(e.global_position.x, e.global_position.z).distance_to(me)
