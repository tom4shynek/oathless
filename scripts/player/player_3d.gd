class_name Player3D
extends CharacterBody3D
## The player in the 3D world: walks where the InputProvider says (camera-
## relative: up on screen = north), follows the terrain height, stops at
## cliffs, the pond and the map edge, and slides round trunks and rocks
## (collision layer 1). He runs (walks when the stick is only tipped); his legs go
## where he moves while the body faces what he fights – running backwards when he
## backs off. HeroAnimator shows it; play_action() adds the swings of Gatherer3D.
## The dodge action rolls him out of the way: nothing hits him on most of it.
## Holds the selected tool in the right hand.
## Health: a HealthComponent ($Health); hits come through receive_hit() (a
## short stagger and shove, a moment of invulnerability), health slowly comes
## back out of combat; at 0 it falls and lies still until revive().

## Where movement intent comes from (an InputRouter).
@export var input_provider: InputProvider
## The world it walks on (height and walkability).
@export var world: ForestWorld
@export var max_speed: float = 5.0
@export var acceleration: float = 32.0
@export var friction: float = 24.0
## Radians per second the model turns towards the walking direction.
@export var turn_speed: float = 14.0
## Camera yaw in degrees: input is turned by it so "up" always means "away from the camera".
@export var view_yaw: float = 0.0

## Where a held tool sits in the right hand (bone "hand.R" space). Tools have
## the grip at their origin, the haft up +Y, the edge towards +Z.
@export var grip: Transform3D = Transform3D(Basis.from_euler(Vector3(deg_to_rad(-90.0), 0.0, 0.0)),
	Vector3(0.016, 0.09, 0.0))

@export_group("Dodge roll")
## Length of the roll (s), how far it carries him (m) and the rest before the next one (s).
@export var roll_time: float = 0.62
@export var roll_distance: float = 4.3
@export var roll_rest: float = 0.45
## Stamina one roll takes.
@export var roll_cost: float = 25.0
## Nothing hits him between these moments of it (s).
@export var roll_safe_from: float = 0.03
@export var roll_safe_to: float = 0.46

@export_group("Health")
## After a hit: no further damage for this long (s).
@export var hit_invulnerability: float = 0.5
## Out of combat (no damage for regen_delay s): +1 health every regen_interval s.
@export var regen_delay: float = 8.0
@export var regen_interval: float = 1.5

signal hurt(hit: HitInfo)
signal fell
## A blow that went past (the Slip Away talent).
signal dodged
## A blow the shield stopped (the Shield Arm talent).
signal blocked
signal ate(item: ItemDefinition, healed: int)
## Got up by itself instead of falling (the Second Wind talent).
signal second_wind
## The blow that should have killed him did not (the Unbroken talent).
signal held_on
signal rolled(direction: Vector2)
## A blow or a missile went past while he rolled.
signal evaded

## A dodge pressed a little too early still counts (s).
const BASE_MANA: float = 100.0
const BASE_STAMINA: float = 100.0
const ROLL_PATIENCE: float = 0.22
## He keeps facing what he fought for this long after the last swing (s).
const AIM_HOLD: float = 0.45
## The back twists this far (radians); beyond it the legs turn along.
const MAX_TWIST: float = 1.15
## Second Wind comes back after this long (s).
const SECOND_WIND_REST: float = 120.0
## ... and Unbroken (s).
const UNBROKEN_REST: float = 180.0
## Thorns reach whoever strikes from this near (m).
const THORNS_REACH: float = 4.5
## The quickened step after a kill lasts this long (s).
const HUNT_TIME: float = 4.0
const EAT_PAUSE: float = 0.6
const HAND_BONE: String = "hand.R"
## Bows are held in the other one.
const BOW_BONE: String = "hand.L"

## Movement speed multiplier (lowered while swinging).
var move_scale: float = 1.0
var _action_left: float = 0.0
var _face_dir: Vector2 = Vector2.ZERO
var _aim_left: float = 0.0
var _heading: float = 0.0  # where the body points
var _hand: BoneAttachment3D
var _held: Node3D
var _holds_bow: bool = false
var _held_length: float = 0.0

