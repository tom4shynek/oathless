class_name PlayerStats
extends Node
## Adds up what the player's level, equipment and talents give. Each giver
## sets its own bonus under its name (set_bonus); whoever needs a number asks
## total(). Holds no other state and knows no item or talent.

signal changed

## Defense that halves what gets through.
const DEFENSE_HALF: float = 60.0
## A critical hit does this much before bonuses.
const CRIT_BASE: float = 1.5
## "Badly hurt": below this share of health.
const HURT_SHARE: float = 0.4
const EXECUTE_SHARE: float = 0.35

var _bonuses: Dictionary = {}  # giver -> {stat: amount}


func set_bonus(giver: StringName, bonus: Dictionary) -> void:
	if _bonuses.get(giver, {}) == bonus:
		return
	_bonuses[giver] = bonus
	changed.emit()


func total(stat: StringName) -> float:
	var sum: float = 0.0
	for giver: StringName in _bonuses:
		sum += float((_bonuses[giver] as Dictionary).get(stat, 0.0))
	return sum


## 1.0 + the bonus: what a speed or a damage is multiplied by.
func scale(stat: StringName) -> float:
	return maxf(0.1, 1.0 + total(stat))


## Share of a blow that armour takes away (0..1).
func damage_reduction() -> float:
	var d: float = maxf(total(Stats.DEFENSE), 0.0)
	return d / (d + DEFENSE_HALF)


## The numbers are small, so a fraction becomes a chance of one more point.
static func whole(value: float) -> int:
	return floori(value) + (1 if randf() < value - floorf(value) - 0.0001 else 0)


static func add(to: Dictionary, bonus: Dictionary, times: float = 1.0) -> void:
	for stat: StringName in bonus:
		to[stat] = float(to.get(stat, 0.0)) + float(bonus[stat]) * times
