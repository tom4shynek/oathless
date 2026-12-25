class_name WorldAmbience
extends Node
## What sounds all the time where the hero is: the night, the breath of the Corrupted Forest, the inside of caves and
## mines, and the fires and furnaces near him. The day's birds, wind, brook and rain are AmbientLife's.

const FIRES: int = 3
## How often the nearest fires are looked for (s).
const LOOK: float = 0.4
## Places that sound hollow (WorldPlaces icon), and how deep in them (share of the radius) it is so.
const HOLLOW: PackedStringArray = ["cave", "mine"]
const DEEP: float = 0.6

var world: ForestWorld
var hero: Node3D
var clock: WorldClock
var life: AmbientLife
var _sounds: SoundPlayer
var _loops: Dictionary[String, AudioStreamPlayer] = {}
var _fires: Array[AudioStreamPlayer3D] = []
var _furnace: AudioStreamPlayer3D
var _next: float = 0.0


func setup(sounds: SoundPlayer, p_world: ForestWorld, p_hero: Node3D, p_clock: WorldClock, p_life: AmbientLife) -> void:
	_sounds = sounds
	world = p_world
	hero = p_hero
	clock = p_clock
	life = p_life
	for id: String in ["amb_night", "amb_blight", "amb_cave"]:
		var p: AudioStreamPlayer = AudioStreamPlayer.new()
		p.stream = sounds._pick(id)
		p.volume_db = -80.0
		p.bus = GameSettings.bus(GameSettings.FOREST)
		add_child(p)
		_loops[id] = p
	for i: int in FIRES:
		_fires.append(_source("fire_loop"))
	_furnace = _source("furnace_loop")


func _source(id: String) -> AudioStreamPlayer3D:
	var v: AudioStreamPlayer3D = _sounds.voice()
	v.process_mode = Node.PROCESS_MODE_PAUSABLE
	v.stream = _sounds._pick(id)
	_sounds.tune(v, id)
	return v


## How much of each there is at `p` (0 .. 1).
func shares(p: Vector2) -> Dictionary[String, float]:
	var sick: float = world.terrain.taint(p)
	var place: String = WorldPlaces.at(p, 0.0, true)
	var hollow: float = 0.0
	if place != "" and HOLLOW.has(WorldPlaces.PLACES[place]["icon"]):
		var r: float = WorldPlaces.PLACES[place]["radius"]
		hollow = 1.0 - smoothstep(r * DEEP * 0.5, r * DEEP, p.distance_to(WorldPlaces.PLACES[place]["at"]))
	var storm: float = life.storm if life != null else 0.0
	return {"amb_night": clock.darkness() * (1.0 - sick) * (1.0 - hollow * 0.7) * (1.0 - storm * 0.8), "amb_blight": sick, "amb_cave": hollow}


func _process(delta: float) -> void:
	if not is_instance_valid(hero):
		return
	var p: Vector2 = Vector2(hero.global_position.x, hero.global_position.z)
	var share: Dictionary[String, float] = shares(p)
	for id: String in _loops:
		var l: AudioStreamPlayer = _loops[id]
		var want: float = linear_to_db(maxf(share[id], 0.0001)) + float(_sounds.bank.sounds[id]["db"])
		l.volume_db = lerpf(l.volume_db, want, 1.0 - exp(-delta * 0.8))
		if share[id] > 0.01 and not l.playing:
			l.play(randf() * 8.0)
		elif share[id] <= 0.01 and l.playing and l.volume_db < -60.0:
			l.stop()
	life.night = clock.darkness()
	_next -= delta
	if _next <= 0.0:
		_next = LOOK
		_find_fires(p)


## The sources stand in the nearest fires; one whose fire is still among them stays where it is.
func _find_fires(p: Vector2) -> void:
	var far: float = _sounds.bank.sounds["fire_loop"]["far"]
	var near: Array[Vector2] = []
	if world.fx != null:
		for f: Vector2 in world.fx.fires:
			if f.distance_to(p) < far:
				near.append(f)
	near.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.distance_squared_to(p) < b.distance_squared_to(p))
	near.resize(mini(near.size(), FIRES))
	var free: Array[AudioStreamPlayer3D] = []
	for v: AudioStreamPlayer3D in _fires:
		var here: Vector2 = Vector2(v.global_position.x, v.global_position.z)
		var kept: int = -1
		for i: int in near.size():
			if v.playing and near[i].distance_to(here) < 0.05:
				kept = i
		if kept >= 0:
			near.remove_at(kept)
		else:
			free.append(v)
	for v: AudioStreamPlayer3D in free:
		if near.is_empty():
			v.stop()
		else:
			_burn(v, near.pop_front())
	var forge: CraftingStation3D = null
	for n: Node in get_tree().get_nodes_in_group(CraftingStation3D.GROUP):
		var s: CraftingStation3D = n as CraftingStation3D
		if s.definition.id == "furnace" and (forge == null or s.ground().distance_to(p) < forge.ground().distance_to(p)):
			forge = s
	if forge == null or forge.ground().distance_to(p) > _furnace.max_distance:
		_furnace.stop()
	elif not _furnace.playing or forge.ground().distance_to(Vector2(_furnace.global_position.x, _furnace.global_position.z)) > 0.05:
		_burn(_furnace, forge.ground())


func _burn(v: AudioStreamPlayer3D, at: Vector2) -> void:
	v.global_position = Vector3(at.x, world.height_at(at.x, at.y) + 0.4, at.y)
	v.play(randf() * 5.0)


## Fires that can be heard now.
func burning() -> int:
	return _fires.filter(func(v: AudioStreamPlayer3D) -> bool: return v.playing).size()
