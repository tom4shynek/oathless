class_name Stats
extends RefCounted
## Names of everything a talent, a piece of equipment or a full set can change,
## and how the UI writes it. A bonus is a Dictionary: stat id -> amount
## (shares as 0.08 = 8 %). PlayerStats adds them up.

const HEALTH: StringName = &"health"
const DEFENSE: StringName = &"defense"
const MELEE: StringName = &"melee_damage"
const RANGED: StringName = &"ranged_damage"
const CRIT: StringName = &"crit_chance"
const CRIT_POWER: StringName = &"crit_power"
const MELEE_SPEED: StringName = &"melee_speed"
const RANGED_SPEED: StringName = &"ranged_speed"
const ARC: StringName = &"swing_arc"
const RANGE: StringName = &"wand_range"
const KNOCKBACK: StringName = &"knockback"
const MOVE: StringName = &"move_speed"
const DODGE: StringName = &"dodge"
const LIFE_ON_KILL: StringName = &"life_on_kill"
const EXECUTE: StringName = &"execute"
const FURY: StringName = &"fury"
const HUNT: StringName = &"hunt_speed"
const CHAIN: StringName = &"chain_lightning"
const HARVEST: StringName = &"harvest_damage"
const HARVEST_YIELD: StringName = &"harvest_yield"
const FORAGE_YIELD: StringName = &"forage_yield"
const EXPERIENCE: StringName = &"experience"
const FOOD: StringName = &"food_healing"
const REACH: StringName = &"pickup_reach"
const COINS: StringName = &"coins"
const REGEN: StringName = &"regeneration"
const POISON_RESIST: StringName = &"poison_resistance"
const SECOND_WIND: StringName = &"second_wind"

## stat -> [name, unit]: "%" = a share, "" = points, anything else is written after the number.
const LINES: Dictionary = {
	HEALTH: ["Health", ""], DEFENSE: ["Defense", ""], MELEE: ["Melee damage", "%"], RANGED: ["Magic damage", "%"],
	CRIT: ["Critical chance", "%"], CRIT_POWER: ["Critical damage", "%"], MELEE_SPEED: ["Swing speed", "%"],
	RANGED_SPEED: ["Casting speed", "%"], ARC: ["Swing width", "°"], RANGE: ["Wand range", " m"], KNOCKBACK: ["Knockback", "%"],
	MOVE: ["Movement speed", "%"], DODGE: ["Chance to slip a blow", "%"], LIFE_ON_KILL: ["Health per kill", ""],
	EXECUTE: ["Damage to the badly hurt", "%"], FURY: ["Damage when badly hurt", "%"], HUNT: ["Speed after a kill", "%"],
	CHAIN: ["Lightning leaps on", "%"], HARVEST: ["Felling and mining", "%"], HARVEST_YIELD: ["Chance of more wood and ore", "%"],
	FORAGE_YIELD: ["Chance of more plants", "%"], EXPERIENCE: ["Experience", "%"], FOOD: ["Healing from food", "%"],
	REACH: ["Pick-up reach", " m"], COINS: ["Coins found", "%"], REGEN: ["Regeneration", "%"],
	POISON_RESIST: ["Poison resistance", "%"], SECOND_WIND: ["Second wind", "%"],
}


static func title(stat: StringName) -> String:
	return LINES[stat][0] if LINES.has(stat) else String(stat).capitalize()


## "+8%", "-10%", "+2 m", "+3"
static func amount(stat: StringName, value: float) -> String:
	var unit: String = LINES[stat][1] if LINES.has(stat) else ""
	var shown: float = value * 100.0 if unit == "%" else value
	var number: String = "%+d" % roundi(shown) if absf(shown - roundf(shown)) < 0.05 else "%+.1f" % shown
	return number + unit


static func line(stat: StringName, value: float) -> String:
	return "%s %s" % [amount(stat, value), title(stat)]
