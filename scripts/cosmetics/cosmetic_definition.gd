class_name CosmeticDefinition
extends Resource
## A look of the wardrobe: a mask, shoulders, a cloak, a whole outfit, a weapon's or a shield's look, or a spirit companion.
## Looks only, never strength. Written to data/cosmetics/ by tools/cosmetics/build_cosmetics.py from
## tools/cosmetics/cosmetics_plan.py; change it there.

const DIR: String = "res://data/cosmetics/"
const ICONS: String = "res://assets/icons/cosmetics/%s.png"
## The places of the wardrobe: place -> the slots that go there.
const P_HEAD: PackedStringArray = ["head"]
const P_SHOULDERS: PackedStringArray = ["shoulders"]
const P_BACK: PackedStringArray = ["back"]
const P_BODY: PackedStringArray = ["body"]
const P_WEAPON: PackedStringArray = ["weapon", "bow"]
const P_SHIELD: PackedStringArray = ["shield"]
const P_COMPANION: PackedStringArray = ["companion"]
const PLACES: Dictionary[String, PackedStringArray] = {
	"head": P_HEAD, "shoulders": P_SHOULDERS, "back": P_BACK, "body": P_BODY, "weapon": P_WEAPON, "shield": P_SHIELD, "companion": P_COMPANION,
}

@export var id: String = ""
## head, shoulders, back, body (a whole outfit), weapon, bow, shield or companion
@export var slot: String = ""
@export var order: int = 0
@export var display_name: String = ""
@export var theme: String = ""
@export var line: String = ""
@export_file("*.gltf") var model: String = ""
## A companion: how big against the creature it is made of.
@export var size: float = 1.0
@export var light: Color = Color.WHITE
## Where its lights are: worn = on the standing hero, held = on the thing itself.
@export var lights_at: PackedVector3Array = []
@export var power: float = 1.0
## The hero's own meshes it takes the place of.
@export var hides: PackedStringArray = []
## Kinds of weapon in the hand it can lie over (WeaponDefinition.kind).
@export var kinds: PackedStringArray = []

@export_group("How it is earned")
## fell (so many foes), shop (the wandering merchant) or pieces (companions)
@export var source: String = ""
## The creatures whose fall counts, or the looks that call it.
@export var of: PackedStringArray = []
## How many of them, or a price.
@export var number: float = 0.0
## The fall of this one gives the next look of its theme at once.
@export var boss: String = ""
## The same in words, for the player.
@export var how: String = ""

static var _all: Dictionary[String, CosmeticDefinition] = {}


## Every one, in order.
static func load_all() -> Dictionary[String, CosmeticDefinition]:
	if _all.is_empty():
		var found: Array[CosmeticDefinition] = []
		for f: String in ResourceLoader.list_directory(DIR):
			if f.ends_with(".tres"):
				found.append(load(DIR + f))
		found.sort_custom(func(a: CosmeticDefinition, b: CosmeticDefinition) -> bool: return a.order < b.order)
		for c: CosmeticDefinition in found:
			_all[c.id] = c
	return _all


static func by_id(look_id: String) -> CosmeticDefinition:
	return load_all().get(look_id)


## All that is earned one way: from("fell", "alpha_wolf"), from("shop").
static func from(way: String, whose: String = "") -> Array[CosmeticDefinition]:
	var out: Array[CosmeticDefinition] = []
	for c: CosmeticDefinition in load_all().values():
		if c.source == way and (whose == "" or c.of.has(whose)):
			out.append(c)
	return out


## All that belong to one place of the wardrobe.
static func of_place(place: String) -> Array[CosmeticDefinition]:
	var out: Array[CosmeticDefinition] = []
	for c: CosmeticDefinition in load_all().values():
		if PLACES[place].has(c.slot):
			out.append(c)
	return out


func place() -> String:
	for p: String in PLACES:
		if PLACES[p].has(slot):
			return p
	return ""


func icon_path() -> String:
	return ICONS % id


## "Mask", "Look of a sword or a spear" ...
func kind_line() -> String:
	if not kinds.is_empty():
		return "Look of a " + " or a ".join(kinds)
	return {"head": "Headpiece", "shoulders": "Shoulders", "back": "Back", "body": "Whole outfit", "shield": "Look of a shield", "companion": "Companion"}.get(slot, "")


func price() -> int:
	return int(number) if source == "shop" else 0
