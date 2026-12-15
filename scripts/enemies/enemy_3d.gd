class_name Enemy3D
extends CharacterBody3D
## An enemy in the 3D world, everything from its EnemyDefinition (3D group):
## the skinned model, health, speeds, the attack (a melee blow or a
## Fireball3D) and the loot.
##
## Behaviour: idles and wanders round its home; notices the player within
## aggro_radius_3d (or when hit, and then calls its camp mates in), chases,
## attacks when in range – melee: walks up and swings, the blow lands at
## attack_hit_at_3d if the player is still in reach and in front; ranged:
## keeps keep_distance_3d, casts from attack_range_3d. Gives up and walks home
## (healing) when the player leaves leash_radius_3d round the home or dies.
## Hits (receive_hit) flash it, stagger it briefly and shove it back. At 0
## health it falls, spills its coins as ResourceDrop3Ds and sinks away.
## Group "enemies_3d"; never subtracts health itself (HealthComponent).

signal died(enemy: Enemy3D)
signal attacked(enemy: Enemy3D)

const GROUP: StringName = &"enemies_3d"
enum State { IDLE, WANDER, CHASE, ATTACK, HURT, RETURN, DEAD }

@export var definition: EnemyDefinition
## Who it hunts (the player); set by whoever spawns it.
var target: Player3D
var world: ForestWorld
var home: Vector3
## Camp it belongs to (mates are alerted together).
var camp: int = -1

var state: State = State.IDLE
var _state_time: float = 0.0
var _wait: float = 1.0
var _goal: Vector2
var _cooldown: float = 0.0
var _attack_done: bool = false
var _push: Vector2 = Vector2.ZERO
var _planar: Vector2 = Vector2.ZERO
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _anim: AnimationPlayer
var _flash: StandardMaterial3D
var _bar: Node3D
var _bar_fill: MeshInstance3D
var _bar_time: float = 0.0
var _targeted: bool = false
var _outline: ShaderMaterial
var _ring: MeshInstance3D

const OUTLINE_SHADER: Shader = preload("res://assets/shaders/outline_3d.gdshader")

@onready var health: HealthComponent = $Health
@onready var _visual: Node3D = $Visual


func _ready() -> void:
	add_to_group(GROUP)
	_rng.randomize()
	if definition == null:
		return
	health.reset(definition.max_health_3d)
	health.damaged.connect(_on_damaged)
	health.died.connect(_on_died)
	health.health_changed.connect(func(_c: int, _m: int) -> void: _refresh_bar())
	var shape: CollisionShape3D = $Shape
	shape.shape = shape.shape.duplicate()
	(shape.shape as CapsuleShape3D).radius = definition.body_radius_3d
	if ResourceLoader.exists(definition.model_3d):
		var model: Node3D = (load(definition.model_3d) as PackedScene).instantiate()
		model.scale = Vector3.ONE * definition.model_scale_3d
		_visual.add_child(model)
		_anim = model.find_child("AnimationPlayer", true, false) as AnimationPlayer
		if _anim:
			for a: String in ["idle", "walk"]:
				if _anim.has_animation(a):
					_anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR
			_anim.play("idle")
			_anim.seek(_rng.randf() * 2.0, true)
	_flash = StandardMaterial3D.new()
	_flash.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_flash.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_flash.albedo_color = Color(1.0, 0.95, 0.85, 0.0)
	_outline = ShaderMaterial.new()
	_outline.shader = OUTLINE_SHADER
	_outline.next_pass = _flash
	_apply_overlay()
	_build_bar()
	_build_ring()
	_visual.rotation.y = _rng.randf() * TAU
	home = global_position
	_wait = _rng.randf_range(0.5, 2.5)


func is_dead() -> bool:
	return state == State.DEAD


## Marks it as the player's auto-target: an outline, a ring at its feet and
## its health bar (TargetSelector3D).
func set_targeted(on: bool) -> void:
	_targeted = on and not is_dead()
	_apply_overlay()
	if _ring:
		_ring.visible = _targeted
	if _targeted:
		_show_bar()
	elif _bar and _bar_time <= 0.0:
		_bar.visible = false


func is_targeted() -> bool:
	return _targeted


func _apply_overlay() -> void:
	for mi: Node in _visual.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).material_overlay = _outline if _targeted else _flash


func is_hostile() -> bool:
	return state in [State.CHASE, State.ATTACK, State.HURT]


## Anything hittable: true when the hit was taken.
func receive_hit(hit: HitInfo) -> bool:
	if is_dead():
		return false
	return health.apply_hit(hit)


## Starts hunting the player (when a camp mate is hit or spots them).
func alert() -> void:
	if state in [State.IDLE, State.WANDER, State.RETURN] and _target_ok():
		_set_state(State.CHASE)


