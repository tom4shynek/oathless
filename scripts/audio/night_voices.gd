class_name NightVoices
extends Node
## Who calls in the wood at night, over the crickets of WorldAmbience. One speaks at a time, from a place of its own far off
## in the dark, a few calls with silence between them; then the wood is still for a while before another begins.
## Rarely the wolves howl, from where the nearest wolfwood lies; sometimes another pack answers, and then all hush.
## Not by day, in a storm, underground or in the Corrupted Forest.

## Sound -> how far off (m), how often at [dusk, deep night, dawn], how many calls, the silence between them (s), how high it
## sits (m), chance that another of its kind answers, only among trees.
const CALLS: Dictionary[String, Dictionary] = {
	"night_owl": {"far": Vector2(35, 70), "often": [1.0, 4.0, 1.0], "calls": Vector2i(2, 4), "gap": Vector2(8, 14), "high": 8.0, "answer": 0.4},
	"night_owl_call": {"far": Vector2(25, 50), "often": [2.5, 2.0, 1.0], "calls": Vector2i(1, 3), "gap": Vector2(5, 9), "high": 6.0},
	"night_fox": {"far": Vector2(45, 80), "often": [2.0, 1.2, 1.0], "calls": Vector2i(1, 2), "gap": Vector2(6, 11)},
	"night_stag": {"far": Vector2(70, 110), "often": [2.0, 0.6, 3.0], "calls": Vector2i(1, 2), "gap": Vector2(10, 16)},
	"night_twig": {"far": Vector2(9, 16), "often": [0.8, 1.2, 0.8], "calls": Vector2i(1, 1), "gap": Vector2(5, 5)},
	"night_creak": {"far": Vector2(14, 28), "often": [1.0, 1.5, 1.0], "calls": Vector2i(1, 2), "gap": Vector2(7, 15), "high": 3.0, "trees": true}}
const WOLVES: String = "night_wolves"
## Between two callers only the crickets (s).
const STILL: Vector2 = Vector2(10, 27)
## The wolves: how long after dark at first, how long between (s), how far (m), chance of an answer, the hush after them (s).
const WOLVES_FIRST: Vector2 = Vector2(40, 110)
const WOLVES_EVERY: Vector2 = Vector2(110, 190)
const WOLVES_FAR: Vector2 = Vector2(70, 120)
const WOLVES_ANSWER: float = 0.5
const HUSH: Vector2 = Vector2(18, 32)
## How much of the night (WorldAmbience.shares) there must be for somebody to begin, and to go on.
const BEGIN: float = 0.4
const GO_ON: float = 0.15

signal called(id: String, at: Vector3)

var ambience: WorldAmbience
var world: ForestWorld
var hero: Node3D
var clock: WorldClock
var _sounds: SoundPlayer
var _voices: Array[AudioStreamPlayer3D] = []
var _turn: int = 0
## What is still to be heard: [after how many s, sound, where, loudness], the next one first.
var _to_come: Array[Array] = []
var _still: float = 6.0
var _wolves: float = 60.0
var _last: String = ""
var _dark: bool = false


func setup(sounds: SoundPlayer, p_ambience: WorldAmbience, p_world: ForestWorld, p_hero: Node3D, p_clock: WorldClock) -> void:
	_sounds = sounds
	ambience = p_ambience
	world = p_world
	hero = p_hero
	clock = p_clock
	process_mode = Node.PROCESS_MODE_PAUSABLE
	for i: int in 3:  # so that a new call does not cut off the end of the last
		var v: AudioStreamPlayer3D = AudioStreamPlayer3D.new()
		v.bus = GameSettings.bus(GameSettings.FOREST)
		v.max_distance = 0.0
		add_child(v)
		_voices.append(v)


