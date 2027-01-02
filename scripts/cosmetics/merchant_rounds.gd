class_name MerchantRounds
extends Node
## The wandering merchant wanders: now and then, wherever the player is in the world, he comes along a road not far from him
## (NEAR..FAR), is told of, walks on slowly with his lantern and stops for whoever comes near. After STAYS he is gone as soon as
## nobody sees him, then stays away at least REST and comes with CHANCE every CHECK seconds, much as the White Stag does.
## Never in a great place, at the homestead or in the player's own camp. About once in a quarter of an hour.

## He came along a road just now.
signal appeared

const FIRST: float = 120.0
const REST: float = 420.0
const CHECK: float = 30.0
const CHANCE: float = 0.35
const STAYS: float = 240.0
const NEAR: float = 45.0
const FAR: float = 80.0
const PACE: float = 1.3
## He waits for who comes this near (m).
const WAITS: float = 15.0
const OUT_OF_SIGHT: float = 50.0
## So far away he was left behind: he may soon be met elsewhere.
const LOST: float = 150.0
## How far he keeps from the homestead and from what the player has built (m).
const FROM_HOME: float = 45.0
const FROM_BUILT: float = 25.0
const FROM_GOBLINS: float = 22.0

var npc: NpcDefinition
var actor: NpcActor3D
var about: bool = false
## Seconds before he may come again.
var rest: float = FIRST
## While it says false he does not come (the beginning of the story).
var allowed: Callable
## The goblins' camps he goes round.
var goblins: EnemyBands3D
var _quests: QuestWorld3D
var _player: Player3D
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _check: float = 0.0
var _here: float = 0.0
var _road: PackedVector2Array = []
var _next: int = 0  # the point of the road he walks to
var _way: int = 1
var _look: float = 0.0


func setup(quests: QuestWorld3D, player: Player3D, who: NpcDefinition) -> void:
	_quests = quests
	_player = player
	npc = who
	_rng.randomize()
	actor = quests.actors.get(who.id)
	if actor == null:
		return
	var lantern: OmniLight3D = OmniLight3D.new()
	lantern.light_color = Color(1.0, 0.74, 0.42)
	lantern.light_energy = 1.5
	lantern.omni_range = 7.0
	lantern.position = Vector3(-0.35, 1.15, 0.45)
	actor.add_child(lantern)
	actor.add_child(CosmeticLook.motes(PackedVector3Array([Vector3(0, 1.0, 0), Vector3(0, 1.9, -0.2)]), Color(1.0, 0.8, 0.45), 11, 0.45))
	_show(false)


## Brings him along a road near the player now; false if there is none that will do.
func appear_now() -> bool:
	if actor == null or about:
		return false
	var found: Array = _stretches(_ground(_player), NEAR, FAR)
	if found.is_empty():
		return false
	var at: Array = found[_rng.randi() % found.size()]
	_road = at[1]
	_next = at[2]
	_way = 1
	if _next > 0 and _road[_next - 1].distance_to(_ground(_player)) < _road[_next].distance_to(_ground(_player)):  # he comes towards him
		_way = -1
		_next -= 1
	_here = STAYS
	actor.global_position = _quests._ground(at[0])
	_show(true)
	appeared.emit()
	return true


## Where on the roads he may be, `near` to `far` from `me`: [where, road, the road's point after it].
func _stretches(me: Vector2, near: float, far: float) -> Array:
	var out: Array = []
	var roads: Array[PackedVector2Array] = _quests.world.terrain.paths.duplicate()
	if _quests.world.terrain.east != null:
		roads.append_array(_quests.world.terrain.east.paths)
	for road: PackedVector2Array in roads:
		for i: int in range(1, road.size()):
			var long: float = road[i - 1].distance_to(road[i])
			if Geometry2D.get_closest_point_to_segment(me, road[i - 1], road[i]).distance_to(me) > far:
				continue
			for k: int in maxi(1, int(long / 4.0)):
				var p: Vector2 = road[i - 1].lerp(road[i], k * 4.0 / maxf(long, 4.0))
				var d: float = p.distance_to(me)
				if d >= near and d <= far and fits(p):
					out.append([p, road, i])
	return out


