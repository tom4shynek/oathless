class_name QuestDefinition
extends Resource
## A side quest (data/quests/<id>.tres, written by tools/quests/build_quests.py from
## tools/quests/quest_plan.py; change it there).
## objectives: each {"kind", "target", "count", "place", "model"} – kinds: kill, gather, go, talk, find, use, build,
## craft, night, follow, station, enchant (see quest_plan.py). The tracker shows them as lines, ticked off one by one.

@export var id: String = ""
## A quest of the main story: blue signs (over the head, on the maps, in the tracker and journal) instead of gold.
@export var main: bool = false
## What "gather" steps asked for stays in the backpack when handed in (it is needed next).
@export var keep_items: bool = false
## Its steps are all open from the start and done in whatever order comes (one trip to one place).
@export var any_order: bool = false
## Another quest that wants the same foe: one felled for it counts here too when this one is taken only afterwards.
@export var shares: String = ""
@export var giver: String = ""
## Who it is handed in to, if not its giver (NpcDefinition id; ask `handed_to()`).
@export var receiver: String = ""
## Who swears when it is handed in, and lives from then on just where they stand ("" = nobody).
@export var stays: String = ""
@export var display_name: String = ""
@export var level: int = 1
## Its heading in the journal: the place or person it belongs to ("Hollow Farm", "Shrines" ...).
@export var area: String = ""
## Opens only after this quest is done ("" = from the start); "a+b" = after all of these.
@export var after: String = ""
## "night" = given (and some steps done) only between dusk and dawn; another quest's choice id = only after that choice.
@export var needs: String = ""
## Stations the things it asks for are made at (written by build_quests.py): offered only once they stand.
@export var stations: PackedStringArray = []
@export var objectives: Array[Dictionary] = []
@export var xp: int = 0
@export var coins: int = 0
## item id -> how many
@export var items: Dictionary[String, int] = {}
@export var offer: PackedStringArray = []
## [question, answer, question, answer ...] the player may ask before deciding.
@export var questions: PackedStringArray = []
@export var accept: String = "I'll do it."
@export var decline: String = "Not now."
@export var waiting: String = ""
@export var done: PackedStringArray = []
@export_multiline var journal: String = ""
@export var summary: String = ""
## A choice at the end: {"prompt": text, "options": [[answer, choice id, {"xp", "coin", "items"}], ...]}
@export var choice: Dictionary = {}
## Quest thing -> [heading, words]: what is told when it is taken or used.
@export var reads: Dictionary = {}
## Quest thing -> {"who", "says"}: the past seen at it (CompanyVision).
@export var visions: Dictionary = {}
## [[kit model, place, [x, z] from its middle, degrees], ...]: what stands about from this quest on, and stays.
@export var dressing: Array = []
## Who waits where while this quest is under way: person -> [place, x, z] (metres from its middle).
@export var people: Dictionary = {}
## It begins by itself as soon as the one before it is done.
@export var auto: bool = false

## Spots of the story that are no great place, site or landmark: id -> [name, where].
const SPOTS: Dictionary = {
	"waking_stone": ["the broken stone", Vector2(-44.0, -6.0)],
	"joan_house": ["Joan's half-built house", Vector2(85.0, -45.0)],
	"edric_camp": ["Edric's camp", Vector2(-94.0, 0.0)],
	"edric_trail_1": ["the blood trail", Vector2(-92.0, -34.0)],
	"edric_trail_2": ["the blood trail", Vector2(-88.0, -66.0)],
	"edric_trail_3": ["the blood trail", Vector2(-84.0, -94.0)],
	"edric_trap": ["the old wolf run", Vector2(-80.0, -115.0)],
	"maud_field": ["Maud's far field", Vector2(-130.0, 60.0)],
	"hollow_edge": ["the edge of the Hollow", Vector2(-215.0, -165.0)],
	"green_hollow": ["Green Hollow", Vector2(380.0, 160.0)],
	"crooked_wood": ["the Crooked Wood", Vector2(-272.0, -196.0)],
	"crows_edge": ["the edge of the Field of Crows", Vector2(-388.0, 230.0)],
	"company_camp": ["the Company's camp", Vector2(-346.0, 184.0)],
}
## "craft" steps that take a whole class of things: what stands for it in pictures.
const CLASSES: Dictionary = {"any_armor": "iron_armor_chestplate", "any_rare": "ironbark_sword"}


static var _all: Dictionary[String, QuestDefinition] = {}


static func load_all() -> Dictionary[String, QuestDefinition]:
	if _all.is_empty():
		var dir: DirAccess = DirAccess.open("res://data/quests")
		if dir != null:
			for f: String in dir.get_files():
				if f.ends_with(".tres"):
					var q: QuestDefinition = load("res://data/quests/" + f)
					_all[q.id] = q
	return _all


## Is `item` what a "craft" step asks for: the very thing, or one of its class (CLASSES)?
static func wants_made(target: String, item: ItemDefinition) -> bool:
	var worn: bool = item.equipment != null and item.equipment.slot in ["head", "chest", "legs", "feet", "hands"]
	match target:
		"any_armor":
			return worn
		"any_rare":
			return item.rarity >= 2 and (worn or item.weapon != null or (item.equipment != null and item.equipment.slot == "shield"))
	return target == item.id


## The quests that come before it.
func befores() -> PackedStringArray:
	return after.split("+", false)


