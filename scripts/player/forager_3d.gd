class_name Forager3D
extends Node
## Gathering by hand: keeps the nearest plant or loose thing within `reach`
## as `offer` (the HUD shows it) and, on the interact action, bends down and
## picks it – ForestHarvest.gather() drops its yield at the player's feet.

## What can be picked now changed ({} = nothing).
signal offer_changed(target: Dictionary)
signal picked(target: Dictionary)

@export var player: Player3D
@export var reach: float = 1.5
## Seconds of bending down; the plant is plucked half way.
@export var pick_time: float = 0.55

var offer: Dictionary = {}
var _time: float = -1.0
var _target: Dictionary = {}


func _physics_process(delta: float) -> void:
	if player == null or player.world == null or player.world.harvest == null:
		return
	var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
	var harvest: ForestHarvest = player.world.harvest
	if _time >= 0.0:
		_time += delta
		if not _target.is_empty() and _time >= pick_time * 0.5:
			if _target["alive"] and not player.is_dead():
				harvest.gather(_target, me)
				picked.emit(_target)
			_target = {}
		if _time >= pick_time:
			_time = -1.0
			player.move_scale = 1.0
		return
	var found: Dictionary = {} if player.is_dead() else harvest.find_gatherable(me, reach)
	if found.get("name", "") != offer.get("name", "") or found.get("index", -1) != offer.get("index", -1) or found.get("chunk") != offer.get("chunk"):
		offer = found
		offer_changed.emit(offer)
	if player.input_provider != null and player.input_provider.consume_action(InputProvider.INTERACT) and not offer.is_empty():
		_pick(me)


func _pick(me: Vector2) -> void:
	_target = offer
	_time = 0.0
	player.face((_target["pos"] as Vector2) - me)
	player.move_scale = 0.0
	player.bend_down(pick_time)
	offer = {}
	offer_changed.emit(offer)
