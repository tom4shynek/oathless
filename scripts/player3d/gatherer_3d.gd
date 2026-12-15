class_name Gatherer3D
extends Node
## The 3D player's tool and weapon use: hotbar keys pick an item from the
## ToolBelt (it shows in the hand), the attack action swings it. A swing turns
## the player to the nearest enemy in reach (else the nearest tree or rock),
## plays the weapon's anim_3d ("slash" for the sword, "chop" for tools) for its
## swing_time_3d and lands the blow at hit_at_3d: every Enemy3D in the arc
## takes damage_3d (HitInfo); with no enemy in the arc it goes to the world's
## ForestHarvest. A press during a swing queues one more.

signal swung(item: ItemDefinition)
signal blow_landed(target: Dictionary, damage: int)
signal enemies_hit(enemies: Array[Enemy3D], damage: int)
signal bolt_fired(bolt: LightningBolt3D)

@export var player: Player3D
@export var tools: ToolBelt
## Picks the target of ranged weapons (the wand).
@export var targeting: TargetSelector3D

var _time: float = -1.0  # seconds into the current swing, < 0 = idle
var _hit_done: bool = false
var _queued: bool = false
var _weapon: WeaponDefinition


func _ready() -> void:
	if tools:
		tools.tool_changed.connect(_on_tool_changed)
		# The player's model is ready only after this node: hold the tool a frame later.
		_on_tool_changed.call_deferred(tools.selected, tools.selected_item())


func _physics_process(delta: float) -> void:
	var input: InputProvider = player.input_provider if player and not player.is_dead() else null
	if input and tools:
		for i: int in tools.slots.size():
			if input.consume_action(InputProvider.hotbar_action(i)) and _time < 0.0:
				tools.select(i)
		if input.consume_action(InputProvider.ATTACK):
			_queued = true
	if _time >= 0.0:
		_time += delta
		if not _hit_done and _time >= _weapon.swing_time_3d * _weapon.hit_at_3d:
			_hit_done = true
			_land_blow()
		if _time >= _weapon.swing_time_3d:
			_time = -1.0
			player.move_scale = 1.0
	if _time < 0.0 and _queued:
		_queued = false
		swing()


## Starts a swing with the tool in hand. False = no tool / already swinging.
func swing() -> bool:
	if _time >= 0.0 or tools == null or player.is_dead():
		return false
	var item: ItemDefinition = tools.selected_item()
	if item == null or item.weapon == null:
		return false
	_weapon = item.weapon
	var me: Vector2 = _ground_pos()
	var foes: Array[Enemy3D] = Enemy3D.find_in_arc(get_tree(), me, Vector2.ZERO, _weapon.reach_m + 1.5)
	var harvest: ForestHarvest = _harvest()
	if _weapon.ranged_3d:
		var t: Enemy3D = _ranged_target()
		if t != null:
			player.face(Vector2(t.global_position.x, t.global_position.z) - me)
	elif not foes.is_empty():
		player.face(Vector2(foes[0].global_position.x, foes[0].global_position.z) - me)
	elif harvest:
		var t: Dictionary = harvest.find_target(me, Vector2.ZERO, _weapon.reach_m + 0.8)
		if not t.is_empty():
			player.face((t["pos"] as Vector2) - me)
	player.play_action(_weapon.anim_3d, _weapon.swing_time_3d)
	player.move_scale = _weapon.move_multiplier * 0.5
	_time = 0.0
	_hit_done = false
	swung.emit(item)
	return true


func is_swinging() -> bool:
	return _time >= 0.0


func _land_blow() -> void:
	var me: Vector2 = _ground_pos()
	if _weapon.ranged_3d:
		_fire_bolt()
		return
	var foes: Array[Enemy3D] = Enemy3D.find_in_arc(get_tree(), me, player.facing(), _weapon.reach_m, _weapon.arc_degrees_3d)
	if not foes.is_empty():
		for e: Enemy3D in foes:
			e.receive_hit(HitInfo.new(_weapon.damage_3d, me, _weapon.knockback_3d, player))
		enemies_hit.emit(foes, _weapon.damage_3d)
		return
	var harvest: ForestHarvest = _harvest()
	if harvest == null:
		return
	var t: Dictionary = harvest.find_target(me, player.facing(), _weapon.reach_m, _weapon.arc_degrees_3d)
	if t.is_empty():
		return
	var dmg: int = harvest.hit(t, _weapon, me)
	blow_landed.emit(t, dmg)


## The wand: a bolt from its tip at the auto-target (or straight ahead).
func _fire_bolt() -> void:
	var t: Enemy3D = _ranged_target()
	var f: Vector2 = player.facing()
	var from: Vector3 = player.global_position + Vector3(f.x * 0.75 - f.y * 0.2, 1.4, f.y * 0.75 + f.x * 0.2)
	var at: Vector3 = t.global_position + Vector3(0.0, 0.7, 0.0) if t != null \
		else from + Vector3(f.x, -0.05, f.y) * _weapon.range_3d
	var bolt: LightningBolt3D = LightningBolt3D.new()
	bolt.damage = _weapon.damage_3d
	bolt.knockback = _weapon.knockback_3d
	bolt.world = player.world
	bolt.attacker = player
	bolt.target = t
	bolt.max_distance = _weapon.range_3d + 4.0
	player.get_parent().add_child(bolt)
	bolt.launch(from, at, _weapon.projectile_speed_3d)
	bolt_fired.emit(bolt)


func _ranged_target() -> Enemy3D:
	if targeting != null and targeting.target != null and is_instance_valid(targeting.target) and not targeting.target.is_dead():
		return targeting.target
	var found: Array[Enemy3D] = Enemy3D.find_in_arc(get_tree(), _ground_pos(), Vector2.ZERO, _weapon.range_3d)
	return found[0] if not found.is_empty() else null


func _harvest() -> ForestHarvest:
	return player.world.harvest if player and player.world else null


func _ground_pos() -> Vector2:
	return Vector2(player.global_position.x, player.global_position.z)


func _on_tool_changed(_index: int, item: ItemDefinition) -> void:
	if player == null:
		return
	player.hold(item.weapon.model_3d if item != null and item.weapon != null else "")
