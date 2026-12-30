class_name NpcDefinition
extends Resource
## One of the people of the Wildwood who give side quests (data/npcs/<id>.tres, written by
## tools/quests/build_quests.py from tools/quests/quest_plan.py).

@export var id: String = ""
@export var display_name: String = ""
## Under the name: "Smith", "Widow of Hollow Farm" ...
@export var title: String = ""
## Where they live: a site, a place, a landmark or a pond of the world ("road" = wanders the roads), and how far from it (m).
@export var home: String = ""
@export var offset: Vector2 = Vector2.ZERO
## Stands before the door of the home's cottage (a homestead site): `offset` is then metres out from the
## front and to the side, and they look out the way the cottage does.
@export var at_door: bool = false
## Their model: assets/source_models/npcs/<model>.gltf, or a creature's (forest_goblin).
@export var model: String = ""
@export var scale: float = 1.0
## The ghost: see-through, only at night.
@export var ghost: bool = false
@export_multiline var look: String = ""
@export_multiline var voice: String = ""
@export var greeting: String = ""
## Said in passing, now and then, when the player walks by.
@export var idle_lines: PackedStringArray = []
## Sells for coins (Merchant3D, ShopWindow), and where he is day by day.
@export var trades: bool = false
@export var stops: PackedStringArray = []
## One of the camp's people: what the token that gives them a place there is called ("Smith's Oath"; item and piece `oath_<id>`), "" = stays at home.
@export var oath: String = ""
## Crafting stations made with them (their "Craft": data/crafting/npc_<id>.tres).
@export var teaches: PackedStringArray = []
## What they tell when asked to talk and no quest waits, one after another.
@export var talk: PackedStringArray = []
## The quests they give, in order.
@export var quests: PackedStringArray = []


static var _all: Dictionary[String, NpcDefinition] = {}


static func load_all() -> Dictionary[String, NpcDefinition]:
	if _all.is_empty():
		var dir: DirAccess = DirAccess.open("res://data/npcs")
		if dir != null:
			for f: String in dir.get_files():
				if f.ends_with(".tres"):
					var n: NpcDefinition = load("res://data/npcs/" + f)
					_all[n.id] = n
	return _all


static func by_id(npc_id: String) -> NpcDefinition:
	return load_all().get(npc_id)


## The people who can live in the player's camp.
static func of_camp() -> Array[NpcDefinition]:
	var out: Array[NpcDefinition] = []
	for n: NpcDefinition in load_all().values():
		if n.oath != "":
			out.append(n)
	return out


## The token that puts them in the camp.
func oath_id() -> String:
	return "oath_" + id


## What is made with them (null = nothing).
func craft() -> StationDefinition:
	var path: String = "res://data/crafting/npc_%s.tres" % id
	return load(path) as StationDefinition if ResourceLoader.exists(path) else null


func model_path() -> String:
	if model.begins_with("npc_"):
		return "res://assets/source_models/npcs/%s.gltf" % model
	return "res://assets/source_models/creatures/%s.gltf" % model
