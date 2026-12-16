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
## Experience for level 2, and how much more each further level takes.
@export var first_level: int = 40
@export var level_growth: int = 25
@export var points: int = 1
@export var points_per_level: int = 1
@export var health_per_level: int = 1

var level: int = 1
var experience: int = 0


func needed() -> int:
	return first_level + (level - 1) * level_growth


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
		if stats:
			stats.set_bonus(&"level", {Stats.HEALTH: (level - 1) * health_per_level})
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
