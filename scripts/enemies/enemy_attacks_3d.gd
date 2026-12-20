class_name EnemyAttacks3D
extends RefCounted
## The blows and spells of an Enemy3D, from its EnemyDefinition: what happens
## at the moment an attack lands. The enemy decides when; this does it.


## The main attack: a melee blow or a projectile.
static func strike(e: Enemy3D) -> void:
	var def: EnemyDefinition = e.definition
	if def.attack_kind_3d == "ranged":
		_throw(e, def.projectile_style, e.hit_damage(def.attack_damage_3d), 0.0, def.attack_poison)
		return
	var to: Vector2 = e.target_ground() - e.ground()
	if to.length() > def.attack_range_3d + 0.45:
		return
	if to.length() > 0.2 and rad_to_deg(absf(e.facing().angle_to(to))) > 70.0:
		return
	var hit: HitInfo = HitInfo.new(e.hit_damage(def.attack_damage_3d), e.ground(), 3.0 + def.body_radius_3d * 2.0, e)
	hit.poison = def.attack_poison
	e.target.receive_hit(hit)


## The second attack.
static func special(e: Enemy3D) -> void:
	var def: EnemyDefinition = e.definition
	match def.special:
		"bolt":
			for i: int in def.special_count:
				_throw(e, def.special_style, e.hit_damage(def.special_damage), (i - (def.special_count - 1) * 0.5) * 0.24, def.special_poison,
					def.special_slow_time, def.special_slow)
		"roots":
			_ground_strike(e, "roots", e.target.global_position, 0.75)
		"shock":
			_ground_strike(e, "shock", e.global_position, 0.02)
		"howl":
			e.drive_band()


static func _throw(e: Enemy3D, style: String, damage: int, spread: float, poison: int, slow_time: float = 0.0, slow: float = 1.0) -> void:
	var def: EnemyDefinition = e.definition
	var ball: Fireball3D = Fireball3D.new()
	ball.style = style
	ball.damage = damage
	ball.poison = poison
	ball.slow_time = slow_time
	ball.slow_scale = slow
	ball.world = e.world
	ball.source = e
	ball.target = e.target
	e.get_parent().add_child(ball)
	var f: Vector2 = e.facing()
	var reach: float = def.body_radius_3d + 0.15
	var from: Vector3 = e.global_position + Vector3(f.x * reach + f.y * 0.15, def.height_3d * 0.72, f.y * reach - f.x * 0.15)
	var aim: Vector3 = e.target.global_position + Vector3(0.0, 0.95, 0.0)
	aim += e.target.velocity * (from.distance_to(aim) / def.projectile_speed_3d) * 0.5
	ball.launch(from, from + (aim - from).rotated(Vector3.UP, spread), def.projectile_speed_3d)


static func _ground_strike(e: Enemy3D, style: String, at: Vector3, delay: float) -> void:
	var def: EnemyDefinition = e.definition
	var blow: GroundStrike3D = GroundStrike3D.new()
	blow.style = style
	blow.radius = def.special_radius
	blow.delay = delay
	blow.target = e.target
	blow.hit = HitInfo.new(e.hit_damage(def.special_damage), e.ground(), 0.0 if style == "roots" else 6.0, e)
	blow.hit.poison = def.special_poison
	blow.hit.slow_time = def.special_slow_time
	blow.hit.slow_scale = def.special_slow
	e.get_parent().add_child(blow)
	blow.global_position = at
