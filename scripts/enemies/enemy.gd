class_name Enemy
extends CharacterBody2D
## A simple, non-aggressive creature: idles, wanders around its home, and
## when hit it staggers, gets knocked back and runs away for a moment.
## All tuning and sprites come from an EnemyDefinition.
##
## States: IDLE -> WANDER -> IDLE …; any hit -> HURT -> FLEE -> IDLE; 0 HP -> DEAD.

signal died(enemy: Enemy)

enum State { IDLE, WANDER, HURT, FLEE, DEAD }

const FADE_TIME: float = 0.7
const FLASH_COLOR: Color = Color(3.2, 3.2, 3.2, 1.0)

@export var definition: EnemyDefinition

## Centre and radius of the area it wanders in (set by EnemySpawner).
var home: Vector2 = Vector2.INF
var home_radius: float = 220.0
var state: State = State.IDLE

var _state_time: float = 0.0
var _state_duration: float = 0.0
var _target: Vector2 = Vector2.ZERO
var _threat: Vector2 = Vector2.ZERO
var _direction: int = 2
var _anim_time: float = 0.0
var _walk_phase: float = 0.0
var _flash: float = 0.0
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()

@onready var _body: Sprite2D = $Body
@onready var _cast_shadow: CastShadow = $CastShadow
@onready var _shadow: Sprite2D = $Shadow
@onready var _collision: CollisionShape2D = $Collision
@onready var _hurtbox: Hurtbox = $Hurtbox
@onready var _hurt_shape: CollisionShape2D = $Hurtbox/Shape
@onready var _health_bar: HealthBar = $HealthBar
@onready var health: HealthComponent = $Health


func _ready() -> void:
	_rng.randomize()
	if home == Vector2.INF:
		home = global_position
	health.reset(definition.max_health)
	health.damaged.connect(_on_damaged)
	health.died.connect(_on_died)
	(_collision.shape as CircleShape2D).radius = definition.collision_radius
	(_hurt_shape.shape as CircleShape2D).radius = definition.hurtbox_radius
	_hurt_shape.position = Vector2(0.0, -definition.hurtbox_height)
	_health_bar.position = Vector2(0.0, -definition.health_bar_height)
	_body.centered = false
	_body.vframes = 8
	_direction = _rng.randi_range(0, 7)
	_anim_time = _rng.randf() * 3.0
	_enter_idle()


func is_dead() -> bool:
	return state == State.DEAD


func _physics_process(delta: float) -> void:
	_state_time += delta
	match state:
		State.IDLE:
			velocity = velocity.move_toward(Vector2.ZERO, 700.0 * delta)
			if _state_time >= _state_duration:
				_enter_wander()
		State.WANDER:
			var to_target: Vector2 = _target - global_position
			if to_target.length() < 8.0 or _state_time > 7.0:
				_enter_idle()
			else:
				velocity = velocity.move_toward(to_target.normalized() * definition.move_speed, 500.0 * delta)
		State.HURT:
			velocity = velocity.move_toward(Vector2.ZERO, 1500.0 * delta)
			if _state_time >= definition.hurt_time:
				_set_state(State.FLEE)
		State.FLEE:
			var away: Vector2 = (global_position - _threat).normalized()
			var from_home: Vector2 = global_position - home
			if from_home.length() > home_radius * 1.4:
				away = (away - from_home.normalized()).normalized()  # don't run off forever
			velocity = velocity.move_toward(away * definition.flee_speed, 1000.0 * delta)
			if _state_time >= definition.flee_time:
				_enter_idle()
		State.DEAD:
			velocity = velocity.move_toward(Vector2.ZERO, 1200.0 * delta)
	move_and_slide()
	if state == State.WANDER and _state_time > 0.4 and get_slide_collision_count() > 0 \
			and get_real_velocity().length() < definition.move_speed * 0.3:
		_enter_idle()  # bumped into something: pick another spot later


func _process(delta: float) -> void:
	_anim_time += delta
	_flash = move_toward(_flash, 0.0, delta * 6.0)
	_body.modulate = Color.WHITE.lerp(FLASH_COLOR, _flash)
	var squash: float = _flash * 0.22
	_body.scale = Vector2(1.0 + squash, 1.0 - squash)
	if state == State.DEAD:
		var t: float = _state_time / definition.die_time
		_show(definition.die_sheet, definition.die_frames, mini(int(t * definition.die_frames), definition.die_frames - 1))
		var fade: float = clampf((_state_time - definition.die_time - 0.35) / FADE_TIME, 0.0, 1.0)
		modulate.a = 1.0 - fade
		if fade >= 1.0:
			queue_free()
		return
	var speed: float = velocity.length()
	if state == State.HURT:
		_direction = _direction_index(_threat - global_position)
	elif speed > 12.0:
		_direction = _direction_index(velocity)
	if speed > 12.0 and state != State.HURT:
		_walk_phase = fmod(_walk_phase + speed * delta / definition.walk_cycle_distance, 1.0)
		_show(definition.walk_sheet, definition.walk_frames, int(_walk_phase * definition.walk_frames) % definition.walk_frames)
	else:
		_show(definition.idle_sheet, definition.idle_frames, int(_anim_time * definition.idle_fps) % definition.idle_frames)


func _show(sheet: Texture2D, frames: int, frame_index: int) -> void:
	if _body.texture != sheet:
		_body.texture = sheet
		_body.hframes = frames
		_body.offset = -definition.pivot
	_body.frame = _direction * frames + frame_index
	_cast_shadow.copy_from(_body)


func _set_state(new_state: State) -> void:
	state = new_state
	_state_time = 0.0


func _enter_idle() -> void:
	_set_state(State.IDLE)
	_state_duration = _rng.randf_range(definition.idle_time_min, definition.idle_time_max)


func _enter_wander() -> void:
	_set_state(State.WANDER)
	var angle: float = _rng.randf() * TAU
	var dist: float = sqrt(_rng.randf()) * home_radius
	_target = home + Vector2(cos(angle), sin(angle) * 0.75) * dist


func _on_damaged(hit: HitInfo) -> void:
	_threat = hit.source_position
	var push: Vector2 = (global_position - hit.source_position).normalized()
	velocity = push * hit.knockback * definition.knockback_scale
	_flash = 1.0
	DamageNumber.spawn(get_parent(), global_position + Vector2(0.0, -definition.health_bar_height - 10.0), hit.damage)
	if not health.is_dead():
		_set_state(State.HURT)


func _on_died() -> void:
	_set_state(State.DEAD)
	_direction = _direction_index(_threat - global_position)
	collision_layer = 0
	collision_mask = 1  # still slides against the world while falling
	_hurtbox.set_deferred("monitorable", false)
	_shadow.visible = false
	died.emit(self)


## 0 = right, 1 = down-right, 2 = down … 7 = up-right (same as the player).
static func _direction_index(direction: Vector2) -> int:
	return posmod(roundi(direction.angle() / (PI / 4.0)), 8)
