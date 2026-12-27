class_name SkillCaster
extends Node
## Does the player's active skills: the movement, and at its moment the thing
## itself (_land, by the skill's id). Blows are made by Prowess like any
## other, so talents and attributes count in skills too.

## Broken off before anything happened.
signal broken(id: String)

## No enemy to aim at: spells fall this far ahead (m).
const AHEAD: float = 5.0

var player: Player3D
var _skill: SkillDefinition
var _time: float = 0.0
var _done: int = 0  # how many of its blows have fallen
var _foe: Enemy3D
var _met: Array[Enemy3D] = []  # by this lunge
var _weapon: WeaponDefinition


func setup(p_player: Player3D) -> void:
	player = p_player


func is_casting() -> bool:
	return _skill != null


## Starts a skill. "" = done, else why it can't be.
func cast(skill: SkillDefinition) -> String:
	var why: String = lacks(skill)
	if why != "":
		return why
	_foe = _find_foe(skill)
	if skill.id == "shadowstep" and (_foe == null or _behind(_foe) == Vector2.INF):
		return "Nobody to step behind"
	player.gatherer.cancel()
	(player.get_node("Forager") as Forager3D).cancel()
	_skill = skill
	_weapon = _weapon_of(skill)
	_time = 0.0
	_done = 0
	_met.clear()
	if _foe != null:
		player.face(_foe.ground() - player.ground())
	player.play_action(skill.anim, skill.time)
	player.move_scale = skill.walk
	if skill.needs == "bow":
		BowDraw3D.draw(player, player.gatherer.best_arrow(), skill.lands, skill.time)
	if skill.id == "whirlwind":
		player.animator.whirl(skill.count, skill.time)
		SwingArc3D.follow(player, skill.time)
	elif skill.id == "lunge":
		var way: Vector2 = _foe.ground() - player.ground() if _foe != null else player.gatherer._way()
		player.face(way)
		player.dash(way, skill.reach if _foe == null else clampf(way.length() + 1.3, 2.5, skill.reach), skill.lasts)
		SwingArc3D.follow(player, skill.time * 0.7)
		player.prowess.begin(_weapon)
	return ""


## What he has not got for this skill ("" = nothing).
func lacks(skill: SkillDefinition) -> String:
	if skill.needs == "blade" and (_in_hand() == null or _in_hand().ranged_3d):
		return "Needs a blade in hand"
	if skill.needs == "shield" and player.equipment.get_item("shield") == null:
		return "Needs a shield"
	if skill.needs == "bow" and (_in_hand() == null or not _in_hand().is_bow()):
		return "Needs a bow in hand"
	if skill.arrows > player.gatherer.arrow_count():
		return "Needs %d arrows" % skill.arrows
	if not player.mana.has(skill.mana):
		return "Not enough mana"
	return ""


## Breaks it off (a roll, a fall).
func cancel() -> void:
	if _skill == null:
		return
	var id: String = _skill.id
	var nothing: bool = _done == 0 and id != "lunge"
	_end()
	if nothing:
		broken.emit(id)


func _end() -> void:
	player.animator.whirl(0, 0.0)
	_skill = null
	player.move_scale = 1.0


func _physics_process(delta: float) -> void:
	if _skill == null:
		return
	_time += delta
	if is_instance_valid(_foe) and not _foe.is_dead() and _done == 0 and _skill.id not in ["whirlwind", "lunge"]:
		player.face(_foe.ground() - player.ground())
	if _skill.id == "lunge":
		_run_through()
	else:
		var blows: int = _skill.count if _skill.id == "whirlwind" else 1
		while _done < blows and _time >= _skill.lands + (_skill.time / blows) * _done:
			_done += 1
			_land()
	if _skill != null and _time >= _skill.time:
		_end()


