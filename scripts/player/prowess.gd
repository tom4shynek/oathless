class_name Prowess
extends Node
## What the player's talents do in a fight: how hard each blow lands, what it
## leaves behind, how fast he swings, what protects him at this very moment.
## Keeps the short memory they need (just dodged, just killed, third cut ...).
## Gatherer3D and Player3D ask it; numbers come from PlayerStats alone.

signal hidden_changed(hidden: bool)

const MOMENT: float = 3.0  # after a dodge or a roll (s)
const AFTER: float = 4.0  # after a block, a spell, a blow taken (s)
const KILL_TIME: float = 5.0
const HIDDEN_TIME: float = 4.0
const DANCE_PAUSE: float = 2.0
const DANCE_MOST: float = 0.5
const NEAR: float = 5.0
const FIRE_NEAR: float = 6.0
const SLOW_TIME: float = 2.0
const STORM_EVERY: float = 2.5
const STORM_REACH: float = 9.0
const STORM_DAMAGE: float = 4.0
const POISON_MOST: int = 40

var player: Player3D
## The arrow on the string (null = none): the bow's damage counts it in.
var arrow: ArrowDefinition
var _left: Dictionary[StringName, float] = {}  # what still lasts -> seconds
var _whole: Dictionary[StringName, float] = {}  # ... of how much at first
var _amount: Dictionary[StringName, float] = {}  # ... and how strong (skills)
var _cuts: int = 0
var _landed: int = 0
var _bolts: int = 0
var _hits: int = 0
var _storm: float = 0.0
var _near: int = 0
var _by_fire: bool = false
var _look: float = 0.0
# The blow under way: what it has going for it, whoever it meets.
var _times: float = 1.0
var _sure: bool = false
var _rune: bool = false


func setup(p_player: Player3D) -> void:
	player = p_player
	player.rolled.connect(func(_d: Vector2) -> void: _start(&"rolled", MOMENT))
	player.dodged.connect(func() -> void: _start(&"dodged", MOMENT))
	player.evaded.connect(func() -> void: _start(&"dodged", MOMENT))
	player.blocked.connect(func() -> void: _start(&"blocked", AFTER))
	player.hurt.connect(func(_h: HitInfo) -> void: _start(&"hurt", AFTER))


func _start(what: StringName, time: float) -> void:
	_left[what] = time
	_whole[what] = time


## A skill gives something for a while (its id, seconds, strength).
func grant(what: StringName, time: float, amount: float) -> void:
	_start(what, time)
	_amount[what] = amount


## The strength of it while it lasts, else 0.
func granted(what: StringName) -> float:
	return _amount.get(what, 0.0) if lasts(what) else 0.0


## How much of it is left, 1 .. 0.
func share_left(what: StringName) -> float:
	return _left.get(what, 0.0) / maxf(_whole.get(what, 1.0), 0.01)


## Nobody sees him for a while.
func hide(time: float) -> void:
	if time <= _left.get(&"hidden", 0.0):
		return
	var was: bool = is_hidden()
	_start(&"hidden", time)
	if not was:
		hidden_changed.emit(true)


func lasts(what: StringName) -> bool:
	return _left.get(what, 0.0) > 0.0


func is_hidden() -> bool:
	return lasts(&"hidden")


func killed() -> void:
	_start(&"killed", KILL_TIME)
	if player.stats.has(Stats.UNSEEN):
		hide(HIDDEN_TIME)


func forget() -> void:
	var was: bool = is_hidden()
	_left.clear()
	_hits = 0
	if was:
		hidden_changed.emit(false)


func _physics_process(delta: float) -> void:
	if player == null:
		return
	var was: bool = is_hidden()
	for what: StringName in _left:
		_left[what] = maxf(0.0, _left[what] - delta)
	if was and not is_hidden():
		hidden_changed.emit(false)
	if not lasts(&"dance"):
		_hits = 0
	if player.is_dead():
		return
	_look -= delta
	if _look <= 0.0:
		_look = 0.25
		_near = _foes(NEAR).size() if player.stats.has(Stats.NEAR_DEFENSE) else 0
		_by_fire = player.stats.has(Stats.FIRE_REGEN) and player.world != null and player.world.is_by_fire(player.global_position, FIRE_NEAR)
	if player.is_rolling() and player.stats.has(Stats.FEY_STEP):
		for e: Enemy3D in _foes(2.0):
			var trail: HitInfo = HitInfo.new(0, player.ground(), 0.0, player)
			trail.slow_time = SLOW_TIME
			trail.slow_scale = 1.0 - player.stats.total(Stats.FEY_STEP)
			e.status.take(trail)
	if player.stats.has(Stats.STORM_EYE) and not is_hidden():
		_storm += delta
		if _storm >= STORM_EVERY:
			_strike_near()


func _foes(reach: float) -> Array[Enemy3D]:
	return Enemy3D.find_in_arc(get_tree(), player.ground(), Vector2.ZERO, reach)