@onready var _visual: Node3D = $Visual
@onready var inventory: Inventory = $Inventory
@onready var tools: ToolBelt = $Tools
@onready var gatherer: Gatherer3D = $Gatherer
@onready var targeting: TargetSelector3D = $Targeting
@onready var pickup: PickupCollector3D = $Pickup
var animator: HeroAnimator
var _roll_time: float = -1.0  # seconds into the roll, < 0 = not rolling
var _roll_dir: Vector2 = Vector2.ZERO
var _roll_rest: float = 0.0
var _roll_wish: float = 0.0
var _evaded: bool = false
var _planar: Vector2 = Vector2.ZERO
var _push: Vector2 = Vector2.ZERO
var _dead: bool = false
var _invulnerable_left: float = 0.0
var _since_hit: float = 100.0
var _regen_time: float = 0.0
@onready var health: HealthComponent = $Health
@onready var status: StatusEffects = $Status
@onready var stats: PlayerStats = $Stats
@onready var progression: Progression = $Progression
@onready var talents: TalentTree = $Talents
@onready var equipment: Equipment = $Equipment
## His looks, apart from the backpack (there from the start: the gatherer asks it before he is ready).
var wardrobe: Wardrobe = Wardrobe.new()
## Spells take mana, dodge rolls stamina; both come back by themselves.
var mana: Reserve = Reserve.new(BASE_MANA, 25.0, 0.0)
var stamina: Reserve = Reserve.new(BASE_STAMINA, 3.4, 0.6)
var _base_health: int = 20
var _wind_rest: float = 0.0
var _unbroken_rest: float = 0.0
var prowess: Prowess
var skills: SkillBelt
var _dash_left: float = 0.0
var _dash_speed: Vector2 = Vector2.ZERO
var _hunt_left: float = 0.0
var _eat_rest: float = 0.0
var _warmth: float = 0.0  # health still to come from a slow meal
var _warmth_rate: float = 0.0  # ... per second
var _warmth_part: float = 0.0


func _ready() -> void:
	animator = HeroAnimator.new()
	animator.name = "Animator"
	add_child(animator)
	animator.setup(_visual.get_child(0) as Node3D)
	CapeCloth.on(_visual.get_child(0) as Node3D)
	var effects: StepFx3D = StepFx3D.new()
	effects.name = "StepFx"
	add_child(effects)
	effects.setup(self)
	wardrobe.name = "Wardrobe"
	add_child(wardrobe)
	equipment.wardrobe = wardrobe
	prowess = Prowess.new()
	prowess.name = "Prowess"
	add_child(prowess)
	prowess.setup(self)
	prowess.hidden_changed.connect(_show_hidden)
	skills = SkillBelt.new()
	skills.name = "Skills"
	add_child(skills)
	skills.setup(self)
	_base_health = health.max_health
	stats.changed.connect(_on_stats_changed)
	health.damaged.connect(_on_damaged)
	health.died.connect(_on_died)


func _physics_process(delta: float) -> void:
	_tick_health(delta)
	if not _dead:
		mana.tick(delta)
		if not is_rolling():
			stamina.tick(delta)
	_hunt_left = maxf(0.0, _hunt_left - delta)
	var move: Vector2 = input_provider.get_move_vector() if input_provider and not _dead else Vector2.ZERO
	move = move.rotated(-deg_to_rad(view_yaw))
	var before: Vector2 = _planar
	_tick_roll(move, delta)
	_dash_left = maxf(0.0, _dash_left - delta)
	if is_rolling():
		_planar = _roll_dir * _roll_speed() * status.speed_scale()
	elif is_dashing():
		_planar = _dash_speed
	elif move.length() > 0.01:
		_planar = _planar.move_toward(move * speed() * move_scale * status.speed_scale(), acceleration * delta)
	else:
		_planar = _planar.move_toward(Vector2.ZERO, friction * delta)
	# Stop at ground a walker can't stand on, axis by axis so it slides along edges.
	if world:
		var p: Vector2 = Vector2(global_position.x, global_position.z)
		var look: float = 0.45
		if _planar.x != 0.0 and not world.is_walkable(p.x + signf(_planar.x) * look + _planar.x * delta, p.y):
			_planar.x = 0.0
		if _planar.y != 0.0 and not world.is_walkable(p.x, p.y + signf(_planar.y) * look + _planar.y * delta):
			_planar.y = 0.0
	var push: Vector2 = _push
	_push = _push.move_toward(Vector2.ZERO, 14.0 * delta)
	velocity = Vector3(_planar.x + push.x, 0.0, _planar.y + push.y)
	move_and_slide()
	_planar = Vector2(velocity.x, velocity.z) - push  # the shove is not walking
	if world:
		global_position.y = world.stand_height(global_position.x, global_position.z)
	_update_visual(before, delta)
	RenderingServer.global_shader_parameter_set(&"player_world", global_position)


