class_name Enemy3D
extends CharacterBody3D
## A creature of the 3D world, friend of nobody: everything from its
## EnemyDefinition – the skinned model, health, speeds, temper, attacks
## (EnemyAttacks3D does them) and the loot.
##
## Behaviour: idles, grazes or howls and wanders round its home. What it does
## about the player is its temper: the aggressive chase whoever comes within
## aggro_radius_3d, the neutral only who hurts them, the skittish run when hurt,
## the timid when someone comes near; its band does the same with it. Chasing,
## it attacks when in range – melee: walks up, the blow lands at
## attack_hit_at_3d if the player is still in reach and in front; ranged: keeps
## keep_distance_3d, throws from attack_range_3d – and now and then uses its
## second attack. Gives up and walks home (healing) when the player leaves
## leash_radius_3d round the home or dies.
## Hits (receive_hit) flash it, stagger it briefly and shove it back. At 0
## health it falls, spills its loot as ResourceDrop3Ds and sinks away.
## Far from the player its band puts it to sleep (set_awake).
## Group "enemies_3d"; never subtracts health itself (HealthComponent).

signal died(enemy: Enemy3D)
signal attacked(enemy: Enemy3D)
## It has seen the player: comes for him, or runs.
signal noticed(enemy: Enemy3D)
## It does what it does when left alone (howls, grazes).
signal pastime_began(what: StringName)

const GROUP: StringName = &"enemies_3d"
const AWAKE: StringName = &"enemies_awake"
enum State { IDLE, WANDER, CHASE, ATTACK, HURT, RETURN, FLEE, DEAD, BESET }

const OUTLINE_SHADER: Shader = preload("res://assets/shaders/outline_3d.gdshader")
## Fleeing: until this far away, and at least this long.
const SAFE_DISTANCE: float = 24.0
## What a bolt of the player left on it lasts this long (s).
const CHARGE_TIME: float = 4.0
## Driven on by a howl: faster for this long.
const RAGE_TIME: float = 8.0

@export var definition: EnemyDefinition
## Its pale light, for a spirit (EnemyDefinition.spirit).
var spirit_glow: SpiritGlow3D
## Who it hunts (the player); set by whoever spawns it.
var target: Player3D
var world: ForestWorld
## Its level (0 = its definition's base_level): set from where it lives (EnemyBands3D) before or after it is added.
var level: int = 0
var home: Vector3
## Its band is on the move (WildSpawns3D moves `home`): it keeps up, running when `hurry`.
var hurry: bool = false
## Farther than this from its home it goes after it at once.
const FOLLOW: float = 7.0
## Somebody of the story it goes for instead of the player (Story, a step's "beset"), and from which side.
var prey: Node3D
var _side: float = 0.0
## Band it belongs to (mates are alerted together) and the spawner it came from.
var camp: int = -1
## Which of the band it is.
var member: int = 0

var state: State = State.IDLE
var marks: EnemyMarks3D
var _state_time: float = 0.0
var _wait: float = 1.0
var _goal: Vector2
var _cooldown: float = 0.0
var _special_cooldown: float = 0.0
var _special: bool = false  # the attack under way is the second one
var _attack_done: bool = false
var _pastime_left: float = 0.0
var _rage: float = 0.0
var _charge: float = 0.0
var _fear: float = 0.0  # runs from a war cry for this long
var _stagger: float = 0.35  # how long this one keeps it from anything (s)
var status: StatusEffects
var _push: Vector2 = Vector2.ZERO
# Getting round trunks and rocks: how long it has been stuck, and the detour under way.
var _stuck: float = 0.0
var _detour: float = 0.0
var _detour_side: float = 1.0
var _planar: Vector2 = Vector2.ZERO
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _anim: AnimationPlayer
var _model: Node3D
var _flash: StandardMaterial3D
var _outline: ShaderMaterial
var _standing_out: bool = false
var _targeted: bool = false

@onready var health: HealthComponent = $Health
@onready var _visual: Node3D = $Visual


