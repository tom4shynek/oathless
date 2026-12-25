class_name SpiritStag3D
extends EnemyBands3D
## The White Stag: a spirit of the wood, never more than one. Now and then, wherever the player is in the
## world, it steps out between the trees some way off (APPEAR_NEAR..APPEAR_FAR), is told of, lingers
## a while (STAYS) and melts away. It runs from whoever comes near; who brings it down gets its loot
## (the Enchanting Stone). After it has come and gone it stays away at least REST, then comes with
## CHANCE every CHECK seconds. A quest may call it to a place (`called`): there it comes surely, as soon as the
## player is about, and again soon if it got away. FOR TESTING now about once in 5 minutes (FIRST 60, REST 180, CHANCE 0.5);
## the balanced game: FIRST 240, REST 360, CHANCE 0.125 = about once in a quarter of an hour.

signal appeared(stag: Enemy3D)
signal left

const DEFINITION: String = "res://data/enemies/white_stag.tres"
const CHECK: float = 60.0
const CHANCE: float = 0.5
const REST: float = 180.0
const FIRST: float = 60.0
const STAYS: float = 240.0
const APPEAR_NEAR: float = 45.0
const APPEAR_FAR: float = 80.0

var definition: EnemyDefinition
## Seconds before it may come again; and how long the one that is here has left.
var rest: float = FIRST
## Where a quest wants it (QuestWorld3D), INF = nowhere; how near the player must be, how far round it steps out.
var called: Vector2 = Vector2.INF
const CALL_HEARD: float = 55.0
const CALL_ROUND: float = 40.0
const CALL_AGAIN: float = 15.0
const CALL_LOST: float = 110.0
var _call_rest: float = 0.0
var _here: float = 0.0
var _check: float = 0.0


func setup(p_world: ForestWorld, p_player: Player3D) -> void:
	_begin(p_world, p_player)
	_rng.randomize()
	definition = load(DEFINITION)
	_add_band(Vector2.ZERO, [definition], 1.0, 1.0e9)


## The stag now in the world, or null.
func stag() -> Enemy3D:
	for e: Enemy3D in present():
		if e.is_in_group(Enemy3D.GROUP):  # not one that is melting away
			return e
	return null


## Brings it out now near the player (tests and tools); false if there is no room for it.
func appear_now() -> bool:
	if stag() != null:
		return false
	var at: Vector2 = _spot()
	if at == Vector2.INF:
		return false
	camps[0] = at
	var made: Array[Enemy3D] = spawn_camp(0)
	_here = STAYS
	appeared.emit(made[0])
	return true


func _physics_process(delta: float) -> void:
	super(delta)
	if player == null or not is_instance_valid(player):
		return
	var s: Enemy3D = stag()
	if s != null:
		_here -= delta
		if called != Vector2.INF and _player_ground().distance_to(called) < CALL_HEARD and s.ground().distance_to(called) > CALL_LOST:
			_fade(s)  # it is somewhere else, or ran too far: another one comes where it is wanted
			_call_rest = 4.0
			return
		if _here <= 0.0 and s.state != Enemy3D.State.FLEE and s.ground().distance_to(_player_ground()) > 14.0:
			_fade(s)
		return
	rest -= delta
	_check += delta
	_call_rest -= delta
	if called != Vector2.INF and _call_rest <= 0.0 and _player_ground().distance_to(called) < CALL_HEARD:
		_call_rest = 1.0
		appear_now()
		return
	if rest <= 0.0 and _check >= CHECK:
		_check = 0.0
		if _rng.randf() < CHANCE:
			appear_now()


## Some way off the player, on open walkable ground, not in a place, the encampment or water.
func _spot() -> Vector2:
	var me: Vector2 = _player_ground()
	var by_call: bool = called != Vector2.INF and me.distance_to(called) < CALL_HEARD
	for k: int in 200:
		var p: Vector2 = me + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(APPEAR_NEAR, APPEAR_FAR)
		if by_call:
			p = called + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(0.0, CALL_ROUND)
			if p.distance_to(me) < 22.0:
				continue
		if absf(p.x) > ForestTerrain.WIDE - 12.0 or p.y < -ForestTerrain.TOP + 12.0 or p.y > ForestTerrain.BOTTOM - 12.0:
			continue
		if WorldPlaces.at(p, 6.0, true) != "" or p.distance_to(ForestTerrain.ENCAMP_C) < ForestTerrain.ENCAMP_R + 8.0 or world.terrain.pond_dist(p) < 1.4:
			continue
		if _open_ground(p, definition.body_radius_3d + 0.6):
			return p
	return Vector2.INF


func _player_ground() -> Vector2:
	return Vector2(player.global_position.x, player.global_position.z)


## Its time is up: it melts into the wood and leaves nothing.
func _fade(s: Enemy3D) -> void:
	s.remove_from_group(Enemy3D.GROUP)
	s.remove_from_group(Enemy3D.AWAKE)
	s.collision_layer = 0
	s.set_physics_process(false)
	s.set_targeted(false)
	if s.spirit_glow:
		s.spirit_glow.fade(2.5)
	var tw: Tween = s.create_tween()
	tw.tween_interval(3.0)
	tw.tween_callback(s.queue_free)
	_gone()


func _on_died(e: Enemy3D) -> void:
	_alive[e.camp] = 0
	enemy_died.emit(e)
	_gone()


func _gone() -> void:
	_alive[0] = 0
	_here = 0.0
	rest = REST
	_call_rest = CALL_AGAIN
	_check = 0.0
	left.emit()


## Only how long until it may come again; the stag itself is not kept.
func save_state() -> Dictionary:
	return {"rest": rest}


func load_state(state: Dictionary) -> void:
	rest = maxf(float(state.get("rest", FIRST)), 0.0)
