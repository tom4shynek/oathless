class_name Story
extends Node
## The main story's hold on the world (docs: the quest rework, 2026-12-30). A new journey begins with it on: the player
## wakes at night by a broken oath stone with nothing but a few berries, and no crafting station stands. The campfire and
## the workbench he makes with his own hands (the Crafting page); the others he makes with the people he has helped:
## each of them swears him an oath (`sworn`), a token he puts up like any piece (BuildMode), and there they live from
## then on (`home_of`). It also sends the foes a step of a quest asks for ("raid" steps).
##
## Off (every station stands, every recipe is known, the people are at their homes): journeys from before the story,
## tests and the showcase, and `--unlock-all` on the command line.

signal station_built(id: String)
signal changed
## He may make these stations from now on (one a quest asked for, or what somebody who swore makes with him).
signal taught(ids: PackedStringArray)
## Somebody gave him their oath.
signal swore(npc: String)

## Stations made without a workbench, known from the start.
const BY_HAND: PackedStringArray = ["campfire", "workbench"]
## How far from the place the beasts of a raid start, metres.
const RAID_FROM: float = 32.0
## Metres from the yard within which a raid that has come goes for the player.
const RAID_NOTICE: float = 50.0
## Seconds between one wave falling and the next coming out of the woods.
const WAVE_PAUSE: float = 6.0
## Round somebody they beset (step "beset"): metres from him at which they are there, at which it is cried out, within which
## they turn on the player, and how many do so of themselves (whoever he strikes turns anyway).
const BESET_FROM: float = 64.0
const BESET_CRY: float = 30.0
const BESET_TURN: float = 11.0
const BESET_AT_ONCE: int = 2
## Kept of what a new journey's backpack holds (the rest is earned in the story).
const KEPT: PackedStringArray = ["wild_berry"]

var enabled: bool = false
## Stations put up at least once (one taken down again counts: he can make it anew any time).
var built: Dictionary[String, bool] = {}
## Stations whose recipe a quest has taught.
var known: Dictionary[String, bool] = {}
## People who have sworn him their oath: he has their token, in the backpack, in a chest or standing in the camp.
var sworn: Dictionary[String, bool] = {}
var base: BaseBuilder
var player: Player3D
var wild: WildSpawns3D
var world: ForestWorld
## Says something on the screen: tell.call(title, words).
var tell: Callable = func(_t: String, _w: String) -> void: pass
## The journey loaded last began when the story was still a list of errands (QuestWorld3D.adopt brings it over).
var from_before_oaths: bool = false
var _raids: Dictionary[String, Array] = {}  # quest id -> the beasts sent
var _tick: float = 0.0
var _calm: Dictionary[String, float] = {}  # quest id -> seconds till its next wave
## What QuestWorld3D says a raid is for while such a step is on: [quest id, enemy id, how many still, where, the step].
var raid_wanted: Callable = func() -> Array: return []
## Who of the people that is, in the world: person.call(id) -> NpcActor3D.
var person: Callable = func(_id: String) -> NpcActor3D: return null
var _cried: Dictionary[String, bool] = {}


func setup(p_world: ForestWorld, p_player: Player3D, p_wild: WildSpawns3D) -> void:
	world = p_world
	player = p_player
	wild = p_wild


## A new journey: the story on, the backpack emptied but for KEPT.
func begin() -> void:
	enabled = true
	built.clear()
	known.clear()
	sworn.clear()
	for i: int in player.inventory.all_size():
		var stack: ItemStack = player.inventory.get_slot(i)
		if stack != null and not KEPT.has(stack.item.id):
			player.inventory.remove_at(i, stack.amount)
	changed.emit()


func is_built(id: String) -> bool:
	return not enabled or built.has(id)


## Does the player know how to make this station? The first two anybody can (by hand); the others a quest of the main
## story teaches when it asks for one, and what is taught stays. Those no quest teaches yet stay unknown.
func is_known(id: String) -> bool:
	return is_built(id) or known.has(id) or BY_HAND.has(id)


## May this recipe be shown and made? (Crafting.knows: only stations are ever kept back.)
func knows_recipe(r: RecipeDefinition) -> bool:
	return r.result.category != "station" or is_known(r.result.id)