# ---------------------------------------------------------------- attacking

## The weapon comes down: settles what is the same for everyone it meets.
func begin(w: WeaponDefinition) -> void:
	var s: PlayerStats = player.stats
	_times = 1.0
	_sure = false
	_rune = false
	if w.is_magic():
		_bolts += 1
		if s.has(Stats.OVERCHARGE) and _bolts % 5 == 0:
			_times *= 2.0
		if s.has(Stats.WARD):
			_start(&"ward", AFTER)
	elif not w.is_bow():
		_cuts += 1
		if s.has(Stats.THIRD_CUT) and _cuts % 3 == 0:
			_times *= 2.0
	if not w.is_magic():
		if lasts(&"dodged"):
			_sure = randf() < s.total(Stats.RIPOSTE)
	if lasts(&"shadowstep"):
		_sure = true
		_left.erase(&"shadowstep")
	if lasts(&"rolled"):
		_times *= 1.0 + s.total(Stats.COLD_BLOOD)
	if is_hidden():
		_times *= 3.0
		_left[&"hidden"] = 0.0
		hidden_changed.emit(false)
	_left.erase(&"rolled")
	if not w.is_magic():
		_left.erase(&"dodged")


## One blow (or bolt) at `foe`, null = at nobody yet.
func blow(w: WeaponDefinition, foe: Enemy3D) -> HitInfo:
	var s: PlayerStats = player.stats
	var magic: bool = w.is_magic()
	var power: float = s.weapon_power(w)
	var lost: float = 1.0 - float(player.health.current) / maxf(player.health.max_health, 1.0)
	power += s.total(Stats.RED_MIST) * lost + granted(&"war_cry")
	if player.is_badly_hurt():
		power += s.total(Stats.FURY) + (s.total(Stats.HURT_MAGIC) if magic else 0.0)
	if lasts(&"blocked"):
		power += s.total(Stats.GRUDGE)
	var chance: float = s.total(Stats.CRIT) + (s.total(Stats.BOLT_CRIT) if magic else 0.0)
	if foe != null:
		power += _against(foe, w)
		if not foe.is_hostile():
			chance += s.total(Stats.UNSEEN_CRIT)
	var hit: HitInfo = HitInfo.new(1, player.ground(), w.knockback_3d * s.scale(Stats.KNOCKBACK), player)
	hit.weapon = w
	hit.critical = _sure or randf() < chance
	if hit.critical:
		power *= PlayerStats.CRIT_BASE + s.total(Stats.CRIT_POWER) + (s.total(Stats.DAGGER_CRIT_POWER) if w.kind == "dagger" else 0.0)
	var base: float = w.damage_3d + (arrow.damage if arrow != null and w.is_bow() else 0)
	hit.damage = maxi(1, PlayerStats.whole(base * power * _times))
	if w.stun_chance_3d > 0.0 and randf() < w.stun_chance_3d:
		hit.stun = w.stun_3d
	if magic:
		hit.charged = true
		if s.has(Stats.MAGIC_SLOW):
			hit.slow_time = SLOW_TIME
			hit.slow_scale = maxf(0.2, 1.0 - s.total(Stats.MAGIC_SLOW))
		if hit.critical:
			hit.stun = s.total(Stats.CRIT_STUN)
	elif w.is_bow():
		hit.bleed = roundi(s.total(Stats.ARROW_BLEED))
		hit.poison = arrow.poison if arrow != null else 0
		hit.charged = s.has(Stats.CHARGED_ARROWS)
		if foe != null and foe.health.current >= foe.health.max_health and s.has(Stats.FIRST_ARROW):
			hit.damage *= 1 + roundi(s.total(Stats.FIRST_ARROW))
	else:
		hit.bleed = roundi(s.total(Stats.BLEED))
		if w.kind == "dagger":
			hit.poison = roundi(s.total(Stats.DAGGER_POISON))
			if foe != null and foe.status.poison_left > 0 and s.has(Stats.FESTERING):
				hit.poison = mini(maxi(hit.poison, ceili(foe.status.poison_left * (1.0 + s.total(Stats.FESTERING)))), POISON_MOST)
	return hit


func _against(foe: Enemy3D, w: WeaponDefinition) -> float:
	var s: PlayerStats = player.stats
	var more: float = 0.0
	if foe.health.current < foe.health.max_health * PlayerStats.EXECUTE_SHARE:
		more += s.total(Stats.EXECUTE)
	if foe.definition.elite:
		more += s.total(Stats.GIANT_SLAYER)
	if foe.is_weakened():
		more += s.total(Stats.EXPLOIT)
	if foe.is_charged():
		more += s.total(Stats.EVIL_EYE) + (s.total(Stats.STATIC) if w.is_magic() else 0.0)
	var to: Vector2 = foe.ground() - player.ground()
	if w.ranged_3d:
		more += s.total(Stats.FAR_MARK) * to.length()
	elif foe.facing().dot(to.normalized()) > 0.35:
		more += s.total(Stats.BACKSTAB)
	if w.is_magic() and foe.status.slow_left > 0.0:
		more += s.total(Stats.HEAVY_WORDS)
	return more


