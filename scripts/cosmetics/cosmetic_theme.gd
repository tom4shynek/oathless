class_name CosmeticTheme
extends Resource
## A theme of the looks (Ghost Stag, Moon Wolf ...), as the journal shows them. What belongs to it = CosmeticDefinition.theme.
## Written to data/cosmetic_themes/ by tools/cosmetics/build_cosmetics.py from tools/cosmetics/cosmetics_plan.py.

const DIR: String = "res://data/cosmetic_themes/"
## The drawer of single things: no whole to be worn at once.
const SINGLE: String = "Curiosities"
const SLOTS: PackedStringArray = ["head", "shoulders", "back", "body", "weapon", "bow", "shield"]

@export var id: String = ""
@export var order: int = 0
## The photograph behind it (assets/journal/places).
@export var place: String = ""
@export var line: String = ""

static var _all: Array[CosmeticTheme] = []


static func load_all() -> Array[CosmeticTheme]:
	if _all.is_empty():
		for f: String in ResourceLoader.list_directory(DIR):
			if f.ends_with(".tres"):
				_all.append(load(DIR + f))
		_all.sort_custom(func(a: CosmeticTheme, b: CosmeticTheme) -> bool: return a.order < b.order)
	return _all


static func by_id(theme: String) -> CosmeticTheme:
	for t: CosmeticTheme in load_all():
		if t.id == theme:
			return t
	return null


func is_single() -> bool:
	return id == SINGLE


## Its looks from head to hand, without the companion.
func pieces() -> Array[CosmeticDefinition]:
	var out: Array[CosmeticDefinition] = []
	for c: CosmeticDefinition in CosmeticDefinition.load_all().values():
		if c.theme == id and SLOTS.has(c.slot):
			out.append(c)
	out.sort_custom(func(a: CosmeticDefinition, b: CosmeticDefinition) -> bool:
		return a.order < b.order if a.slot == b.slot else SLOTS.find(a.slot) < SLOTS.find(b.slot))
	return out


## The companion its looks call (null = none).
func companion() -> CosmeticDefinition:
	for c: CosmeticDefinition in CosmeticDefinition.load_all().values():
		if c.theme == id and c.slot == "companion":
			return c
	return null


## What it is known by: its first headpiece.
func sign_piece() -> CosmeticDefinition:
	return pieces()[0]


func light() -> Color:
	return Color(1.0, 0.8, 0.42) if is_single() else pieces()[0].light


## (his, all)
func totals(wardrobe: Wardrobe) -> Vector2i:
	var all: Array[CosmeticDefinition] = pieces()
	return Vector2i(all.filter(func(c: CosmeticDefinition) -> bool: return wardrobe.has(c.id)).size(), all.size())