func _land() -> void:
	var p: Prowess = player.prowess
	var here: Vector3 = player.global_position
	var quiver: Array[ItemDefinition] = []
	for k: int in _skill.arrows:
		quiver.append(player.gatherer.take_arrow())
	if _weapon != null and _skill.power > 0.0 and _skill.id != "shadowstep":
		p.begin(_weapon)
	match _skill.id:
		"shield_slam":
			player.lunge(player.facing(), 4.0)
			var f: Vector3 = Vector3(player.facing().x, 0.0, player.facing().y)
			SkillFx.wave(_world(), here + f * 1.2, 2.6, Color(1.0, 0.66, 0.28), 0.3)
			SkillFx.sparks(_world(), here + f * 1.0 + Vector3.UP, Color(1.0, 0.75, 0.4), 26, 6.0)
			_strike(Enemy3D.find_in_arc(get_tree(), player.ground(), player.facing(), _skill.reach, 150.0), 4.5, _skill.lasts)
		"bears_challenge":
			p.grant(&"bears_challenge", _skill.lasts, _skill.amount)
			SkillFx.wave(_world(), here, _skill.radius, Color(1.0, 0.4, 0.14), 0.6)
			for e: Enemy3D in _round(here, _skill.radius):
				e.provoke(player)
		"stone_wall":
			p.grant(&"stone_wall", _skill.lasts, 1.0)
			SkillFx.ward(player, _skill.lasts, Color(1.0, 0.74, 0.4))
		"whirlwind":
			_strike(_round(here, _weapon.reach_m + _skill.reach), _weapon.knockback_3d)
			SkillFx.dust(_world(), here, 1.2, 14)
		"war_cry":
			p.grant(&"war_cry", _skill.lasts, _skill.amount)
			SkillFx.wave(_world(), here, _skill.radius, Color(1.0, 0.5, 0.2), 0.5)
			SkillFx.wave(_world(), here, _skill.radius * 0.6, Color(1.0, 0.7, 0.35), 0.35)
			for e: Enemy3D in _round(here, _skill.radius):
				if e.definition.max_health_3d <= WEAK and not e.definition.elite:
					e.frighten(FEAR, player)
		"shadowstep":
			if not is_instance_valid(_foe) or _foe.is_dead() or _behind(_foe) == Vector2.INF:
				return
			var to: Vector2 = _behind(_foe)
			SkillFx.smoke(_world(), here, 0.9, 0.8, 34)
			player.step_to(to, _foe.ground() - to)
			SkillFx.smoke(_world(), player.global_position, 0.8, 0.7, 26)
			p.grant(&"shadowstep", _skill.lasts, 1.0)
		"fan_of_knives":
			for k: int in _skill.count:
				var way: Vector2 = player.facing().rotated(deg_to_rad(lerpf(-45.0, 45.0, float(k) / (_skill.count - 1))))
				var knife: ThrownKnife3D = ThrownKnife3D.new()
				knife.caster = self
				knife.weapon = _weapon
				knife.power = _skill.power
				knife.reach = _skill.reach
				_world().add_child(knife)
				knife.launch(here + Vector3(way.x * 0.4, 1.1, way.y * 0.4), way)
		"split_shot":
			var far: float = player.prowess.reach(_weapon)
			var aim: Vector2 = (_foe.ground() - player.ground()).normalized() if is_instance_valid(_foe) else player.facing()
			for k: int in quiver.size():
				var turn: float = deg_to_rad(lerpf(-_skill.amount, _skill.amount, float(k) / maxi(quiver.size() - 1, 1)))
				var way: Vector2 = aim.rotated(turn)
				var meant: Enemy3D = _foe if absf(turn) < 0.01 else Enemy3D.worst(Enemy3D.find_in_arc(get_tree(), player.ground(), way, far, 16.0))
				player.gatherer.loose_arrow(quiver[k], _weapon, meant, _blow(meant), way)
		"rain_of_arrows":
			var rain: RainOfArrows3D = RainOfArrows3D.new()
			rain.setup(self, _skill, _weapon, quiver[0])
			_put_down(rain, _spot())
		"smoke":
			SkillFx.smoke(_world(), here, _skill.radius, _skill.lasts, 90)
			p.hide(_skill.lasts)
		"chain_lightning":
			var bolt: LightningBolt3D = player.gatherer.send_bolt(_foe, _blow(_foe), _weapon)
			bolt.chain = maxf(_skill.amount, player.stats.total(Stats.CHAIN))
			bolt.leaps = _skill.count - 1
		"ball_lightning":
			var ball: BallLightning3D = BallLightning3D.new()
			ball.setup(self, _skill, _weapon)
			_world().add_child(ball)
			ball.launch(here + Vector3(player.facing().x, 0.0, player.facing().y), player.facing())
		"storm_nova":
			var r: float = _area()
			LightningNova3D.burst(_world(), here, r)
			SkillFx.wave(_world(), here, r, Color(0.35, 0.6, 1.0), 0.4)
			for e: Enemy3D in _strike(_round(here, r), 9.0):
				LightningHit3D.strike(_world(), e.global_position + Vector3.UP * e.definition.height_3d * 0.5, e, player.world, 0.8)
		"entangling_roots":
			var roots: EntanglingRoots3D = EntanglingRoots3D.new()
			roots.setup(self, _skill, _weapon, _area(), _lasts())
			_put_down(roots, _spot())
		"healing_spring":
			var spring: HealingSpring3D = HealingSpring3D.new()
			spring.setup(player, _area(), _lasts(), _skill.amount * (1.0 + p.magic()))
			_put_down(spring, player.ground())
		"falling_star":
			_drop_star(_spot(), _area())


## Those a war cry can scare have at most this much health; they run this long (s).
const WEAK: int = 16
const FEAR: float = 4.0


