class_name LightningBolt3D
extends Node3D
## The storm wand's bolt: a ball of light that streaks at its target (steering
## after it, so a marked enemy can't sidestep) and drags forked lightning behind
## it, still tied to the wand at first. Bursts on the target (damage through
## receive_hit), on trunks and rocks (physics layer 1), the ground or at the end
## of its range – LightningHit3D shows that. Without a target it flies straight.

signal struck(at: Vector3, enemy: Node3D)

## Length of the lightning behind it (m), how often it changes shape (s).
const TAIL: float = 5.5
const FLICKER: float = 0.035
## The lightning stays in the air this long after the hit (s).
const FADE: float = 0.14

## The blow it carries.
var hit: HitInfo = HitInfo.new(3, Vector2.ZERO, 1.5)
var world: ForestWorld
var attacker: Node3D
## What it hunts (an Enemy3D or anything with receive_hit and is_dead).
var target: Node3D
var max_distance: float = 18.0
## Bursts this wide (m): half of the damage to everyone else there. 0 = it does not.
var splash: float = 0.0
## ... and holds them for a moment, giving the player a point of health for each (the World Root talent).
var roots: bool = false
const ROOT_TIME: float = 1.0
## Leaps on to one more enemy near the first with this share of the damage (0 = does not).
var chain: float = 0.0
## How far it leaps (m).
const LEAP: float = 7.0
## How many more it reaches, one after another.
var leaps: int = 1
var _met: Array[Node3D] = []  # by this bolt and those before it

var _velocity: Vector3 = Vector3.ZERO
var _speed: float = 28.0
var _travelled: float = 0.0
var _done: bool = false
var _history: Array[Vector3] = []
var _arcs: MeshInstance3D
var _ball: MeshInstance3D
var _light: OmniLight3D
var _since: float = 1.0
var _fade: float = 1.0
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
## Its end hangs on the attacker's wand until it is this far away (leaps hang on nothing).
var tied: bool = false


func _ready() -> void:
	_rng.randomize()
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_arcs = LightningArc.canvas(self)
	_ball = LightningArc.ball(self, 0.95, 1.5)
	_light = OmniLight3D.new()
	_light.light_color = Color(0.55, 0.75, 1.0)
	_light.light_energy = 3.0
	_light.omni_range = 5.5
	add_child(_light)


## Fires from `from` towards `at` (the target's chest, or straight ahead).
func launch(from: Vector3, at: Vector3, speed: float) -> void:
	global_position = from
	_speed = speed
	_velocity = (at - from).normalized() * speed
	_history = [from]


func _physics_process(delta: float) -> void:
	if _done:
		return
	if _target_ok():
		var want: Vector3 = (_aim_point() - global_position).normalized() * _speed
		_velocity = _velocity.lerp(want, clampf(delta * 14.0, 0.0, 1.0)).normalized() * _speed
	var from: Vector3 = global_position
	var to: Vector3 = from + _velocity * delta
	_travelled += _velocity.length() * delta
	_light.light_energy = 2.4 + randf() * 1.6
	if _target_ok():
		var aim: Vector3 = _aim_point()
		if Geometry3D.get_closest_point_to_segment(aim, from, to).distance_to(aim) <= 0.5:
			hit.source_position = Vector2(from.x, from.z)
			_strike(target, hit)
			if chain > 0.0 and leaps > 0:
				_leap(aim)
			_burst(aim, target)
			return
	var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(from, to, 1)
	var r: Dictionary = get_world_3d().direct_space_state.intersect_ray(q)
	if not r.is_empty():
		_burst(r["position"], null)
		return
	global_position = to
	_history.push_front(to)
	while _history.size() > 2 and _length(_history) > TAIL:
		_history.pop_back()
	if (world != null and to.y < world.height_at(to.x, to.z)) or _travelled > max_distance:
		_burst(to, null)


func _process(delta: float) -> void:
	_since += delta
	if _done:
		_fade -= delta / FADE
		if _fade <= 0.0:
			queue_free()
			return
	if tied and attacker is Player3D and is_instance_valid(attacker) and _length(_history) < TAIL * 0.9:
		_history[_history.size() - 1] = (attacker as Player3D).tool_tip()
	if _since >= FLICKER or _done:
		_since = 0.0
		_draw()


