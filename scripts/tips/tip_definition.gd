class_name TipDefinition
extends Resource
## One tip card: how a thing of the game works (data/tips/<id>.tres, written by tools/tips/build_tips.py; change it there).

@export var id: String = ""
@export var order: int = 0
## Its group in the journal.
@export var part: String = ""
@export var title: String = ""
@export var words: String = ""
## Icon of an item, or of assets/icons.
@export var picture: String = ""
## [[keys (actions, "lmb", "rmb" or letters), what they do], ...]
@export var keys: Array = []
## Seconds on the screen at most.
@export var stay: float = 45.0
## Shown in a fight too (the others wait till it is over).
@export var in_fight: bool = false
## About what he is doing this very moment, or what the story waits for: comes first and takes the place of a card that can wait.
@export var pressing: bool = false

static var _all: Array[TipDefinition] = []


static func load_all() -> Array[TipDefinition]:
	if _all.is_empty():
		for f: String in DirAccess.get_files_at("res://data/tips"):
			if f.trim_suffix(".remap").ends_with(".tres"):
				_all.append(load("res://data/tips/" + f.trim_suffix(".remap")))
		_all.sort_custom(func(a: TipDefinition, b: TipDefinition) -> bool: return a.order < b.order)
	return _all


static func by_id(tip_id: String) -> TipDefinition:
	for t: TipDefinition in load_all():
		if t.id == tip_id:
			return t
	return null
