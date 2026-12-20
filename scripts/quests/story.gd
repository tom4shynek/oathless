class_name Story
extends Node
## The main story's hold on the world (docs: Content Bible ch. 19). A new journey begins with it on:
## the player arrives with nothing but a few berries, and of the crafting stations by the homestead
## none stands until a quest of the main story asks for it. Then it is a blue outline where it will
## stand (WorldStations3D.show_as "site"); E on it with what it takes (StationDefinition.build_cost)
## builds it. It also sends the beasts a step of the main story asks to drive off from a homestead
## ("kill" at a site: they come out of the woods when the step begins).
##
## Off (every station stands, as before): journeys from before the story, tests and the showcase,
## and `--unlock-all` on the command line.

signal station_built(id: String)
signal changed

const SITE_REACH: float = 3.2
## How far from the place the beasts of a raid start, metres.
const RAID_FROM: float = 32.0
## Kept of what a new journey's backpack holds (the rest is earned in the story).
const KEPT: PackedStringArray = ["wild_berry"]

var enabled: bool = false
var built: Dictionary[String, bool] = {}
var stations: WorldStations3D
var player: Player3D
var wild: WildSpawns3D
var world: ForestWorld
## Says something on the screen: tell.call(title, words).
var tell: Callable = func(_t: String, _w: String) -> void: pass
var _wanted: Array[String] = []
var _signs: Dictionary[String, QuestMarker3D] = {}
var _raids: Dictionary[String, Array] = {}  # quest id -> the beasts sent
var _tick: float = 0.0
## What QuestWorld3D says a raid is for: [quest id, enemy id, how many, place] while such a step is on.
var raid_wanted: Callable = func() -> Array: return []


func setup(p_world: ForestWorld, p_player: Player3D, p_stations: WorldStations3D, p_wild: WildSpawns3D) -> void:
	world = p_world
	player = p_player
	stations = p_stations
	wild = p_wild


## A new journey: the story on, the backpack emptied but for KEPT.
func begin() -> void:
	enabled = true
	built.clear()
	for i: int in player.inventory.size():
		var stack: ItemStack = player.inventory.get_slot(i)
		if stack != null and not KEPT.has(stack.item.id):
			player.inventory.remove_at(i, stack.amount)
	apply()
	changed.emit()


func is_built(id: String) -> bool:
	return not enabled or built.has(id)


## The stations the current steps of the main story want built (QuestWorld3D).
func set_wanted(ids: Array[String]) -> void:
	if ids == _wanted:
		return
	_wanted = ids
	apply()


func apply() -> void:
	if stations == null:
		return
	for s: CraftingStation3D in stations.stations:
		var id: String = s.definition.id
		var state: String = "built" if is_built(id) else ("site" if _wanted.has(id) else "")
		stations.show_as(id, state)
		var sign: QuestMarker3D = _signs.get(id)
		if state == "site" and sign == null:
			sign = QuestMarker3D.new()
			sign.name = "Site_" + id
			add_child(sign)
			sign.main = true
			sign.kind = "thing"
			sign.global_position = s.global_position + Vector3(0, 2.4, 0)
			_signs[id] = sign
		elif state != "site" and sign != null:
			sign.queue_free()
			_signs.erase(id)


## The station site within reach of `me`, as Forager3D offers things (through QuestWorld3D).
func offer(me: Vector2) -> Dictionary:
	if not enabled:
		return {}
	for id: String in _wanted:
		var s: CraftingStation3D = stations.station(id) if not built.has(id) else null
		if s != null and s.distance_to(me) < SITE_REACH:
			return {"name": "site|" + id, "extra": true, "site": id, "pos": s.ground(), "label": "Build the " + s.definition.display_name}
	return {}


## What building it still lacks: item id -> how many more.
func missing(id: String) -> Dictionary[String, int]:
	var out: Dictionary[String, int] = {}
	var s: CraftingStation3D = stations.station(id)
	if s == null:
		return out
	for item: String in s.definition.build_cost:
		var lack: int = s.definition.build_cost[item] - player.inventory.get_amount(item)
		if lack > 0:
			out[item] = lack
	return out


## E on a site: builds it if everything is in the backpack, or says what is missing.
func build(id: String) -> bool:
	var s: CraftingStation3D = stations.station(id)
	if s == null or built.has(id):
		return false
	var lack: Dictionary[String, int] = missing(id)
	if not lack.is_empty():
		var words: PackedStringArray = []
		for item: String in lack:
			var def: ItemDefinition = ItemDefinition.by_id(item)
			words.append("%d %s" % [lack[item], def.display_name if def != null else item])
		tell.call("Not yet", "Still needed: " + ", ".join(words))
		return false
	for item: String in s.definition.build_cost:
		player.inventory.remove(item, s.definition.build_cost[item])
	built[id] = true
	apply()
	tell.call(s.definition.display_name, "Built. Press E by it to use it.")
	station_built.emit(id)
	changed.emit()
	return true


func _process(delta: float) -> void:
	_tick -= delta
	if not enabled or _tick > 0.0 or wild == null:
		return
	_tick = 1.0
	for want: Array in raid_wanted.call():  # [quest id, enemy, how many, where]
		var qid: String = want[0]
		var alive: Array = (_raids.get(qid, []) as Array).filter(func(e: Variant) -> bool: return is_instance_valid(e) and not (e as Enemy3D).is_dead())
		_raids[qid] = alive
		if alive.is_empty() and int(want[2]) > 0:
			_raids[qid] = _raid(want[1], int(want[2]), want[3])
			alive = _raids[qid]
		# Come so far, they go for the player if he stands by the yard (by night he is hard to notice).
		var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
		var to: Vector2 = _yard(want[3])
		for e: Enemy3D in alive:
			if Vector2(e.home.x, e.home.z).distance_to(to) < 14.0 and me.distance_to(to) < 18.0 and not player.is_dead():
				e.provoke(player)


## The open yard before the cottage's door at `at`, where the player stands to meet them.
static func _yard(at: Vector2) -> Vector2:
	return at + (ForestTerrain.CLEARING_C - at).normalized() * 7.0


## A band of `enemy` coming out of the woods to `place`.
func _raid(enemy: String, count: int, at: Vector2) -> Array:
	var def: EnemyDefinition = load("res://data/enemies/%s.tres" % enemy) as EnemyDefinition
	if def == null:
		return []
	var front: Vector2 = (ForestTerrain.CLEARING_C - at).normalized()
	var to: Vector2 = _yard(at)
	var from: Vector2 = to
	for k: int in 24:  # out of the woods to the side of the yard (not through the clearing), on walkable ground
		var turn: float = PI * 0.5 + (k + 1) / 2 * (1.0 if k % 2 == 0 else -1.0) * TAU / 48.0
		var q: Vector2 = to + front.rotated(turn if k % 4 < 2 else -turn) * RAID_FROM
		if world.is_walkable(q.x, q.y):
			from = q
			break
	var members: Array[EnemyDefinition] = []
	for i: int in count:
		members.append(def)
	return wild.add_travellers(members, PackedVector2Array([from, to]), 1.8, true, 2.5)


func save_state() -> Dictionary:
	return {"enabled": enabled, "built": built.keys()}


## A journey from before the story has no entry: then it stays off and every station stands.
func load_state(state: Dictionary) -> void:
	enabled = bool(state.get("enabled", false))
	built.clear()
	for id: Variant in state.get("built", []):
		built[str(id)] = true
	apply()