## A swing that met somebody (once a swing).
func swing_landed(w: WeaponDefinition, foe: Enemy3D) -> void:
	var s: PlayerStats = player.stats
	_hits += 1
	_start(&"dance", DANCE_PAUSE)
	_landed += 1
	if s.has(Stats.LIFE_ON_HIT) and player.is_badly_hurt():
		player.health.heal(roundi(s.total(Stats.LIFE_ON_HIT)))
	if s.has(Stats.LIVING_RUNE) and _landed % 5 == 0:
		player.gatherer.loose_bolt(foe, maxi(1, PlayerStats.whole(w.damage_3d * (1.0 + magic()) * 0.75)))


## A bolt that struck `foe` for `damage`.
func bolt_landed(_foe: Enemy3D, damage: int) -> void:
	player.health.heal(PlayerStats.whole(damage * player.stats.total(Stats.MAGIC_LEECH)))


## What talents and intelligence add to magic (0.2 = a fifth).
func magic() -> float:
	return player.stats.total(Stats.RANGED) + player.stats.total(Stats.INTELLIGENCE) * PlayerStats.DAMAGE_PER_POINT


## The storm that walks with him.
func _strike_near() -> void:
	for e: Enemy3D in _foes(STORM_REACH):
		if e.is_hostile():
			_storm = 0.0
			var hit: HitInfo = HitInfo.new(maxi(1, PlayerStats.whole(STORM_DAMAGE * (1.0 + magic()))), player.ground(), 1.0, player)
			hit.charged = true
			LightningHit3D.strike(player.get_parent(), e.global_position + Vector3(0.0, e.definition.height_3d * 0.5, 0.0), e, player.world, 1.0)
			e.receive_hit(hit)
			return


## How fast he swings or casts with `w` (1 = as it is).
func pace(w: WeaponDefinition) -> float:
	var s: PlayerStats = player.stats
	if w.is_magic():
		return s.scale(Stats.RANGED_SPEED) + (s.total(Stats.HURT_HASTE) if lasts(&"hurt") else 0.0)
	return s.scale(Stats.MELEE_SPEED) + (s.total(Stats.DAGGER_SPEED) if w.kind == "dagger" else 0.0) \
		+ (s.total(Stats.KILL_HASTE) if lasts(&"killed") else 0.0) + (0.0 if w.is_bow() else minf(_hits * s.total(Stats.BLADE_DANCE), DANCE_MOST))


## How far `w` reaches when it shoots (m).
func reach(w: WeaponDefinition) -> float:
	if w.is_bow():
		return w.range_3d * player.stats.scale(Stats.ARROW_RANGE)
	return w.range_3d + player.stats.total(Stats.RANGE) + (player.stats.total(Stats.STAFF_RANGE) if w.kind == "staff" else 0.0)


## How fast he walks while swinging.
func swing_walk(w: WeaponDefinition) -> float:
	return lerpf(w.move_multiplier, 1.0, clampf(player.stats.total(Stats.CAST_MOVE), 0.0, 1.0)) if w.is_magic() else w.move_multiplier


# ---------------------------------------------------------------- protection

## Defense of this moment, on top of what he wears.
func defense() -> float:
	var s: PlayerStats = player.stats
	var more: float = s.total(Stats.NEAR_DEFENSE) * _near
	if player.velocity.length() < 0.3:
		more += s.total(Stats.STAND_DEFENSE)
	if lasts(&"ward"):
		more += s.total(Stats.WARD)
	if s.has(Stats.BARK_DEFENSE) and not player.equipment.wears("metal"):
		more += s.total(Stats.BARK_DEFENSE)
	return more


func dodge_chance() -> float:
	return player.stats.total(Stats.DODGE) + (player.stats.total(Stats.LEATHER_DODGE) if player.equipment.wears("leather", "chest") else 0.0)


## Share of a blow a skill takes away.
func shelter() -> float:
	return granted(&"bears_challenge")


## Does the shield stop this one?
func blocks() -> bool:
	if lasts(&"stone_wall") and player.equipment.get_item("shield") != null:
		return true
	return player.stats.has(Stats.BLOCK) and player.equipment.get_item("shield") != null and randf() < player.stats.total(Stats.BLOCK)


func regeneration() -> float:
	var s: PlayerStats = player.stats
	return s.scale(Stats.REGEN) + (s.total(Stats.HURT_REGEN) if player.health.current * 2 < player.health.max_health else 0.0) \
		+ (s.total(Stats.FIRE_REGEN) if _by_fire else 0.0)


func stands_firm() -> bool:
	return player.stats.has(Stats.IMMOVABLE) or (player.stats.has(Stats.NO_RETREAT) and player.gatherer.is_swinging())