func _physics_process(delta: float) -> void:
	if definition == null:
		return
	_state_time += delta
	_cooldown = maxf(0.0, _cooldown - delta)
	var desired: Vector2 = Vector2.ZERO
	var speed: float = 0.0
	var me: Vector2 = _ground()
	match state:
		State.IDLE:
			if _state_time >= _wait:
				_pick_wander()
			_look_for_player()
		State.WANDER:
			if me.distance_to(_goal) < 0.4 or _state_time > 8.0:
				_set_state(State.IDLE)
				_wait = _rng.randf_range(1.5, 4.0)
			desired = me.direction_to(_goal)
			speed = definition.wander_speed_3d
			_look_for_player()
		State.RETURN:
			var h: Vector2 = Vector2(home.x, home.z)
			if me.distance_to(h) < 1.0:
				health.reset()
				_set_state(State.IDLE)
			desired = me.direction_to(h)
			speed = definition.wander_speed_3d * 1.8
		State.CHASE:
			if not _target_ok() or _target_ground().distance_to(Vector2(home.x, home.z)) > definition.leash_radius_3d:
				_set_state(State.RETURN)
			else:
				var r: Array = _chase(me)
				desired = r[0]
				speed = r[1]
		State.ATTACK:
			_face(_target_ground() - me if _target_ok() else Vector2.ZERO, delta, 10.0)
			var t: float = _state_time / definition.attack_time_3d
			if not _attack_done and t >= definition.attack_hit_at_3d:
				_attack_done = true
				_strike()
			if t >= 1.0:
				_cooldown = definition.attack_cooldown_3d * _rng.randf_range(0.85, 1.2)
				_set_state(State.CHASE)
		State.HURT:
			if _state_time >= 0.35:
				_set_state(State.CHASE if _target_ok() else State.RETURN)
		State.DEAD:
			pass
	_move(desired, speed, delta)
	_update_anim(delta, speed)
	if _bar and _bar.visible and not _targeted:
		_bar_time -= delta
		if _bar_time <= 0.0:
			_bar.visible = false
	if _ring and _ring.visible:
		_ring.rotate_y(delta * 1.2)


# ---------------------------------------------------------------- behaviour

func _chase(me: Vector2) -> Array:
	var tp: Vector2 = _target_ground()
	var to: Vector2 = tp - me
	var d: float = to.length()
	var dir: Vector2 = to / maxf(d, 0.001)
	if definition.attack_kind_3d == "ranged":
		if d < definition.keep_distance_3d:
			return [-dir, definition.chase_speed_3d * 0.8]  # back off (facing kept below)
		if d > definition.attack_range_3d * 0.85:
			return [dir, definition.chase_speed_3d]
		if _cooldown <= 0.0 and _clear_shot():
			_start_attack()
			return [Vector2.ZERO, 0.0]
		return [dir.orthogonal() * (1.0 if int(_state_time) % 4 < 2 else -1.0), definition.wander_speed_3d]
	var reach: float = definition.attack_range_3d
	if d <= reach:
		if _cooldown <= 0.0:
			_start_attack()
		return [Vector2.ZERO, 0.0]
	return [dir, definition.chase_speed_3d]


func _start_attack() -> void:
	_set_state(State.ATTACK)
	_attack_done = false
	_play(definition.attack_anim_3d, definition.attack_time_3d)
	attacked.emit(self)


func _strike() -> void:
	if not _target_ok():
		return
	if definition.attack_kind_3d == "ranged":
		var fb: Fireball3D = Fireball3D.new()
		fb.damage = definition.attack_damage_3d
		fb.world = world
		fb.source = self
		fb.target = target
		get_parent().add_child(fb)
		var f: Vector2 = _facing()
		var from: Vector3 = global_position + Vector3(f.x * 0.45 + f.y * 0.15, 1.05, f.y * 0.45 - f.x * 0.15)
		var aim: Vector3 = target.global_position + Vector3(0.0, 0.95, 0.0)
		aim += target.velocity * (from.distance_to(aim) / definition.projectile_speed_3d) * 0.5
		fb.launch(from, aim, definition.projectile_speed_3d)
		return
	var to: Vector2 = _target_ground() - _ground()
	if to.length() > definition.attack_range_3d + 0.45:
		return
	if to.length() > 0.2 and rad_to_deg(_facing().angle_to(to.normalized())) > 70.0:
		return
	var hit: HitInfo = HitInfo.new(definition.attack_damage_3d, _ground(), 3.0, self)
	target.receive_hit(hit)