func _ready() -> void:
	add_to_group(GROUP)
	add_to_group(AWAKE)
	_rng.randomize()
	if definition == null:
		return
	if level <= 0:
		level = made_for()
	health.reset(scaled_health())
	status = StatusEffects.new()
	status.name = "Status"
	status.health = health
	add_child(status)
	health.damaged.connect(_on_damaged)
	health.died.connect(_on_died)
	var shape: CollisionShape3D = $Shape
	shape.shape = shape.shape.duplicate()
	var capsule: CapsuleShape3D = shape.shape
	capsule.radius = minf(definition.body_radius_3d, 0.8)
	capsule.height = maxf(capsule.height, capsule.radius * 2.0)
	shape.position.y = capsule.height * 0.5
	if ResourceLoader.exists(definition.model_3d):
		_model = (load(definition.model_3d) as PackedScene).instantiate()
		_model.scale = Vector3.ONE * definition.model_scale_3d
		_visual.add_child(_model)
		_anim = _model.find_child("AnimationPlayer", true, false) as AnimationPlayer
		if _anim:
			for a: String in ["idle", "walk", "run"]:
				if _anim.has_animation(a):
					_anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR
			_anim.play("idle")
			_anim.seek(_rng.randf() * 2.0, true)
		if definition.spirit:
			spirit_glow = SpiritGlow3D.new()
			spirit_glow.name = "SpiritGlow"
			_visual.add_child(spirit_glow)
			spirit_glow.dress(_model, definition.height_3d)
	_flash = StandardMaterial3D.new()
	_flash.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_flash.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_flash.albedo_color = Color(1.0, 0.95, 0.85, 0.0)
	_outline = ShaderMaterial.new()
	_outline.shader = OUTLINE_SHADER
	_outline.next_pass = _flash
	_outline.set_shader_parameter("behind", clampf(definition.body_radius_3d * 1.1, 0.3, 0.9))
	marks = EnemyMarks3D.new()
	marks.name = "Marks"
	add_child(marks)
	marks.setup(definition, health, self)
	_visual.rotation.y = _rng.randf() * TAU
	home = global_position
	_special_cooldown = _rng.randf_range(0.5, 1.5)
	_wait = _rng.randf_range(0.5, 2.5)


## The level its definition's numbers are made for (an elite shows two above its base, its numbers are already an elite's).
func made_for() -> int:
	return definition.base_level + (WorldLevels.ELITE if definition.elite else 0)


## How much more it can take than its definition says, by its level above what it is made for: +12 % a level.
func scaled_health() -> int:
	return roundi(definition.max_health_3d * (1.0 + 0.12 * maxi(0, level - made_for())))


## Its blows: +8 % a level above its base.
func hit_damage(base: int) -> int:
	return maxi(1, roundi(base * (1.0 + 0.08 * maxi(0, level - made_for()))))


## A new level (a band spawned somewhere stronger, the showcase): health follows.
func set_level(lv: int) -> void:
	level = maxi(1, lv)
	if definition != null and health != null and not is_dead():
		health.reset(scaled_health())
	if marks != null:
		marks.refresh_level()


## Experience for killing it, by its level against `player_level`.
func experience_for(player_level: int) -> int:
	var base: float = definition.experience() * (1.0 + 0.12 * maxi(0, level - made_for()))
	return maxi(1, roundi(base * WorldLevels.experience_scale(level, player_level)))


## The attack under way is its second one.
func is_special() -> bool:
	return _special


func is_dead() -> bool:
	return state == State.DEAD


## Asleep it neither thinks, moves nor shows: for enemies far from the player.
func set_awake(on: bool) -> void:
	if on == is_in_group(AWAKE) or is_dead():
		return
	visible = on
	process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED
	if on:
		add_to_group(AWAKE)
	else:
		remove_from_group(AWAKE)
		if state != State.IDLE:  # back home meanwhile
			global_position = home
			_recover()
			_set_state(State.IDLE)


## Marks it as the player's auto-target: an outline, a ring at its feet and
## its health bar (TargetSelector3D).
func set_targeted(on: bool) -> void:
	_targeted = on and not is_dead()
	_show_overlay(_look())
	marks.set_targeted(_targeted)


func is_targeted() -> bool:
	return _targeted


