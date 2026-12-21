class_name Forager3D
extends Node
## Gathering by hand: keeps the nearest plant or loose thing within `reach`
## as `offer` (the HUD shows it) and, on the interact action, bends down and
## picks it – ForestHarvest.gather() drops its yield at the player's feet.
## A closed treasure chest in reach comes first: the same action opens it.
## Its offer is {name, chest, pos, guarded}. Next come the crafting stations (the
## action reports station_used, the window is not its business) and the well,
## which gives water, and the player's own storage chests (store_used).

## What can be picked now changed ({} = nothing).
signal offer_changed(target: Dictionary)
signal picked(target: Dictionary)
signal station_used(station: CraftingStation3D)
## E at a storage chest the player put up (a piece of BaseBuilder with a "store").
signal store_used(rec: Dictionary)
## E on something another system offered (a quest giver, a quest thing): see `extra_offer`.
signal extra_used(offer: Dictionary)

const WATER: ItemDefinition = preload("res://data/items/water.tres")
## From the middle of a well to its rim (m).
const WELL_RADIUS: float = 1.2

@export var player: Player3D
@export var reach: float = 1.5
## Seconds of bending down; the plant is plucked half way.
@export var pick_time: float = 0.55

var offer: Dictionary = {}
## func(me: Vector2, reach: float) -> Dictionary: what else is in reach ({name, pos, extra: true, label, icon?}; {} = nothing).
## Asked after the chests, before stations, doors and plants.
var extra_offer: Callable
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
			if _target.has("chest"):
				if not player.is_dead() and (_target["chest"] as TreasureChest3D).open():
					picked.emit(_target)
			elif _target.has("well"):
				if not player.is_dead() and player.inventory.add(WATER, 1) == 0:
					player.pickup.picked_up.emit(WATER, 1)
					picked.emit(_target)
			elif _target["alive"] and not player.is_dead():
				harvest.gather(_target, me)
				picked.emit(_target)
			_target = {}
		if _time >= pick_time:
			_time = -1.0
			player.move_scale = 1.0
		return
	var found: Dictionary = {} if player.is_dead() else _find_chest(me)
	if found.is_empty() and not player.is_dead() and extra_offer.is_valid():
		found = extra_offer.call(me, reach)
	if found.is_empty() and not player.is_dead():
		found = _find_fixture(me)
	if found.is_empty() and not player.is_dead() and player.world.base != null:
		var door: Dictionary = player.world.base.nearest_door(me, reach + 0.6)
		if not door.is_empty():
			found = {"name": "door|" + str(door["key"]) + ("|open" if door["open"] else ""), "door": door, "pos": player.world.base.door_middle(door)}
	if found.is_empty() and not player.is_dead():
		found = harvest.find_gatherable(me, reach)
	if player.is_rolling():
		found = {}
	if found.get("name", "") != offer.get("name", "") or found.get("index", -1) != offer.get("index", -1) or found.get("chunk") != offer.get("chunk") or found.get("guarded") != offer.get("guarded"):
		offer = found
		offer_changed.emit(offer)
	if player.input_provider != null and player.input_provider.consume_action(InputProvider.INTERACT) and not offer.is_empty() \
			and not offer.get("guarded", false):
		if offer.has("station"):
			player.face((offer["pos"] as Vector2) - me)
			station_used.emit(offer["station"])
		elif offer.has("store"):
			player.face((offer["pos"] as Vector2) - me)
			store_used.emit(offer["store"])
		elif offer.has("extra"):
			player.face((offer["pos"] as Vector2) - me)
			var used: Dictionary = offer
			offer = {}  # asks again next frame
			offer_changed.emit(offer)
			extra_used.emit(used)
		elif offer.has("door"):
			player.world.base.toggle(offer["door"])
			offer = {}  # asks again next frame: Open becomes Close
		else:
			_pick(me)


func _find_chest(me: Vector2) -> Dictionary:
	var chest: TreasureChest3D = TreasureChest3D.nearest(get_tree(), me, reach)
	return {} if chest == null else {"name": chest.name, "chest": chest, "pos": chest.ground(), "guarded": chest.is_guarded()}


## A crafting station, a storage chest or a well, whichever is nearest.
func _find_fixture(me: Vector2) -> Dictionary:
	var station: CraftingStation3D = CraftingStation3D.nearest(get_tree(), me, reach)
	var near: float = station.distance_to(me) if station != null else reach
	for well: Vector2 in player.world.scatter.wells:
		if well.distance_to(me) - WELL_RADIUS < near:
			return {"name": "well", "well": true, "pos": well}
	var chest: Dictionary = player.world.base.nearest_store(me, near) if player.world.base != null else {}
	if not chest.is_empty():
		return {"name": "store|%s" % chest["pos"], "store": chest, "pos": Vector2((chest["pos"] as Vector3).x, (chest["pos"] as Vector3).z)}
	if station != null:
		return {"name": "station|%d" % station.get_instance_id(), "station": station, "pos": station.ground()}
	return {}


## Stands up again without it (he rolls away).
func cancel() -> void:
	if _time >= 0.0:
		_time = -1.0
		_target = {}
		player.move_scale = 1.0


func _pick(me: Vector2) -> void:
	_target = offer
	_time = 0.0
	player.face((_target["pos"] as Vector2) - me)
	player.move_scale = 0.0
	player.bend_down(pick_time)
	offer = {}
	offer_changed.emit(offer)
