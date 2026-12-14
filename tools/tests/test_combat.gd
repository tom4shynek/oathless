extends SceneTree
## Isolated combat tests (no level, no player scene):
##   godot --headless --path . --script res://tools/tests/test_combat.gd
## Exit code 0 = all passed.

const GOBLIN: EnemyDefinition = preload("res://data/enemies/goblin_minion.tres")

var _passed: int = 0
var _failed: int = 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	print("COMBAT TEST")
	_test_health()
	await _test_hit_stop()
	await _test_melee_arc()
	await _test_enemy_lifecycle()
	print("COMBAT TEST: %d passed, %d failed" % [_passed, _failed])
	quit(1 if _failed > 0 else 0)


func _test_health() -> void:
	var h: HealthComponent = HealthComponent.new()
	h.max_health = 3
	root.add_child(h)
	var deaths: Array[int] = [0]
	h.died.connect(func() -> void: deaths[0] += 1)
	_check("health starts full", h.current == 3)
	_check("a hit removes health", h.apply_hit(HitInfo.new(1)) and h.current == 2)
	h.invulnerable = true
	_check("invulnerable ignores hits", not h.apply_hit(HitInfo.new(1)) and h.current == 2)
	h.invulnerable = false
	h.apply_hit(HitInfo.new(5))
	_check("overkill clamps to 0 and dies once", h.current == 0 and deaths[0] == 1)
	_check("no hits after death", not h.apply_hit(HitInfo.new(1)) and deaths[0] == 1)
	h.reset()
	_check("reset restores health", h.current == 3 and not h.is_dead())
	h.queue_free()


func _test_hit_stop() -> void:
	var hs: HitStop = HitStop.new()
	root.add_child(hs)
	hs.freeze(0.05)
	_check("hitstop slows the game", Engine.time_scale < 1.0)
	await _real_wait(0.2)
	_check("hitstop restores full speed", Engine.time_scale == 1.0, "time_scale %.2f" % Engine.time_scale)
	hs.freeze(0.05)
	await _real_wait(0.02)
	hs.freeze(0.08)  # overlapping hits
	await _real_wait(0.25)
	_check("overlapping hitstops restore full speed", Engine.time_scale == 1.0, "time_scale %.2f" % Engine.time_scale)
	hs.freeze(5.0)  # absurd request
	await _real_wait(0.5)
	_check("hitstop never lasts longer than max_freeze", Engine.time_scale == 1.0, "time_scale %.2f" % Engine.time_scale)
	hs.queue_free()


## Waits real (wall-clock) time, unaffected by Engine.time_scale.
func _real_wait(seconds: float) -> void:
	var end: int = Time.get_ticks_msec() + int(seconds * 1000.0)
	while Time.get_ticks_msec() < end:
		await process_frame


func _test_melee_arc() -> void:
	var world: Node2D = Node2D.new()
	root.add_child(world)
	var front: Hurtbox = _hurtbox(world, Vector2(0, 60))
	var back: Hurtbox = _hurtbox(world, Vector2(0, -70))
	var far: Hurtbox = _hurtbox(world, Vector2(0, 200))
	var side: Hurtbox = _hurtbox(world, Vector2(85, 0))
	var close_behind: Hurtbox = _hurtbox(world, Vector2(0, -20))
	await physics_frame
	await physics_frame
	var space: PhysicsDirectSpaceState2D = world.get_world_2d().direct_space_state
	var found: Array[Hurtbox] = MeleeQuery.find_targets(space, Vector2.ZERO, Vector2.DOWN, 84.0, 130.0, 16)
	_check("swing hits the target in front", found.has(front))
	_check("swing misses the target behind", not found.has(back))
	_check("swing misses targets out of reach", not found.has(far))
	_check("swing misses targets outside the arc", not found.has(side))
	_check("point-blank targets are always hit", found.has(close_behind))
	var wrong_layer: Array[Hurtbox] = MeleeQuery.find_targets(space, Vector2.ZERO, Vector2.DOWN, 84.0, 130.0, 8)
	_check("swing ignores other hurtbox layers", wrong_layer.is_empty())
	world.queue_free()


func _test_enemy_lifecycle() -> void:
	var world: Node2D = Node2D.new()
	root.add_child(world)
	var spawner: EnemySpawner = EnemySpawner.new()
	spawner.definition = GOBLIN
	spawner.count = 1
	spawner.respawn_delay = 0.3
	world.add_child(spawner)
	for i: int in 4:
		await physics_frame
	_check("spawner spawns its enemies", spawner.alive().size() == 1, str(spawner.alive().size()))
	if spawner.alive().is_empty():
		return
	var goblin: Enemy = spawner.alive()[0]
	var hurtbox: Hurtbox = goblin.get_node("Hurtbox") as Hurtbox
	var start: Vector2 = goblin.global_position
	hurtbox.receive_hit(HitInfo.new(1, goblin.global_position + Vector2(0, -50), 400.0))
	await physics_frame
	await physics_frame
	_check("hit knocks the enemy away from the attacker", goblin.global_position.y > start.y + 3.0,
		"moved %.1f px" % (goblin.global_position.y - start.y))
	_check("hit enemy staggers", goblin.state == Enemy.State.HURT)
	await create_timer(goblin.definition.hurt_time + 0.1).timeout
	_check("then it flees (non-aggressive)", goblin.state == Enemy.State.FLEE)
	hurtbox.receive_hit(HitInfo.new(1, goblin.global_position, 0.0))
	hurtbox.receive_hit(HitInfo.new(1, goblin.global_position, 0.0))
	_check("dies after max_health hits", goblin.is_dead() and goblin.health.current == 0)
	_check("dead enemies can't be hit", not hurtbox.receive_hit(HitInfo.new(1)))
	await create_timer(0.5).timeout
	_check("spawner respawns after the delay", spawner.alive().size() == 1 and spawner.alive()[0] != goblin)
	await create_timer(2.0).timeout
	_check("corpse fades out and is removed", not is_instance_valid(goblin))
	world.queue_free()


func _hurtbox(parent: Node, pos: Vector2) -> Hurtbox:
	var hurtbox: Hurtbox = Hurtbox.new()
	hurtbox.collision_layer = 16
	hurtbox.collision_mask = 0
	hurtbox.position = pos
	var health: HealthComponent = HealthComponent.new()
	hurtbox.add_child(health)
	hurtbox.health = health
	var shape: CollisionShape2D = CollisionShape2D.new()
	var circle: CircleShape2D = CircleShape2D.new()
	circle.radius = 20.0
	shape.shape = circle
	hurtbox.add_child(shape)
	parent.add_child(hurtbox)
	return hurtbox


func _check(label: String, ok: bool, detail: String = "") -> void:
	if ok:
		_passed += 1
	else:
		_failed += 1
	print("  [%s] %s%s" % ["PASS" if ok else "FAIL", label, ("  (" + detail + ")") if detail != "" else ""])