func is_hostile() -> bool:
	return state in [State.CHASE, State.ATTACK] or (state == State.HURT and not _runs())


## How much it matters as a target: 2 = fighting, 1 = would attack, 0 = leaves the player alone.
func threat() -> int:
	return 2 if is_hostile() else 1 if definition.temper == "aggressive" else 0


## Anything hittable: true when the hit was taken.
func receive_hit(hit: HitInfo) -> bool:
	if is_dead():
		return false
	var taken: bool = health.apply_hit(hit)
	if taken and not is_dead():
		var slow: float = hit.slow_time
		hit.slow_time *= 1.0 - definition.poise_3d * 0.5  # only for this one, the bolt may go on
		status.take(hit)
		hit.slow_time = slow
		if hit.charged:
			_charge = CHARGE_TIME
	return taken


## Struck by the player's magic a moment ago.
func is_charged() -> bool:
	return _charge > 0.0


## Staggered, slowed, poisoned or bleeding.
func is_weakened() -> bool:
	return state == State.HURT or status.slow_left > 0.0 or status.poison_left > 0 or status.bleed_left > 0


## Whole again.
func _recover() -> void:
	health.reset()
	status.clear()


## Stirred up by a mate that was hit or spotted the player.
func alert() -> void:
	if state in [State.IDLE, State.WANDER, State.RETURN] and _target_ok():
		_set_state(State.FLEE if _runs() else State.CHASE)


## Called out (Bear's Challenge): comes for the player wherever it is.
func provoke(by: Player3D) -> void:
	if is_dead() or _runs():
		return
	target = by
	_fear = 0.0
	if state in [State.IDLE, State.WANDER, State.RETURN, State.FLEE, State.BESET]:
		_set_state(State.CHASE)


## Goes for `who` and keeps snapping at him (he takes no harm) till the player strikes it or it is provoked.
func beset(who: Node3D, side: float) -> void:
	prey = who
	_side = side
	if state in [State.IDLE, State.WANDER, State.RETURN]:
		_set_state(State.BESET)


## Scared (War Cry): turns and runs for `time` seconds, then comes back.
func frighten(time: float, of: Player3D) -> void:
	if is_dead():
		return
	target = of
	_fear = time
	_set_state(State.FLEE)


## A howl: the whole band runs faster for a while.
func drive_band() -> void:
	for e: Enemy3D in _band():
		e._rage = RAGE_TIME
		e.alert()


func ground() -> Vector2:
	return Vector2(global_position.x, global_position.z)


func target_ground() -> Vector2:
	return Vector2(target.global_position.x, target.global_position.z)


func facing() -> Vector2:
	return Vector2(sin(_visual.rotation.y), cos(_visual.rotation.y))


func _physics_process(delta: float) -> void:
	if definition == null or is_dead():
		return
	_state_time += delta
	_cooldown = maxf(0.0, _cooldown - delta)
	_special_cooldown = maxf(0.0, _special_cooldown - delta)
	_rage = maxf(0.0, _rage - delta)
	_charge = maxf(0.0, _charge - delta)
	_fear = maxf(0.0, _fear - delta)
	var desired: Vector2 = Vector2.ZERO
	var speed: float = 0.0
	var me: Vector2 = ground()
	match state:
		State.IDLE:
			if _state_time >= _wait or me.distance_to(Vector2(home.x, home.z)) > FOLLOW:
				_pick_wander()
			_look_for_player()
		State.WANDER:
			if me.distance_to(_goal) < 0.4 or _state_time > 8.0:
				_rest()
			desired = me.direction_to(_goal)
			speed = definition.wander_speed_3d
			if me.distance_to(Vector2(home.x, home.z)) > FOLLOW:  # left behind by its band
				speed = definition.chase_speed_3d if hurry else definition.wander_speed_3d * 1.7
			_look_for_player()
		State.RETURN:
			var h: Vector2 = Vector2(home.x, home.z)
			if me.distance_to(h) < 1.0 or _state_time > 40.0:
				_recover()
				_rest()
			desired = me.direction_to(h)
			speed = definition.wander_speed_3d * 1.8
		State.FLEE:
			if not _runs():  # only scared
				if _fear > 0.0 and _target_ok():
					desired = target_ground().direction_to(me)
					speed = definition.chase_speed_3d
				else:
					_set_state(State.CHASE)
			elif not _target_ok() or (_state_time > 2.5 and me.distance_to(target_ground()) > SAFE_DISTANCE):
				_settle(me)
			else:
				desired = target_ground().direction_to(me)
				speed = definition.chase_speed_3d
		State.CHASE:
			if not _target_ok() or target_ground().distance_to(Vector2(home.x, home.z)) > definition.leash_radius_3d:
				_set_state(State.RETURN)
			else:
				var r: Array = _chase(me)
				desired = r[0]
				speed = float(r[1]) * (1.3 if _rage > 0.0 else 1.0)
		State.BESET:
			var b: Array = _harry(me, delta)
			desired = b[0]
			speed = b[1]
		State.ATTACK:
			_attack(me, delta)
		State.HURT:
			if _state_time >= _stagger:
				_set_state(State.RETURN if not _target_ok() else State.FLEE if _runs() or _fear > 0.0 else State.CHASE)
	speed *= status.speed_scale()
	if speed > 0.0:
		desired = _steer(me, _round_obstacles(desired, speed, delta))
	_move(desired, speed, delta)
	_update_anim(delta)
	if is_hostile():
		marks.keep_bar()
	marks.tick(delta)