## Is this a stretch of open road: no place, camp or home of anybody, free to walk?
func fits(p: Vector2) -> bool:
	var world: ForestWorld = _quests.world
	if not world.is_walkable(p.x, p.y) or p.distance_to(ForestTerrain.CLEARING_C) < FROM_HOME:
		return false
	if WorldPlaces.at(p, 8.0, true) != "" or p.distance_to(ForestTerrain.ENCAMP_C) < ForestTerrain.ENCAMP_R + 20.0:
		return false
	if p.x > ForestTerrain.WIDE:
		if world.terrain.east == null or world.terrain.east.place_mask(p) > 0.0:
			return false
	elif world.terrain.taint(p) > 0.0:
		return false
	if goblins != null:
		for c: Vector2 in goblins.camps:
			if c.distance_to(p) < FROM_GOBLINS:
				return false
	if _quests.story != null and _quests.story.base != null:
		for rec: Dictionary in _quests.story.base.pieces:
			var at: Vector3 = rec["pos"]
			if Vector2(at.x, at.z).distance_to(p) < FROM_BUILT:
				return false
	return true


func _process(delta: float) -> void:
	if actor == null or _player == null:
		return
	if about:
		_wander(delta)
		return
	if allowed.is_valid() and not allowed.call():
		return
	rest -= delta
	_check += delta
	if rest <= 0.0 and _check >= CHECK:
		_check = 0.0
		if _rng.randf() < CHANCE:
			appear_now()


func _wander(delta: float) -> void:
	if actor.talking:
		return
	_here -= delta
	var here: Vector2 = _ground(actor)
	var far: float = here.distance_to(_ground(_player))
	if far > LOST or (_here <= 0.0 and far > OUT_OF_SIGHT):
		_go_away()
		return
	if far < WAITS:
		actor.walking = false
		return
	if here.distance_to(_road[_next]) < 1.0:
		_next += _way
		if _next < 0 or _next >= _road.size():
			_turn_back()
	var ahead: Vector2 = (_road[_next] - here).normalized()
	_look -= delta
	if _look <= 0.0:  # where the road comes to a place he turns round
		_look = 0.5
		if not fits(here + ahead * 4.0):
			_turn_back()
			ahead = (_road[_next] - here).normalized()
	var step: Vector2 = Vector2.ZERO
	for turn: float in [0.0, 0.7, -0.7, 1.4, -1.4]:  # round what is in the way
		var q: Vector2 = here + ahead.rotated(turn) * 0.7
		if _quests.world.is_walkable(q.x, q.y):
			step = ahead.rotated(turn) * PACE * delta
			break
	actor.walking = step != Vector2.ZERO
	if step != Vector2.ZERO:
		actor.global_position = _quests._ground(here + step)
		actor.rotation.y = lerp_angle(actor.rotation.y, atan2(step.x, step.y), minf(1.0, delta * 5.0))


func _turn_back() -> void:
	_way = -_way
	_next = clampi(_next + _way, 0, _road.size() - 1)


func _go_away() -> void:
	_show(false)
	rest = REST
	_check = 0.0


func _show(on: bool) -> void:
	about = on
	actor.walking = false
	if on:
		_quests.away.erase(npc.id)
	else:
		_quests.away[npc.id] = true
	actor.visible = on


static func _ground(n: Node3D) -> Vector2:
	return Vector2(n.global_position.x, n.global_position.z)


## Only how long until he may come again; he himself is not kept.
func save_state() -> Dictionary:
	return {"rest": REST if about else rest}


func load_state(state: Dictionary) -> void:
	rest = maxf(float(state.get("rest", FIRST)), 0.0)