## The way it came as one jagged ribbon, a thinner one wound round it, and forks that break away.
func _draw() -> void:
	var mesh: ImmediateMesh = _arcs.mesh as ImmediateMesh
	mesh.clear_surfaces()
	if _history.size() < 2:
		return
	var eye: Vector3 = LightningArc.eye(self)
	var head: Vector3 = _history[0]
	var tail: Vector3 = _history[_history.size() - 1]
	var middle: Vector3 = _history[_history.size() / 2]
	for strand: int in 2:
		var wild: float = 0.05 if strand == 0 else 0.1
		var line: PackedVector3Array = LightningArc.jagged(head, middle, wild, _rng, 4)
		line.append_array(LightningArc.jagged(middle, tail, wild, _rng, 4).slice(1))
		LightningArc.ribbon(mesh, line, eye, 0.2 if strand == 0 else 0.09, _fade, 0.2 * _fade)
		if strand == 1:
			continue
		for k: int in 4:
			var at: int = _rng.randi_range(1, line.size() * 2 / 3)
			var along: Vector3 = (head - tail).normalized()
			var out: Vector3 = (along * _rng.randf_range(0.2, 1.0) + Vector3(_rng.randf_range(-1, 1), _rng.randf_range(-0.8, 0.8), _rng.randf_range(-1, 1))).normalized()
			LightningArc.ribbon(mesh, LightningArc.jagged(line[at], line[at] + out * _rng.randf_range(0.4, 1.2), 0.16, _rng, 3), eye, 0.08, 0.8 * _fade, 0.0)


static func _length(points: Array[Vector3]) -> float:
	var sum: float = 0.0
	for i: int in points.size() - 1:
		sum += points[i].distance_to(points[i + 1])
	return sum


## A weaker bolt goes on to the nearest other enemy.
func _leap(from: Vector3) -> void:
	_met.append(target)
	for e: Enemy3D in Enemy3D.find_in_arc(get_tree(), Vector2(from.x, from.z), Vector2.ZERO, LEAP):
		if _met.has(e) or not e.is_hostile():
			continue
		var next: LightningBolt3D = LightningBolt3D.new()
		next.hit = hit.echo(maxi(1, roundi(hit.damage * chain)), Vector2(from.x, from.z), hit.knockback * 0.5)
		next.world = world
		next.attacker = attacker
		next.target = e
		next.leaps = leaps - 1
		next.chain = chain if next.leaps > 0 else 0.0
		next._met = _met
		next.max_distance = LEAP + 4.0
		get_parent().add_child(next)
		next.launch(from, e.global_position + Vector3(0.0, 0.7, 0.0), _speed)
		return


func _strike(whom: Node3D, blow: HitInfo) -> void:
	if roots:
		blow.slow_time = maxf(blow.slow_time, ROOT_TIME)
		blow.slow_scale = 0.0
	var taken: bool = whom.call("receive_hit", blow)
	var caster: Player3D = attacker as Player3D
	if taken and caster != null and is_instance_valid(caster) and whom is Enemy3D:
		caster.prowess.bolt_landed(whom, blow.damage)
		if roots:
			caster.health.heal(1)


func _burst(at: Vector3, enemy: Node3D) -> void:
	if splash > 0.0:
		var here: Vector2 = Vector2(at.x, at.z)
		for e: Enemy3D in Enemy3D.find_in_arc(get_tree(), here, Vector2.ZERO, splash):
			if e != enemy:
				_strike(e, hit.echo(maxi(1, roundi(hit.damage * 0.5)), here, hit.knockback))
	_done = true
	global_position = at
	_history.push_front(at)
	_ball.visible = false
	_light.visible = false
	LightningHit3D.strike(get_parent(), at, enemy, world, (1.35 if hit.critical else 1.0) * (1.25 if splash > 0.0 else 1.0))
	struck.emit(at, enemy)
	SoundPlayer.at("bolt_hit", at)


func _target_ok() -> bool:
	return target != null and is_instance_valid(target) and not bool(target.call("is_dead"))


func _aim_point() -> Vector3:
	return target.global_position + Vector3(0.0, 0.7, 0.0)
