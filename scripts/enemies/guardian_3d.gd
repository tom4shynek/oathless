class_name Guardian3D
extends Enemy3D
## The Corrupted Forest Guardian, boss of Wildwood. Stands asleep in its hollow until somebody comes near, then
## roars and fights: claws at arm's length, both fists into the ground (a wide shock), roots that break out
## under the feet – one, later a whole row of them. At two shares of its health it roars again, calls what
## crawls in its hollow and gets faster. It never leaves the hollow: who runs away or falls finds it whole again.
## Numbers of the claws come from the EnemyDefinition, those of the rest from MOVES.

signal woke
## The roar that begins phase 1 or 2.
signal called(phase: int)
## Gave up: the player left the hollow or fell.
signal calmed

## time = length of the movement, hit = when it lands (share of it), reach = it starts nearer than this, rest = seconds between two.
const MOVES: Dictionary[StringName, Dictionary] = {
	&"claws": {"anim": &"attack"},
	&"slam": {"anim": &"slam", "time": 2.1, "hit": 0.5, "reach": 6.2, "rest": 7.0, "damage": 13, "radius": 5.0},
	&"roots": {"anim": &"roots", "time": 2.3, "hit": 0.4, "reach": 17.0, "rest": 8.0, "damage": 8, "radius": 1.8},
	&"roar": {"anim": &"roar", "time": 2.6, "hit": 0.4, "reach": 99.0, "rest": 0.0},
}
## Left share of health at which it calls for help.
const PHASES: Array[float] = [0.66, 0.33]
## Everything goes this much faster in each phase.
const PACE: Array[float] = [1.0, 1.15, 1.3]
## Visual layer of the lights that are only for it.
const ONLY_IT: int = 1 << 9
## How far in front the fists land.
const SLAM_AHEAD: float = 2.6

var phase: int = 0
## The colour of its light and of what it calls out of the ground.
var tint: Color = Color(0.55, 1.0, 0.3)
var _move_now: StringName = &"claws"
var _rest_left: Dictionary[StringName, float] = {}
var _roar_next: bool = false
var _fought: bool = false
var _light: OmniLight3D
var _see_through: float = 0.0


func _ready() -> void:
	super()
	_rest_left = _first_rests()
	_visual.rotation.y = 0.0
	for n: Node in marks.bar.get_children():
		(n as Node3D).visible = false  # the bar at the top of the screen is enough
	_light = OmniLight3D.new()
	_light.light_color = tint if tint != Color(0.55, 1.0, 0.3) else Color(0.5, 1.0, 0.3)
	_light.light_energy = 1.2
	_light.omni_range = 9.0
	_light.position = Vector3(0.0, 3.4, 1.8)
	_visual.add_child(_light)
	# Dark bark in a dark hollow: lights of its own that fall on nothing else, from the camera's side and from behind.
	for mi: Node in _visual.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).layers |= ONLY_IT
	for l: Array in [[Vector3(-2.5, 9.0, 8.0), Color(1.0, 0.95, 0.82), 9.0, 17.0], [Vector3(3.0, 8.0, -6.0), Color(0.6, 1.0, 0.45), 7.0, 14.0]]:
		var own: OmniLight3D = OmniLight3D.new()
		own.position = l[0]
		own.light_color = l[1]
		own.light_energy = l[2]
		own.omni_range = l[3]
		own.omni_attenuation = 0.7
		own.light_cull_mask = ONLY_IT
		own.light_volumetric_fog_energy = 0.0
		add_child(own)


## It has lights of its own and its name at the top of the screen.
func stands_out() -> bool:
	return false


func _process(delta: float) -> void:
	if is_dead():
		return
	for m: StringName in _rest_left:
		_rest_left[m] = maxf(0.0, _rest_left[m] - delta)
	_light.light_energy = lerpf(_light.light_energy, (2.6 + phase + 0.5 * sin(Time.get_ticks_msec() * 0.006)) if _fought else 1.0, 1.0 - exp(-2.0 * delta))
	# The camera looks from the south: whoever fights behind its back must see himself.
	var behind: bool = false
	if target != null and is_instance_valid(target):
		var d: Vector3 = target.global_position - global_position
		behind = d.z < 0.8 and d.z > -8.5 and absf(d.x) < 4.2
	var want: float = 0.62 if behind else 0.0
	if not is_equal_approx(_see_through, want):
		_see_through = move_toward(_see_through, want, delta * 2.5)
		for mi: Node in _visual.find_children("*", "MeshInstance3D", true, false):
			(mi as MeshInstance3D).transparency = _see_through


## What it can do (another boss brings its own).
func moves() -> Dictionary[StringName, Dictionary]:
	return MOVES


func _first_rests() -> Dictionary[StringName, float]:
	return {&"slam": 4.0, &"roots": 2.5}


func move_now() -> StringName:
	return _move_now


func pace() -> float:
	return PACE[phase]


## Waits, it does not wander.
func _pick_wander() -> void:
	_state_time = 0.0


func _rest() -> void:
	super()
	_visual.rotation.y = 0.0


func frighten(_time: float, _of: Player3D) -> void:
	pass


## Once awake it is not fooled by who hides.
func _target_ok() -> bool:
	return target != null and is_instance_valid(target) and not target.is_dead() and (_fought or not target.is_hidden())


func is_hostile() -> bool:
	return _fought


