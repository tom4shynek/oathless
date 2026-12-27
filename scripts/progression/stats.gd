class_name Stats
extends RefCounted
## Names of everything a talent, a piece of equipment or a full set can change,
## and how the UI writes it. A bonus is a Dictionary: stat id -> amount
## (shares as 0.08 = 8 %). PlayerStats adds them up.

const HEALTH: StringName = &"health"
const MANA: StringName = &"mana"
const STAMINA: StringName = &"stamina"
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
const STRENGTH: StringName = &"strength"
const DEXTERITY: StringName = &"dexterity"
const INTELLIGENCE: StringName = &"intelligence"
const VITALITY: StringName = &"vitality"
const BLOCK: StringName = &"block"
const THORNS: StringName = &"thorns"
const STAND_DEFENSE: StringName = &"stand_defense"
const GRUDGE: StringName = &"grudge"
const ARMOR_POWER: StringName = &"armor_power"
const NEAR_DEFENSE: StringName = &"near_defense"
const HURT_REGEN: StringName = &"hurt_regen"
const UNBROKEN: StringName = &"unbroken"
const DAMAGE_TAKEN: StringName = &"damage_taken"
const IMMOVABLE: StringName = &"immovable"
const BLEED: StringName = &"bleed"
const RIPOSTE: StringName = &"riposte"
const KILL_HASTE: StringName = &"kill_haste"
const THIRD_CUT: StringName = &"third_cut"
const GIANT_SLAYER: StringName = &"giant_slayer"
const NO_RETREAT: StringName = &"no_retreat"
const RED_MIST: StringName = &"red_mist"
const BLADE_DANCE: StringName = &"blade_dance"
const LIFE_ON_HIT: StringName = &"life_on_hit"
const DAGGER_SPEED: StringName = &"dagger_speed"
const NOTICED: StringName = &"noticed"
const BACKSTAB: StringName = &"backstab"
const DAGGER_POISON: StringName = &"dagger_poison"
const LEATHER_DODGE: StringName = &"leather_dodge"
const DAGGER_CRIT_POWER: StringName = &"dagger_crit_power"
const EXPLOIT: StringName = &"exploit"
const UNSEEN_CRIT: StringName = &"unseen_crit"
const COLD_BLOOD: StringName = &"cold_blood"
const UNSEEN: StringName = &"unseen"
const FESTERING: StringName = &"festering"
const FAR_MARK: StringName = &"far_mark"
const STATIC: StringName = &"static"
const CAST_MOVE: StringName = &"cast_move"
const BOLT_CRIT: StringName = &"bolt_crit"
const CRIT_STUN: StringName = &"crit_stun"
const LEAP_CHANCE: StringName = &"leap_chance"
const HURT_MAGIC: StringName = &"hurt_magic"
const HURT_HASTE: StringName = &"hurt_haste"
const OVERCHARGE: StringName = &"overcharge"
const STORM_EYE: StringName = &"storm_eye"
const TWIN_STORM: StringName = &"twin_storm"
const STAFF: StringName = &"staff_damage"
const BARK_DEFENSE: StringName = &"bark_defense"
const SPELL_AREA: StringName = &"spell_area"
const SPELL_TIME: StringName = &"spell_time"
const MAGIC_SLOW: StringName = &"magic_slow"
const MAGIC_LEECH: StringName = &"magic_leech"
const EVIL_EYE: StringName = &"evil_eye"
const HEAVY_WORDS: StringName = &"heavy_words"
const STAFF_RANGE: StringName = &"staff_range"
const WORLD_ROOT: StringName = &"world_root"
const FIRE_REGEN: StringName = &"fire_regen"
const LIGHT_IRON: StringName = &"light_iron"
const STORM_OF_STEEL: StringName = &"storm_of_steel"
const FEY_STEP: StringName = &"fey_step"
const RUNED_BLADE: StringName = &"runed_blade"
const WARD: StringName = &"ward"
const LIVING_RUNE: StringName = &"living_rune"
const BOW: StringName = &"bow_damage"
const ARROW_RANGE: StringName = &"arrow_range"
const ARROW_BLEED: StringName = &"arrow_bleed"
const FLETCHER: StringName = &"fletcher"
const PIERCE: StringName = &"pierce"
const FIRST_ARROW: StringName = &"first_arrow"
const CHARGED_ARROWS: StringName = &"charged_arrows"

