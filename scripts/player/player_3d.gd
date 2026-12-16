class_name Player3D
extends CharacterBody3D
## The player in the 3D world: walks where the InputProvider says (camera-
## relative: up on screen = north), follows the terrain height, stops at
## cliffs, the pond and the map edge, and slides round trunks and rocks
## (collision layer 1). The hero model (tools/blender/hero_sculpt.py) turns to the walking direction and plays
## idle / walk, and one-shot actions (the tool swing) for its Gatherer3D.
## Holds the selected tool in the right hand.
## Health: a HealthComponent ($Health); hits come through receive_hit() (a
## short stagger and shove, a moment of invulnerability), health slowly comes
## back out of combat; at 0 it falls and lies still until revive().

## Where movement intent comes from (an InputRouter).
@export var input_provider: InputProvider
## The world it walks on (height and walkability).
@export var world: ForestWorld
@export var max_speed: float = 4.2
@export var acceleration: float = 30.0
@export var friction: float = 26.0
## Radians per second the model turns towards the walking direction.
@export var turn_speed: float = 12.0
## Camera yaw in degrees: input is turned by it so "up" always means "away from the camera".
@export var view_yaw: float = 0.0

## Where a held tool sits in the right hand (bone "hand.R" space). Tools have
## the grip at their origin, the haft up +Y, the edge towards +Z.
@export var grip: Transform3D = Transform3D(Basis.from_euler(Vector3(deg_to_rad(-90.0), 0.0, 0.0)),
	Vector3(0.016, 0.09, 0.0))

## After a hit: no further damage for this long (s).
@export var hit_invulnerability: float = 0.5
## Out of combat (no damage for regen_delay s): +1 health every regen_interval s.
@export var regen_delay: float = 8.0
@export var regen_interval: float = 1.5

signal hurt(hit: HitInfo)
signal fell
## A blow that went past (the Slip Away talent).
signal dodged
signal ate(item: ItemDefinition, healed: int)
## Got up by itself instead of falling (the Second Wind talent).
signal second_wind

## Ground speed (m/s) at which the walk animation's feet don't slide.
const WALK_ANIM_SPEED: float = 2.7
## Second Wind comes back after this long (s).
const SECOND_WIND_REST: float = 120.0
## The quickened step after a kill lasts this long (s).
const HUNT_TIME: float = 4.0
const EAT_PAUSE: float = 0.6
const HAND_BONE: String = "hand.R"

## Movement speed multiplier (lowered while swinging).
var move_scale: float = 1.0
var _action_left: float = 0.0
var _face_dir: Vector2 = Vector2.ZERO
var _hand: BoneAttachment3D
var _held: Node3D

@onready var _visual: Node3D = $Visual
@onready var inventory: Inventory = $Inventory
@onready var tools: ToolBelt = $Tools
@onready var gatherer: Gatherer3D = $Gatherer
@onready var targeting: TargetSelector3D = $Targeting
@onready var pickup: PickupCollector3D = $Pickup
var _anim: AnimationPlayer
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
var _base_health: int = 20
var _wind_rest: float = 0.0
var _hunt_left: float = 0.0
var _eat_rest: float = 0.0


func _ready() -> void:
	_anim = _visual.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if _anim:
		for a: String in ["idle", "walk"]:
			if _anim.has_animation(a):
				_anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR
		_anim.play("idle")
	_base_health = health.max_health
	stats.changed.connect(_on_stats_changed)
	health.damaged.connect(_on_damaged)
	health.died.connect(_on_died)


func _physics_process(delta: float) -> void:
	_tick_health(delta)
	_hunt_left = maxf(0.0, _hunt_left - delta)
	var move: Vector2 = input_provider.get_move_vector() if input_provider and not _dead else Vector2.ZERO
	move = move.rotated(-deg_to_rad(view_yaw))
	if move.length() > 0.01:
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
		global_position.y = world.height_at(global_position.x, global_position.z)
	_update_visual(delta)
	RenderingServer.global_shader_parameter_set(&"player_world", global_position)


## Plays a one-shot animation (e.g. "chop") stretched to `duration` seconds;
## walking animations wait until it ends.
func play_action(anim_name: StringName, duration: float) -> void:
	_action_left = duration
	if _anim and _anim.has_animation(anim_name):
		_anim.play(anim_name, 0.06)
		_anim.seek(0.0, true)
		_anim.speed_scale = _anim.get_animation(anim_name).length / maxf(duration, 0.05)


## Leans down to the ground and up again (picking something).
func bend_down(duration: float) -> void:
	var model: Node3D = _visual.get_child(0)
	var tw: Tween = create_tween()
	tw.set_trans(Tween.TRANS_SINE)
	tw.tween_property(model, "rotation:x", 0.6, duration * 0.45)
	tw.parallel().tween_property(model, "position:y", -0.22, duration * 0.45)
	tw.tween_property(model, "rotation:x", 0.0, duration * 0.55)
	tw.parallel().tween_property(model, "position:y", 0.0, duration * 0.55)


## Anything hittable: true when the hit was taken.
func receive_hit(hit: HitInfo) -> bool:
	if _dead or _invulnerable_left > 0.0:
		return false
	if randf() < stats.total(Stats.DODGE):
		_invulnerable_left = hit_invulnerability * 0.5
		dodged.emit()
		return false
	hit.damage = maxi(1, PlayerStats.whole(hit.damage * (1.0 - stats.damage_reduction())))
	if hit.damage >= health.current and stats.total(Stats.SECOND_WIND) > 0.0 and _wind_rest <= 0.0:
		_wind_rest = SECOND_WIND_REST
		_invulnerable_left = 1.5
		health.heal(maxi(1, roundi(health.max_health * stats.total(Stats.SECOND_WIND)) - health.current))
		second_wind.emit()
		return false
	var taken: bool = health.apply_hit(hit)
	if taken and not _dead:
		status.take(hit)
	return taken