# ---------------------------------------------------------------- behaviour

func _chase(me: Vector2) -> Array:
	var to: Vector2 = target_ground() - me
	var d: float = to.length()
	var dir: Vector2 = to / maxf(d, 0.001)
	if definition.special != "none" and _special_cooldown <= 0.0 and d >= definition.special_min and d <= definition.special_max \
			and (definition.special != "bolt" or _clear_shot()):
		_start_attack(true)
		return [Vector2.ZERO, 0.0]
	if definition.attack_kind_3d == "ranged":
		if d < definition.keep_distance_3d:
			return [-dir, definition.chase_speed_3d * 0.8]  # back off (facing kept below)
		if d > definition.attack_range_3d * 0.85:
			return [dir, definition.chase_speed_3d]
		if _cooldown <= 0.0 and _clear_shot():
			_start_attack(false)
			return [Vector2.ZERO, 0.0]
		return [dir.orthogonal() * (1.0 if int(_state_time) % 4 < 2 else -1.0), definition.wander_speed_3d]
	if d <= definition.attack_range_3d:
		if _cooldown <= 0.0:
			_start_attack(false)
		return [Vector2.ZERO, 0.0]
	return [dir, definition.chase_speed_3d]


## Round its prey, each from its own side: up to him, a snap, a breath.
func _harry(me: Vector2, delta: float) -> Array:
	if not is_instance_valid(prey) or not prey.is_visible_in_tree():
		_set_state(State.RETURN)
		return [Vector2.ZERO, 0.0]
	var at: Vector2 = Vector2(prey.global_position.x, prey.global_position.z)
	var spot: Vector2 = at + Vector2.from_angle(_side) * (definition.attack_range_3d + 0.1)
	if me.distance_to(spot) > 0.6 and _pastime_left <= 0.0:
		return [me.direction_to(spot), definition.chase_speed_3d if me.distance_to(spot) > 3.0 else definition.wander_speed_3d * 1.5]
	_face(at - me, delta, 9.0)
	if _cooldown <= 0.0:
		_cooldown = definition.attack_cooldown_3d * _rng.randf_range(1.0, 2.0)
		_pastime_left = definition.attack_time_3d
		_play(definition.attack_anim_3d, definition.attack_time_3d)
		attacked.emit(self)
	return [Vector2.ZERO, 0.0]


func _start_attack(second: bool) -> void:
	_set_state(State.ATTACK)
	_special = second
	_attack_done = false
	if second:
		_play(definition.special_anim, definition.special_time)
	else:
		_play(definition.attack_anim_3d, definition.attack_time_3d)
	attacked.emit(self)