## Is this recipe offered at this station (or with this person: "npc_tor")? What somebody of the camp makes with him is
## made there, not at the Workbench; without the story it is the Workbench's as ever.
func offers(r: RecipeDefinition, at: String) -> bool:
	if not knows_recipe(r):
		return false
	var theirs: bool = not r.stations.is_empty() and r.stations[0].begins_with("npc_")  # (named second, they only make it too)
	return at.begins_with("npc_") == enabled if theirs else true


# ---------------------------------------------------------------- the people of the camp

## `npc` swears him an oath: from now on he can live in the camp, and what is made with him is known.
func swear(npc: String) -> void:
	if sworn.has(npc):
		return
	sworn[npc] = true
	var fresh: PackedStringArray = []
	for id: String in NpcDefinition.by_id(npc).teaches:
		if StationDefinition.load_all().has(id) and not is_known(id):
			fresh.append(id)
		known[id] = true
	swore.emit(npc)
	if not fresh.is_empty():
		taught.emit(fresh)
	changed.emit()


## The piece that is this person's place in the camp ({} = none now).
func place_of(npc: String) -> Dictionary:
	if base != null:
		for rec: Dictionary in base.pieces:
			if (rec["def"] as BuildPieceDefinition).npc == npc:
				return rec
	return {}


## An oath can't be lost: a token that is nowhere any more (thrown away) is back in the backpack.
func _keep_tokens() -> void:
	for npc: String in sworn:
		var token: String = NpcDefinition.by_id(npc).oath_id()
		if player.inventory.has(token) or not place_of(npc).is_empty():
			continue
		if base != null and base.pieces.any(func(rec: Dictionary) -> bool: return rec.has("store") and (rec["store"] as Inventory).has(token)):
			continue
		player.inventory.add(ItemDefinition.by_id(token), 1)


## The stations the current steps of the main story ask for (QuestWorld3D): their recipes are known from now on.
func teach(ids: Array[String]) -> void:
	for id: String in ids:
		if known.has(id) or not enabled:
			continue
		known[id] = true
		if not built.has(id):
			taught.emit(PackedStringArray([id]))
		changed.emit()


## Who can make this station with him, in words.
static func made_with(id: String, several: bool = false) -> String:
	for n: NpcDefinition in NpcDefinition.of_camp():
		if n.teaches.has(id):
			return "%s can make %s with you" % [n.display_name, "them" if several else "it"]
	return "It can be made at the Workbench"


## A piece was put up (BuildMode.placed). The first station of its kind is what a quest waited for.
func on_placed(rec: Dictionary) -> void:
	var id: String = (rec["def"] as BuildPieceDefinition).station
	if not enabled or id == "" or built.has(id):
		return
	built[id] = true
	station_built.emit(id)
	changed.emit()


func _process(delta: float) -> void:
	_tick -= delta
	if not enabled or _tick > 0.0 or wild == null:
		return
	_tick = 1.0
	_keep_tokens()
	for want: Array in raid_wanted.call():
		var qid: String = want[0]
		var alive: Array = (_raids.get(qid, []) as Array).filter(func(e: Variant) -> bool: return is_instance_valid(e) and not (e as Enemy3D).is_dead())
		_raids[qid] = alive
		var him: NpcActor3D = person.call(want[4].get("beset", ""))
		if him != null:
			_beset(want, alive, him)
			continue
		if alive.is_empty() and int(want[2]) > 0:
			if player.is_dead() or Vector2(player.global_position.x, player.global_position.z).distance_to(want[3]) > RAID_NOTICE:
				continue  # they come only when he is there to meet them
			_calm[qid] = _calm.get(qid, WAVE_PAUSE * 0.5) - 1.0
			if _calm[qid] <= 0.0:
				_calm[qid] = WAVE_PAUSE
				_raids[qid] = _wave(want[4], want[1], int(want[2]), want[3])
				alive = _raids[qid]
		# Come so far, they wait by the yard and go for the player as soon as he is anywhere about the homestead.
		var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
		var to: Vector2 = _yard(want[3], want[4])
		for e: Enemy3D in alive:
			if Vector2(e.home.x, e.home.z).distance_to(to) < 14.0 and me.distance_to(to) < RAID_NOTICE and not player.is_dead():
				e.provoke(player)