## Metres per second with the bonuses.
func speed() -> float:
	return max_speed * (stats.scale(Stats.MOVE) + (stats.total(Stats.HUNT) if _hunt_left > 0.0 else 0.0))


func is_badly_hurt() -> bool:
	return health.current < health.max_health * PlayerStats.HURT_SHARE


## Eats one of `item` from the inventory. False = not hungry (unhurt), none left or still chewing.
func eat(item: ItemDefinition) -> bool:
	if _dead or item == null or item.heals <= 0 or (_eat_rest > 0.0 and not get_tree().paused) or health.current >= health.max_health \
			or not inventory.remove(item.id):
		return false
	_eat_rest = EAT_PAUSE
	var healed: int = roundi(item.heals * stats.scale(Stats.FOOD))
	health.heal(healed)
	ate.emit(item, healed)
	return true


## The world says an enemy died (by the player's hand or not far from it).
func on_kill(_enemy: Enemy3D) -> void:
	health.heal(roundi(stats.total(Stats.LIFE_ON_KILL)))
	_hunt_left = HUNT_TIME


func _on_stats_changed() -> void:
	health.set_maximum(_base_health + roundi(stats.total(Stats.HEALTH)))
	status.poison_resistance = stats.total(Stats.POISON_RESIST)


func is_dead() -> bool:
	return _dead


## Back on its feet at `at` with full health.
func revive(at: Vector3) -> void:
	_dead = false
	health.reset()
	health.invulnerable = false
	status.clear()
	global_position = at
	_planar = Vector2.ZERO
	_push = Vector2.ZERO
	_action_left = 0.0
	move_scale = 1.0
	if _anim:
		_anim.speed_scale = 1.0
		_anim.play("idle", 0.0)


func _tick_health(delta: float) -> void:
	_invulnerable_left = maxf(0.0, _invulnerable_left - delta)
	_since_hit += delta
	_wind_rest = maxf(0.0, _wind_rest - delta)
	_eat_rest = maxf(0.0, _eat_rest - delta)
	if _dead or health.current >= health.max_health or _since_hit < regen_delay / stats.scale(Stats.REGEN):
		_regen_time = 0.0
		return
	_regen_time += delta
	if _regen_time >= regen_interval / stats.scale(Stats.REGEN):
		_regen_time = 0.0
		health.heal(1)


func _on_damaged(hit: HitInfo) -> void:
	_since_hit = 0.0
	if hit.lingering:
		return
	_invulnerable_left = hit_invulnerability
	var away: Vector2 = Vector2(global_position.x, global_position.z) - hit.source_position
	if away.length() > 0.01:
		_push = away.normalized() * hit.knockback
	if not health.is_dead() and not is_acting() and _anim and _anim.has_animation("hurt"):
		play_action(&"hurt", 0.32)
	hurt.emit(hit)


func _on_died() -> void:
	_dead = true
	status.clear()
	move_scale = 0.0
	_planar = Vector2.ZERO
	_action_left = 0.0
	if _anim and _anim.has_animation("die"):
		_anim.play("die", 0.08)
		_anim.speed_scale = 1.0
	fell.emit()


func is_acting() -> bool:
	return _action_left > 0.0


## Turn the body towards a ground direction (and keep it there during an action).
func face(dir: Vector2) -> void:
	if dir.length() > 0.01:
		_face_dir = dir.normalized()


## Where the body points on the ground plane (x, z).
func facing() -> Vector2:
	return Vector2(sin(_visual.rotation.y), cos(_visual.rotation.y))


## Puts a tool model (glTF / glb path) in the right hand; "" = empty hand.
func hold(model_path: String) -> void:
	if _held != null:
		_held.queue_free()
		_held = null
	if model_path == "" or not ResourceLoader.exists(model_path):
		return
	if _hand == null:
		var skel: Skeleton3D = _visual.find_child("Skeleton3D", true, false) as Skeleton3D
		if skel == null or skel.find_bone(HAND_BONE) < 0:
			return
		_hand = BoneAttachment3D.new()
		_hand.name = "HandR"
		_hand.bone_name = HAND_BONE
		skel.add_child(_hand)
	var scene: PackedScene = load(model_path)
	_held = Node3D.new()
	_held.name = "Held"
	_held.transform = grip
	_held.add_child(scene.instantiate())
	_hand.add_child(_held)


func held_tool() -> Node3D:
	return _held


func _update_visual(delta: float) -> void:
	if _dead:
		return
	var speed: float = _planar.length()
	if _action_left > 0.0:
		_action_left -= delta
		if _face_dir != Vector2.ZERO:
			var aim: float = atan2(_face_dir.x, _face_dir.y)
			_visual.rotation.y = lerp_angle(_visual.rotation.y, aim, 1.0 - exp(-turn_speed * 1.5 * delta))
		if _action_left > 0.0:
			return
		_face_dir = Vector2.ZERO
	if speed > 0.3:
		var target: float = atan2(_planar.x, _planar.y)
		_visual.rotation.y = lerp_angle(_visual.rotation.y, target, 1.0 - exp(-turn_speed * delta))
	if _anim:
		var want: StringName = &"walk" if speed > 0.6 else &"idle"
		if _anim.current_animation != want:
			_anim.play(want, 0.15)
		_anim.speed_scale = clampf(speed / WALK_ANIM_SPEED, 0.6, 1.8) if want == &"walk" else 1.0


func _exit_tree() -> void:
	RenderingServer.global_shader_parameter_set(&"player_world", Vector3(0.0, -1000.0, 0.0))
