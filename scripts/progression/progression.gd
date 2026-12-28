class_name Progression
extends Node
## Experience, level and unspent skill points (GDD §3.2). Whoever rewards the
## player calls gain(); talents take points with spend() and give them back
## with refund().

signal gained(amount: int, reason: String)
signal experience_changed(current: int, needed: int)
signal level_up(level: int)
signal points_changed(points: int)

const MAX_LEVEL: int = 50

@export var stats: PlayerStats
## Experience for level 2; a level after it takes first_level × level^level_power (rounded to 5):
## 100, 285, 520, 800, 1120, 1470 ... – the Prologue's quests alone bring a new hero to about level 4.
@export var first_level: int = 100
@export var level_power: float = 1.5
@export var points: int = 2
@export var points_per_level: int = 2
@export var health_per_level: int = 1

var level: int = 1
var experience: int = 0


func needed() -> int:
	return needed_at(level)


## Experience a player of `lv` needs for the next level.
func needed_at(lv: int) -> int:
	return maxi(5, roundi(first_level * pow(float(lv), level_power) / 5.0) * 5)


func gain(amount: int, reason: String = "") -> void:
	if amount <= 0 or level >= MAX_LEVEL:
		return
	var got: int = PlayerStats.whole(amount * (stats.scale(Stats.EXPERIENCE) if stats else 1.0))
	experience += got
	gained.emit(got, reason)
	while experience >= needed() and level < MAX_LEVEL:
		experience -= needed()
		level += 1
		points += points_per_level
		_apply()
		points_changed.emit(points)
		level_up.emit(level)
	experience_changed.emit(experience, needed())


## Up to level `to` at once, with the points of all the levels between; told once.
func reach(to: int) -> void:
	to = mini(to, MAX_LEVEL)
	if to <= level:
		return
	points += points_per_level * (to - level)
	level = to
	experience = 0
	_apply()
	points_changed.emit(points)
	level_up.emit(level)
	experience_changed.emit(experience, needed())


func spend(amount: int = 1) -> bool:
	if points < amount:
		return false
	points -= amount
	points_changed.emit(points)
	return true


func refund(amount: int) -> void:
	if amount > 0:
		points += amount
		points_changed.emit(points)


func _apply() -> void:
	if stats:
		stats.set_bonus(&"level", {Stats.HEALTH: (level - 1) * health_per_level})


func save_state() -> Dictionary:
	return {"level": level, "experience": experience, "points": points, "per_level": points_per_level}


func load_state(state: Dictionary) -> void:
	level = clampi(int(state.get("level", 1)), 1, MAX_LEVEL)
	experience = clampi(int(state.get("experience", 0)), 0, needed() - 1)
	points = maxi(int(state.get("points", 0)), 0)
	points += maxi(points_per_level - int(state.get("per_level", 1)), 0) * level  # journeys from when a level gave less
	_apply()
	points_changed.emit(points)
	experience_changed.emit(experience, needed())
