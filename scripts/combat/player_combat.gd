class_name PlayerCombat
extends Node
## Attack and dodge for the player. A child of Player; the Player asks it each
## physics tick how to move. Input arrives through the InputProvider, so the
## same code serves keyboard, gamepad, touch buttons and tests.
##
## Attack: windup -> active (hit query) -> recovery. Dodge: a short dash with
## invulnerability; it can cancel an attack's recovery. Presses made slightly
## early are buffered, so combos feel responsive.

signal attack_started(direction: Vector2)
## Emitted when a swing connects with at least one target.
signal attack_hit(hits: int, weapon: WeaponDefinition)
## The weapon in hand changed (after equip(), once any swing in progress ends).
signal weapon_changed(weapon: WeaponDefinition)
signal dodge_started(direction: Vector2)
signal dodge_ended

enum State { READY, ATTACK, DODGE }

@export var weapon: WeaponDefinition
## Physics layers the swing can hit (default: 5 enemy_hurtbox + 6 harvestable).
@export_flags_2d_physics var target_mask: int = 48
## Height of the swing centre above the feet, pixels.
@export var chest_height: float = 26.0

@export_group("Dodge")
@export var dodge_speed: float = 760.0
@export var dodge_time: float = 0.22
@export var dodge_cooldown: float = 0.35
## Physics layers the player passes through while dodging (layer 3, enemies).
@export_flags_2d_physics var dodge_through_mask: int = 4

@export_group("Feel")
## Presses up to this many seconds early are remembered.
@export var input_buffer: float = 0.18

var state: State = State.READY
var attack_direction: Vector2 = Vector2.DOWN
var dodge_direction: Vector2 = Vector2.DOWN

var _state_time: float = 0.0
var _pending_weapon: WeaponDefinition
## Off while the Hammer is in hand (the click places buildings instead).
var attacks_enabled: bool = true
var _clock: float = 0.0
var _hit_done: bool = false
var _dodge_ready_at: float = 0.0
var _attack_pressed_at: float = -1.0
var _dodge_pressed_at: float = -1.0
var _player: Player
var _health: HealthComponent


func _ready() -> void:
	_player = get_parent() as Player
	assert(_player != null, "PlayerCombat must be a child of Player")
	_health = _player.get_node_or_null("Health") as HealthComponent


## Switch weapon/tool. A swing in progress finishes with the old one.
func equip(new_weapon: WeaponDefinition) -> void:
	if new_weapon == null:
		return
	_pending_weapon = new_weapon
	if not is_attacking():
		_apply_pending_weapon()


func _apply_pending_weapon() -> void:
	if _pending_weapon == null:
		return
	var changed: bool = _pending_weapon != weapon
	weapon = _pending_weapon
	_pending_weapon = null
	if changed:
		weapon_changed.emit(weapon)


## Called by Player once per physics tick, before it moves.
func tick(input: InputProvider, intent: Vector2, delta: float) -> void:
	_clock += delta
	_state_time += delta
	if state != State.ATTACK:
		_apply_pending_weapon()
	if input != null:
		if input.consume_action(InputProvider.ATTACK):
			_attack_pressed_at = _clock
		if input.consume_action(InputProvider.DODGE):
			_dodge_pressed_at = _clock
	match state:
		State.READY:
			_try_start(intent)
		State.ATTACK:
			if not _hit_done and _state_time >= weapon.windup:
				_strike()
			if _state_time >= weapon.total_time():
				state = State.READY
				_apply_pending_weapon()
				_try_start(intent)
			elif _state_time >= weapon.windup + weapon.active and _buffered(_dodge_pressed_at) \
					and _clock >= _dodge_ready_at:
				_start_dodge(intent)
		State.DODGE:
			if _state_time >= dodge_time:
				_end_dodge()
				_try_start(intent)


func is_attacking() -> bool:
	return state == State.ATTACK


func is_dodging() -> bool:
	return state == State.DODGE


## Facing is driven by combat (not by movement) while attacking or dodging.
func locks_facing() -> bool:
	return state != State.READY


## 0..1 through the current attack.
func attack_progress() -> float:
	return clampf(_state_time / weapon.total_time(), 0.0, 1.0) if is_attacking() else 0.0


## Seconds since the current attack started.
func attack_time() -> float:
	return _state_time if is_attacking() else 0.0


func dodge_progress() -> float:
	return clampf(_state_time / dodge_time, 0.0, 1.0) if is_dodging() else 0.0


func move_multiplier() -> float:
	return weapon.move_multiplier if is_attacking() else 1.0


## Dash velocity: fast at the start, easing out towards the end.
func dodge_velocity() -> Vector2:
	var p: float = dodge_progress()
	return dodge_direction * dodge_speed * (1.0 - 0.55 * p * p)


func _try_start(intent: Vector2) -> void:
	if _buffered(_dodge_pressed_at) and _clock >= _dodge_ready_at:
		_start_dodge(intent)
	elif _buffered(_attack_pressed_at) and weapon != null and attacks_enabled:
		_start_attack(intent)


func _buffered(pressed_at: float) -> bool:
	return pressed_at >= 0.0 and _clock - pressed_at <= input_buffer


func _start_attack(intent: Vector2) -> void:
	_attack_pressed_at = -1.0
	state = State.ATTACK
	_state_time = 0.0
	_hit_done = false
	attack_direction = Player.snap_direction(intent) if intent.length_squared() > 0.04 else _player.facing
	_player.face(attack_direction)
	_player.velocity += attack_direction * weapon.lunge_speed
	attack_started.emit(attack_direction)


func _strike() -> void:
	_hit_done = true
	var origin: Vector2 = _player.global_position + Vector2(0.0, -chest_height)
	var space: PhysicsDirectSpaceState2D = _player.get_world_2d().direct_space_state
	var hits: int = 0
	for target: Node in MeleeQuery.find_targets(space, origin, attack_direction, weapon.reach,
			weapon.arc_degrees, target_mask):
		var hit: HitInfo = HitInfo.new(weapon.damage, origin, weapon.knockback, _player)
		hit.weapon = weapon
		if target.call(&"receive_hit", hit):
			hits += 1
	if hits > 0:
		attack_hit.emit(hits, weapon)


func _start_dodge(intent: Vector2) -> void:
	_dodge_pressed_at = -1.0
	_attack_pressed_at = -1.0
	state = State.DODGE
	_state_time = 0.0
	dodge_direction = intent.normalized() if intent.length_squared() > 0.04 else _player.facing
	_player.face(Player.snap_direction(dodge_direction))
	if _health != null:
		_health.invulnerable = true
	_player.collision_mask &= ~dodge_through_mask
	dodge_started.emit(dodge_direction)


func _end_dodge() -> void:
	state = State.READY
	_dodge_ready_at = _clock + dodge_cooldown
	if _health != null:
		_health.invulnerable = false
	_player.collision_mask |= dodge_through_mask
	dodge_ended.emit()
