class_name LevelFinds
extends Resource
## What stronger places give on top of their own loot (data/loot/level_finds.tres): a find of the tier their level
## belongs to (WorldLevels.loot_tier: 7–12 uncommon, 13–18 rare, 19+ epic), picked by weight (LootEntry.chance).
## Enemies (Enemy3D._drop_loot) and chests (TreasureChest3D._spill) roll it with their own chance.

const PATH: String = "res://data/loot/level_finds.tres"

@export var uncommon: Array[LootEntry] = []
@export var rare: Array[LootEntry] = []
@export var epic: Array[LootEntry] = []
## How often a common foe, an elite and a chest give a find.
@export_range(0.0, 1.0, 0.01) var foe_chance: float = 0.12
@export_range(0.0, 1.0, 0.01) var elite_chance: float = 0.5
@export_range(0.0, 1.0, 0.01) var chest_chance: float = 0.7

static var _loaded: LevelFinds


static func get_default() -> LevelFinds:
	if _loaded == null and ResourceLoader.exists(PATH):
		_loaded = load(PATH) as LevelFinds
	return _loaded


func pool(tier: int) -> Array[LootEntry]:
	match tier:
		1:
			return uncommon
		2:
			return rare
		3:
			return epic
	return []


## A find for `level` with `chance`: {} or {item: amount}.
func roll(level: int, chance: float, rng: RandomNumberGenerator) -> Dictionary[ItemDefinition, int]:
	var out: Dictionary[ItemDefinition, int] = {}
	var list: Array[LootEntry] = pool(WorldLevels.loot_tier(level))
	if list.is_empty() or rng.randf() > chance:
		return out
	var total: float = 0.0
	for e: LootEntry in list:
		total += e.chance
	var at: float = rng.randf() * total
	for e: LootEntry in list:
		at -= e.chance
		if at <= 0.0 or e == list.back():
			if e.item != null:
				out[e.item] = rng.randi_range(e.min_amount, maxi(e.min_amount, e.max_amount))
			break
	return out