## Plays a one-shot animation (e.g. "chop") stretched to `duration` seconds; the legs go on running under it.
func play_action(anim_name: StringName, duration: float) -> void:
	_action_left = duration
	animator.play(anim_name, duration)


## Breaks the action off (a roll out of a swing).
func stop_action() -> void:
	_action_left = 0.0
	_aim_left = 0.0
	_face_dir = Vector2.ZERO


## Throws himself where he is going (standing: where he looks). False = not now.
func roll(direction: Vector2 = Vector2.ZERO) -> bool:
	if _dead or is_rolling() or is_dashing() or _roll_rest > 0.0 or not stamina.has(roll_cost):
		return false
	stamina.spend(roll_cost)
	gatherer.cancel()
	skills.caster.cancel()
	(get_node("Forager") as Forager3D).cancel()
	stop_action()
	_roll_dir = direction.normalized() if direction.length() > 0.1 else facing()
	_roll_time = 0.0
	_roll_wish = 0.0
	_evaded = false
	_push = Vector2.ZERO
	_heading = atan2(_roll_dir.x, _roll_dir.y)
	animator.play(&"roll", roll_time, HeroAnimator.Part.WHOLE, 0.07)
	rolled.emit(_roll_dir)
	return true


func is_rolling() -> bool:
	return _roll_time >= 0.0


## The part of the roll on which nothing hits him.
func is_untouchable() -> bool:
	return is_dashing() or (_roll_time >= roll_safe_from and _roll_time <= roll_safe_to)


## Flies forward `distance` metres in `time` seconds (the Lunge); nothing hits him on the way.
func dash(direction: Vector2, distance: float, time: float) -> void:
	_dash_left = time
	_dash_speed = direction.normalized() * distance / maxf(time, 0.05)
	_evaded = true  # says nothing about it
	_heading = atan2(direction.x, direction.y)


func is_dashing() -> bool:
	return _dash_left > 0.0


## Stands somewhere else at once, looking in `direction`.
func step_to(at: Vector2, direction: Vector2) -> void:
	global_position = Vector3(at.x, world.stand_height(at.x, at.y), at.y)
	_planar = Vector2.ZERO
	_push = Vector2.ZERO
	_heading = atan2(direction.x, direction.y)
	_visual.rotation.y = _heading
	face(direction)
	reset_physics_interpolation()


## Would he fit there, no trunk or rock in the way?
func is_room(at: Vector2) -> bool:
	var q: PhysicsShapeQueryParameters3D = PhysicsShapeQueryParameters3D.new()
	var body: CollisionShape3D = $Shape
	q.shape = body.shape
	q.collision_mask = 1
	q.transform = Transform3D(Basis.IDENTITY, Vector3(at.x, world.stand_height(at.x, at.y) + 0.95, at.y))
	return get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty()


func _tick_roll(move: Vector2, delta: float) -> void:
	_roll_rest = maxf(0.0, _roll_rest - delta)
	_roll_wish = maxf(0.0, _roll_wish - delta)
	if input_provider and input_provider.consume_action(InputProvider.DODGE):
		_roll_wish = ROLL_PATIENCE
		if not _dead and not stamina.has(roll_cost):
			stamina.short.emit()
	if is_rolling():
		_roll_time += delta
		if move.length() > 0.1:  # he can bend it a little
			_roll_dir = Vector2.from_angle(rotate_toward(_roll_dir.angle(), move.angle(), 1.3 * delta))
		if _roll_time >= roll_time:
			_roll_time = -1.0
			_roll_rest = roll_rest
			_planar = _roll_dir * (speed() if move.length() > 0.1 else speed() * 0.45)
	if _roll_wish > 0.0:
		roll(move)


## Fast off the ground, slower as he comes up; covers roll_distance.
func _roll_speed() -> float:
	var t: float = clampf(_roll_time / roll_time, 0.0, 1.0)
	return roll_distance / roll_time * (1.28 - 0.56 * t) * stats.scale(Stats.MOVE)


## A short shove in a direction (stepping into a blow), m/s.
func lunge(direction: Vector2, strength: float) -> void:
	_push += direction.normalized() * strength