func _look_for_player() -> void:
	if _target_ok() and _ground().distance_to(_target_ground()) <= definition.aggro_radius_3d \
			and _target_ground().distance_to(Vector2(home.x, home.z)) < definition.leash_radius_3d:
		_set_state(State.CHASE)
		_alert_camp()


func _pick_wander() -> void:
	for i: int in 6:
		var q: Vector2 = Vector2(home.x, home.z) + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(1.0, 5.0)
		if world == null or world.is_walkable(q.x, q.y):
			_goal = q
			_set_state(State.WANDER)
			return
	_wait = 1.0
	_state_time = 0.0


func _alert_camp() -> void:
	for n: Node in get_tree().get_nodes_in_group(GROUP):
		var e: Enemy3D = n as Enemy3D
		if e != self and e != null and not e.is_dead() and (e.camp == camp and camp >= 0
				or e.global_position.distance_to(global_position) < 9.0):
			e.alert()


func _clear_shot() -> bool:
	var from: Vector3 = global_position + Vector3(0.0, 1.05, 0.0)
	var to: Vector3 = target.global_position + Vector3(0.0, 0.95, 0.0)
	var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(from, to, 1)
	return get_world_3d().direct_space_state.intersect_ray(q).is_empty()


# ---------------------------------------------------------------- hits

func _on_damaged(hit: HitInfo) -> void:
	_show_bar()
	var tw: Tween = create_tween()
	_flash.albedo_color.a = 0.5
	tw.tween_property(_flash, "albedo_color:a", 0.0, 0.18)
	var away: Vector2 = _ground() - hit.source_position
	if away.length() < 0.01:
		away = -_facing()
	_push = away.normalized() * hit.knockback * (1.0 - definition.poise_3d)
	if health.is_dead():
		return
	_alert_camp()
	if hit.attacker is Player3D and target == null:
		target = hit.attacker
	# A blow interrupts an attack before it lands; after the blow it is ignored.
	if (state != State.ATTACK or not _attack_done) and _rng.randf() >= definition.poise_3d:
		_set_state(State.HURT)
		_play(&"hurt", 0.35)


func _on_died() -> void:
	_set_state(State.DEAD)
	set_targeted(false)
	remove_from_group(GROUP)
	collision_layer = 0
	_play(&"die", 1.3)
	if _bar:
		_bar.visible = false
	_drop_loot()
	died.emit(self)
	var tw: Tween = create_tween()
	tw.tween_interval(5.0)
	tw.tween_property(_visual, "position:y", -0.9, 2.0).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	tw.tween_callback(queue_free)


func _drop_loot() -> void:
	if definition.drop_item == null:
		return
	var amount: int = definition.roll_drop_amount(_rng)
	if amount <= 0:
		return
	ResourceDrop3D.spill(get_parent(), world, definition.drop_item, amount,
		ResourceDrop3D.mesh_from(definition.drop_model_3d), 1.0, global_position, definition.drop_piles_3d, _rng)


# ---------------------------------------------------------------- movement / visuals

func _move(desired: Vector2, speed: float, delta: float) -> void:
	var want: Vector2 = desired * speed
	# Keep off camp mates and the player.
	for n: Node in get_tree().get_nodes_in_group(GROUP):
		var e: Node3D = n as Node3D
		if e != self:
			var d: Vector2 = _ground() - Vector2(e.global_position.x, e.global_position.z)
			if d.length() < 0.9 and d.length() > 0.001:
				want += d.normalized() * (0.9 - d.length()) * 4.0
	if _target_ok():
		var d: Vector2 = _ground() - _target_ground()
		if d.length() < 0.8 and d.length() > 0.001:
			want += d.normalized() * (0.8 - d.length()) * 6.0
	_planar = _planar.move_toward(want, 14.0 * delta)
	var v: Vector2 = _planar + _push
	_push = _push.move_toward(Vector2.ZERO, 12.0 * delta)
	if world:
		var p: Vector2 = _ground()
		if v.x != 0.0 and not world.is_walkable(p.x + signf(v.x) * 0.4 + v.x * delta, p.y):
			v.x = 0.0
		if v.y != 0.0 and not world.is_walkable(p.x, p.y + signf(v.y) * 0.4 + v.y * delta):
			v.y = 0.0
	velocity = Vector3(v.x, 0.0, v.y)
	move_and_slide()
	if world:
		global_position.y = world.height_at(global_position.x, global_position.z)
	if state in [State.CHASE] and _target_ok():
		_face(_target_ground() - _ground(), delta, 8.0)
	elif _planar.length() > 0.3 and state != State.DEAD:
		_face(_planar, delta, 8.0)