func _process(delta: float) -> void:
	if not is_instance_valid(hero):
		return
	var dark: float = ambience.shares(_here())["amb_night"]
	if dark < GO_ON:
		_to_come.clear()
		_dark = _dark and clock.darkness() > 0.0  # out of a cave it is still the same night
		return
	if not _dark:
		_dark = true
		_still = randf_range(3.0, 9.0)
		_wolves = randf_range(WOLVES_FIRST.x, WOLVES_FIRST.y)
	_wolves -= delta
	if not _to_come.is_empty():
		_to_come[0][0] -= delta
		if _to_come[0][0] <= 0.0:
			var c: Array = _to_come.pop_front()
			_call(c[1], c[2], c[3])
			if _to_come.is_empty():
				_still = randf_range(HUSH.x, HUSH.y) if c[1] == WOLVES else randf_range(STILL.x, STILL.y)
		return
	_still -= delta
	if _still > 0.0 or dark < BEGIN:
		return
	if _wolves <= 0.0 and clock.darkness() > 0.8:
		_wolves = randf_range(WOLVES_EVERY.x, WOLVES_EVERY.y)
		_howl()
	else:
		_begin(_choose())


func _here() -> Vector2:
	return Vector2(hero.global_position.x, hero.global_position.z)


## Who begins now: by the time of night, never the same kind twice running.
func _choose() -> String:
	var part: int = 0 if clock.time < WorldClock.DEEP else 1 if clock.time < WorldClock.DAWN else 2
	var here: Vector2 = _here()
	var trees: bool = world.scatter.density(here.x, here.y) > 0.2
	var often: Dictionary[String, float] = {}
	var sum: float = 0.0
	for id: String in CALLS:
		if id != _last and (trees or not CALLS[id].get("trees", false)):
			often[id] = CALLS[id]["often"][part]
			sum += often[id]
	var x: float = randf() * sum
	for id: String in often:
		x -= often[id]
		if x <= 0.0:
			return id
	return often.keys()[-1]


func _begin(id: String) -> void:
	_last = id
	var about: Dictionary = CALLS[id]
	var gap: Vector2 = about["gap"]
	var angle: float = randf() * TAU
	var mine: Vector3 = _somewhere(angle, about["far"], about.get("high", 0.8))
	var other: Vector3 = _somewhere(angle + randf_range(1.6, 4.6), about["far"], about.get("high", 0.8))
	var answered: bool = randf() < about.get("answer", 0.0)
	var after: float = 0.0
	for i: int in randi_range(about["calls"].x, about["calls"].y):
		_to_come.append([after, id, mine, randf_range(-2.0, 0.0)])
		if answered:
			_to_come.append([randf_range(4.0, 6.0), id, other, randf_range(-5.0, -3.0)])
		after = randf_range(gap.x, gap.y)


func _howl() -> void:
	var here: Vector2 = _here()
	var den: Vector2 = Vector2.INF
	for mark: Dictionary in WorldPlaces.WOODS:
		if mark["kind"] == "wolfwood" and (den == Vector2.INF or here.distance_to(mark["at"]) < here.distance_to(den)):
			den = mark["at"]
	var angle: float = (den - here).angle() if den != Vector2.INF else randf() * TAU
	_to_come.append([0.0, WOLVES, _somewhere(angle, WOLVES_FAR, 2.0), 0.0])
	if randf() < WOLVES_ANSWER:
		_to_come.append([randf_range(6.5, 9.0), WOLVES, _somewhere(angle + randf_range(1.8, 4.4), WOLVES_FAR, 2.0), -5.0])


func _somewhere(angle: float, far: Vector2, high: float) -> Vector3:
	var p: Vector2 = _here() + Vector2.from_angle(angle) * randf_range(far.x, far.y)
	return Vector3(p.x, world.height_at(p.x, p.y) + high, p.y)


func _call(id: String, at: Vector3, db: float) -> void:
	var v: AudioStreamPlayer3D = _voices[_turn]
	_turn = (_turn + 1) % _voices.size()
	v.global_position = at
	v.unit_size = maxf(at.distance_to(hero.global_position), 4.0)  # the loudness of the bank is what is heard from there
	v.volume_db = float(_sounds.bank.sounds[id]["db"]) + db
	v.max_db = v.volume_db + 4.0
	v.stream = _sounds._pick(id)
	v.pitch_scale = randf_range(0.94, 1.05)
	v.play()
	called.emit(id, at)