## Leans down to the ground and up again (picking something).
func bend_down(duration: float) -> void:
	_action_left = duration
	animator.play(&"pick", duration, HeroAnimator.Part.WHOLE, 0.1)


## Anything hittable: true when the hit was taken.
func receive_hit(hit: HitInfo) -> bool:
	if is_untouchable() and not _dead:
		if not _evaded:
			_evaded = true
			evaded.emit()
		return false
	if _dead or _invulnerable_left > 0.0:
		return false
	if randf() < prowess.dodge_chance():
		_invulnerable_left = hit_invulnerability * 0.5
		dodged.emit()
		return false
	if prowess.blocks():
		_invulnerable_left = hit_invulnerability * 0.5
		blocked.emit()
		return false
	_return_blow(hit)
	hit.damage = maxi(1, PlayerStats.whole(hit.damage * (1.0 - stats.damage_reduction(prowess.defense())) * stats.scale(Stats.DAMAGE_TAKEN) * (1.0 - prowess.shelter())))
	if hit.damage >= health.current and stats.total(Stats.SECOND_WIND) > 0.0 and _wind_rest <= 0.0:
		_wind_rest = SECOND_WIND_REST
		_invulnerable_left = 1.5
		health.heal(maxi(1, roundi(health.max_health * stats.total(Stats.SECOND_WIND)) - health.current))
		second_wind.emit()
		return false
	if hit.damage >= health.current and stats.has(Stats.UNBROKEN) and _unbroken_rest <= 0.0:
		_unbroken_rest = UNBROKEN_REST
		_invulnerable_left = 2.0
		held_on.emit()
		return false
	var taken: bool = health.apply_hit(hit)
	if taken and not _dead:
		status.take(hit)
	return taken


## Thorns: a part of the blow goes back to whoever struck it.
func _return_blow(hit: HitInfo) -> void:
	var foe: Enemy3D = hit.attacker as Enemy3D
	if foe == null or not stats.has(Stats.THORNS) or foe.ground().distance_to(ground()) > THORNS_REACH:
		return
	var back: int = PlayerStats.whole(hit.damage * stats.total(Stats.THORNS))
	if back > 0:
		var thorn: HitInfo = HitInfo.new(back, ground(), 0.0, self)
		thorn.lingering = true
		foe.receive_hit(thorn)


func ground() -> Vector2:
	return Vector2(global_position.x, global_position.z)


## Nobody sees him (the Unseen talent).
func is_hidden() -> bool:
	return prowess.is_hidden()


func _show_hidden(hidden: bool) -> void:
	for n: Node in _visual.find_children("*", "GeometryInstance3D", true, false):
		(n as GeometryInstance3D).transparency = 0.65 if hidden else 0.0


## Metres per second with the bonuses.
func speed() -> float:
	return max_speed * (stats.scale(Stats.MOVE) + (stats.total(Stats.HUNT) if _hunt_left > 0.0 else 0.0))


func is_badly_hurt() -> bool:
	return health.current < health.max_health * PlayerStats.HURT_SHARE


## Eats one of `item` from the inventory (from its slot `from`, -1 = any). False = not hungry (unhurt), none left or still chewing.
func eat(item: ItemDefinition, from: int = -1) -> bool:
	if _dead or item == null or item.heals <= 0 or (_eat_rest > 0.0 and not get_tree().paused) or health.current >= health.max_health \
			or not (inventory.remove(item.id) if from < 0 else inventory.remove_at(from)):
		return false
	_eat_rest = EAT_PAUSE
	var healed: int = roundi(item.heals * stats.scale(Stats.FOOD))
	if item.heal_time > 0.0:
		_warmth = maxf(_warmth, healed + 0.01)
		_warmth_rate = healed / item.heal_time
	else:
		health.heal(healed)
	ate.emit(item, healed)
	return true


## The world says an enemy died (by the player's hand or not far from it).
func on_kill(_enemy: Enemy3D) -> void:
	health.heal(roundi(stats.total(Stats.LIFE_ON_KILL)))
	_hunt_left = HUNT_TIME
	prowess.killed()


func _on_stats_changed() -> void:
	health.set_maximum(_base_health + roundi(stats.total(Stats.HEALTH)))
	mana.set_most(BASE_MANA + roundf(stats.total(Stats.MANA)))
	stamina.set_most(BASE_STAMINA + roundf(stats.total(Stats.STAMINA)))
	status.poison_resistance = stats.total(Stats.POISON_RESIST)


