class_name ExperienceRewards
extends Node
## Gives experience for what the player does in the world (GDD §3.2): kills,
## felled trees, broken rocks, picked plants, opened chests and places seen for the first time.

## A named place entered for the first time.
signal discovered(place: String)

const REWARD: Dictionary[String, int] = {"tree": 4, "stump": 1, "rock": 5, "plant": 3, "loose": 1}
const DISCOVERY: int = 20
const CHECK: float = 0.5

var seen: Dictionary[String, bool] = {}
var _player: Player3D
var _world: ForestWorld
var _since: float = 0.0
var _last_target: Dictionary = {}


func setup(world: ForestWorld, player: Player3D, bands: Array[EnemyBands3D]) -> void:
	_world = world
	_player = player
	seen[_place()] = true  # where the story starts is no discovery
	world.harvest.harvested.connect(_on_harvested)
	for b: EnemyBands3D in bands:
		b.enemy_died.connect(_on_enemy_died)


func _physics_process(delta: float) -> void:
	_since += delta
	if _since < CHECK or _player == null or _player.is_dead():
		return
	_since = 0.0
	for site: Dictionary in _world.scatter.wild_sites:  # the maps show it from now on
		if not site["found"]:
			site["found"] = (site["at"] as Vector2).distance_to(Vector2(_player.global_position.x, _player.global_position.z)) < float(site["radius"]) + 4.0
	var place: String = _place()
	if place != "" and not seen.has(place):
		seen[place] = true
		discovered.emit(place)
		_player.progression.gain(DISCOVERY, "Discovery")


func _place() -> String:
	return _world.place_name(_player.global_position.x, _player.global_position.z)


func _on_enemy_died(enemy: Enemy3D) -> void:
	_player.progression.gain(enemy.experience_for(_player.progression.level), enemy.definition.display_name)


func on_chest_opened(chest: TreasureChest3D) -> void:
	_player.progression.gain(chest.definition.experience, chest.definition.display_name)


func on_crafted(recipe: RecipeDefinition, times: int) -> void:
	_player.progression.gain(recipe.experience * times, "Crafting")


func _on_harvested(target: Dictionary, _item: ItemDefinition, _amount: int) -> void:
	if is_same(target, _last_target):  # one reward, however many things fell out
		return
	_last_target = target
	var kind: String = (target["def"] as HarvestableDefinition).kind
	_player.progression.gain(REWARD.get(kind, 1), kind.capitalize())


func save_state() -> Dictionary:
	var finds: PackedStringArray = []
	for site: Dictionary in _world.scatter.wild_sites:
		if site["found"]:
			finds.append(SaveGames.spot(site["at"]))
	return {"places": seen.keys(), "finds": finds}


func load_state(state: Dictionary) -> void:
	for place: Variant in state.get("places", []):
		seen[str(place)] = true
	var finds: Array = state.get("finds", [])
	for site: Dictionary in _world.scatter.wild_sites:
		site["found"] = finds.has(SaveGames.spot(site["at"]))