func _drop_star(at: Vector2, radius: float) -> void:
	var ground: Vector3 = Vector3(at.x, player.world.height_at(at.x, at.y), at.y)
	var skill: SkillDefinition = _skill
	var w: WeaponDefinition = _weapon
	var star: Fireball3D = Fireball3D.new()
	star.world = player.world
	star.source = player
	star.ghost = true
	star.scale = Vector3.ONE * 2.4
	_world().add_child(star)
	SkillFx.mark(_world(), ground, radius, Color(1.0, 0.45, 0.15), 0.85)
	star.launch(ground + Vector3(-5.0, 14.0, -3.0), ground, 18.0)
	star.exploded.connect(func(_at: Vector3, _hit: bool) -> void:
		SkillFx.wave(_world(), ground, radius * 1.1, Color(1.0, 0.45, 0.12), 0.45)
		SkillFx.dust(_world(), ground, radius * 0.6, 44)
		for e: Enemy3D in _round(ground, radius):
			var near: float = 1.0 - 0.5 * clampf(e.ground().distance_to(at) / radius, 0.0, 1.0)
			deal(e, w, skill.power * near, at, 6.0))


## Everybody on the way of the lunge, each once.
func _run_through() -> void:
	if not player.is_dashing():
		return
	_done = 1
	for e: Enemy3D in _round(player.global_position, 1.5):
		if not _met.has(e):
			_met.append(e)
			deal(e, _weapon, _skill.power, player.ground() - player.facing(), _weapon.knockback_3d)
			if _met.size() == 1:
				player.prowess.swing_landed(_weapon, e)


# ---------------------------------------------------------------- what they share

## Strikes everyone in `foes`; returns them.
func _strike(foes: Array[Enemy3D], knockback: float, stun: float = 0.0) -> Array[Enemy3D]:
	for e: Enemy3D in foes:
		deal(e, _weapon, _skill.power, player.ground(), knockback, stun)
	if not foes.is_empty() and not _weapon.ranged_3d:
		player.prowess.swing_landed(_weapon, foes[0])
	return foes


## One blow of a skill, with all that talents add.
func deal(e: Enemy3D, w: WeaponDefinition, power: float, from: Vector2, knockback: float, stun: float = 0.0, hold: float = 0.0) -> void:
	var hit: HitInfo = player.prowess.blow(w, e)
	hit.damage = maxi(1, PlayerStats.whole(hit.damage * power))
	hit.source_position = from
	hit.knockback = knockback * player.stats.scale(Stats.KNOCKBACK)
	hit.stun = maxf(hit.stun, stun)
	if hold > 0.0:
		hit.slow_time = hold
		hit.slow_scale = 0.0
	if e.receive_hit(hit) and w.is_magic():
		player.prowess.bolt_landed(e, hit.damage)


func _blow(e: Enemy3D) -> HitInfo:
	var hit: HitInfo = player.prowess.blow(_weapon, e)
	hit.damage = maxi(1, PlayerStats.whole(hit.damage * _skill.power))
	return hit


func _round(at: Vector3, radius: float) -> Array[Enemy3D]:
	return Enemy3D.find_in_arc(get_tree(), Vector2(at.x, at.z), Vector2.ZERO, radius)


func _in_hand() -> WeaponDefinition:
	var item: ItemDefinition = player.tools.selected_item()
	return item.weapon if item != null else null


func _weapon_of(skill: SkillDefinition) -> WeaponDefinition:
	var held: WeaponDefinition = _in_hand()
	var own: WeaponDefinition = skill.weapon
	if own == null:
		return held if held != null else FIST
	var same: bool = held != null and (held.is_magic() if own.is_magic() else held.kind == own.kind)
	return held if same and held.damage_3d > own.damage_3d else own


## With nothing in hand (a shield alone).
const FIST: WeaponDefinition = preload("res://data/skills/fist.tres")


func _find_foe(skill: SkillDefinition) -> Enemy3D:
	var reach: float = maxf(skill.reach, 3.0)
	if skill.needs == "bow":
		reach = player.prowess.reach(_in_hand())
	var marked: Enemy3D = player.targeting.target if is_instance_valid(player.targeting.target) else null
	if marked != null and not marked.is_dead() and marked.ground().distance_to(player.ground()) <= reach + 1.0:
		return marked
	return Enemy3D.worst(Enemy3D.find_in_arc(get_tree(), player.ground(), Vector2.ZERO, reach))


## Where a spell falls: under the enemy, else ahead.
func _spot() -> Vector2:
	if is_instance_valid(_foe) and not _foe.is_dead():
		return _foe.ground()
	return player.ground() + player.facing() * AHEAD


## Free ground behind an enemy, INF = none.
func _behind(e: Enemy3D) -> Vector2:
	for a: float in [0.0, 0.6, -0.6, 1.2, -1.2]:
		var p: Vector2 = e.ground() - e.facing().rotated(a) * (e.definition.body_radius_3d + 1.0)
		if player.world.is_walkable(p.x, p.y) and player.is_room(p):
			return p
	return Vector2.INF


func _area() -> float:
	return _skill.radius * player.stats.scale(Stats.SPELL_AREA)


func _lasts() -> float:
	return _skill.lasts + player.stats.total(Stats.SPELL_TIME)


func _put_down(what: Node3D, at: Vector2) -> void:
	_world().add_child(what)
	what.global_position = Vector3(at.x, player.world.height_at(at.x, at.y), at.y)


func _world() -> Node:
	return player.get_parent()