## stat -> [name, unit]: "%" = a share, "" = points, anything else is written after the number; "!" = there or not, told in words only.
const LINES: Dictionary = {
	HEALTH: ["Health", ""], MANA: ["Mana", ""], STAMINA: ["Stamina", ""], DEFENSE: ["Defense", ""], MELEE: ["Melee damage", "%"], RANGED: ["Magic damage", "%"],
	CRIT: ["Critical chance", "%"], CRIT_POWER: ["Critical damage", "%"], MELEE_SPEED: ["Attack speed", "%"],
	RANGED_SPEED: ["Casting speed", "%"], ARC: ["Swing width", "°"], RANGE: ["Range of magic", " m"], KNOCKBACK: ["Knockback", "%"],
	MOVE: ["Movement speed", "%"], DODGE: ["Chance to slip a blow", "%"], LIFE_ON_KILL: ["Health per kill", ""],
	EXECUTE: ["Damage to the badly hurt", "%"], FURY: ["Damage when badly hurt", "%"], HUNT: ["Speed after a kill", "%"],
	CHAIN: ["Lightning leaps on", "%"], HARVEST: ["Felling and mining", "%"], HARVEST_YIELD: ["Chance of more wood and ore", "%"],
	FORAGE_YIELD: ["Chance of more plants", "%"], EXPERIENCE: ["Experience", "%"], FOOD: ["Healing from food", "%"],
	REACH: ["Pick-up reach", " m"], COINS: ["Coins found", "%"], REGEN: ["Regeneration", "%"],
	POISON_RESIST: ["Poison resistance", "%"], SECOND_WIND: ["Second wind", "%"],
	STRENGTH: ["Strength", ""],
	DEXTERITY: ["Dexterity", ""],
	INTELLIGENCE: ["Intelligence", ""],
	VITALITY: ["Vitality", ""],
	BLOCK: ["Chance to block with a shield", "%"],
	THORNS: ["Blow returned", "%"],
	STAND_DEFENSE: ["Defense while standing", ""],
	GRUDGE: ["Damage after a block", "%"],
	ARMOR_POWER: ["Strength of armour", "%"],
	NEAR_DEFENSE: ["Defense per enemy near", ""],
	HURT_REGEN: ["Regeneration below half health", "%"],
	UNBROKEN: ["", "!"],
	DAMAGE_TAKEN: ["Damage taken", "%"],
	IMMOVABLE: ["", "!"],
	BLEED: ["Bleeding", ""],
	RIPOSTE: ["Critical chance after a dodge", "%"],
	KILL_HASTE: ["Swing speed after a kill", "%"],
	THIRD_CUT: ["", "!"],
	GIANT_SLAYER: ["Damage to great enemies", "%"],
	NO_RETREAT: ["", "!"],
	RED_MIST: ["Damage near death", "%"],
	BLADE_DANCE: ["Swing speed per hit", "%"],
	LIFE_ON_HIT: ["", "!"],
	DAGGER_SPEED: ["Dagger speed", "%"],
	NOTICED: ["Distance you are noticed from", "%"],
	BACKSTAB: ["Damage from behind", "%"],
	DAGGER_POISON: ["Poison of daggers", ""],
	LEATHER_DODGE: ["Chance to slip a blow in leather", "%"],
	DAGGER_CRIT_POWER: ["Critical damage of daggers", "%"],
	EXPLOIT: ["Damage to the weakened", "%"],
	UNSEEN_CRIT: ["Critical chance unnoticed", "%"],
	COLD_BLOOD: ["", "!"],
	UNSEEN: ["", "!"],
	FESTERING: ["", "!"],
	FAR_MARK: ["Damage per metre", "%"],
	STATIC: ["Damage of the next bolt", "%"],
	CAST_MOVE: ["Slowing while casting taken away", "%"],
	BOLT_CRIT: ["Critical chance of bolts", "%"],
	CRIT_STUN: ["Stun of critical bolts", " s"],
	LEAP_CHANCE: ["Chance to leap on", "%"],
	HURT_MAGIC: ["Magic damage when badly hurt", "%"],
	HURT_HASTE: ["", "!"],
	OVERCHARGE: ["", "!"],
	STORM_EYE: ["", "!"],
	TWIN_STORM: ["", "!"],
	STAFF: ["Damage of staves", "%"],
	BARK_DEFENSE: ["Defense without metal", ""],
	SPELL_AREA: ["Size of bursts and circles", "%"], SPELL_TIME: ["Spells on the ground last", " s"],
	MAGIC_SLOW: ["Slowing by magic", "%"],
	MAGIC_LEECH: ["Magic damage back as health", "%"],
	EVIL_EYE: ["Damage to the struck", "%"],
	HEAVY_WORDS: ["Magic damage to the slowed", "%"],
	STAFF_RANGE: ["Staff range", " m"],
	WORLD_ROOT: ["", "!"],
	FIRE_REGEN: ["Regeneration by a fire", "%"],
	LIGHT_IRON: ["Weight of armour taken away", "%"],
	STORM_OF_STEEL: ["", "!"],
	FEY_STEP: ["Slowing by your trail", "%"],
	RUNED_BLADE: ["Magic damage that counts for blades", "%"],
	WARD: ["Defense after a spell", ""],
	LIVING_RUNE: ["", "!"],
	BOW: ["Bow damage", "%"],
	ARROW_RANGE: ["Flight of arrows", "%"],
	ARROW_BLEED: ["Bleeding from arrows", ""],
	FLETCHER: ["Arrows found again", "%"],
	PIERCE: ["", "!"],
	FIRST_ARROW: ["", "!"],
	CHARGED_ARROWS: ["Lightning in arrows", "%"],
}


## Is it a number worth a line?
static func counts(stat: StringName) -> bool:
	return not LINES.has(stat) or LINES[stat][1] != "!"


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
