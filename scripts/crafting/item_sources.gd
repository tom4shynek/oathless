class_name ItemSources
extends RefCounted
## Where a thing is to be had, in a few words ("Copper Mine", "Wolves", "made at the Furnace"): shown under what is missing
## for a recipe. Read once from the recipes, the plants and rocks, and what the beasts leave.

const ENEMIES: String = "res://data/enemies/"
const HARVEST: String = "res://data/harvestables/"
## The ores have their mines round home (WorldPlaces).
const MINES: Dictionary[String, String] = {"copper_ore": "Copper Mine, south of home", "iron_ore": "Iron Mine, west of home", "coal": "Coal Mine, north of home"}
## Better said than read out of the data.
const KNOWN: Dictionary[String, String] = {"wood": "from trees, with an axe", "stone": "from rocks, with a pickaxe", "branch": "lies under trees", "water": "from a well", "coin": "from bandits and goblins",
	"enchanting_stone": "from the White Stag, or an Enchanting Table", "hardwood": "from old ironwoods in the far woods", "ancient_fragment": "from ancient stones and skeletons"}

static var _said: Dictionary[String, String] = {}


static func of(item: ItemDefinition) -> String:
	if _said.is_empty():
		_read()
	return _said.get(item.id, "")


static func _read() -> void:
	var from: Dictionary = {}  # item id -> names of what gives it, the surest first
	for def: HarvestableDefinition in _all(HARVEST):
		if def.drop_item != null:
			_add(from, def.drop_item.id, "grows in the wood" if def.kind == "plant" else "from rocks" if def.kind == "rock" else "from trees", 1.0)
	for def: EnemyDefinition in _all(ENEMIES):
		for l: LootEntry in def.loot:
			if l.item != null and l.chance >= 0.2 and def.base_level < 20:
				_add(from, l.item.id, "from " + def.display_name + "s" if not def.display_name.ends_with("s") else "from " + def.display_name, l.chance - def.base_level * 0.02)
	var made: Dictionary = {}
	for file: String in DirAccess.get_files_at("res://data/recipes/"):
		var r: RecipeDefinition = load("res://data/recipes/" + file.trim_suffix(".remap")) as RecipeDefinition
		if r == null or r.stations.is_empty() or made.has(r.result.id):
			continue
		for s: String in r.stations:
			var st: StationDefinition = StationDefinition.load_all().get(s)
			if st != null:
				made[r.result.id] = "made at the " + st.display_name
				break
	for id: String in made:
		_said[id] = made[id]
	for id: String in from:
		if not made.has(id):
			var all: Array = from[id]
			all.sort_custom(func(a: Array, b: Array) -> bool: return a[1] > b[1])
			_said[id] = all[0][0]
	_said.merge(KNOWN, true)
	_said.merge(MINES, true)


static func _add(to: Dictionary, id: String, words: String, weight: float) -> void:
	if not to.has(id):
		to[id] = []
	(to[id] as Array).append([words, weight])


static func _all(dir: String) -> Array:
	var out: Array = []
	for file: String in DirAccess.get_files_at(dir):
		var f: String = file.trim_suffix(".remap")
		if f.ends_with(".tres"):
			out.append(load(dir + f))
	return out