func _attack(me: Vector2, delta: float) -> void:
	var length: float = definition.special_time if _special else definition.attack_time_3d
	var lands: float = definition.special_hit_at if _special else definition.attack_hit_at_3d
	var t: float = _state_time / length
	if _target_ok() and t < lands:  # commits to a direction once the blow falls
		_face(target_ground() - me, delta, 10.0)
	if not _attack_done and t >= lands:
		_attack_done = true
		if _target_ok():
			if _special:
				EnemyAttacks3D.special(self)
			else:
				EnemyAttacks3D.strike(self)
	if t >= 1.0:
		_cooldown = definition.attack_cooldown_3d * _rng.randf_range(0.85, 1.2) * (0.5 if _special else 1.0)
		if _special:
			_special_cooldown = definition.special_cooldown * _rng.randf_range(0.85, 1.25)
		_set_state(State.CHASE)


func _look_for_player() -> void:
	if definition.temper not in ["aggressive", "timid"] or not _target_ok():
		return
	if ground().distance_to(target_ground()) > definition.aggro_radius_3d * target.stats.scale(Stats.NOTICED):
		return
	if definition.temper == "timid":
		_set_state(State.FLEE)
	elif target_ground().distance_to(Vector2(home.x, home.z)) < definition.leash_radius_3d:
		_set_state(State.CHASE)
	else:
		return
	_alert_band()


## Stands a while, maybe with its pastime.
func _rest() -> void:
	_set_state(State.IDLE)
	_wait = _rng.randf_range(1.5, 4.0)
	if definition.pastime != &"" and _anim and _anim.has_animation(definition.pastime) and _rng.randf() < 0.55:
		_pastime_left = _anim.get_animation(definition.pastime).length
		_wait = _pastime_left + 0.3
		_play(definition.pastime, _pastime_left)
		pastime_began.emit(definition.pastime)


## Got away: lives on where it stands if that is far from its old home's danger, else walks back.
func _settle(me: Vector2) -> void:
	if _target_ok() and target_ground().distance_to(Vector2(home.x, home.z)) < SAFE_DISTANCE and me.distance_to(Vector2(home.x, home.z)) < 60.0:
		home = global_position
	_recover()
	_set_state(State.RETURN)


func _pick_wander() -> void:
	for i: int in 6:
		var q: Vector2 = Vector2(home.x, home.z) + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(1.0, 5.0 + definition.body_radius_3d * 3.0)
		if world == null or world.is_walkable(q.x, q.y):
			_goal = q
			_set_state(State.WANDER)
			return
	_wait = 1.0
	_state_time = 0.0


func _runs() -> bool:
	return definition.temper in ["skittish", "timid"]


## The living of its own band, itself included.
func _band() -> Array[Enemy3D]:
	var out: Array[Enemy3D] = []
	for n: Node in get_tree().get_nodes_in_group(AWAKE):
		var e: Enemy3D = n as Enemy3D
		if e != null and not e.is_dead() and (e == self or (e.get_parent() == get_parent() and e.camp == camp and camp >= 0)
				or (e.definition == definition and e.global_position.distance_to(global_position) < 9.0)):
			out.append(e)
	return out


func _alert_band() -> void:
	for e: Enemy3D in _band():
		if e != self:
			e.alert()


func _clear_shot() -> bool:
	var from: Vector3 = global_position + Vector3(0.0, 1.05, 0.0)
	var to: Vector3 = target.global_position + Vector3(0.0, 0.95, 0.0)
	var q: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(from, to, 1)
	return get_world_3d().direct_space_state.intersect_ray(q).is_empty()


# ---------------------------------------------------------------- hits

func _on_damaged(hit: HitInfo) -> void:
	marks.show_bar()
	if hit.lingering:
		return
	_flash.albedo_color.a = 0.5
	_show_overlay(_outline if _targeted else _flash)
	var tw: Tween = create_tween()
	tw.tween_property(_flash, "albedo_color:a", 0.0, 0.18)
	tw.tween_callback(func() -> void: _show_overlay(_look()))
	var away: Vector2 = ground() - hit.source_position
	if away.length() < 0.01:
		away = -facing()
	_push = away.normalized() * hit.knockback * (1.0 - definition.poise_3d)
	if health.is_dead():
		return
	if hit.attacker is Player3D and target == null:
		target = hit.attacker
	_alert_band()
	# A blow interrupts an attack before it lands; after the blow it is ignored.
	var stun: float = hit.stun * (1.0 - definition.poise_3d)
	if stun > 0.1 or ((state != State.ATTACK or not _attack_done) and _rng.randf() >= definition.poise_3d):
		_stagger = maxf(0.35, stun)
		_set_state(State.HURT)
		_play(&"hurt", _stagger)
	else:
		alert()