## They were there before the player: all of them round `him`, till the player takes them off him, a few at a time.
func _beset(want: Array, alive: Array, him: NpcActor3D) -> void:
	var qid: String = want[0]
	var at: Vector2 = Vector2(him.global_position.x, him.global_position.z)
	var me: Vector2 = Vector2(player.global_position.x, player.global_position.z)
	if alive.is_empty() and int(want[2]) > 0 and me.distance_to(at) < BESET_FROM and not player.is_dead():
		alive = _raid(want[1], int(want[2]), at, (want[4] as Dictionary).merged({"waits": true, "place": ""}, true))
		_raids[qid] = alive
	if me.distance_to(at) < BESET_CRY and not alive.is_empty() and not _cried.has(qid) and want[4].has("cry"):
		_cried[qid] = true
		tell.call(want[4]["cry"][0][0], want[4]["cry"][0][1])
	var on_me: int = alive.filter(func(e: Enemy3D) -> bool: return e.is_hostile()).size()
	for k: int in alive.size():
		var e: Enemy3D = alive[k]
		if e.is_hostile():
			continue
		if on_me < BESET_AT_ONCE and not player.is_dead() and e.ground().distance_to(me) < BESET_TURN:
			e.provoke(player)
			on_me += 1
		else:
			e.beset(him, TAU * k / alive.size())
	him.beset_by = alive


## Where they come to: the spot itself, or the open yard before the cottage's door of a homestead.
static func _yard(at: Vector2, step: Dictionary) -> Vector2:
	return at + (ForestTerrain.CLEARING_C - at).normalized() * 7.0 if step.get("place", "") == "homestead" else at


## Those who come next when `left` of `enemy` are still wanted by `step`: all of them at once, or (step "waves": how many
## of each) the wave those still wanted fall in, and "leader" with the last.
func _wave(step: Dictionary, enemy: String, left: int, at: Vector2) -> Array:
	var sizes: Array = step.get("waves", [])
	var total: int = 0
	for n: int in sizes:
		total += n
	var killed: int = total - left
	var upto: int = 0
	for k: int in sizes.size():
		upto += int(sizes[k])
		if killed < upto:
			var band: Array = _raid(enemy, upto - killed, at, step)
			if k == sizes.size() - 1 and step.get("leader", "") != "":
				band.append_array(_raid(step["leader"], 1, at, step))
			if step.has("cry") and k < (step["cry"] as Array).size():
				tell.call(step["cry"][k][0], step["cry"][k][1])
			return band
	return _raid(enemy, left, at, step)


## A band of `enemy`: out of the woods to the spot, or (step "waits") standing there already. Of level "lv".
func _raid(enemy: String, count: int, at: Vector2, step: Dictionary) -> Array:
	var def: EnemyDefinition = load("res://data/enemies/%s.tres" % enemy) as EnemyDefinition
	if def == null:
		return []
	var to: Vector2 = _yard(at, step)
	var from: Vector2 = to
	var front: Vector2 = (ForestTerrain.CLEARING_C - at).normalized()
	for k: int in (0 if step.get("waits", false) else 24):  # from the side (not through the clearing), on walkable ground
		var turn: float = PI * 0.5 + (k + 1) / 2 * (1.0 if k % 2 == 0 else -1.0) * TAU / 48.0
		var q: Vector2 = to + front.rotated(turn if k % 4 < 2 else -turn) * RAID_FROM
		if world.is_walkable(q.x, q.y):
			from = q
			break
	var members: Array[EnemyDefinition] = []
	for i: int in count:
		members.append(def)
	var band: Array[Enemy3D] = wild.add_travellers(members, PackedVector2Array([from, to]) if from != to else PackedVector2Array([to]), 2.4, true, 2.5)
	for e: Enemy3D in band:
		e.set_level(int(step.get("lv", e.made_for())))
	return band


func save_state() -> Dictionary:
	return {"enabled": enabled, "built": built.keys(), "known": known.keys(), "sworn": sworn.keys(), "oaths": true}


## A journey from before the story has no entry: then it stays off and every station stands.
func load_state(state: Dictionary) -> void:
	enabled = bool(state.get("enabled", false))
	built.clear()
	for id: Variant in state.get("built", []):
		built[str(id)] = true
	known.clear()
	for id: Variant in state.get("known", []):
		known[str(id)] = true
	sworn.clear()
	for id: Variant in state.get("sworn", []):
		if NpcDefinition.by_id(str(id)) != null:
			sworn[str(id)] = true
	from_before_oaths = enabled and not state.has("oaths")