func _update_anim(_delta: float, _speed: float) -> void:
	if _anim == null or state in [State.ATTACK, State.HURT, State.DEAD]:
		return
	var speed: float = _planar.length()
	var want: StringName = &"walk" if speed > 0.4 else &"idle"
	if _anim.current_animation != want:
		_anim.play(want, 0.15)
	_anim.speed_scale = clampf(speed / definition.walk_anim_speed_3d, 0.5, 1.8) if want == &"walk" else 1.0


func _play(anim_name: StringName, duration: float) -> void:
	if _anim and _anim.has_animation(anim_name):
		_anim.play(anim_name, 0.06)
		_anim.seek(0.0, true)
		_anim.speed_scale = _anim.get_animation(anim_name).length / maxf(duration, 0.05)


func _face(dir: Vector2, delta: float, rate: float) -> void:
	if dir.length() > 0.01:
		_visual.rotation.y = lerp_angle(_visual.rotation.y, atan2(dir.x, dir.y), 1.0 - exp(-rate * delta))


func _facing() -> Vector2:
	return Vector2(sin(_visual.rotation.y), cos(_visual.rotation.y))


func _build_bar() -> void:
	_bar = Node3D.new()
	_bar.name = "HealthBar"
	_bar.position.y = definition.height_3d + 0.2
	_bar.visible = false
	add_child(_bar)
	var mk: Callable = func(color: Color, size: Vector2, z: float) -> MeshInstance3D:
		var mi: MeshInstance3D = MeshInstance3D.new()
		var q: QuadMesh = QuadMesh.new()
		q.size = size
		mi.mesh = q
		var m: StandardMaterial3D = StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
		m.no_depth_test = true
		m.albedo_color = color
		m.render_priority = int(z)
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_bar.add_child(mi)
		return mi
	mk.call(Color(0.06, 0.05, 0.04), Vector2(0.74, 0.11), 0)
	_bar_fill = mk.call(Color(0.84, 0.2, 0.17), Vector2(0.7, 0.07), 1)


func _build_ring() -> void:
	_ring = MeshInstance3D.new()
	_ring.name = "TargetRing"
	var t: TorusMesh = TorusMesh.new()
	t.inner_radius = definition.body_radius_3d + 0.22
	t.outer_radius = definition.body_radius_3d + 0.3
	t.rings = 32
	t.ring_segments = 4
	_ring.mesh = t
	_ring.scale = Vector3(1.0, 0.15, 1.0)
	_ring.position.y = 0.06
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_color = Color(1.0, 0.82, 0.38, 0.85)
	_ring.material_override = m
	_ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_ring.visible = false
	add_child(_ring)


func _show_bar() -> void:
	if _bar == null:
		return
	_bar.visible = true
	_bar_time = 4.0
	_refresh_bar()


func _refresh_bar() -> void:
	if _bar_fill == null:
		return
	var f: float = float(health.current) / float(maxi(health.max_health, 1))
	# Billboards ignore node scale: resize the quad, shifted so it shrinks to the left.
	var q: QuadMesh = _bar_fill.mesh as QuadMesh
	q.size.x = 0.7 * maxf(f, 0.001)
	q.center_offset = Vector3(-0.35 * (1.0 - f), 0.0, 0.0)


func _set_state(s: State) -> void:
	state = s
	_state_time = 0.0


func _target_ok() -> bool:
	return target != null and is_instance_valid(target) and not target.is_dead()


func _ground() -> Vector2:
	return Vector2(global_position.x, global_position.z)


func _target_ground() -> Vector2:
	return Vector2(target.global_position.x, target.global_position.z)


## Living enemies within `reach` (metres to their edge) of `origin`, and inside
## `arc_degrees` round `facing` (Vector2.ZERO = any direction). Nearest first.
static func find_in_arc(tree: SceneTree, origin: Vector2, facing: Vector2, reach: float, arc_degrees: float = 360.0) -> Array[Enemy3D]:
	var out: Array[Enemy3D] = []
	for n: Node in tree.get_nodes_in_group(GROUP):
		var e: Enemy3D = n as Enemy3D
		if e == null or e.is_dead():
			continue
		var to: Vector2 = Vector2(e.global_position.x, e.global_position.z) - origin
		var r: float = e.definition.body_radius_3d if e.definition else 0.3
		if to.length() - r > reach:
			continue
		if facing != Vector2.ZERO and to.length() > r + 0.3 and rad_to_deg(absf(facing.angle_to(to))) > arc_degrees * 0.5:
			continue
		out.append(e)
	out.sort_custom(func(a: Enemy3D, b: Enemy3D) -> bool:
		return a.global_position.distance_squared_to(Vector3(origin.x, a.global_position.y, origin.y)) \
			< b.global_position.distance_squared_to(Vector3(origin.x, b.global_position.y, origin.y)))
	return out