func _set_state(s: State) -> void:
	if s == State.CHASE and not _fought:
		_fought = true
		_roar_next = true
		woke.emit()
	if s in [State.RETURN, State.IDLE] and _fought:
		_fought = false
		phase = 0
		_rest_left = _first_rests()
		_recover()
		calmed.emit()
	super(s)


func _on_damaged(hit: HitInfo) -> void:
	super(hit)
	_flash.albedo_color = Color(0.75, 1.0, 0.5, 0.14)  # a body this big must not go white
	if phase < PHASES.size() and not is_dead() and float(health.current) / health.max_health <= PHASES[phase]:
		phase += 1
		_roar_next = true


func _chase(me: Vector2) -> Array:
	var to: Vector2 = target_ground() - me
	var d: float = to.length()
	if _roar_next:
		_roar_next = false
		_begin_move(&"roar")
		return [Vector2.ZERO, 0.0]
	if _cooldown <= 0.0:
		var open: Array[StringName] = []
		for m: StringName in _rest_left:
			if _rest_left[m] <= 0.0 and d <= float(moves()[m]["reach"]) and (m != &"roots" or d > 4.0 or phase > 0):
				open.append(m)
		if not open.is_empty():
			_begin_move(open[_rng.randi() % open.size()])
			return [Vector2.ZERO, 0.0]
		if d <= definition.attack_range_3d:
			_begin_move(&"claws")
			return [Vector2.ZERO, 0.0]
	if d <= definition.attack_range_3d * 0.85:
		return [Vector2.ZERO, 0.0]
	return [to / maxf(d, 0.001), definition.chase_speed_3d * pace()]


func _begin_move(m: StringName) -> void:
	_move_now = m
	_set_state(State.ATTACK)
	_attack_done = false
	_play(moves()[m]["anim"], _length())
	attacked.emit(self)
	if m == &"slam":  # the ring on the ground shows where not to stand
		var f: Vector2 = facing() if not _target_ok() else (target_ground() - ground()).normalized()
		_visual.rotation.y = atan2(f.x, f.y)
		var at: Vector2 = ground() + f * SLAM_AHEAD
		_ground_blow("shock", at, _length() * float(moves()[m]["hit"]), 0.35, 1.2)


func _length() -> float:
	return (definition.attack_time_3d if _move_now == &"claws" else float(moves()[_move_now]["time"])) / pace()


func _attack(me: Vector2, delta: float) -> void:
	var lands: float = definition.attack_hit_at_3d if _move_now == &"claws" else float(moves()[_move_now]["hit"])
	var t: float = _state_time / _length()
	if _target_ok() and t < lands * 0.8 and _move_now != &"slam":
		_face(target_ground() - me, delta, 5.0 * pace())
	if not _attack_done and t >= lands:
		_attack_done = true
		_land()
	if t >= 1.0:
		_cooldown = definition.attack_cooldown_3d / pace() * _rng.randf_range(0.8, 1.15)
		if _rest_left.has(_move_now):
			_rest_left[_move_now] = float(moves()[_move_now]["rest"]) / pace() * _rng.randf_range(0.85, 1.2)
		_set_state(State.CHASE)


func _land() -> void:
	match _move_now:
		&"claws":
			if _target_ok():
				EnemyAttacks3D.strike(self)
		&"roots":
			_roots()
		&"roar":
			if phase > 0:
				called.emit(phase)


## Under the player's feet, and in later phases on towards where it is going and round it.
func _roots() -> void:
	if not _target_ok():
		return
	var at: Vector2 = target_ground()
	var ahead: Vector2 = Vector2(target.velocity.x, target.velocity.z)
	ahead = ahead.normalized() if ahead.length() > 0.5 else (at - ground()).normalized()
	_ground_blow("roots", at, 0.95, 0.0, 1.0)
	if phase >= 1:
		_ground_blow("roots", at + ahead * 3.4, 1.2, 0.0, 1.0)
		_ground_blow("roots", at - ahead * 3.4, 1.2, 0.0, 1.0)
	if phase >= 2:
		for s: float in [-1.0, 1.0]:
			_ground_blow("roots", at + ahead.orthogonal() * 3.6 * s, 1.45, 0.0, 1.0)


func _ground_blow(style: String, at: Vector2, delay: float, slow: float, slow_time: float) -> void:
	var m: Dictionary = moves()[&"slam" if style == "shock" else &"roots"]
	var blow: GroundStrike3D = GroundStrike3D.new()
	blow.style = style
	blow.radius = m["radius"]
	blow.delay = delay
	blow.target = target
	blow.tint = tint
	blow.hit = HitInfo.new(m["damage"], at, 7.0 if style == "shock" else 0.0, self)
	blow.hit.slow_time = slow_time
	blow.hit.slow_scale = slow
	get_parent().add_child(blow)
	blow.global_position = Vector3(at.x, world.height_at(at.x, at.y) if world != null else global_position.y, at.y)


## Kneels, falls on its face, lies long and goes back into the ground.
func _sink() -> void:
	var tw: Tween = create_tween()
	tw.tween_property(_light, "light_energy", 0.0, 3.5)
	tw.tween_interval(8.0)
	tw.tween_property(_visual, "position:y", -6.5, 7.0).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	tw.tween_callback(queue_free)
	for mi: Node in _visual.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).transparency = 0.0


## What it leaves lies behind it, not under the fallen body.
func _loot_at() -> Vector3:
	var f: Vector2 = facing() * 2.6
	return global_position - Vector3(f.x, 0.0, f.y)