func _on_died() -> void:
	set_targeted(false)
	_set_state(State.DEAD)
	remove_from_group(GROUP)
	remove_from_group(AWAKE)
	collision_layer = 0
	_play(&"die", _anim.get_animation(&"die").length if _anim and _anim.has_animation(&"die") else 1.3)
	marks.hide_bar()
	_drop_loot()
	died.emit(self)
	_sink()


## Lies a while, then the ground takes it (a spirit melts away instead).
func _sink() -> void:
	if spirit_glow:
		spirit_glow.fade(2.5)
		var gone: Tween = create_tween()
		gone.tween_interval(3.0)
		gone.tween_callback(queue_free)
		return
	var tw: Tween = create_tween()
	tw.tween_interval(5.0)
	tw.tween_property(_visual, "position:y", -0.9 - definition.body_radius_3d, 2.0).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	tw.tween_callback(queue_free)


func _drop_loot() -> void:
	var drops: Dictionary[ItemDefinition, int] = loot_roll(_rng)
	for item: ItemDefinition in drops:
		ResourceDrop3D.spill(get_parent(), world, item, drops[item], ResourceDrop3D.mesh_from(item.model_3d),
			item.model_scale, _loot_at(), 3, _rng)


## What it leaves: its own loot (one more of a kind it drops for every 5 levels above what it is made for)
## and, from level 7, sometimes a find of its level's tier (LevelFinds; elites far more often, never the small game).
func loot_roll(rng: RandomNumberGenerator) -> Dictionary[ItemDefinition, int]:
	var out: Dictionary[ItemDefinition, int] = {}
	var more: int = maxi(0, level - made_for()) / 5
	for entry: LootEntry in definition.loot:
		if not may_drop(entry.item, level):
			continue
		var amount: int = entry.roll(rng)
		if amount > 0:
			out[entry.item] = out.get(entry.item, 0) + amount + (more if entry.item.max_stack > 1 else 0)
	var finds: LevelFinds = LevelFinds.get_default()
	if finds != null and definition.base_level > 1:
		var got: Dictionary[ItemDefinition, int] = finds.roll(level, finds.elite_chance if definition.elite else finds.foe_chance, rng)
		for item: ItemDefinition in got:
			out[item] = out.get(item, 0) + got[item]
	return out


## Rare gear (and the late materials of LATE) falls only from foes of RARE_FROM and above, epic from EPIC_FROM
## (their level where they live). Other materials keep falling: the White Stag's stone, a boss's heart, spirit essence.
const RARE_FROM: int = 10
const EPIC_FROM: int = 15
const LATE: PackedStringArray = ["primal_essence"]


static func may_drop(item: ItemDefinition, at_level: int) -> bool:
	if item == null:
		return false
	if item.rarity < 2 or not (item.equipment != null or item.weapon != null or LATE.has(item.id)):
		return true
	return at_level >= (EPIC_FROM if item.rarity >= 3 else RARE_FROM)


func _loot_at() -> Vector3:
	return global_position


# ---------------------------------------------------------------- movement / visuals

## Held up by a trunk or a rock it walks aside for a moment, then tries again.
func _round_obstacles(dir: Vector2, speed: float, delta: float) -> Vector2:
	if _detour > 0.0:
		_detour -= delta
		return dir.rotated(_detour_side * 1.35)
	var got: float = Vector2(get_real_velocity().x, get_real_velocity().z).length()
	_stuck = _stuck + delta if got < speed * 0.35 and _planar.length() > speed * 0.6 else 0.0
	if _stuck > 0.25:
		_stuck = 0.0
		_detour = _rng.randf_range(0.4, 0.8)
		_detour_side = -_detour_side if _rng.randf() < 0.7 else _detour_side
	return dir