## The people who have a place in the player's camp now, and where (QuestWorld3D keeps it).
static var in_camp: Dictionary[String, Vector2] = {}
## Stations made and waiting in the backpack to be put up (QuestWorld3D keeps it).
static var to_put_up: Dictionary[String, bool] = {}
## Seconds left of a step with a time, by the person it is about (QuestWorld3D keeps it).
static var clocks: Dictionary[String, int] = {}


static func by_id(quest_id: String) -> QuestDefinition:
	return load_all().get(quest_id)


## The line of an objective in the tracker and journal: "Hunt wolves  3 / 5".
static func line(o: Dictionary) -> String:
	var count: int = o.get("count", 1)
	var target: String = o.get("target", "")
	var place: String = QuestDefinition.place_name(o.get("place", ""))
	if o.get("kind", "") == "station" and to_put_up.has(target):
		return "Put up the %s" % StationDefinition.load_all()[target].display_name
	if o.get("label", "") != "":
		if (o.get("place", "") as String).begins_with("encampment_") or o.has("beset"):  # which hut or tower: the map shows it
			place = ""
		return o["label"] + (("  ·  " + place) if place != "" and o["kind"] in ["kill", "find", "use", "gather"] else "")
	match o.get("kind", ""):
		"kill":
			var e: String = target.replace("_", " ").capitalize()
			if count > 1 and not e.ends_with("s"):
				e += "s"
			return "Defeat %d %s" % [count, e] + (("  ·  " + place) if place != "" else "")
		"gather":
			var item: ItemDefinition = ItemDefinition.by_id(target)
			var what: String = item.display_name if item != null else target
			return ("%s  ·  %s" % [what, place]) if place != "" else "Gather " + what  # with its place it is short enough to fit
		"craft":
			var made: ItemDefinition = ItemDefinition.by_id(target)
			return "Make %s" % (made.display_name if made != null else target)
		"go":
			return "Go to %s" % QuestDefinition.place_name(target)
		"talk":
			var n: NpcDefinition = NpcDefinition.by_id(target)
			return "Speak with %s" % (n.display_name if n != null else target)
		"find":
			return "Find %s" % target.replace("_", " ").trim_suffix(" 1").trim_suffix(" 2").trim_suffix(" 3")
		"use":
			return "Use the %s at %s" % [target.get_slice("_", 0), place]
		"build":
			return "Build %s" % (("%d %s" % [count, target]) if target[0] == target[0].to_upper() else target.replace("_", " "))
		"night":
			return "Wait for nightfall"
		"station":
			var st: StationDefinition = StationDefinition.load_all().get(target)
			return "Make and place the %s" % (st.display_name if st != null else target.replace("_", " "))
		"settle":
			return "Give %s a place in your camp" % QuestWorld3D.e_npc(target)
		"follow":
			var who: NpcDefinition = NpcDefinition.by_id(target)
			return "Walk with %s to %s" % [who.display_name if who != null else target.capitalize(), place] + ("  ·  %d:%02d" % [clocks[target] / 60, clocks[target] % 60] if clocks.has(target) and o.has("within") else "")
	return target


## Whom it is handed in to.
func handed_to() -> String:
	return receiver if receiver != "" else giver


## Whom to see to take it: "Speak with Edric Tamsworth".
func lead_line() -> String:
	return QuestDefinition.line({"kind": "talk", "target": giver})


## Where they live: "Trapper's Cabin".
func giver_place() -> String:
	var n: NpcDefinition = NpcDefinition.by_id(giver)
	if in_camp.has(giver):
		return "your camp"
	return QuestDefinition.place_name(n.home) if n != null else ""


## A place id of the world as the map names it.
static func place_name(place: String) -> String:
	if place == "" or place.begins_with("by_"):
		return ""
	if SPOTS.has(place):
		return SPOTS[place][0]
	if WorldPlaces.PLACES.has(place):
		return WorldPlaces.PLACES[place]["name"]
	if ForestWorld.SITE_NAMES.has(place):
		return ForestWorld.SITE_NAMES[place]
	return {"elder_oak": "The Elder Oak", "beacon_tower": "Beacon Tower", "old_stones": "The Old Stones", "road": "the north road", "old_road": "the old road",
		"deep_wood": "the Deep Wood"}.get(place, place.replace("_", " ").capitalize())


## Where a place id lies in the world (sites, great places, landmarks, ponds; "road" = on the north road by the homestead).
static func spot(world: ForestWorld, place: String) -> Vector2:
	if world.scatter.sites.has(place):
		return world.scatter.sites[place]
	if place.begins_with("by_"):  # beside somebody of the camp, on the side to the middle of it
		var at: Vector2 = in_camp.get(place.trim_prefix("by_"), ForestTerrain.CLEARING_C)
		return at + (ForestTerrain.CLEARING_C - at).normalized() * 3.0
	if SPOTS.has(place):
		return SPOTS[place][1]
	if WorldPlaces.PLACES.has(place):
		return WorldPlaces.centre(place)
	var named: String = place_name(place)
	for mark: Dictionary in WorldPlaces.LANDMARKS:
		if mark["name"] == named:
			return mark["at"]
	for pond: Dictionary in GloamPlaces.all_ponds():
		if (pond["name"] as String).to_snake_case() == place:
			return pond["at"]
	if world.scatter.sites.has("homestead"):
		return world.scatter.sites["homestead"] + (Vector2(26, -40) if place in ["road", "old_road"] else Vector2(0, -60))
	return Vector2.ZERO