func is_dead() -> bool:
	return _dead


## Back on its feet at `at` with full health.
func revive(at: Vector3) -> void:
	_dead = false
	_warmth = 0.0
	health.reset()
	health.invulnerable = false
	status.clear()
	prowess.forget()
	skills.forget_rest()
	mana.refill()
	stamina.refill()
	global_position = at
	_planar = Vector2.ZERO
	_push = Vector2.ZERO
	stop_action()
	_roll_time = -1.0
	move_scale = 1.0
	animator.reset()
	reset_physics_interpolation()


func _tick_health(delta: float) -> void:
	_invulnerable_left = maxf(0.0, _invulnerable_left - delta)
	_since_hit += delta
	_wind_rest = maxf(0.0, _wind_rest - delta)
	_unbroken_rest = maxf(0.0, _unbroken_rest - delta)
	_eat_rest = maxf(0.0, _eat_rest - delta)
	if _warmth > 0.0 and not _dead:
		_warmth -= _warmth_rate * delta
		_warmth_part += _warmth_rate * delta
		if _warmth_part >= 1.0:
			_warmth_part -= 1.0
			health.heal(1)
	if _dead or health.current >= health.max_health or _since_hit < regen_delay / prowess.regeneration():
		_regen_time = 0.0
		return
	_regen_time += delta
	if _regen_time >= regen_interval / prowess.regeneration():
		_regen_time = 0.0
		health.heal(1)


func _on_damaged(hit: HitInfo) -> void:
	_since_hit = 0.0
	if hit.lingering:
		return
	_invulnerable_left = hit_invulnerability
	var away: Vector2 = Vector2(global_position.x, global_position.z) - hit.source_position
	if away.length() > 0.01 and not prowess.stands_firm():
		_push = away.normalized() * hit.knockback
	if not health.is_dead() and not is_acting() and not is_rolling():
		animator.play(&"hurt", 0.32)
	hurt.emit(hit)


func _on_died() -> void:
	_dead = true
	status.clear()
	gatherer.cancel()
	skills.caster.cancel()
	_dash_left = 0.0
	move_scale = 0.0
	_planar = Vector2.ZERO
	stop_action()
	_roll_time = -1.0
	animator.play(&"die", 1.4, HeroAnimator.Part.WHOLE, 0.12, true)
	fell.emit()


func is_acting() -> bool:
	return _action_left > 0.0


## Turn the body towards a ground direction (and keep it there during an action).
func face(dir: Vector2) -> void:
	if dir.length() > 0.01:
		_face_dir = dir.normalized()
		_aim_left = AIM_HOLD


## Where the body points on the ground plane (x, z).
func facing() -> Vector2:
	return Vector2(sin(_heading), cos(_heading))


## Puts a tool model (glTF / glb path) in the right hand, a bow in the left one; "" = empty hand.
func hold(model_path: String, bow: bool = false) -> void:
	HeroOutfit.take_bow(_visual, bow)
	_holds_bow = bow
	if _held != null:
		_held.queue_free()
		_held = null
	if model_path == "" or not ResourceLoader.exists(model_path):
		return
	var skel: Skeleton3D = _visual.find_child("Skeleton3D", true, false) as Skeleton3D
	if skel == null or skel.find_bone(HAND_BONE) < 0:
		return
	if _hand == null:
		_hand = BoneAttachment3D.new()
		_hand.name = "HandHeld"
		skel.add_child(_hand)
	_hand.bone_name = BOW_BONE if bow else HAND_BONE
	var scene: PackedScene = load(model_path)
	_held = Node3D.new()
	_held.name = "Held"
	_held.transform = HeroOutfit.bow_grip(_visual) if bow else grip
	_held.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF  # the hand moves every frame, not every tick
	var model: Node3D = scene.instantiate()
	_held.add_child(model)
	_held_length = 0.0
	for n: Node in model.find_children("*", "MeshInstance3D", true, false) + ([model] if model is MeshInstance3D else []):
		_held_length = maxf(_held_length, (n as MeshInstance3D).mesh.get_aabb().end.y)
	_hand.add_child(_held)


func held_tool() -> Node3D:
	return _held


func holds_bow() -> bool:
	return _holds_bow