## The way there round ponds and cliffs: the direction itself or the nearest one that can be walked.
func _steer(me: Vector2, dir: Vector2) -> Vector2:
	if world == null or dir == Vector2.ZERO:
		return dir
	for a: float in [0.0, 0.6, -0.6, 1.2, -1.2, 1.9, -1.9]:
		var d: Vector2 = dir.rotated(a)
		var near: Vector2 = me + d * 0.8
		var far: Vector2 = me + d * 2.2
		if world.is_walkable(near.x, near.y) and world.is_walkable(far.x, far.y):
			return d
	return dir


func _move(desired: Vector2, speed: float, delta: float) -> void:
	var want: Vector2 = desired * speed
	# Keep off mates and the player.
	var me: Vector2 = ground()
	for e: Enemy3D in _close_by(me):
		if e != self:
			want += _elbow(me - e.ground(), 0.28 + definition.body_radius_3d + e.definition.body_radius_3d, 4.0)
	if _target_ok():
		want += _elbow(me - target_ground(), 0.48 + definition.body_radius_3d, 6.0)
	_planar = _planar.move_toward(want, 14.0 * delta)
	var v: Vector2 = _planar + _push
	_push = _push.move_toward(Vector2.ZERO, 12.0 * delta)
	if v.length() > 0.01:
		if world:
			if v.x != 0.0 and not world.is_walkable(me.x + signf(v.x) * 0.4 + v.x * delta, me.y):
				v.x = 0.0
			if v.y != 0.0 and not world.is_walkable(me.x, me.y + signf(v.y) * 0.4 + v.y * delta):
				v.y = 0.0
		velocity = Vector3(v.x, 0.0, v.y)
		move_and_slide()
	else:
		velocity = Vector3.ZERO
	if world:
		global_position.y = world.height_at(global_position.x, global_position.z)
		_lean(delta)
	if state == State.CHASE and _target_ok():
		_face(target_ground() - me, delta, 8.0)
	elif _planar.length() > 0.3:
		_face(_planar, delta, 8.0)


## Who is awake, by squares of CROWD metres; written down anew once a physics frame for all (nobody elbows farther than a square).
const CROWD: float = 4.0
static var _crowd: Dictionary[Vector2i, Array] = {}
static var _crowd_at: int = -1


func _close_by(me: Vector2) -> Array[Enemy3D]:
	var now: int = Engine.get_physics_frames()
	if _crowd_at != now:
		_crowd_at = now
		_crowd.clear()
		for n: Node in get_tree().get_nodes_in_group(AWAKE):
			var e: Enemy3D = n as Enemy3D
			var c: Vector2i = Vector2i((e.ground() / CROWD).floor())
			if not _crowd.has(c):
				_crowd[c] = []
			_crowd[c].append(e)
	var out: Array[Enemy3D] = []
	var mine: Vector2i = Vector2i((me / CROWD).floor())
	for x: int in range(mine.x - 1, mine.x + 2):
		for z: int in range(mine.y - 1, mine.y + 2):
			for e: Variant in _crowd.get(Vector2i(x, z), []):
				if is_instance_valid(e):
					out.append(e)
	return out


func _elbow(away: Vector2, room: float, force: float) -> Vector2:
	var d: float = away.length()
	return away / d * (room - d) * force if d < room and d > 0.001 else Vector2.ZERO


## Four legs follow the slope of the ground.
func _lean(delta: float) -> void:
	if definition.body_length_3d <= 0.0 or _model == null:
		return
	var f: Vector2 = facing() * definition.body_length_3d
	var rise: float = world.height_at(global_position.x + f.x, global_position.z + f.y) - world.height_at(global_position.x - f.x, global_position.z - f.y)
	_model.rotation.x = lerp_angle(_model.rotation.x, clampf(-atan2(rise, definition.body_length_3d * 2.0), -0.5, 0.5), 1.0 - exp(-8.0 * delta))


