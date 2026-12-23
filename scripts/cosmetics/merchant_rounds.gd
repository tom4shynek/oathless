class_name MerchantRounds
extends Node
## The wandering merchant wanders: another stop every game day, over and over (NpcDefinition.stops). In the morning he sets out
## on foot if the player is about, and is at the next stop once out of sight. His lantern shows him at night.

## He is at another stop from now on.
signal moved(where: String)

const PACE: float = 1.7
const OUT_OF_SIGHT: float = 55.0
## Longest he is seen walking off (s).
const WALK: float = 90.0

var npc: NpcDefinition
var actor: NpcActor3D
var stop: String = ""
var _quests: QuestWorld3D
var _player: Player3D
var _spots: Dictionary[String, Vector2] = {}
var _leaving: float = -1.0  # seconds on his way, < 0 = he stays
var _goal: Vector2 = Vector2.ZERO


func setup(quests: QuestWorld3D, player: Player3D, who: NpcDefinition) -> void:
	_quests = quests
	_player = player
	npc = who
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


func stop_of(day: int) -> String:
	return npc.stops[posmod(day, npc.stops.size())]


## Where he stands at a stop: in the open, where he is seen from afar – by the clearing at home, elsewhere a little aside of the
## middle. The best of the free spots round it: few crowns over it and south of it (the camera looks from there).
func spot_of(where: String) -> Vector2:
	if _spots.has(where):
		return _spots[where]
	var home: bool = where == npc.home
	var middle: Vector2 = ForestTerrain.CLEARING_C if home else QuestDefinition.spot(_quests.world, where)
	var crowns: Array[Vector3] = _quests.world.scatter.trees.filter(func(t: Vector3) -> bool: return middle.distance_to(Vector2(t.x, t.y)) < 40.0)
	var best: Vector2 = middle
	var least: float = INF
	for k: int in 72:
		var p: Vector2 = _quests.free_spot(middle + Vector2.from_angle(k * TAU / 24.0) * [9.0, 13.0, 18.0][k / 24], 1.4)
		var cost: float = p.distance_to(middle) * 0.05
		for t: Vector3 in crowns:
			for look: float in [0.0, 3.5]:
				cost += maxf(0.0, t.z + 1.0 - Vector2(t.x, t.y).distance_to(p + Vector2(0, look)))
		for a: NpcActor3D in _quests.actors.values():
			if a != actor and Vector2(a.global_position.x, a.global_position.z).distance_to(p) < 4.0:
				cost += 10.0
		if cost < least:
			least = cost
			best = p
	_spots[where] = best
	return best


## At once (the journey begins or goes on).
func stand(day: int) -> void:
	stop = stop_of(day)
	_leaving = -1.0
	if actor != null:
		actor.walking = false
		actor.global_position = _quests._ground(spot_of(stop))


func set_out(day: int) -> void:
	var next: String = stop_of(day)
	if next == stop:
		return
	stop = next
	_goal = spot_of(next)
	_leaving = 0.0
	moved.emit(next)


func place() -> String:
	return QuestDefinition.place_name(stop) if stop != npc.home else "the homestead"


func _process(delta: float) -> void:
	if _leaving < 0.0 or actor == null or actor.talking:
		return
	_leaving += delta
	var here: Vector2 = Vector2(actor.global_position.x, actor.global_position.z)
	var far: bool = here.distance_to(Vector2(_player.global_position.x, _player.global_position.z)) > OUT_OF_SIGHT
	if far or _leaving > WALK or here.distance_to(_goal) < 1.0:
		_leaving = -1.0
		actor.walking = false
		actor.global_position = _quests._ground(_goal)
		return
	var step: Vector2 = (_goal - here).normalized() * PACE * delta
	var next: Vector2 = here + step
	for turn: float in [0.0, 0.7, -0.7, 1.4, -1.4]:  # round what is in the way
		var ahead: Vector2 = here + step.normalized().rotated(turn) * 0.7
		if _quests.world.is_walkable(ahead.x, ahead.y):
			next = here + step.rotated(turn)
			break
	actor.walking = true
	actor.global_position = _quests._ground(next)
	actor.rotation.y = lerp_angle(actor.rotation.y, atan2(step.x, step.y), minf(1.0, delta * 5.0))