## Where a hand is in the world, at this drawn frame.
func hand_point(bone: String) -> Vector3:
	var skeleton: Skeleton3D = _hand.get_parent() as Skeleton3D if _hand != null else null
	if skeleton == null:
		return global_position + Vector3.UP * 1.3
	return skeleton.get_global_transform_interpolated() * skeleton.get_bone_global_pose(skeleton.find_bone(bone)) * Vector3(0.0, 0.09, 0.0)


## The far end of what he holds, in the world (the chest when the hand is empty).
func tool_tip() -> Vector3:
	return tool_point(1.0)


## A point on what he holds: 0 = in the hand, 1 = the far end.
func tool_point(along: float) -> Vector3:
	if _held == null or not _held.is_inside_tree():
		return global_position + Vector3.UP * 1.3
	if _holds_bow:
		return hand_point(BOW_BONE)
	# From the pose itself: the attachment follows it only at the end of the frame.
	var skeleton: Skeleton3D = _hand.get_parent() as Skeleton3D
	return skeleton.get_global_transform_interpolated() * skeleton.get_bone_global_pose(skeleton.find_bone(HAND_BONE)) * grip * Vector3(0.0, _held_length * along, 0.0)


## Where the body faces, where the legs go, and what the animator has to show. `before` = the speed a tick ago.
func _update_visual(before: Vector2, delta: float) -> void:
	_action_left = maxf(0.0, _action_left - delta)
	if _dead:
		animator.speed = 0.0
		animator.twist = 0.0
		return
	var pace: float = _planar.length()
	var going: float = atan2(_planar.x, _planar.y)
	var legs: float = _visual.rotation.y
	var backwards: bool = false
	if is_rolling():
		_heading = atan2(_roll_dir.x, _roll_dir.y)
		legs = _heading
	elif _face_dir != Vector2.ZERO:
		_aim_left -= delta if _action_left <= 0.0 else 0.0
		_heading = rotate_toward(_heading, atan2(_face_dir.x, _face_dir.y), turn_speed * 1.6 * delta)
		legs = _heading
		if pace > 0.5:
			var off: float = angle_difference(_heading, going)
			backwards = absf(off) > (1.5 if animator.backwards else 1.95)  # no dithering on the edge
			if backwards:
				off = angle_difference(_heading, going + PI)
			legs = _heading + clampf(off, -MAX_TWIST, MAX_TWIST)
		if _aim_left <= 0.0:
			_face_dir = Vector2.ZERO
	elif pace > 0.3:
		_heading = going
		legs = going
	var was: float = _visual.rotation.y
	_visual.rotation.y = lerp_angle(was, legs, 1.0 - exp(-turn_speed * (2.2 if is_rolling() else 1.0) * delta))
	var gain: Vector2 = (_planar - before) / maxf(delta, 0.001)
	var ahead: Vector2 = Vector2(sin(_visual.rotation.y), cos(_visual.rotation.y))
	animator.speed = pace
	animator.backwards = backwards
	animator.twist = angle_difference(_visual.rotation.y, _heading) if _face_dir != Vector2.ZERO else 0.0
	animator.push = Vector2(gain.dot(Vector2(ahead.y, -ahead.x)), gain.dot(ahead))
	animator.turning = angle_difference(was, _visual.rotation.y) / maxf(delta, 0.001)


func _exit_tree() -> void:
	RenderingServer.global_shader_parameter_set(&"player_world", Vector3(0.0, -1000.0, 0.0))


## Fallen = as he will get up.
func save_state() -> Dictionary:
	var at: Vector3 = world.spawn_point() if _dead else global_position
	return {"x": at.x, "z": at.z, "heading": _heading, "health": health.max_health if _dead else health.current}


## Last, when level, talents and clothes have set his full health.
func load_state(state: Dictionary) -> void:
	var at: Vector2 = Vector2(float(state.get("x", 0.0)), float(state.get("z", 0.0)))
	if world.is_walkable(at.x, at.y):
		global_position = Vector3(at.x, world.stand_height(at.x, at.y), at.y)
		reset_physics_interpolation()
	_heading = float(state.get("heading", 0.0))
	_visual.rotation.y = _heading
	health.current = clampi(int(state.get("health", health.max_health)), 1, health.max_health)
	health.health_changed.emit(health.current, health.max_health)
	_invulnerable_left = 3.0  # time to look round
