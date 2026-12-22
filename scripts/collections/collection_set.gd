class_name CollectionSet
extends Resource
## One set of the journal's Collections (data/collections/<id>.tres, written by tools/collections/build_collections.py
## from tools/collections/collections_plan.py; change it there).

## The four kinds, in the order the journal shows them: what it is called, and how a new one is announced.
const CATEGORIES: Dictionary[String, Array] = {"beasts": ["Beasts & Foes", "NEW AMONG BEASTS & FOES"], "herbs": ["Herbarium", "NEW IN THE HERBARIUM"],
	"treasures": ["Treasures", "NEW AMONG THE TREASURES"], "places": ["Places", "NEW ON THE MAP"]}

@export var id: String = ""
@export var category: String = ""
@export var order: int = 0
@export var display_name: String = ""
## Under its name.
@export var line: String = ""
## Said when it is whole.
@export var whole: String = ""
## What belongs to it: {"id", "name", "need", "where", "words", "hint" (while unknown), "counted" ("FELLED"), "head" and
## "slots" (the row of small pictures: "item:", "creature:", "chest:", "npc:" + id, or "note:<icon>:<words>")}.
@export var entries: Array[Dictionary] = []
## For the whole set: experience, a thing for the home, and a bonus for good (Stats id -> amount).
@export var xp: int = 0
@export var item: String = ""
@export var bonus: Dictionary = {}

static var _all: Array[CollectionSet] = []


## Every set, in the journal's order.
static func load_all() -> Array[CollectionSet]:
	if _all.is_empty():
		for f: String in DirAccess.get_files_at("res://data/collections"):
			if f.trim_suffix(".remap").ends_with(".tres"):
				_all.append(load("res://data/collections/" + f.trim_suffix(".remap")))
		_all.sort_custom(func(a: CollectionSet, b: CollectionSet) -> bool: return a.order < b.order)
	return _all


static func by_id(set_id: String) -> CollectionSet:
	for s: CollectionSet in load_all():
		if s.id == set_id:
			return s
	return null


static func of(p_category: String) -> Array[CollectionSet]:
	return load_all().filter(func(s: CollectionSet) -> bool: return s.category == p_category)


## The bonus in words. The same share of blade and magic is said once: "+5% Damage".
func bonus_line() -> String:
	if bonus.has("melee_damage") and bonus.get("ranged_damage") == bonus["melee_damage"]:
		return "%s damage" % Stats.amount(Stats.MELEE, bonus["melee_damage"])
	var out: PackedStringArray = []
	for stat: String in bonus:
		out.append("%s %s" % [Stats.amount(stat, bonus[stat]), Stats.title(stat).to_lower()])
	return ", ".join(out)