func _update_anim(delta: float) -> void:
	if _anim == null or state in [State.ATTACK, State.HURT, State.DEAD]:
		return
	var speed: float = _planar.length()
	if _pastime_left > 0.0:
		_pastime_left -= delta
		if state in [State.IDLE, State.BESET] and speed < 0.6:
			return
		_pastime_left = 0.0
	var want: StringName = &"idle"
	var pace: float = 1.0
	if speed > 0.25:
		var runs: bool = _anim.has_animation(&"run") and speed > lerpf(definition.walk_anim_speed_3d, definition.run_anim_speed_3d, 0.35)
		want = &"run" if runs else &"walk"
		pace = clampf(speed / (definition.run_anim_speed_3d if runs else definition.walk_anim_speed_3d), 0.5, 2.0)
	if _anim.current_animation != want:
		_anim.play(want, 0.18)
	_anim.speed_scale = pace


func _play(anim_name: StringName, duration: float) -> void:
	if _anim and _anim.has_animation(anim_name):
		_anim.play(anim_name, 0.08)
		_anim.seek(0.0, true)
		_anim.speed_scale = _anim.get_animation(anim_name).length / maxf(duration, 0.05)


func _face(dir: Vector2, delta: float, rate: float) -> void:
	if dir.length() > 0.01:
		_visual.rotation.y = lerp_angle(_visual.rotation.y, atan2(dir.x, dir.y), 1.0 - exp(-rate * delta))


## It knows of the player and comes for him: a fine red edge round it (StandOut3D).
func stands_out() -> bool:
	return (is_hostile() or state == State.BESET) and not definition.spirit


## What is drawn over the model when nothing happens to it: the target's outline, the red edge while it fights, or nothing.
func _look() -> Material:
	return _outline if _targeted else StandOut3D.edge() if _standing_out and not is_dead() else null


## Puts the edge on or off when it has noticed the player or given up.
func _refresh_look() -> void:
	if is_dead() or stands_out() == _standing_out:
		return
	_standing_out = not _standing_out
	_show_overlay(_look())


## What shows of it through a house while it is the target (StandOut3D; the red edge has its own).
func show_behind(material: Material) -> void:
	if _flash != null and _flash.next_pass != material:
		_flash.next_pass = material


## The flash of a hit, the target's outline or the red edge, drawn over the model (each costs a second drawing).
func _show_overlay(material: Material) -> void:
	for mi: Node in _visual.find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).material_overlay = material


func _set_state(s: State) -> void:
	if s in [State.CHASE, State.FLEE] and state in [State.IDLE, State.WANDER, State.RETURN]:
		noticed.emit(self)
	state = s
	_state_time = 0.0
	_pastime_left = 0.0
	_refresh_look()


func _target_ok() -> bool:
	return target != null and is_instance_valid(target) and not target.is_dead() and not target.is_hidden()


## The most dangerous of `found` (nearest first), the nearest of those.
static func worst(found: Array[Enemy3D]) -> Enemy3D:
	var best: Enemy3D = null
	for e: Enemy3D in found:
		if best == null or e.threat() > best.threat():
			best = e
	return best


## Living enemies within `reach` (metres to their edge) of `origin`, and inside
## `arc_degrees` round `direction` (Vector2.ZERO = any direction). Nearest first.
static func find_in_arc(tree: SceneTree, origin: Vector2, direction: Vector2, reach: float, arc_degrees: float = 360.0) -> Array[Enemy3D]:
	var out: Array[Enemy3D] = []
	for n: Node in tree.get_nodes_in_group(AWAKE):
		var e: Enemy3D = n as Enemy3D
		if e == null or e.is_dead():
			continue
		var to: Vector2 = e.ground() - origin
		var r: float = e.definition.body_radius_3d if e.definition else 0.3
		if to.length() - r > reach:
			continue
		if direction != Vector2.ZERO and to.length() > r + 0.3 and rad_to_deg(absf(direction.angle_to(to))) > arc_degrees * 0.5:
			continue
		out.append(e)
	out.sort_custom(func(a: Enemy3D, b: Enemy3D) -> bool:
		return a.ground().distance_squared_to(origin) < b.ground().distance_squared_to(origin))
	return out
