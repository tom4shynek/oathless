class_name Gatherer3D
extends Node
## The 3D player's tool use: hotbar keys pick a tool from the ToolBelt (the
## tool shows in the hand), the attack action swings it. A swing turns the
## player to the nearest tree or rock in reach, plays the chop animation for
## the tool's swing_time_3d and lands the blow at hit_at_3d through the
## world's ForestHarvest. A press during a swing queues one more.

signal swung(item: ItemDefinition)
signal blow_landed(target: Dictionary, damage: int)

@export var player: Player3D
@export var tools: ToolBelt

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
	var input: InputProvider = player.input_provider if player else null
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
	if _time >= 0.0 or tools == null:
		return false
	var item: ItemDefinition = tools.selected_item()
	if item == null or item.weapon == null:
		return false
	_weapon = item.weapon
	var harvest: ForestHarvest = _harvest()
	if harvest:
		var me: Vector2 = _ground_pos()
		var t: Dictionary = harvest.find_target(me, Vector2.ZERO, _weapon.reach_m + 0.8)
		if not t.is_empty():
			player.face((t["pos"] as Vector2) - me)
	player.play_action(&"chop", _weapon.swing_time_3d)
	player.move_scale = _weapon.move_multiplier * 0.5
	_time = 0.0
	_hit_done = false
	swung.emit(item)
	return true


func is_swinging() -> bool:
	return _time >= 0.0


func _land_blow() -> void:
	var harvest: ForestHarvest = _harvest()
	if harvest == null:
		return
	var me: Vector2 = _ground_pos()
	var t: Dictionary = harvest.find_target(me, player.facing(), _weapon.reach_m, _weapon.arc_degrees_3d)
	if t.is_empty():
		return
	var dmg: int = harvest.hit(t, _weapon, me)
	blow_landed.emit(t, dmg)


func _harvest() -> ForestHarvest:
	return player.world.harvest if player and player.world else null


func _ground_pos() -> Vector2:
	return Vector2(player.global_position.x, player.global_position.z)


func _on_tool_changed(_index: int, item: ItemDefinition) -> void:
	if player == null:
		return
	player.hold(item.weapon.model_3d if item != null and item.weapon != null else "")
