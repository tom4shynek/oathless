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

## What one point of an attribute gives besides damage (weapon_power).
const PER_POINT: Dictionary = {
	Stats.KNOCKBACK: [Stats.STRENGTH, 0.01], Stats.CRIT: [Stats.DEXTERITY, 0.005],
	Stats.RANGED_SPEED: [Stats.INTELLIGENCE, 0.01], Stats.HEALTH: [Stats.VITALITY, 2.0],
	Stats.MANA: [Stats.INTELLIGENCE, 3.0], Stats.STAMINA: [Stats.VITALITY, 3.0],
}
const DAMAGE_PER_POINT: float = 0.02

var _bonuses: Dictionary = {}  # giver -> {stat: amount}


func set_bonus(giver: StringName, bonus: Dictionary) -> void:
	if _bonuses.get(giver, {}) == bonus:
		return
	_bonuses[giver] = bonus
	changed.emit()


func total(stat: StringName) -> float:
	var sum: float = 0.0
	var weight: float = 1.0 - minf(_sum(Stats.LIGHT_IRON), 1.0) if stat == Stats.MOVE else 1.0
	for giver: StringName in _bonuses:
		var part: float = float((_bonuses[giver] as Dictionary).get(stat, 0.0))
		sum += part * weight if part < 0.0 else part
	if PER_POINT.has(stat):
		sum += _sum(PER_POINT[stat][0]) * float(PER_POINT[stat][1])
	return sum


func _sum(stat: StringName) -> float:
	var sum: float = 0.0
	for giver: StringName in _bonuses:
		sum += float((_bonuses[giver] as Dictionary).get(stat, 0.0))
	return sum


func has(stat: StringName) -> bool:
	return total(stat) > 0.0


## What the damage of a weapon is multiplied by: strength for heavy steel, dexterity for
## daggers and bows, intelligence for wands and staves, and the talents.
func weapon_power(w: WeaponDefinition) -> float:
	var strength: float = total(Stats.STRENGTH) * DAMAGE_PER_POINT
	var dexterity: float = total(Stats.DEXTERITY) * DAMAGE_PER_POINT
	var magic: float = total(Stats.RANGED) + total(Stats.INTELLIGENCE) * DAMAGE_PER_POINT
	if w.is_magic():
		return maxf(0.1, 1.0 + magic + (total(Stats.STAFF) if w.kind == "staff" else 0.0))
	if w.kind == "bow":
		return maxf(0.1, 1.0 + dexterity + total(Stats.BOW) + total(Stats.CHARGED_ARROWS))
	var own: float = dexterity if w.kind == "dagger" else strength
	if has(Stats.STORM_OF_STEEL):
		own = strength + dexterity
	return maxf(0.1, 1.0 + total(Stats.MELEE) + own + magic * total(Stats.RUNED_BLADE))


## 1.0 + the bonus: what a speed or a damage is multiplied by.
func scale(stat: StringName) -> float:
	return maxf(0.1, 1.0 + total(stat))


## Share of a blow that armour takes away (0..1).
func damage_reduction(more_defense: float = 0.0) -> float:
	var d: float = maxf((total(Stats.DEFENSE) + more_defense) * scale(Stats.ARMOR_POWER), 0.0)
	return d / (d + DEFENSE_HALF)


## The numbers are small, so a fraction becomes a chance of one more point.
static func whole(value: float) -> int:
	return floori(value) + (1 if randf() < value - floorf(value) - 0.0001 else 0)


static func add(to: Dictionary, bonus: Dictionary, times: float = 1.0) -> void:
	for stat: StringName in bonus:
		to[stat] = float(to.get(stat, 0.0)) + float(bonus[stat]) * times
